# -*- coding: utf-8 -*-
"""Phase 02 tests: Quality Max registry, dedup, anti-leakage, SIRAG-Bench Q08, and manifest inventory."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import quality_max_registry as qm
from scripts.benchmark.manifest import load_manifest, verify_manifest_integrity


class Phase02QualityMaxTests(unittest.TestCase):
    def test_v4_and_quality_max_manifests_validate(self):
        v4 = load_manifest(ROOT / "benchmarks/manifests/v4_silver_holdout_manifest.json")
        r4 = verify_manifest_integrity(v4)
        self.assertEqual(r4["status"], "PASS")
        self.assertEqual(r4["unique_case_count"], 2604)

        qm_man = load_manifest(ROOT / "benchmarks/manifests/quality_max_v2.json")
        rq = verify_manifest_integrity(qm_man)
        self.assertEqual(rq["status"], "PASS")
        self.assertEqual(rq["unique_case_count"], 42000)

    def test_200_case_multi_axis_fixture_passes_deterministic_oracles(self):
        fix = ROOT / "benchmarks/fixtures/quality_max_sample_200.jsonl"
        self.assertTrue(fix.is_file(), "quality_max_sample_200.jsonl must exist")
        res = qm.verify_fixture_file(fix)
        self.assertEqual(res["status"], "PASS", res.get("failures"))
        self.assertEqual(res["total"], 200)
        self.assertEqual(res["passed"], 200)

    def test_full_42000_quality_max_in_memory_dedup_leakage_and_oracles(self):
        rec = qm.generate_and_verify(ROOT / "dist" / "quality_max_memcheck", verify=True, write_shards=False)
        self.assertEqual(rec["total_unique_cases"], 42000)
        self.assertEqual(rec["total_passed_deterministic"], 42000)
        self.assertEqual(rec["total_failed"], 0)
        self.assertEqual(rec["duplicate_count"], 0)
        self.assertEqual(rec["cross_split_leakage_count"], 0)
        self.assertEqual(rec["sirag_bench_q08_total"], 2000)
        self.assertEqual(len(rec["sirag_bench_categories"]), 10)
        self.assertEqual(rec["human_expert_e5_status"], "DEFERRED_ROADMAP")


if __name__ == "__main__":
    unittest.main()
