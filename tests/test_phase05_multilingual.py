# -*- coding: utf-8 -*-
"""Phase 05 tests: Universal multilingual support, script isolation, direct A<->B pairs & honest capabilities."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.translation.multilingual_router import (
    assess_translation_pair,
    check_script_invariants,
    load_capability_matrix,
    lookup_language_capability,
)
from scripts.translation.pipeline import audit_translation_pair


class Phase05MultilingualTests(unittest.TestCase):
    def test_all_8_language_groups_routable_and_never_claim_unverified_human_accept(self):
        matrix = load_capability_matrix()
        self.assertEqual(len(matrix["groups"]), 8)
        for tag in ("ar-EG", "en", "fr", "es", "de", "ru", "uk", "fa", "ur", "he", "ps",
                    "zh-Hans", "zh-Hant", "ja", "ko", "hi", "bn", "ta", "am", "ha", "yo", "so", "und"):
            cap = lookup_language_capability(tag)
            self.assertTrue(cap["states"]["routable"])
            self.assertFalse(cap["states"]["human_reviewed"])
            self.assertFalse(cap["states"]["independently_accepted"])

    def test_non_arabic_rtl_isolation_and_south_asian_combining_marks(self):
        for lang in ("fa", "ur", "he", "ps"):
            cap = lookup_language_capability(lang)
            self.assertEqual(cap["direction"], "rtl")
            self.assertFalse(cap["arabic_rules_applicable"])
            with self.assertRaises(ValueError):
                check_script_invariants(lang, "می‌تواند", operation="arabic_diacritize")

        bad_hi = "\u093e" + "पानी"  # orphaned combining vowel sign at start
        res = check_script_invariants("hi", bad_hi)
        self.assertEqual(res["status"], "FAIL")
        self.assertIn("ORPHANED_COMBINING_MARK_AT_START", res["issues"])

    def test_direct_non_english_bidirectional_pairs_no_hidden_pivot(self):
        pair_fe = assess_translation_pair("fr", "es")
        pair_ef = assess_translation_pair("es", "fr")
        self.assertTrue(pair_fe["is_direct_non_english"])
        self.assertNotEqual(pair_fe["direction"], pair_ef["direction"])
        self.assertTrue(pair_fe["direct_pair"])

        res_fe = audit_translation_pair(
            "La conductivité hydraulique est de 1,5 m/j (EPSG:32636).",
            "La conductividad hidráulica es de 1,5 m/día (EPSG:32636).",
            direction="fr-es",
            protected_spans=["EPSG:32636"],
        )
        self.assertEqual(res_fe["s7_status"], "PASS")
        self.assertEqual(res_fe["hidden_pivot_used"], False)
        self.assertEqual(res_fe["language_tier"], "T2")

        res_pivot = audit_translation_pair(
            "La pluie est 20 mm.",
            "المطر 20 مم.",
            direction="fr-ar",
            allow_hidden_pivot=True,
        )
        self.assertTrue(res_pivot["hidden_pivot_used"])
        self.assertEqual(res_pivot["effective_assurance_level"], "L0")


if __name__ == "__main__":
    unittest.main()
