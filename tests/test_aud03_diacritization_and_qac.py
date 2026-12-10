"""AUD-03 regression tests: bounded coverage denominators, NOM/MOOD_IND/diptote/proclitic fixes, and non-mutating QAC alignment."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from diacritization.operations import run_dia_operation  # type: ignore
from quran_reference import quran_reference as qr  # type: ignore


class Aud03DiacritizationAndQacTests(unittest.TestCase):
    def test_placed_mark_precision_bounds_coverage_to_unit_interval(self) -> None:
        # Reference has 1 marked final letter and 1 unmarked final letter (alif)
        ref = "عَلَى الدِّرَاسَةِ"
        # Hypothesis spuriously adds marks on unmarked letters too
        hyp = "عَلَىَ الدِّرَاسَةِ"
        res = qr.placed_mark_precision(ref, hyp)
        self.assertFalse(res["alignment_violation"])
        self.assertLessEqual(res["final_coverage"], 1.0)
        self.assertGreaterEqual(res["final_coverage"], 0.0)
        self.assertEqual(res["final_spurious_on_ref_unmarked"], 1)
        self.assertLess(res["final_precision"], 1.0)

    def test_proclitic_exclusion_and_negative_in_guard(self) -> None:
        # 'بالغة' is NOT ب + الغة, and 'إن الحكم إلا لله' has negative إنْ not accusative إنّ
        out1 = run_dia_operation("حكمة بالغة", {"operation": "ADD", "mode": "D5", "protect_quotes": False})["output_text"]
        self.assertNotIn("بالغةِ", out1)
        out2 = run_dia_operation("إن الحكم إلا لله", {"operation": "ADD", "mode": "D5", "protect_quotes": False})["output_text"]
        self.assertNotIn("الحكمَ", out2)

    def test_nom_kana_subject_mood_ind_and_diptotes(self) -> None:
        s_kana = run_dia_operation("كان الخزان غنيا", {"operation": "ADD", "mode": "D5", "protect_quotes": False})["output_text"]
        self.assertIn("الخزانُ", s_kana)
        s_subj = run_dia_operation("يعتمد الباحث في المنطقة الشمالية", {"operation": "ADD", "mode": "D5", "protect_quotes": False})["output_text"]
        self.assertIn("يعتمدُ", s_subj)
        self.assertIn("الباحثُ", s_subj)
        self.assertIn("المنطقةِ", s_subj)
        self.assertIn("الشماليةِ", s_subj)
        s_dip = run_dia_operation("ينتشر الجفاف في مناطق شاسعة", {"operation": "ADD", "mode": "D5", "protect_quotes": False})["output_text"]
        self.assertIn("مناطقَ", s_dip)
        s_gen_tool = run_dia_operation("يسعى الفريق إلى تطوير أداة مهمة", {"operation": "ADD", "mode": "D5", "protect_quotes": False})["output_text"]
        self.assertIn("أداةٍ", s_gen_tool)
        self.assertIn("مهمةٍ", s_gen_tool)

    def test_selective_vs_full_diacritization_modes(self) -> None:
        text = "يعتمد النموذج على الحرارة والرطوبة والهطول."
        sel = run_dia_operation(text, {"operation": "ADD", "mode": "SELECTIVE_DIACRITIZATION", "protect_quotes": False})["output_text"]
        full = run_dia_operation(text, {"operation": "ADD", "mode": "FULL_DIACRITIZATION", "protect_quotes": False})["output_text"]
        self.assertIn("الحرارةِ", sel)
        self.assertIn("والرطوبةِ", full)
        self.assertEqual(qr.strip_harakat(sel), qr.strip_harakat(text))
        self.assertEqual(qr.strip_harakat(full), qr.strip_harakat(text))

    def test_derived_qac_alignment_preserves_raw_text_and_counts_unaligned(self) -> None:
        raw_analyses = [{"bare": "يا"}, {"bare": "أيها"}, {"bare": "الناس"}, {"bare": "اعبدوا"}]
        # QAC Uthmani merges يَا أَيُّهَا into 1 token (yA>ay~uhA)
        qac_verse = [
            [{"form_bw": "yA>ay~uhA", "tag": "VOC", "features": {}}],
            [{"form_bw": "Aln~Asu", "tag": "N", "features": {"STEM": True, "NOM": True}}],
            [{"form_bw": "AEbuduwA", "tag": "V", "features": {"STEM": True}}],
        ]
        pairs, unaligned = qr.align_tanzil_qac_verse(raw_analyses, qac_verse)
        self.assertEqual(len(pairs), 2)
        self.assertEqual(unaligned, 1)
        self.assertEqual(pairs[0][2]["bare"], "الناس")
        self.assertEqual(pairs[1][2]["bare"], "اعبدوا")


if __name__ == "__main__":
    unittest.main()
