"""Tests for P7/G7/H7 Silver/Holdout isolation, Honest Gold Review Kits, and V4 Diagnostics."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class TestV4BenchmarksAndIsolation(unittest.TestCase):
    def test_silver_and_holdout_strict_isolation_and_gold_honesty(self):
        man = json.loads((ROOT / "benchmarks/manifests/v4_silver_holdout_manifest.json").read_text(encoding="utf-8"))
        self.assertTrue(man["split_isolation_verified"])
        self.assertEqual(man["overlap_count"], 0)
        self.assertEqual(man["gold_status"], "DEFERRED_ROADMAP")
        self.assertEqual(man["domains_covered"], 23)
        self.assertEqual(man["geology_tracks_covered"], 14)
        self.assertEqual(man["domain_packs_covered"], 10)

        silver_ids = {json.loads(l)["record_id"] for l in (ROOT / "benchmarks/v4/silver_sample.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
        holdout_ids = {json.loads(l)["record_id"] for l in (ROOT / "benchmarks/v4/holdout_stratified.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
        self.assertEqual(silver_ids & holdout_ids, set())
        self.assertGreaterEqual(len(silver_ids), 1500)
        self.assertGreaterEqual(len(holdout_ids), 500)

        for name in ("HUMAN_REVIEW_GUIDE.md", "gold_geolex_sample.csv", "gold_geoscience_sample.csv", "gold_gazetteer_sample.csv"):
            self.assertTrue((ROOT / "review_templates" / name).is_file())

    def test_v4_stratified_diagnostic_suites_all_pass(self):
        diag = json.loads((ROOT / "benchmarks/manifests/v4_geoscience_domains_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(diag["executed_diagnostic_gates"], 18)
        self.assertEqual(diag["failed_count"], 0)
        self.assertEqual(diag["passed_count"], 18)
        self.assertEqual(diag["gold_status"], "DEFERRED_ROADMAP")
        self.assertLessEqual(diag["latency_benchmark"]["p95_ms"], 200.0)


if __name__ == "__main__":
    unittest.main()
