"""Fast local GeoLex, Acronym & Lazy Domain-Pack lookup engine (§2, §3.4, §23.1).

Builds a source-versioned SQLite FTS5 cache outside the install directory.
"""
import argparse
import hashlib
import json
import os
import sqlite3
import statistics
import tempfile
import time
from functools import lru_cache
from pathlib import Path
from typing import Any

from scripts.geolex.index_builder import (
    ACRONYMS_PATH,
    CONCEPTS_PATH,
    INDEX_PATH,
    INDEX_SCHEMA_VERSION,
    build_sqlite_index,
    norm_text,
)

ROOT = Path(__file__).resolve().parents[2]
DOMAINS_DIR = ROOT / "knowledge/domains"
RELATIONS_PATH = ROOT / "knowledge/geolex/relations.json"
BIBLIO_REFS_PATH = ROOT / "knowledge/geolex/bibliography_geomorph_refs.jsonl"
FIELD_APPS_PATH = ROOT / "knowledge/geolex/field_applications_geomorph.jsonl"
CONFLICTS_PATH = ROOT / "knowledge/geolex/terminology_conflicts.json"

_BOOK_TITLES_AR = {
    "torab-geomorph-2009": "الموسوعة الجيومورفولوجية (أ.د. محمد مجدي تراب 2009)",
    "pierre-george-ar-2002": "معجم المصطلحات الجغرافية (بيار جورج / ترجمة د. حمد الطفيلي 2002)",
    "alecso-geog-1994": "المعجم الموحد لمصطلحات الجغرافيا (الألكسو 1994)",
}


def _default_private_refs_db() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
    return base / "SIRAG" / "private_refs" / "arabic_references.sqlite"


@lru_cache(maxsize=1)
def _load_relations_map() -> dict[str, list[dict[str, str]]]:
    mapping: dict[str, list[dict[str, str]]] = {}
    if not RELATIONS_PATH.is_file():
        return mapping
    try:
        data = json.loads(RELATIONS_PATH.read_text(encoding="utf-8"))
        for edge in data.get("edges") or []:
            src, rel_type, dst = edge.get("from"), edge.get("type", "related"), edge.get("to")
            if src and dst:
                item = {"concept_id": dst, "type": rel_type}
                if edge.get("note"):
                    item["note"] = edge["note"]
                mapping.setdefault(src, []).append(item)
    except (OSError, json.JSONDecodeError):
        pass
    return mapping


