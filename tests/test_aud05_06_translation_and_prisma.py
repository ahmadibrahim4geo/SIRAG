"""AUD-05 & AUD-06 regression tests: thousands separator, negation symmetry, 3-track WP-17, PRISMA-27, and citation cards."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from translation.claim_and_numbers import audit_pair_deterministic, normalize_digits_and_decimals  # type: ignore


class Aud05And06Tests(unittest.TestCase):
    def test_thousands_separator_not_corrupted_into_decimal(self) -> None:
        self.assertEqual(normalize_digits_and_decimals("6,000 and 330,000 cases"), "6000 and 330000 cases")
        self.assertEqual(normalize_digits_and_decimals("1,7 °C and 0,21"), "1.7 °C and 0.21")
        issues = audit_pair_deterministic("6,000 wells and 330,000 m3", "6000 بئر و330000 متر مكعب", direction="en->ar")
        self.assertFalse(any(i["category"] == "VALUE_CHANGED" for i in issues))

    def test_rather_than_negation_symmetry_has_zero_false_positive(self) -> None:
        src = "Global Moran's I reached 0.64 (p < 0.001), suggesting strong positive spatial autocorrelation rather than random dispersion."
        tgt = "وصل مؤشر موران العالمي إلى 0.64 (p < 0.001)، مما يشير إلى ارتباط مكاني ذاتي موجب قوي لا تشتت عشوائي."
        issues = audit_pair_deterministic(src, tgt, direction="en->ar")
        self.assertEqual([i for i in issues if i["severity"] == "CRITICAL"], [])

    def test_en_to_fr_negation_uses_non_arabic_patterns(self) -> None:
        src = "The aquifer did not recover after the drought."
        tgt = "L'aquifère ne s'est pas rétabli après la sécheresse."
        issues = audit_pair_deterministic(src, tgt, direction="en->fr")
        self.assertEqual([i for i in issues if i["category"] == "NEGATION_FLIPPED"], [])

    def test_wp17_receipt_separates_three_tracks_and_flores_plus(self) -> None:
        rec = json.loads((ROOT / "execution/P13/receipt_WP-17.json").read_text(encoding="utf-8"))
        self.assertEqual(rec["original_resource_status"], "NOT_RUN_FLORES_PLUS_GATED")
        self.assertEqual(rec["track_statuses"]["CORPUS_INTEGRITY_VERIFIED"], "PASS")
        self.assertEqual(rec["track_statuses"]["PARITY_DETECTOR_EVALUATED"], "PASS")
        self.assertTrue(rec["track_statuses"]["TRANSLATION_ENGINE_EVALUATED"].startswith("TRANSLATION_ENGINE_EVALUATED"))
        self.assertEqual(rec["track_2_parity_detector_evaluation"]["scientific_domain_16_synthetic_pairs"]["total_critical_parity_violations"], 0)
        t3 = rec["track_3_translation_engine_evaluation"]
        self.assertTrue(t3["arm_a_baseline_no_skill"]["blind_to_reference"])
        self.assertTrue(t3["arm_b_with_sirag_rules"]["blind_to_reference"])
        self.assertEqual(t3["arm_a_baseline_no_skill"]["total_sentences_evaluated"], 80)
        self.assertEqual(t3["arm_b_with_sirag_rules"]["total_sentences_evaluated"], 80)

    def test_wp14_receipt_has_run_id_27_items_confusion_matrix_and_no_stale_note(self) -> None:
        rec = json.loads((ROOT / "execution/P13/receipt_WP-14.json").read_text(encoding="utf-8"))
        self.assertNotIn("prisma_note", rec)
        pb = rec["prisma_oa_benchmark"]
        self.assertTrue(pb["run_id"].startswith("WP14-PRISMA27-"))
        self.assertEqual(pb["completed_papers"], 10)
        self.assertEqual(pb["failed_papers_count"], 0)
        self.assertEqual(len(pb["per_item_27_summary"]), 27)
        ov = pb["overall_confusion_and_agreement"]
        self.assertEqual(ov["tp"] + ov["tn"] + ov["fp"] + ov["fn"], ov["n_pairs"])
        self.assertEqual(ov["n_pairs"], 270)
        # Honest gate status: BELOW_TARGET when kappa < 0.6
        if ov["cohen_kappa"] < 0.6:
            self.assertEqual(pb["prisma_gate_status"], "BELOW_TARGET")
            self.assertFalse(pb["gate_pass"])


if __name__ == "__main__":
    unittest.main()
