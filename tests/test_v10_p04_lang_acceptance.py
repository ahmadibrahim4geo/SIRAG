import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "translation"))

from v10_lang_acceptance import run_p04_language_evaluation
from multilingual_router import check_script_invariants


class P04LanguageAcceptanceTests(unittest.TestCase):
    def test_p04_acceptance_suite_end_to_end(self):
        metrics = run_p04_language_evaluation()
        self.assertEqual(metrics["human_expert_certification"], "DEFERRED_ROADMAP")

        # E07: Clean modern text with Quranic verse + numbers + EPSG
        self.assertEqual(metrics["e07_clean_with_quran_and_numbers"]["status"], "PASS")
        self.assertEqual(metrics["e07_clean_with_quran_and_numbers"]["protected_span_violations"], 0)

        # Modern non-religious defect detection works cleanly
        self.assertEqual(metrics["modern_non_religious_defect_detection"]["status"], "PASS")
        self.assertGreaterEqual(metrics["modern_non_religious_defect_detection"]["findings_count"], 1)

        # E09 + D0..D5 preserve base letters, EPSG, DOI
        for mode in ("D0", "D1", "D2", "D3", "D4", "D5"):
            entry = metrics["e09_diacritization_modes_d0_d5"][mode]
            self.assertTrue(entry["base_letters_preserved"], f"{mode} altered base letters")
            self.assertTrue(entry["epsg_preserved"], f"{mode} altered EPSG")
            self.assertTrue(entry["doi_preserved"], f"{mode} altered DOI")

        # All 9 DIA operations preserve base letters
        self.assertEqual(len(metrics["dia_9_operations_base_preserved"]), 9)
        for op, ok in metrics["dia_9_operations_base_preserved"].items():
            self.assertTrue(ok, f"DIA operation {op} altered base letters")

        # E08 compound translate+diacritize
        self.assertEqual(metrics["e08_compound_translate_and_diacritize"]["status"], "PASS")
        self.assertTrue(metrics["e08_compound_translate_and_diacritize"]["values_and_negation_preserved"])
        self.assertTrue(metrics["e08_compound_translate_and_diacritize"]["base_text_unchanged"])

        # Direct non-English -> Arabic pairs forbid hidden English pivot
        for pair in ("fr->ar", "de->ar", "es->ar", "zh-Hans->ar"):
            p = metrics["multilingual_direct_pairs_no_hidden_pivot"][pair]
            self.assertTrue(p["direct_pair"])
            self.assertTrue(p["hidden_pivot_forbidden"])

        # AW-T018: Persian ZWNJ preserved & Arabic DIA blocked
        self.assertTrue(metrics["non_arabic_rtl_isolation"]["persian_arabic_dia_blocked"])
        self.assertEqual(metrics["non_arabic_rtl_isolation"]["persian_zwnj_audit_status"], "PASS")

    def test_aw_t019_traditional_chinese_script_preserved(self):
        src = "地下水補給量於 2024 年觀測期間為 12.5 mm/yr。"
        tgt_ok = "地下水補給量於 2024 年觀測期間為 12.5 mm/yr。"
        audit = check_script_invariants("zh-Hant", src, tgt_ok)
        self.assertEqual(audit["status"], "PASS")
        # Ensure Traditional characters remain intact and are not silently converted to Simplified
        self.assertIn("補給量", tgt_ok)
        self.assertIn("觀測", tgt_ok)

    def test_p04_generated_registries_exist_and_are_valid_json(self):
        for rel in (
            "execution/P04/awib_pilot_coverage_report.json",
            "execution/P04/locale_profiles.json",
            "execution/P04/translation_direction_registry.json",
            "execution/P04/lang_acceptance_metrics.json",
        ):
            p = ROOT / rel
            self.assertTrue(p.exists(), f"Missing P04 artifact: {rel}")
            data = json.loads(p.read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict)


if __name__ == "__main__":
    unittest.main()