@lru_cache(maxsize=1)
def _load_biblio_map() -> dict[str, list[dict[str, Any]]]:
    mapping: dict[str, list[dict[str, Any]]] = {}
    if not BIBLIO_REFS_PATH.is_file():
        return mapping
    try:
        with BIBLIO_REFS_PATH.open("r", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                rec = json.loads(line)
                cid = rec.get("concept_id")
                if cid:
                    mapping.setdefault(cid, []).append(
                        {
                            "citation_text": rec.get("citation_text"),
                            "year": rec.get("year"),
                            "pdf_page": rec.get("pdf_page"),
                            "source_origin": rec.get("source_origin"),
                            "verification_status": rec.get("verification_status", "METADATA_ONLY"),
                        }
                    )
    except (OSError, json.JSONDecodeError):
        pass
    return mapping


@lru_cache(maxsize=1)
def _load_field_apps_map() -> dict[str, list[dict[str, Any]]]:
    mapping: dict[str, list[dict[str, Any]]] = {}
    if not FIELD_APPS_PATH.is_file():
        return mapping
    try:
        with FIELD_APPS_PATH.open("r", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                rec = json.loads(line)
                cid = rec.get("concept_id")
                if cid:
                    mapping.setdefault(cid, []).append(
                        {
                            "app_no": rec.get("app_no"),
                            "case_summary": rec.get("case_summary"),
                            "source_id": rec.get("source_id"),
                        }
                    )
    except (OSError, json.JSONDecodeError):
        pass
    return mapping


@lru_cache(maxsize=1)
def _load_conflicts_map() -> dict[str, dict[str, Any]]:
    mapping: dict[str, dict[str, Any]] = {}
    if not CONFLICTS_PATH.is_file():
        return mapping
    try:
        data = json.loads(CONFLICTS_PATH.read_text(encoding="utf-8"))
        for rec in data.get("conflicts") or []:
            cid = rec.get("concept_id")
            if cid:
                mapping[cid] = {
                    "conflict_type": rec.get("conflict_type"),
                    "governing_authority": rec.get("governing_authority"),
                    "governing_authority_title_ar": rec.get("governing_authority_title_ar"),
                    "authority_rule": rec.get("authority_rule"),
                    "source_readings": rec.get("source_readings") or [],
                }
    except (OSError, json.JSONDecodeError):
        pass
    return mapping


def _fetch_private_explanations(concept_ids: list[str], private_db: Path | None = None) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    if not concept_ids:
        return out
    db_path = private_db if private_db is not None else _default_private_refs_db()
    if not db_path.is_file():
        return out
    conn = None
    try:
        conn = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True)
        placeholders = ",".join("?" for _ in concept_ids)
        rows = conn.execute(
            f"SELECT concept_id, source_id, term_ar, term_foreign, domain_tag, pdf_page, ocr_quality, quality_score, substr(body_text, 1, 360) "
            f"FROM ref_entries WHERE concept_id IN ({placeholders}) ORDER BY quality_score DESC",
            concept_ids,
        ).fetchall()
        for r in rows:
            cid = r[0]
            if not cid:
                continue
            out.setdefault(cid, []).append(
                {
                    "source_id": r[1],
                    "book_title_ar": _BOOK_TITLES_AR.get(r[1], r[1]),
                    "term_ar": r[2],
                    "term_foreign": r[3],
                    "domain_tag": r[4],
                    "pdf_page": r[5],
                    "ocr_quality": r[6],
                    "quality_score": r[7],
                    "excerpt_for_paraphrase_only": r[8],
                    "usage_policy": "PARAPHRASE_ONLY_DO_NOT_COPY_VERBATIM",
                }
            )
    except sqlite3.DatabaseError:
        pass
    finally:
        if conn is not None:
            conn.close()
    return out


def _enrich_results_with_context(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not results:
        return results
    rel_map = _load_relations_map()
    bib_map = _load_biblio_map()
    app_map = _load_field_apps_map()
    conf_map = _load_conflicts_map()
    cids = [r.get("concept_id", "") for r in results if r.get("concept_id")]
    priv_map = _fetch_private_explanations(cids)
    for rec in results:
        cid = rec.get("concept_id")
        if not cid:
            continue
        if cid in rel_map:
            rels = rel_map[cid][:8]
            rec["related_concepts"] = rels
            alias_edge = next((e for e in rels if e.get("note") == "canonical_study_method_alias"), None)
            if alias_edge:
                rec["canonical_preferred_id"] = alias_edge["concept_id"]
                rec["is_legacy_alias"] = True
        if cid in bib_map:
            rec["bibliography_refs"] = bib_map[cid][:5]
        if cid in app_map:
            rec["field_applications"] = app_map[cid]
        if cid in conf_map:
            rec["terminology_authority"] = conf_map[cid]
        if cid in priv_map:
            rec["reference_explanations"] = priv_map[cid][:3]
    return results


def _expected_stat_meta(concepts_path: Path, acronyms_path: Path) -> dict[str, str]:
    c_stat = concepts_path.stat()
    expected = {
        "schema_version": INDEX_SCHEMA_VERSION,
        "concepts_size": str(c_stat.st_size),
        "concepts_mtime_ns": str(c_stat.st_mtime_ns),
    }
    if acronyms_path.is_file():
        a_stat = acronyms_path.stat()
        expected["acronyms_size"] = str(a_stat.st_size)
        expected["acronyms_mtime_ns"] = str(a_stat.st_mtime_ns)
    else:
        expected["acronyms_size"] = "0"
        expected["acronyms_mtime_ns"] = "0"
    return expected


def _index_matches_meta(db_path: Path, expected: dict[str, str]) -> bool:
    if not db_path.is_file():
        return False
    conn = None
    try:
        conn = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True)
        rows = dict(conn.execute("SELECT key, value FROM index_meta").fetchall())
        if all(rows.get(k) == v for k, v in expected.items()):
            return True
        return False
    except sqlite3.DatabaseError:
        return False
    finally:
        if conn is not None:
            conn.close()


def _cache_index_path(concepts_path: Path, acronyms_path: Path, cache_dir: Path | None = None) -> Path:
    base = Path(cache_dir) if cache_dir is not None else Path(os.environ.get("SIRAG_GEOLEX_CACHE_DIR") or tempfile.gettempdir())
    path_key = hashlib.sha256(f"{concepts_path.resolve()}|{acronyms_path.resolve()}".encode("utf-8")).hexdigest()[:16]
    return base / "sirag-geolex" / f"geolex_{path_key}_v{INDEX_SCHEMA_VERSION}.sqlite"


def _ensure_index(
    *,
    concepts_path: Path = CONCEPTS_PATH,
    acronyms_path: Path = ACRONYMS_PATH,
    repo_index_path: Path = INDEX_PATH,
    cache_dir: Path | None = None,
    force_rebuild: bool = False,
) -> Path | None:
    if not concepts_path.is_file():
        return None
    expected = _expected_stat_meta(concepts_path, acronyms_path)
    if not force_rebuild and repo_index_path is not None and _index_matches_meta(repo_index_path, expected):
        return repo_index_path
    cached = _cache_index_path(concepts_path, acronyms_path, cache_dir=cache_dir)
    if not force_rebuild and _index_matches_meta(cached, expected):
        return cached
    try:
        build_sqlite_index(concepts_path, acronyms_path, cached)
    except PermissionError:
        # A concurrent requester may have published and opened this exact version on Windows.
        if not _index_matches_meta(cached, expected):
            raise
    return cached


def _sanitize_fts_query(q: str) -> str:
    tokens = [t for t in norm_text(q).split() if len(t) >= 2]
    if not tokens:
        return ""
    return " AND ".join(f'"{t.replace(chr(34), "")}"*' for t in tokens[:6])


def _run_geolex_query(
    idx: Path,
    query: str,
    q_norm: str,
    primary_domain: str | None,
    geology_track: str | None,
    domain_pack: str | None,
    limit: int,
    include_acronyms: bool,
) -> tuple[list[dict], list[dict]]:
    results: list[dict] = []
    acronyms: list[dict] = []
    conn = sqlite3.connect(f"{idx.resolve().as_uri()}?mode=ro", uri=True)
    try:
        seen_ids: set[str] = set()
        filters = []
        params: list[Any] = []
        if primary_domain:
            filters.append("c.primary_domain = ?")
            params.append(primary_domain)
        if geology_track:
            filters.append("c.geology_track = ?")
            params.append(geology_track)
        if domain_pack:
            filters.append("c.domain_pack = ?")
            params.append(domain_pack)
        where_extra = (" AND " + " AND ".join(filters)) if filters else ""

        if q_norm:
            exact_sql = (
                "SELECT c.payload_json FROM concepts c "
                f"WHERE (c.en_norm = ? OR c.ar_norm = ? OR c.acronyms_lower = ?){where_extra} LIMIT ?"
            )
            for (payload,) in conn.execute(exact_sql, [q_norm, q_norm, q_norm, *params, limit]):
                rec = json.loads(payload)
                if rec["concept_id"] not in seen_ids:
                    seen_ids.add(rec["concept_id"])
                    results.append(rec)

            if len(results) < limit:
                fts_q = _sanitize_fts_query(query)
                if fts_q:
                    fts_sql = (
                        "SELECT c.payload_json FROM concepts_fts f "
                        "JOIN concepts c ON c.concept_id = f.concept_id "
                        f"WHERE concepts_fts MATCH ?{where_extra} LIMIT ?"
                    )
                    try:
                        for (payload,) in conn.execute(fts_sql, [fts_q, *params, limit * 2]):
                            rec = json.loads(payload)
                            if rec["concept_id"] not in seen_ids:
                                seen_ids.add(rec["concept_id"])
                                results.append(rec)
                                if len(results) >= limit:
                                    break
                    except sqlite3.OperationalError:
                        pass

            if len(results) < limit:
                like_pat = f"%{q_norm}%"
                like_sql = (
                    "SELECT c.payload_json FROM concepts c "
                    f"WHERE (c.en_norm LIKE ? OR c.ar_norm LIKE ?){where_extra} LIMIT ?"
                )
                for (payload,) in conn.execute(like_sql, [like_pat, like_pat, *params, limit]):
                    rec = json.loads(payload)
                    if rec["concept_id"] not in seen_ids:
                        seen_ids.add(rec["concept_id"])
                        results.append(rec)
                        if len(results) >= limit:
                            break
        else:
            list_sql = f"SELECT c.payload_json FROM concepts c WHERE 1=1{where_extra} LIMIT ?"
            for (payload,) in conn.execute(list_sql, [*params, limit]):
                results.append(json.loads(payload))

        if include_acronyms and q_norm:
            acr_sql = (
                "SELECT payload_json FROM acronyms "
                "WHERE acronym_norm = ? OR LOWER(expanded_en) LIKE ? LIMIT 5"
            )
            for (payload,) in conn.execute(acr_sql, [q_norm, f"%{q_norm}%"]):
                acronyms.append(json.loads(payload))
    finally:
        conn.close()
    return results, acronyms


def lookup_geolex(
    query: str,
    primary_domain: str | None = None,
    geology_track: str | None = None,
    domain_pack: str | None = None,
    limit: int = 10,
    include_acronyms: bool = True,
    evidence_status: str | None = None,
    include_context: bool = True,
    *,
    concepts_path: Path = CONCEPTS_PATH,
    acronyms_path: Path = ACRONYMS_PATH,
    repo_index_path: Path = INDEX_PATH,
    cache_dir: Path | None = None,
) -> dict[str, Any]:
    started = time.perf_counter()
    q_norm = norm_text(query)
    if not q_norm and not primary_domain and not geology_track and not domain_pack:
        return {
            "dictionary_name_ar": "قاموس سراج الجغرافي",
            "dictionary_name_en": "SIRAG Geographic Dictionary",
            "dictionary_abbr": "SGD",
            "query": query,
            "results": [],
            "acronyms": [],
            "latency_ms": 0.0,
        }

    idx = _ensure_index(
        concepts_path=concepts_path,
        acronyms_path=acronyms_path,
        repo_index_path=repo_index_path,
        cache_dir=cache_dir,
    )
    results: list[dict] = []
    acronyms: list[dict] = []

    if idx and idx.exists():
        try:
            results, acronyms = _run_geolex_query(
                idx, query, q_norm, primary_domain, geology_track, domain_pack, limit, include_acronyms
            )
        except sqlite3.DatabaseError:
            idx = _ensure_index(
                concepts_path=concepts_path,
                acronyms_path=acronyms_path,
                repo_index_path=repo_index_path,
                cache_dir=cache_dir,
                force_rebuild=True,
            )
            if idx and idx.exists():
                results, acronyms = _run_geolex_query(
                    idx, query, q_norm, primary_domain, geology_track, domain_pack, limit, include_acronyms
                )

    if evidence_status:
        results = [r for r in results if r.get("evidence_status") == evidence_status]
    if include_context and concepts_path == CONCEPTS_PATH:
        results = _enrich_results_with_context(results)
    elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
    return {
        "dictionary_name_ar": "قاموس سراج الجغرافي",
        "dictionary_name_en": "SIRAG Geographic Dictionary",
        "dictionary_abbr": "SGD",
        "query": query,
        "count": len(results),
        "results": results,
        "acronyms": acronyms,
        "latency_ms": elapsed_ms,
    }


def load_domain_pack_lazy(pack_id: str) -> dict[str, Any]:
    """Load a single DP-01..DP-10 pack lazily without bulk-loading sibling packs."""
    safe_id = pack_id.strip().upper()
    path = DOMAINS_DIR / f"{safe_id}.json"
    if not path.is_file():
        raise FileNotFoundError(f"Domain pack not found: {safe_id}")
    return json.loads(path.read_text(encoding="utf-8"))


def benchmark_latency(queries: list[str] | None = None, iterations: int = 30) -> dict[str, float]:
    sample_queries = queries or [
        "Spatial resolution",
        "الاستبانة المكانية",
        "Quartz",
        "Normal fault",
        "SMR",
        "MAUP",
        "NDVI",
        "Bathymetry",
        "الجزيرة الحرارية الحضرية",
        "Hydrology",
        "GSSP",
        "Geodesy",
        "Permafrost",
        "Location quotient",
        "التعرية",
    ]
    _ensure_index()
    timings: list[float] = []
    for i in range(iterations):
        q = sample_queries[i % len(sample_queries)]
        res = lookup_geolex(q, limit=5)
        timings.append(res["latency_ms"])
    timings.sort()
    p95_idx = min(len(timings) - 1, int(len(timings) * 0.95))
    return {
        "queries_run": iterations,
        "p50_ms": round(statistics.median(timings), 2),
        "p95_ms": round(timings[p95_idx], 2),
        "max_ms": round(max(timings), 2),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Query SIRAG GeoLex & Domain Packs")
    parser.add_argument("--query", default="")
    parser.add_argument("--domain", default=None)
    parser.add_argument("--track", default=None)
    parser.add_argument("--pack", default=None)
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--benchmark", action="store_true")
    args = parser.parse_args()
    if args.benchmark:
        print(json.dumps(benchmark_latency(), ensure_ascii=False, indent=2))
    else:
        print(
            json.dumps(
                lookup_geolex(args.query, args.domain, args.track, args.pack, args.limit),
                ensure_ascii=False,
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
