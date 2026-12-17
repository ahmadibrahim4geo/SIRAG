"""Contextual Entity & Toponym Resolver separating Gazetteer Places from Geoscience Units (§7, §18.1, G-A04, H-A15)."""
import hashlib
import json
import os
import re
import sqlite3
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Any

from scripts.geolex.entity_index_builder import (
    ENTITY_INDEX_PATH,
    ENTITY_INDEX_SCHEMA_VERSION,
    GAZ_PATH,
    GEO_ENT_PATH,
    build_entity_sqlite_index,
)
from scripts.geolex.governance import apply_gazetteer_publication_policy

ROOT = Path(__file__).resolve().parents[2]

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


_ORIG_LOAD_GAZETTEER = _load_gazetteer
_ORIG_LOAD_GEOSCIENCE = _load_geoscience_entities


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


def _expected_entity_meta() -> dict[str, str]:
    g_stat = GAZ_PATH.stat()
    meta = {
        "schema_version": ENTITY_INDEX_SCHEMA_VERSION,
        "gaz_size": str(g_stat.st_size),
        "gaz_mtime_ns": str(g_stat.st_mtime_ns),
    }
    if GEO_ENT_PATH.is_file():
        e_stat = GEO_ENT_PATH.stat()
        meta["geo_size"] = str(e_stat.st_size)
        meta["geo_mtime_ns"] = str(e_stat.st_mtime_ns)
    else:
        meta["geo_size"] = "0"
        meta["geo_mtime_ns"] = "0"
    return meta


def _entity_index_matches(db_path: Path, expected: dict[str, str]) -> bool:
    if not db_path.is_file():
        return False
    conn = None
    try:
        conn = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True)
        rows = dict(conn.execute("SELECT key, value FROM index_meta").fetchall())
        return all(rows.get(k) == v for k, v in expected.items())
    except sqlite3.DatabaseError:
        return False
    finally:
        if conn is not None:
            conn.close()


def _ensure_entity_index(*, force_rebuild: bool = False) -> Path | None:
    if not GAZ_PATH.is_file():
        return None
    expected = _expected_entity_meta()
    if not force_rebuild and _entity_index_matches(ENTITY_INDEX_PATH, expected):
        return ENTITY_INDEX_PATH
    base = Path(os.environ.get("SIRAG_GEOLEX_CACHE_DIR") or tempfile.gettempdir())
    path_key = hashlib.sha256(f"{GAZ_PATH.resolve()}|{GEO_ENT_PATH.resolve()}".encode("utf-8")).hexdigest()[:16]
    cached = base / "sirag-geolex" / f"entities_{path_key}_v{ENTITY_INDEX_SCHEMA_VERSION}.sqlite"
    if not force_rebuild and _entity_index_matches(cached, expected):
        return cached
    try:
        build_entity_sqlite_index(GAZ_PATH, GEO_ENT_PATH, cached)
    except PermissionError:
        if not _entity_index_matches(cached, expected):
            raise
    return cached


def _lookup_entities_sqlite(q_norm: str, q_base: str) -> tuple[list[dict], bool, list[dict]]:
    idx = _ensure_entity_index()
    if not idx or not idx.is_file():
        raise sqlite3.DatabaseError("Entity SQLite index unavailable")

    def _query(db_path: Path) -> tuple[list[dict], bool, list[dict]]:
        conn = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True)
        try:
            place_rows = conn.execute(
                "SELECT DISTINCT e.entry_idx, e.payload_json FROM gazetteer_keys k "
                "JOIN gazetteer_entries e ON e.entry_idx = k.entry_idx "
                "WHERE k.norm_key = ? ORDER BY e.entry_idx",
                (q_norm,),
            ).fetchall()
            place_hits = [json.loads(p) for _, p in place_rows]
            seen_idx = {i for i, _ in place_rows}
            if q_norm == "عمان":
                for i, p in conn.execute(
                    "SELECT entry_idx, payload_json FROM gazetteer_entries WHERE payload_json LIKE '%\"عُمان\"%'"
                ).fetchall():
                    if i not in seen_idx:
                        rec = json.loads(p)
                        if rec.get("vocalized") == "عُمان":
                            place_hits.append(rec)
                            seen_idx.add(i)
            place_overlap = bool(place_hits)
            if not place_overlap and q_base and q_base != q_norm:
                overlap_row = conn.execute(
                    "SELECT 1 FROM gazetteer_keys WHERE norm_key = ? LIMIT 1",
                    (q_base,),
                ).fetchone()
                place_overlap = overlap_row is not None
            geo_rows = conn.execute(
                "SELECT DISTINCT e.entry_idx, e.payload_json FROM geoscience_keys k "
                "JOIN geoscience_entries e ON e.entry_idx = k.entry_idx "
                "WHERE k.norm_key = ? ORDER BY e.entry_idx",
                (q_norm,),
            ).fetchall()
            geo_hits = [json.loads(p) for _, p in geo_rows]
            return place_hits, place_overlap, geo_hits
        finally:
            conn.close()

    try:
        return _query(idx)
    except sqlite3.DatabaseError:
        idx = _ensure_entity_index(force_rebuild=True)
        if not idx or not idx.is_file():
            raise
        return _query(idx)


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
    use_sqlite = (_load_gazetteer is _ORIG_LOAD_GAZETTEER) and (_load_geoscience_entities is _ORIG_LOAD_GEOSCIENCE)
    if use_sqlite:
        try:
            place_hits, place_overlap, geo_hits = _lookup_entities_sqlite(q_norm, q_base)
        except sqlite3.DatabaseError:
            use_sqlite = False
    if not use_sqlite:
        gazetteer = _load_gazetteer()
        place_hits = [e for keys, e in gazetteer if q_norm in keys]
        place_overlap = any(q_norm in keys or q_base in keys for keys, _ in gazetteer)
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
