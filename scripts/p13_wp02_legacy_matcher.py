"""SIRAG P13 WP-02 — Automated matcher for 777 inherited legacy rows + seeded 30-row critic sample."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import random
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACE_PATH = ROOT / "execution/P01/requirements_traceability.json"
OUT_DIR = ROOT / "execution/P13"
SEED = 20261210


def _extract_paths(raw: str) -> list[str]:
    if not raw:
        return []
    parts = re.split(r"<br\s*/?>|[,;\n]+", str(raw))
    out = []
    for p in parts:
        p = p.strip().strip("`").strip()
        if not p or p.upper() in {"TBD", "NONE", "N/A", "-"}:
            continue
        # Strip trailing parentheticals or line anchors
        p = re.sub(r"\s*\([^)]*\)$", "", p).strip()
        p = re.sub(r"#L\d+.*$", "", p).strip()
        if "/" in p or p.endswith((".md", ".py", ".mjs", ".json", ".jsonl", ".js", ".yml", ".yaml")):
            out.append(p)
    return out


def _path_exists(rel: str) -> bool:
    if "*" in rel:
        return any(ROOT.glob(rel))
    return (ROOT / rel).exists()


def main() -> int:
    raw = TRACE_PATH.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    records = data["legacy_source"]["records"]
    assert len(records) == 777, f"Expected 777 records, got {len(records)}"

    # Index test files for test-id lookup
    test_corpus = ""
    for tf in sorted((ROOT / "tests").glob("*")):
        if tf.is_file() and tf.suffix in {".py", ".mjs", ".js"}:
            test_corpus += "\n" + tf.name + "\n" + tf.read_text(encoding="utf-8", errors="ignore")[:8000]
    for tr in sorted((ROOT / "execution").glob("P*/test-results.json")):
        test_corpus += "\n" + tr.read_text(encoding="utf-8", errors="ignore")

    seen_locators: dict[str, str] = {}
    matched = []
    counts = Counter()

    for rec in records:
        rid = rec.get("id", "")
        loc = str(rec.get("legacy_locator", "")).strip()
        comp_raw = str(rec.get("candidate_component", ""))
        tests_raw = str(rec.get("candidate_tests", ""))
        legacy_status = str(rec.get("legacy_status", ""))

        norm_loc = re.sub(r"^L\d+:\s*", "", loc).strip().lower()
        if norm_loc and norm_loc in seen_locators:
            cls = "DUPLICATE"
            ev = [f"duplicate_of:{seen_locators[norm_loc]}"]
            missing = []
        else:
            if norm_loc:
                seen_locators[norm_loc] = rid
            cand_paths = _extract_paths(comp_raw)
            existing = [p for p in cand_paths if _path_exists(p)]
            missing = [p for p in cand_paths if not _path_exists(p)]

            # Do not parse range endpoints like "T01-T60" as individual verified test IDs (per AI Critic WP-02 finding).
            tests_no_ranges = re.sub(r"\bT\d+\s*[-–]\s*T\d+\b", "", tests_raw)
            test_ids = re.findall(r"\b(?:T\d+|E\d+|V\d+-[A-Z]\d+|AW-T\d+|G\d+-\d+)\b", tests_no_ranges)
            found_tests = [tid for tid in test_ids if tid in test_corpus]

            legacy_is_partial = any(tok in legacy_status.upper() for tok in ("PARTIAL", "NOT_STARTED", "BLOCKED", "OPEN", "PENDING", "GAP"))
            legacy_is_pass = "PASS" in legacy_status.upper() and not legacy_is_partial

            if existing and not missing and legacy_is_pass and (found_tests or not test_ids):
                cls = "COVERED"
            elif existing or found_tests:
                cls = "PARTIAL"
            else:
                cls = "GAP"
            ev = existing + [f"test_id:{t}" for t in found_tests]

        counts[cls] += 1
        matched.append({
            "id": rid,
            "legacy_locator": loc,
            "legacy_status": legacy_status,
            "candidate_component": comp_raw,
            "candidate_tests": tests_raw,
            "classification": cls,
            "evidence_locators": ev,
            "missing_paths": missing,
        })

    rng = random.Random(SEED)
    sample_30 = rng.sample(matched, 30)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "wp": "WP-02",
        "blocker_id": "B-02",
        "delegation_id": "OWNER-DELEGATED-2026-12-10-P13",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source_path": "execution/P01/requirements_traceability.json",
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "total_rows": len(matched),
        "summary_counts": dict(counts),
        "sample_seed": SEED,
        "sample_size": len(sample_30),
        "rows": matched,
    }
    (OUT_DIR / "wp02_legacy_777_match.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT_DIR / "wp02_critic_sample_30.json").write_text(json.dumps({
        "seed": SEED,
        "source_sha256": report["source_sha256"],
        "sample_size": len(sample_30),
        "rows": sample_30,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"total": len(matched), "counts": dict(counts), "sample_ids": [r["id"] for r in sample_30[:10]]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
