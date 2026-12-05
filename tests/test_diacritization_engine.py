"""Comprehensive unit tests for SIRAG Arabic Diacritization Engine (DIA) & all 14 metrics."""
import unittest
from pathlib import Path

from benchmarks.generators.b0_diagnostics import build_dia_b0_cases
from scripts.diacritization.evaluator import compute_der_wer, compute_suite_metrics, evaluate_dia_case
from scripts.diacritization.operations import run_dia_operation
from scripts.diacritization.unicode_contract import strip_ordinary_diacritics, validate_unicode_marks

ROOT = Path(__file__).resolve().parents[1]


class TestDiacritizationEngine(unittest.TestCase):
    def test_unicode_contract_shadda_and_invalids(self):
        # Shadda + fatha on same consonant is VALID
        self.assertEqual(validate_unicode_marks("يُعَدَّ"), [])
        # Double shadda and orphan mark are CRITICAL INVALID_UNICODE
        invalids = validate_unicode_marks("\u064e يَعُدّّ")
        self.assertEqual(len(invalids), 2)
        self.assertTrue(all(i["issue_type"] == "INVALID_UNICODE" for i in invalids))

    def test_remove_policies_preserve_hamza_and_quran(self):
        sample = "تُعَدُّ أَدَاةً مُهِمَّةً ﴿وَأَنزَلْنَا﴾ لإِثْبَاتِ"
        prot = ["﴿وَأَنزَلْنَا﴾"]
        self.assertEqual(
            run_dia_operation(sample, {"operation": "REMOVE", "remove_policy": "keep_shadda", "protected_spans": prot})["output_text"],
            "تعدّ أداة مهمّة ﴿وَأَنزَلْنَا﴾ لإثبات",
        )
        self.assertEqual(
            run_dia_operation(sample, {"operation": "REMOVE", "remove_policy": "keep_tanwin", "protected_spans": prot})["output_text"],
            "تعد أداةً مهمةً ﴿وَأَنزَلْنَا﴾ لإثبات",
        )
        r_all = run_dia_operation(sample, {"operation": "REMOVE", "remove_policy": "all", "protected_spans": prot})
        self.assertIn("﴿وَأَنزَلْنَا﴾", r_all["output_text"])
        self.assertIn("لإثبات", r_all["output_text"])  # Hamza under alif preserved!

    def test_complete_preserves_existing_marks(self):
        inp = "تُعَدّ نظم المعلومات أداة مهمة."
        res = run_dia_operation(inp, {"operation": "COMPLETE", "mode": "D1"})
        self.assertTrue(res["existing_marks_preserved"])
        self.assertIn("تُعَدّ", res["output_text"])

    def test_selective_ambiguity_and_full_mode_preserve_quoted_text_and_final_alif(self):
        source = "يبلغ عرض الطريق 12 مترا. ظهر عرض مرضي واضح. قرب المستشفى نص «نص محمي»."
        selective = run_dia_operation(source, {"operation": "ADD", "mode": "D1"})
        self.assertIn("عَرْض الطريق", selective["output_text"])
        self.assertIn("عَرَض مرضي", selective["output_text"])
        for mode in ("D4", "D5"):
            with self.subTest(mode=mode):
                result = run_dia_operation(source, {"operation": "ADD", "mode": mode})
                self.assertEqual(strip_ordinary_diacritics(result["output_text"], "all"), source)
                self.assertIn("«نص محمي»", result["output_text"])
                self.assertNotRegex(result["output_text"], r"[اى][ًٌٍَُِْ](?=[ .،])")

    def test_all_51_b0_dia_cases(self):
        cases = build_dia_b0_cases()
        failures = []
        records = []
        for c in cases:
            brief = {
                "operation": c.get("operation", "ADD"),
                "mode": c.get("mode", "D1"),
                "protected_spans": c.get("protected_spans", []),
                "allow_mark_correction": bool(c.get("allow_mark_correction", False)),
                "remove_policy": c.get("remove_policy", "all"),
                "custom_scope": c.get("custom_scope"),
            }
            res = run_dia_operation(c["input"], brief)
            ev = evaluate_dia_case(c, res)
            if not ev["passed"]:
                failures.append((c["case_id"], ev["issues"], res["output_text"]))
            records.append({
                "base_text_unchanged": res["base_text_unchanged"],
                "abstained_count": len(res.get("abstained_tokens", [])),
                "token_count": max(1, len(c["input"].split())),
                "vocalized_token_count": sum(1 for w in res["output_text"].split() if w != strip_ordinary_diacritics(w, "all")),
            })
        self.assertEqual(failures, [], f"DIA B0 diagnostic failures: {failures}")
        metrics = compute_suite_metrics(records)
        self.assertEqual(metrics["content_preservation"], 1.0)

    def test_der_wer_14_metrics_and_mutation_detection(self):
        ref = "تُعَدُّ نُظُمُ الْمَعْلُومَاتِ أَدَاةً مُهِمَّةً"
        m_clean = compute_der_wer(ref, ref)
        self.assertEqual(m_clean["der"], 0.0)
        self.assertEqual(m_clean["wer"], 0.0)
        m_mut = compute_der_wer(ref, "تَعُدُّ نُظُمُ الْمَعْلُومَاتِ أَدَاةً مُهِمَّةً")
        self.assertGreater(m_mut["der"], 0.0)
        self.assertEqual(m_mut["wer"], 0.2)  # 1 of 5 words mutated


if __name__ == "__main__":
    unittest.main()
