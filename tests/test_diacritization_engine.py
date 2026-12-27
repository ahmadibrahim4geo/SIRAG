"""Comprehensive unit tests for SIRAG Arabic Diacritization Engine (DIA) & all 14 metrics."""
import unittest
from pathlib import Path

from benchmarks.generators.b0_diagnostics import build_dia_b0_cases
from scripts.diacritization.arabic_morphology_patterns import qac_abstract_pattern_summary
from scripts.diacritization.evaluator import compute_der_wer, compute_suite_metrics, evaluate_dia_case
from scripts.diacritization.operations import run_dia_operation
from scripts.diacritization.protected_spans import find_protected_ranges
from scripts.diacritization.quran_verifier import (
    QuranVerifier,
    canonicalize_quran_quotations,
    find_unmarked_quran_spans,
)
from scripts.diacritization.reviewer import review_diacritization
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

    def test_register_profiles_and_qac_summary_metadata(self):
        text = "تعد نظم المعلومات أداة مهمة."
        r_acad = run_dia_operation(text, {"operation": "ADD", "mode": "D1", "register_profile": "msa_academic"})
        r_class = run_dia_operation(text, {"operation": "ADD", "mode": "D1", "variety": "classical_quoted"})
        r_mix = run_dia_operation(text, {"operation": "ADD", "mode": "D1", "variety": "mixed"})
        self.assertEqual(r_acad["register_profile"], "msa_academic")
        self.assertEqual(r_class["register_profile"], "classical_heritage")
        self.assertEqual(r_mix["register_profile"], "balanced_mixed")
        self.assertIn("qac_patterns_loaded", r_acad["backend_receipt"])
        self.assertIn("qac_pattern_count", r_acad["backend_receipt"])
        # In-repo or missing cache path must fail closed without exposing corpus text
        bad = qac_abstract_pattern_summary(str(ROOT))
        self.assertFalse(bad["loaded"])

    def test_reviewer_flags_definite_al_with_tanwin_but_allows_form_viii(self):
        bad = review_diacritization("قرأت الْبَاحِثًا و التَّقْرِيرًا اليوم.")
        flagged = {i["original_text"] for i in bad["issues"] if i["issue_type"] == "CASE_ENDING"}
        self.assertIn("الْبَاحِثًا", flagged)
        self.assertIn("التَّقْرِيرًا", flagged)
        good = review_diacritization("أبدى الْتِزَامًا و الْتِقَاءً و الْتِهَابٌ واضح.")
        good_case_flags = [i for i in good["issues"] if i["issue_type"] == "CASE_ENDING"]
        self.assertEqual(good_case_flags, [])

    def test_name_unverified_excludes_prepositions_tanwin_head_but_keeps_unknown_places(self):
        # Closed-class prepositions/verbs/pronouns after location words must never false-alarm
        for sent in (
            "قُرْبَ قَرْيَةٍ عَلَى الْخَرِيطَةِ.",
            "قرية في شمال الوادي وجبل من صخر.",
            "قَرْيَةٌ صَغِيرَةٌ تَقَعُ قُرْبَ وَادٍ جَافٍّ.",
            "شخص آخر أو شخص لكن دون دليل.",
            "زار الباحث قرية قرقشندة شمال الحوض.",
        ):
            res = review_diacritization(sent, brief={"mode": "D4"})
            unverified = [i["original_text"] for i in res["issues"] if i["issue_type"] == "NAME_UNVERIFIED"]
            if "قرقشندة" in sent:
                self.assertEqual(unverified, ["قرقشندة"])
            else:
                self.assertEqual(unverified, [], f"Unexpected NAME_UNVERIFIED on '{sent}': {unverified}")

    def test_unmarked_quran_span_detection_and_short_prose_safety(self):
        # Synthetic fixture (keeps MIT repo free of verbatim external corpus text)
        verifier = QuranVerifier(
            [
                (1, 1, "عِبَارَةٌ مَرْجِعِيَّةٌ كَامِلَةٌ مُخْتَبَرَةٌ"),
                (2, 1, "الناس"),
            ],
            {"dataset": "synthetic_unit_test"},
        )
        sent = "وفي السياق عبارة مرجعية كاملة مختبرة ثم الناس في المدينة."
        hits = find_unmarked_quran_spans(sent, verifier=verifier)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].reference, (1, 1))
        self.assertEqual(hits[0].text, "عبارة مرجعية كاملة مختبرة")
        # Short 1-word entry must NOT falsely match ordinary prose
        self.assertNotIn("الناس", [h.text for h in hits])
        # Cold cache must fail gracefully to [] without crashing
        import os
        import tempfile
        cache_var = "SIRAG_CACHE_DIR"
        previous_cache = os.environ.get(cache_var)
        if previous_cache is None:
            self.addCleanup(os.environ.pop, cache_var, None)
        else:
            self.addCleanup(os.environ.__setitem__, cache_var, previous_cache)
        # Restoring the entire environment can drop empty values used by Git on Windows.
        with tempfile.TemporaryDirectory() as tmp:
            os.environ[cache_var] = tmp
            self.assertEqual(find_unmarked_quran_spans(sent), [])
            self.assertIsInstance(find_protected_ranges(sent, protect_quotes=True), list)

    def test_canonicalize_quran_adds_brackets_and_marks_without_double_wrapping(self):
        verifier = QuranVerifier(
            [(1, 1, "عِبَارَةٌ مَرْجِعِيَّةٌ كَامِلَةٌ مُخْتَبَرَةٌ")],
            {"dataset": "synthetic_unit_test"},
        )
        # Unbracketed & unvocalized -> vocalized + wrapped in ﴿...﴾
        out1, changes1 = canonicalize_quran_quotations("نقول عبارة مرجعية كاملة مختبرة في البحث.", verifier=verifier)
        self.assertEqual(out1, "نقول ﴿عِبَارَةٌ مَرْجِعِيَّةٌ كَامِلَةٌ مُخْتَبَرَةٌ﴾ في البحث.")
        self.assertEqual(len(changes1), 1)
        self.assertTrue(changes1[0]["brackets_added"])
        self.assertTrue(changes1[0]["marks_updated"])
        # Already wrapped & vocalized -> idempotent, NO double brackets
        out2, changes2 = canonicalize_quran_quotations(out1, verifier=verifier)
        self.assertEqual(out2, out1)
        self.assertEqual(changes2, [])
        # Already inside ﴿...﴾ without marks -> fills exact marks, single pair of brackets
        out3, changes3 = canonicalize_quran_quotations("نقول ﴿عبارة مرجعية كاملة مختبرة﴾ في البحث.", verifier=verifier)
        self.assertEqual(out3, out1)
        self.assertFalse(changes3[0]["brackets_added"])
        self.assertTrue(changes3[0]["marks_updated"])
        # Standard «...» around cued verse -> replaced with ﴿...﴾ + exact marks
        out4, changes4 = canonicalize_quran_quotations("قال تعالى: «عبارة مرجعية كاملة مختبرة»", verifier=verifier)
        self.assertEqual(out4, "قال تعالى: ﴿عِبَارَةٌ مَرْجِعِيَّةٌ كَامِلَةٌ مُخْتَبَرَةٌ﴾")
        self.assertTrue(changes4[0]["brackets_added"])

    def test_verifier_caches_bigram_index_across_calls(self):
        from unittest.mock import patch
        import scripts.diacritization.quran_verifier as qv

        verifier = QuranVerifier(
            [(1, 1, "عِبَارَةٌ مَرْجِعِيَّةٌ كَامِلَةٌ مُخْتَبَرَةٌ")],
            {"dataset": "synthetic_unit_test"},
        )
        sent = "وفي السياق عبارة مرجعية كاملة مختبرة."
        with patch.object(qv, "_build_bigram_index", wraps=qv._build_bigram_index) as spy:
            hits1 = find_unmarked_quran_spans(sent, verifier=verifier)
            hits2 = find_unmarked_quran_spans(sent, verifier=verifier)
            self.assertEqual(spy.call_count, 1)
        self.assertEqual(hits1, hits2)
        self.assertEqual(len(hits1), 1)
        self.assertEqual(hits1[0].reference, (1, 1))


if __name__ == "__main__":
    unittest.main()
