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

from scripts.geolex.index_builder import ACRONYMS_PATH, CONCEPTS_PATH, build_sqlite_index, norm_text

ROOT = Path(__file__).resolve().parents[2]
DOMAINS_DIR = ROOT / "knowledge/domains"


@lru_cache(maxsize=4)
def _source_digest(path: Path, size: int, modified_ns: int) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _ensure_index() -> Path | None:
    if not CONCEPTS_PATH.is_file():
        return None
    signature = hashlib.sha256(b"sirag-geolex-index-v1")
    for path in (CONCEPTS_PATH, ACRONYMS_PATH):
        if path.is_file():
            metadata = path.stat()
            signature.update(_source_digest(path, metadata.st_size, metadata.st_mtime_ns).encode("ascii"))
    cache_dir = Path(os.environ.get("SIRAG_GEOLEX_CACHE_DIR") or tempfile.gettempdir())
    index_path = cache_dir / "sirag-geolex" / f"{signature.hexdigest()}.sqlite"
    if not index_path.is_file():
        try:
            build_sqlite_index(CONCEPTS_PATH, ACRONYMS_PATH, index_path)
        except PermissionError:
            # A concurrent requester may have published and opened this exact version on Windows.
            if not index_path.is_file():
                raise
    return index_path


def _sanitize_fts_query(q: str) -> str:
    tokens = [t for t in norm_text(q).split() if len(t) >= 2]
    if not tokens:
        return ""
    return " AND ".join(f'"{t.replace(chr(34), "")}"*' for t in tokens[:6])


def lookup_geolex(
    query: str,
    primary_domain: str | None = None,
    geology_track: str | None = None,
    domain_pack: str | None = None,
    limit: int = 10,
    include_acronyms: bool = True,
    evidence_status: str | None = None,
) -> dict[str, Any]:
    started = time.perf_counter()
    q_norm = norm_text(query)
    if not q_norm and not primary_domain and not geology_track and not domain_pack:
        return {"query": query, "results": [], "acronyms": [], "latency_ms": 0.0}

    idx = _ensure_index()
    results: list[dict] = []
    acronyms: list[dict] = []

    if idx and idx.exists():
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
                    f"WHERE (c.en_norm = ? OR c.ar_norm = ? OR LOWER(c.acronyms_text) = ?){where_extra} LIMIT ?"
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
