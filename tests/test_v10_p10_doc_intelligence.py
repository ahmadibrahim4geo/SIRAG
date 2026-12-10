import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from v10_p10_academic_doc_runner import run_p10_suite


class P10AcademicDocumentIntelligenceTests(unittest.TestCase):
    def test_p10_scenario_a_defects_and_scenario_b_clean_ooxml(self):
        # Cross-platform fast test (does not require Windows Word COM in Linux CI)
        res = run_p10_suite(use_word_com=False, write_reports=False)
        self.assertTrue(res["scenario_a_defective_reproduced"]["defects_detected"])
        self.assertTrue(res["scenario_b_fixed_verified"]["ooxml_clean"])
        self.assertTrue(res["scenario_f_v10_t112_post_edit_repagination"]["sha_changed_after_edit"])
        scale = res["v8_scale_accounting"]
        self.assertEqual(scale["v7_seeds"], 120)
        self.assertEqual(scale["v8_seeds_total_inclusive"], 300)
        self.assertEqual(scale["v8_candidate_matrix_specs"], 12000)
        self.assertEqual(scale["v8_conditional_ceiling"], 60000)
        self.assertFalse(scale["candidates_counted_as_executed"])

    def test_p10_generated_artifacts_exist_and_valid(self):
        for rel in (
            "execution/P10/p10_document_verification_receipt.json",
            "execution/P10/INDEX_LEDGER.json",
            "execution/P10/checkpoint.json",
            "execution/P10/requirement_gate_coverage.json",
            "execution/P10/stage_docs_sync.json",
        ):
            p = ROOT / rel
            self.assertTrue(p.is_file(), f"Missing P10 artifact: {rel}")
            self.assertIsInstance(json.loads(p.read_text(encoding="utf-8")), dict)


if __name__ == "__main__":
    unittest.main()
