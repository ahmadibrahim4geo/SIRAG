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
    *,
    concepts_path: Path = CONCEPTS_PATH,
    acronyms_path: Path = ACRONYMS_PATH,
    repo_index_path: Path = INDEX_PATH,
    cache_dir: Path | None = None,
) -> dict[str, Any]:
    started = time.perf_counter()
    q_norm = norm_text(query)
    if not q_norm and not primary_domain and not geology_track and not domain_pack:
        return {"query": query, "results": [], "acronyms": [], "latency_ms": 0.0}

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
    elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
    return {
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
