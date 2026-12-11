# -*- coding: utf-8 -*-
import json
from pathlib import Path
import unittest

from scripts.quality_max_registry import verify_fixture_file

ROOT = Path(__file__).resolve().parents[1]


class Phase16QualityMaxV2Test(unittest.TestCase):
    def test_upgraded_method_acceptance_matrix_and_e5_block(self):
        base = json.loads((ROOT / "reports/METHOD_ACCEPTANCE_MATRIX.json").read_text(encoding="utf-8"))
        self.assertEqual(len(base), 101)
        by_base = {m["method_id"]: m for m in base}
        self.assertEqual(by_base["gwr-mgwr"]["evidence_tier"], "E3")
        self.assertTrue(all(m.get("human_expert_e5_status") == "DEFERRED_ROADMAP" for m in base))

        v2 = json.loads((ROOT / "reports/V2_METHOD_ACCEPTANCE_MATRIX.json").read_text(encoding="utf-8"))
        self.assertEqual(len(v2), 27)
        by_v2 = {m["method_id"]: m for m in v2}
        self.assertEqual(by_v2["mgwr-gam-backfitting"]["evidence_tier"], "E3")
        self.assertEqual(by_v2["epa-swmm-5.2-adapter"]["evidence_tier"], "E4")
        self.assertEqual(by_v2["theis-1935"]["evidence_tier"], "E3")
        self.assertEqual(by_v2["alphaearth-dequantization"]["evidence_tier"], "E3")
        self.assertTrue(all(m.get("human_expert_e5_status") == "DEFERRED_ROADMAP" for m in v2))

    def test_42000_quality_max_receipt_and_sample_200(self):
        fix = verify_fixture_file(ROOT / "benchmarks/fixtures/quality_max_sample_200.jsonl")
        self.assertEqual(fix["status"], "PASS")
        self.assertEqual(fix["passed"], 200)

        rec = json.loads((ROOT / "reports/quality_max_receipt.json").read_text(encoding="utf-8"))
        self.assertEqual(rec["suite"], "SIRAG_QUALITY_MAX_V2")
        self.assertGreaterEqual(rec["total_unique_cases"], 42000)
        self.assertEqual(rec["total_passed_deterministic"], 42000)
        self.assertEqual(rec["total_failed"], 0)
        self.assertEqual(rec["duplicate_count"], 0)
        self.assertEqual(rec["cross_split_leakage_count"], 0)
        self.assertEqual(rec["sirag_bench_q08_total"], 2000)
        self.assertEqual(rec["historical_b0_b1_runs_kept_separate"], 218079)
        self.assertEqual(rec["independent_gold_status"], "DEFERRED_ROADMAP")


if __name__ == "__main__":
    unittest.main()
