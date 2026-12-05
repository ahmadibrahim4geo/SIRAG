"""Contextual Entity & Toponym Resolver separating Gazetteer Places from Geoscience Units (§7, §18.1, G-A04, H-A15)."""
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from scripts.geolex.governance import apply_gazetteer_publication_policy

ROOT = Path(__file__).resolve().parents[2]
GAZ_PATH = ROOT / "knowledge/arabic/diacritization/geographical_names/gazetteer.json"
GEO_ENT_PATH = ROOT / "knowledge/geoscience/geoscience_entities.jsonl"

HARAKAT_RE = re.compile(r"[\u064b-\u0652\u0670]")
UNNAMED_PLACE_LABELS = frozenset({"untitled", "unnamed", "غير مسمى", "بلا عنوان"})
GEOLOGY_CUE_RE = re.compile(
    r"\b(formation|shale|limestone|sandstone|chalk|group|member|basin|fault|stratigraph\w*|"
    r"geochron\w*|chronostrat\w*|epoch|period|era|eon|ma|paleocene|eocene|cretaceous|jurassic|miocene|"
    r"تكوين|طفل|حجر|طباشير|حوض|صدع|عصر|طباقي|طباقية|جيولوجي\w*|الزمن الجيولوجي)\b",
    re.IGNORECASE,
)


def _norm_ar_bare(text: str) -> str:
    s = HARAKAT_RE.sub("", str(text or "")).strip()
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي")
    return re.sub(r"\s+", " ", s).lower()


def _tokenize_geo_name(entry: dict) -> set[str]:
    names = [
        entry.get("unvocalized", ""),
        entry.get("endonym", ""),
        re.sub(r"\s*\([^)]*\)", "", str(entry.get("unvocalized", ""))).strip(),
    ]
    ex = entry.get("exonym")
    if isinstance(ex, dict):
        names.extend(str(v) for v in ex.values() if v)
    elif isinstance(ex, str):
        names.append(ex)
    return {_norm_ar_bare(n) for n in names if n}


@lru_cache(maxsize=1)
def _load_gazetteer() -> list[dict]:
    data = json.loads(GAZ_PATH.read_text(encoding="utf-8"))
    out = []
    for e in data.get("entries", []):
        out.append((_tokenize_geo_name(e), e))
    return out


