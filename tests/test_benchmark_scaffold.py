"""Unit tests for PH-02 benchmark scaffold, shard generators, manifest integrity, and runner."""
import json
import tempfile
import unittest
from pathlib import Path

from benchmarks.generators.b0_diagnostics import write_b0_fixtures_and_manifests
from scripts.benchmark.generators import generate_synthetic_shards
from scripts.benchmark.manifest import assign_family_split, load_manifest, verify_manifest_integrity
from scripts.benchmark.runner import run_benchmark

ROOT = Path(__file__).resolve().parents[1]


class TestBenchmarkScaffold(unittest.TestCase):
    def test_generator_reproduces_tracked_b0_files(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            write_b0_fixtures_and_manifests(output)
            for path in output.rglob("*"):
                if path.is_file():
                    tracked = ROOT / "benchmarks" / path.relative_to(output)
                    self.assertEqual(path.read_text(encoding="utf-8"), tracked.read_text(encoding="utf-8"))

    def test_b0_manifests_and_fixtures_integrity(self):
        b0 = load_manifest(ROOT / "benchmarks" / "manifests" / "b0_manifest.json")
        self.assertEqual(b0["benchmark_stage"], "B0")
        self.assertIn("BLOCKED", b0["gold_status"])
        dia_rows = [json.loads(line) for line in (ROOT / "benchmarks" / "fixtures" / "dia_b0_diagnostic.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
        tr_rows = [json.loads(line) for line in (ROOT / "benchmarks" / "fixtures" / "tr_b0_diagnostic.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertGreaterEqual(len(dia_rows), 48)
        self.assertGreaterEqual(len(tr_rows), 28)
        res = verify_manifest_integrity(b0, dia_rows + tr_rows)
        self.assertEqual(res["status"], "PASS", res)

    def test_deterministic_split_isolation(self):
        self.assertEqual(assign_family_split("fam-test-42"), assign_family_split("fam-test-42"))
        b4 = load_manifest(ROOT / "benchmarks" / "manifests" / "b4_target_manifest.json")
        self.assertEqual(b4["tier_breakdown"]["b4_combined_target"], 2240000)
        self.assertEqual(b4["tier_breakdown"]["gold_actual"], 0)

    def test_contamination_and_fake_gold_rejection(self):
        b0 = load_manifest(ROOT / "benchmarks" / "manifests" / "b0_manifest.json")
        bad_gold = {
            "case_id": "FAKE-G-1", "task": "dia", "tier": "gold", "source_id": "x", "family_id": "f",
            "case_family_id": "f", "split": "holdout", "domain": "gis", "input": "x", "expected": {},
            "protected_spans": [], "expected_properties": {}, "generator_version": "1", "seed": 1,
            "license_id": "MIT", "reviewer_ids": [], "review_status": "UNREVIEWED", "adjudication": None,
            "created_at": "2026-12-04T00:00:00Z", "dataset_version": "v1.0", "content_hash": "a" * 64,
        }
        silver_same = {**bad_gold, "case_id": "SIL-1", "tier": "silver", "split": "train"}
        res = verify_manifest_integrity(b0, [bad_gold, silver_same])
        self.assertEqual(res["status"], "FAIL")
        self.assertGreaterEqual(len(res["issues"]), 3)

    def test_jsonl_and_parquet_shard_generation_and_resume(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            man_j = generate_synthetic_shards("dia", 120, p / "dia", seed=20261204, shard_size=50, fmt="jsonl")
            self.assertEqual(man_j["unique_case_count"], 120)
            self.assertEqual(len(man_j["shards"]), 3)

            man_p = generate_synthetic_shards("tr", 100, p / "tr", seed=20261204, shard_size=50, fmt="parquet")
            self.assertEqual(man_p["unique_case_count"], 100)
            self.assertEqual(len(man_p["shards"]), 2)

            ck = p / "checkpoint.json"
            r1 = run_benchmark("scale", task="dia", shard_dir=p / "dia", checkpoint_path=ck, max_cases=60)
            self.assertEqual(r1["executed_count"], 60)
            r2 = run_benchmark("scale", task="dia", shard_dir=p / "dia", checkpoint_path=ck, resume=True)
            self.assertEqual(r2["skipped_count"], 60)
            self.assertEqual(r2["executed_count"], 60)

    def test_gold_and_human_eval_honest_blocked(self):
        g = run_benchmark("gold_release", task="tr")
        self.assertEqual(g["status"], "BLOCKED")
        self.assertEqual(g["executed_count"], 0)
        h = run_benchmark("human_eval", task="dia")
        self.assertEqual(h["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
