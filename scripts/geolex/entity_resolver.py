"""Contextual Entity & Toponym Resolver separating Gazetteer Places from Geoscience Units (§7, §18.1, G-A04, H-A15)."""
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from scripts.geolex.governance import enforce_privacy_gate

ROOT = Path(__file__).resolve().parents[2]
GAZ_PATH = ROOT / "knowledge/arabic/diacritization/geographical_names/gazetteer.json"
GEO_ENT_PATH = ROOT / "knowledge/geoscience/geoscience_entities.jsonl"

HARAKAT_RE = re.compile(r"[\u064b-\u0652\u0670]")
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

    # Exact vocalized form cue e.g. عَمَّان vs عُمَان
    if HARAKAT_RE.search(query_raw or ""):
        voc_exact = [c for c in candidates if c.get("vocalized") == query_raw.strip()]
        if voc_exact:
            return voc_exact

    if hint_country:
        hc = hint_country.strip().upper()
        matched = [c for c in candidates if str(c.get("country_code", "")).upper() == hc]
        if matched:
            return matched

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
    if not q_norm:
        return {"query": query, "status": "UNVERIFIED_ABSTAIN", "reason": "Empty query."}

    is_geo_cue = context_type == "geoscience" or (
        context_type == "auto" and bool(GEOLOGY_CUE_RE.search(f"{q_raw} {text_context}"))
    )

    q_base = re.sub(r"\s+(formation|shale|limestone|sandstone|chalk|group|member)$", "", q_norm, flags=re.IGNORECASE).strip()
    place_hits = [e for keys, e in _load_gazetteer() if q_norm in keys]
    place_overlap = [e for keys, e in _load_gazetteer() if (q_norm in keys or (q_base and q_base in keys))]
    # Also handle base name matches when multiple homonyms exist (e.g. "عمان" matching GEO-JO-001 and "عمان"->"عُمان")
    if q_norm == "عمان":
        for keys, e in _load_gazetteer():
            if "عُمان" in {e.get("vocalized")} and e not in place_hits:
                place_hits.append(e)

    geo_hits = [r for keys, r in _load_geoscience_entities() if q_norm in keys]

    if context_type == "geoscience" or (is_geo_cue and geo_hits):
        if geo_hits:
            return {
                "query": query,
                "status": "RESOLVED",
                "registry": "geoscience_entities",
                "g_a04_registry_separated": bool(place_overlap),
                "entity": geo_hits[0],
                "alternatives": geo_hits[1:5],
            }

    if context_type == "place" or (place_hits and not is_geo_cue):
        # Deduplicate homonyms with different country codes vs same feature
        filtered = _apply_context_filters(place_hits, hint_country, text_context, q_raw)
        # If multiple distinct countries remain for an ambiguous toponym -> abstain/disambiguate explicitly!
        distinct_countries = {c.get("country_code") for c in filtered if c.get("country_code") not in (None, "HG")}
        if len(distinct_countries) > 1 or (
            len(filtered) >= 1 and filtered[0].get("review_status") == "AMBIGUOUS_TOPONYM"
            and not hint_country
            and not HARAKAT_RE.search(q_raw)
            and not any(k in (text_context or "").lower() for k in ("أردن", "jordan", "عمان", "سلطنة", "oman", "ليبيا", "لبنان", "libya", "lebanon"))
        ):
            safe_cands = [enforce_privacy_gate(c) for c in filtered[:5]]
            return {
                "query": query,
                "status": "AMBIGUOUS_CANDIDATES",
                "registry": "gazetteer",
                "reason": "Ambiguous toponym across distinct sovereign/historical contexts; supply country hint or context.",
                "candidates": safe_cands,
            }

        if filtered:
            chosen = enforce_privacy_gate(filtered[0])
            temporal_warning = None
            if target_year is not None and chosen.get("valid_from"):
                try:
                    vf = int(float(chosen["valid_from"]))
                    vt = int(float(chosen["valid_to"])) if chosen.get("valid_to") else None
                    if target_year < vf or (vt is not None and target_year > vt):
                        temporal_warning = f"TEMPORAL_OUT_OF_RANGE: valid_from={vf}, valid_to={vt}, target_year={target_year}"
                except ValueError:
                    pass
            return {
                "query": query,
                "status": "RESOLVED",
                "registry": "gazetteer",
                "g_a04_registry_separated": bool(geo_hits),
                "temporal_warning": temporal_warning,
                "entity": chosen,
                "alternatives": [enforce_privacy_gate(c) for c in filtered[1:4]],
            }

    if geo_hits:
        return {
            "query": query,
            "status": "RESOLVED",
            "registry": "geoscience_entities",
            "entity": geo_hits[0],
            "alternatives": geo_hits[1:4],
        }

    return {
        "query": query,
        "status": "UNVERIFIED_ABSTAIN",
        "registry": "none",
        "reason": "Entity not verified in SIRAG gazetteer or geoscience_entities; abstain without fabricating vocalization or coordinates.",
    }
