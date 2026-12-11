import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from v10_p09_eval_harness_runner import build_p09_eval_bundle


class P09EvaluationHarnessTests(unittest.TestCase):
    def test_p09_eval_bundle_and_e01_e30_coverage(self):
        rep = build_p09_eval_bundle(write_reports=False)
        self.assertEqual(rep["human_gold_status"], "DEFERRED_ROADMAP")
        self.assertEqual(rep["suite_inventory_summary"]["e01_e30_mapped"], 30)
        self.assertGreaterEqual(rep["suite_inventory_summary"]["benchmark_manifests"], 5)
        self.assertGreaterEqual(rep["suite_inventory_summary"]["node_test_files"], 30)
        self.assertGreaterEqual(rep["suite_inventory_summary"]["python_test_files"], 25)

    def test_p09_academic_use_doc_and_generated_reports_exist(self):
        acad = ROOT / "docs/ACADEMIC_USE.md"
        self.assertTrue(acad.is_file())
        txt = acad.read_text(encoding="utf-8")
        self.assertIn("USER_FEEDBACK", txt)
        self.assertIn("suggest-only", txt)
        for rel in (
            "execution/P09/suite_inventory_and_targets.json",
            "execution/P09/e01_e30_regression_matrix.json",
            "execution/P09/test_status_ledger.json",
            "execution/P09/quality_scorecard_p09.json",
            "execution/P09/eval_report.json",
        ):
            p = ROOT / rel
            self.assertTrue(p.is_file(), f"Missing P09 artifact: {rel}")
            self.assertIsInstance(json.loads(p.read_text(encoding="utf-8")), dict)


if __name__ == "__main__":
    unittest.main()
