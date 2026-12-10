"""SIRAG AUD-12 — Governance, Path-Redaction, Critical Overclaim Lint, and Cold/Warm Retrieval Performance Baseline."""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import overclaim_lint as ol  # type: ignore


def _percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(round((p / 100.0) * (len(s) - 1)))))
    return round(s[idx], 4)


def benchmark_sqlite_fts(db_path: Path, sql: str, queries: list[str]) -> dict:
    # Cold query (fresh connection)
    t0 = time.perf_counter()
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    cold_hits = len(con.execute(sql, (queries[0],)).fetchall())
    cold_ms = round((time.perf_counter() - t0) * 1000.0, 4)

    warm_latencies: list[float] = []
    total_hits = 0
    for _ in range(5):
        for q in queries:
            ts = time.perf_counter()
            rows = con.execute(sql, (q,)).fetchall()
            warm_latencies.append((time.perf_counter() - ts) * 1000.0)
            total_hits += len(rows)
    con.close()

    return {
        "db_file": str(db_path.relative_to(ROOT)).replace("\\", "/"),
        "db_bytes": db_path.stat().st_size,
        "cold_query_ms": cold_ms,
        "cold_hits": cold_hits,
        "warm_runs": len(warm_latencies),
        "warm_p50_ms": _percentile(warm_latencies, 50),
        "warm_p95_ms": _percentile(warm_latencies, 95),
        "warm_mean_ms": round(statistics.mean(warm_latencies), 4) if warm_latencies else 0.0,
        "warm_total_hits": total_hits,
    }


def main() -> int:
    geolex_db = ROOT / "knowledge/geolex/index.sqlite"
    acr_db = ROOT / "knowledge/academic-content-reduction/indexes/acr_fts5.sqlite"

    geolex_perf = benchmark_sqlite_fts(
        geolex_db,
        "SELECT concept_id FROM concepts_fts WHERE concepts_fts MATCH ? LIMIT 20",
        ["aquifer", "datum", "Miocene", "watershed", "خزان", "السكان"],
    )
    acr_perf = benchmark_sqlite_fts(
        acr_db,
        "SELECT rowid FROM kb_fts WHERE kb_fts MATCH ? LIMIT 20",
        ["الإيجاز", "حذف", "الأرقام", "خريطة", "المرجع"],
    )

    # Check critical overclaim & path leaks
    criticals = ol.scan_critical_receipts([ROOT / "execution", ROOT / "reports"])
    rc_idx = subprocess.run([sys.executable, "scripts/check_derived_indexes.py"], cwd=str(ROOT), capture_output=True, text=True).returncode
    rc_reg = subprocess.run(["node", "scripts/v10_canonical_registry.mjs", "--check"], cwd=str(ROOT), capture_output=True, text=True).returncode

    receipt = {
        "gate_id": "AUD-12",
        "audit_id": "AUD-12",
        "related_wp": ["G6", "G7", "G8", "G11"],
        "executed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "status": "PASS" if (not criticals and rc_idx == 0 and rc_reg == 0) else "FAIL",
        "tier": "AUTOMATED_FIXTURE",
        "governance_checks": {
            "overclaim_strict_critical_violations": len(criticals),
            "critical_details": criticals,
            "derived_indexes_drift_check": "PASS" if rc_idx == 0 else "FAIL",
            "canonical_registry_sync_check": "IN_SYNC" if rc_reg == 0 else "DRIFT",
            "local_user_path_leaks_in_p13_receipts": sum(1 for c in criticals if c["code"] == "LOCAL_USER_PATH_LEAK"),
        },
        "retrieval_performance_baseline": {
            "geolex_sqlite_fts5": geolex_perf,
            "acr_sqlite_fts5": acr_perf,
        },
    }
    out = ROOT / "execution/P13/receipt_AUD12_governance_and_perf.json"
    out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0 if receipt["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