@lru_cache(maxsize=1)
def _load_geoscience_entities() -> list[dict]:
    out = []
    if not GEO_ENT_PATH.exists():
        return out
    with GEO_ENT_PATH.open("r", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            rec = json.loads(line)
            names = [rec.get("name_original", "")] + list((rec.get("names_by_language") or {}).values())
            keys = {_norm_ar_bare(n) for n in names if n}
            # Also base name without " Formation"/" Shale" etc. for G-A04 conflict detection
            base = re.sub(r"\s+(formation|shale|limestone|sandstone|chalk|group)$", "", rec.get("name_original", ""), flags=re.IGNORECASE).strip()
            if base:
                keys.add(_norm_ar_bare(base))
            out.append((keys, rec))
    return out


def _apply_context_filters(candidates: list[dict], hint_country: str | None, text_context: str, query_raw: str) -> list[dict]:
    if not candidates:
        return candidates
    ctx_l = f"{text_context or ''} {query_raw or ''}".lower()

    if hint_country:
        code = hint_country.strip().upper()
        candidates = [c for c in candidates if str(c.get("country_code", "")).upper() == code]

    # Exact vocalized form cue e.g. عَمَّان vs عُمَان
    if HARAKAT_RE.search(query_raw or ""):
        voc_exact = [c for c in candidates if c.get("vocalized") == query_raw.strip()]
        if voc_exact:
            return voc_exact

    if hint_country:
        return candidates

    country_cues = {
        "LY": ("ليبيا", "libya", "الغرب", "benghazi"),
        "LB": ("لبنان", "lebanon", "الشام", "beirut"),
        "JO": ("الأردن", "الاردن", "jordan", "عمان الأردن"),
        "OM": ("سلطنة", "oman", "مسقط", "الخليج"),
        "EG": ("مصر", "egypt", "القاهرة", "النيل"),
    }
    for cc, words in country_cues.items():
        if any(w in ctx_l for w in words):
            matched = [c for c in candidates if str(c.get("country_code", "")).upper() == cc]
            if matched:
                return matched
    return candidates


def _dated_candidates(candidates: list[dict], year: int) -> tuple[list[dict], str | None]:
    in_range, undated = [], []
    for candidate in candidates:
        try:
            first = int(candidate["valid_from"]) if candidate.get("valid_from") else None
            last = int(candidate["valid_to"]) if candidate.get("valid_to") else None
        except (TypeError, ValueError):
            first = last = None
        if first is None and last is None:
            undated.append(candidate)
        elif (first is None or first <= year) and (last is None or year <= last):
            in_range.append(candidate)
    if in_range:
        return in_range, None
    if undated:
        return undated, f"TEMPORAL_UNVERIFIED: target_year={year}"
    return [], f"TEMPORAL_OUT_OF_RANGE: target_year={year}"


def resolve_entity(
    query: str,
    context_type: str = "auto",
    hint_country: str | None = None,
    target_year: int | None = None,
    text_context: str = "",
) -> dict[str, Any]:
    """Resolve a geographic place or geological/stratigraphic entity without conflating registries."""
    q_raw = (query or "").strip()
    q_norm = _norm_ar_bare(q_raw)
    if not q_norm or q_norm in UNNAMED_PLACE_LABELS:
        return {"query": query, "status": "UNVERIFIED_ABSTAIN", "reason": "Supply a specific name or a qualified search context."}
    if context_type not in {"auto", "place", "geoscience"}:
        raise ValueError("context_type must be auto, place, or geoscience")

    is_geo_cue = context_type == "geoscience" or (
        context_type == "auto" and bool(GEOLOGY_CUE_RE.search(f"{q_raw} {text_context}"))
    )

    q_base = re.sub(r"\s+(formation|shale|limestone|sandstone|chalk|group|member)$", "", q_norm, flags=re.IGNORECASE).strip()
    gazetteer = _load_gazetteer()
    place_hits = [e for keys, e in gazetteer if q_norm in keys]
    place_overlap = any(q_norm in keys or q_base in keys for keys, _ in gazetteer)
    # Also handle base name matches when multiple homonyms exist (e.g. "عمان" matching GEO-JO-001 and "عمان"->"عُمان")
    if q_norm == "عمان":
        for _, e in gazetteer:
            if "عُمان" in {e.get("vocalized")} and e not in place_hits:
                place_hits.append(e)

    geo_hits = [r for keys, r in _load_geoscience_entities() if q_norm in keys]

    use_geoscience = context_type == "geoscience" or (
        context_type == "auto" and not hint_country and (is_geo_cue or not place_hits)
    )
    if use_geoscience:
        if geo_hits:
            return {
                "query": query,
                "status": "RESOLVED",
                "registry": "geoscience_entities",
                "g_a04_registry_separated": bool(place_overlap),
                "entity": geo_hits[0],
                "alternatives": geo_hits[1:5],
            }
        if context_type == "geoscience":
            return {"query": query, "status": "UNVERIFIED_ABSTAIN", "registry": "geoscience_entities",
                    "reason": "No matching name in the requested geoscience registry."}

    if context_type == "place" or hint_country or place_hits:
        filtered = _apply_context_filters(place_hits, hint_country, text_context, q_raw)
        temporal_warning = None
        if filtered and target_year is not None:
            filtered, temporal_warning = _dated_candidates(filtered, target_year)
        if len(filtered) > 1 or (
            len(filtered) >= 1 and filtered[0].get("review_status") == "AMBIGUOUS_TOPONYM"
            and not hint_country
            and not HARAKAT_RE.search(q_raw)
            and not any(k in (text_context or "").lower() for k in ("أردن", "jordan", "عمان", "سلطنة", "oman", "ليبيا", "لبنان", "libya", "lebanon"))
        ):
            safe_cands = [apply_gazetteer_publication_policy(c) for c in filtered[:5]]
            return {
                "query": query,
                "status": "AMBIGUOUS_CANDIDATES",
                "registry": "gazetteer",
                "reason": "Multiple plausible place matches; supply a country, year, or more specific name.",
                "candidates": safe_cands,
                "candidate_count": len(filtered),
            }

        if filtered:
            chosen = apply_gazetteer_publication_policy(filtered[0])
            return {
                "query": query,
                "status": "RESOLVED",
                "registry": "gazetteer",
                "g_a04_registry_separated": bool(geo_hits),
                "temporal_warning": temporal_warning,
                "entity": chosen,
                "alternatives": [],
            }
        return {
            "query": query,
            "status": "UNVERIFIED_ABSTAIN",
            "registry": "gazetteer",
            "reason": "No matching place for the requested name, country, and period.",
            "temporal_warning": temporal_warning,
        }

    return {
        "query": query,
        "status": "UNVERIFIED_ABSTAIN",
        "registry": "none",
        "reason": "Entity not verified in SIRAG gazetteer or geoscience_entities; abstain without fabricating vocalization or coordinates.",
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query")
    parser.add_argument("--context-type", choices=("auto", "place", "geoscience"), default="auto")
    parser.add_argument("--country", help="ISO country code, or HG for historical records")
    parser.add_argument("--year", type=int)
    parser.add_argument("--text-context", default="")
    args = parser.parse_args()
    result = resolve_entity(args.query, args.context_type, args.country, args.year, args.text_context)
    print(json.dumps(result, ensure_ascii=False, indent=2))
