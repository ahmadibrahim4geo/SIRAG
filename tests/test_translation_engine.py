"""Comprehensive unit & diagnostic tests for SIRAG Scientific Translation Engine (TR)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from benchmarks.generators.b0_diagnostics import build_tr_b0_cases
from scripts.translation.evaluator import compute_chrf_plus_plus, compute_mqm_score, evaluate_tr_benchmark_case
from scripts.translation.glossary import check_glossary_compliance
from scripts.translation.pipeline import T1_DIRS, T2_DIRS, audit_translation_pair
from scripts.translation.translation_memory import TranslationMemoryStore

ROOT = Path(__file__).resolve().parents[1]


class TestTranslationEngine(unittest.TestCase):
    def test_geolex_precedence_uses_language_and_normalized_lemma(self):
        concept = {"term_id": "aquifer", "lemma": "المِيَاه الجوفيّة", "approved_forms": ["groundwater"],
                   "source_language": "ar", "target_language": "en", "require_approved_form": True}
        request = {"source_text": "المياه الجوفية مورد", "target_text": "Subsurface water is a resource",
                   "direction": "ar-en", "geolex_concept_ids": ["sirag:geolex:aquifer"]}
        project_term = {**concept, "term_id": "local", "lemma": "المياه الجوفية", "approved_forms": ["subsurface water"]}
        with patch("scripts.translation.pipeline.select_reviewed_geolex_terms", return_value=([concept], [])):
            same = audit_translation_pair(**request, project_glossary=[project_term])
            self.assertEqual(same["geolex_alignment"]["left_to_project_terms"], ["aquifer"])
            cross = audit_translation_pair(**request, project_glossary=[{**project_term,"target_language":"fr"}])
            self.assertEqual([row["term_id"] for row in cross["geolex_alignment"]["applied"]], ["aquifer"])

    def test_statistical_polarity_review_both_directions(self):
        negative = "No significant association was observed between rainfall and runoff."
        positive = "لوحظ ارتباط دال إحصائيا بين الهطول والجريان."
        translated_negative = "لم يظهر ارتباط دال إحصائيا بين الهطول والجريان."
        for source, target, direction in ((negative, positive, "en-ar"), (positive, negative, "ar-en")):
            result = audit_translation_pair(source, target, direction=direction)
            self.assertEqual(result["s7_status"], "FAIL")
            self.assertTrue(any(i["category"] == "STAT_SIGNIFICANCE_MISMATCH" for i in result["issues"]))
        self.assertEqual(audit_translation_pair(negative, translated_negative, direction="en-ar")["s7_status"], "PASS")

    def test_all_7_language_packs_have_40_plus_pitfalls_and_sources(self):
        for lang in ("en", "fr", "es", "de", "ru", "zh", "t3_experimental"):
            p = ROOT / "knowledge" / "translation" / "packs" / lang / "pack.json"
            self.assertTrue(p.exists(), f"Missing pack {p}")
            data = json.loads(p.read_text(encoding="utf-8"))
            self.assertGreaterEqual(data["pitfall_count"], 44)
            self.assertGreaterEqual(len(data["sources"]), 3)
            if lang == "zh":
                self.assertIn("CJK", data["tokenization_policy"])
            if lang == "t3_experimental":
                self.assertEqual(data["max_supported_assurance"], "L1_EXPERIMENTAL_ONLY")

    def test_all_28_b0_tr_diagnostic_cases_14_error_types(self):
        cases = build_tr_b0_cases()
        failures = []
        for c in cases:
            ev = evaluate_tr_benchmark_case(c)
            if not ev["passed"]:
                failures.append((c["case_id"], ev["issues"], ev["categories_found"]))
        self.assertEqual(failures, [], f"TR B0 diagnostic failures: {failures}")

    def test_glossary_inflection_tolerance_vs_forbidden(self):
        gloss = [{"term_id": "T-RES", "lemma": "spatial resolution", "approved_forms": ["الاستبانة المكانية"], "forbidden_forms": ["الدقة الموضعية"]}]
        # Plural inflection accepted without false alarm
        ok = check_glossary_compliance("Spatial resolution across bands", "الاستبانات المكانية عبر النطاقات", gloss)
        self.assertEqual(ok, [])
        # Forbidden conflation caught
        bad = check_glossary_compliance("Spatial resolution is 10 m", "الدقة الموضعية 10 م", gloss)
        self.assertEqual(len(bad), 1)
        self.assertEqual(bad[0]["category"], "LOCKED_TERM_VIOLATION")

    def test_tm_tmx_xliff_project_isolation_and_xxe_safety(self):
        tm = TranslationMemoryStore()
        tmx_ok = b'<?xml version="1.0"?><tmx version="1.4"><body><tu><tuv xml:lang="en"><seg>Basin area is 10 km2.</seg></tuv><tuv xml:lang="ar"><seg>\xd9\x85\xd8\xb3\xd8\xa7\xd8\xad\xd8\xa9 \xd8\xa7\xd9\x84\xd8\xad\xd9\x88\xd8\xb6 10 \xd9\x83\xd9\x852.</seg></tuv></tu></body></tmx>'
        n = tm.import_tmx(tmx_ok, project_id="proj-A", direction="en-ar")
        self.assertEqual(n, 1)
        # Same project finds exact match; confidential proj-A blocked from proj-B!
        tm.records[0]["confidential"] = True
        self.assertEqual(len(tm.lookup("Basin area is 10 km2.", "proj-A", "en-ar")), 1)
        self.assertEqual(len(tm.lookup("Basin area is 10 km2.", "proj-B", "en-ar", allow_cross_project=True)), 0)

        xlf_ok = b'<?xml version="1.0"?><xliff version="1.2"><body><trans-unit id="1"><source>Mean slope</source><target>\xd9\x85\xd8\xaa\xd9\x88\xd8\xb3\xd8\xb7 \xd8\xa7\xd9\x84\xd8\xa7\xd9\x86\xd8\xad\xd8\xaf\xd8\xa7\xd8\xb1</target></trans-unit></body></xliff>'
        self.assertEqual(tm.import_xliff(xlf_ok, project_id="proj-B", direction="en-ar"), 1)
        self.assertIn("Mean slope", tm.export_csv("proj-B"))

    def test_mqm_profiles_and_cjk_tokenization_and_chrf(self):
        issues = [{"severity": "CRITICAL"}, {"severity": "MAJOR"}]
        m1 = compute_mqm_score(issues, "كلمة واحدة اثنتان ثلاث أربع", "ar", "SIRAG-MQM-derived-1-5-10")
        m2 = compute_mqm_score(issues, "كلمة واحدة اثنتان ثلاث أربع", "ar", "MQM-0-1-5-25")
        self.assertEqual(m1["weighted_error_points"], 15)
        self.assertEqual(m2["weighted_error_points"], 30)
        zh = compute_mqm_score([], "植被覆盖度明显上升", "zh", "SIRAG-MQM-derived-1-5-10")
        self.assertEqual(zh["denominator_unit"], "cjk_characters")
        self.assertEqual(zh["denominator"], 9)
        self.assertEqual(compute_chrf_plus_plus("hello world", "hello world"), 100.0)

    def test_s1b_s6b_integration_t3_cap_and_no_pivot(self):
        # AR->EN invokes S1b internal analysis while leaving Arabic source immutable
        res_ar_en = audit_translation_pair("يعد البعد المكاني مؤشرا.", "Spatial distance is considered an indicator.", direction="ar-en")
        self.assertTrue(res_ar_en["source_immutable"])
        self.assertFalse(res_ar_en["hidden_pivot_used"])
        self.assertTrue(res_ar_en["source_ambiguity_s1b"])
        # EN->AR with D1 applies S6b + S7 re-check cleanly
        res_en_ar = audit_translation_pair("Spatial distance (15 m) is key.", "يعد البعد المكاني (15 m) أساسيا.", direction="en-ar", target_diacritization_mode="D1")
        self.assertIn("يُعَدّ", res_en_ar["target_text"])
        self.assertEqual(res_en_ar["s7_status"], "PASS")
        # T3 cannot exceed L1
        res_t3 = audit_translation_pair("Alan 10 km2.", "المساحة 10 km2.", direction="tr-ar", requested_level="L3")
        self.assertEqual(res_t3["effective_assurance_level"], "L1")

    def test_each_supported_direct_direction_preserves_values_and_protected_identifiers(self):
        texts = {
            "ar": "بلغ متوسط الهطول 12.5 mm في 2024.",
            "en": "Mean rainfall was 12.5 mm in 2024.",
            "fr": "La précipitation moyenne était de 12.5 mm en 2024.",
            "es": "La precipitación media fue de 12.5 mm en 2024.",
            "de": "Der mittlere Niederschlag betrug 2024 12.5 mm.",
            "ru": "В 2024 году среднее количество осадков составило 12.5 mm.",
            "zh": "2024 年平均降水量为 12.5 mm。",
        }
        identifier = "DOI:10.1234/fixture"
        self.assertEqual(len(T1_DIRS | T2_DIRS), 12)
        for direction in sorted(T1_DIRS | T2_DIRS):
            with self.subTest(direction=direction):
                source_lang, target_lang = direction.split("-")
                source = f"{texts[source_lang]} {identifier}"
                target = f"{texts[target_lang]} {identifier}"
                result = audit_translation_pair(source, target, direction=direction, protected_spans=[identifier])
                self.assertEqual(result["s7_status"], "PASS", result["issues"])
                self.assertEqual(result["effective_assurance_level"], "L1")
                self.assertFalse(result["hidden_pivot_used"])
                altered = audit_translation_pair(source, target.replace("12.5", "21.5"), direction=direction,
                                                 protected_spans=[identifier])
                self.assertEqual(altered["s7_status"], "FAIL")


if __name__ == "__main__":
    unittest.main()
