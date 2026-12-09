import unittest
from unittest.mock import patch
from scripts.diacritization.protected_spans import find_protected_ranges, verify_protected_ranges
from scripts.diacritization.operations import run_dia_operation

class V10ProtectedOutputTests(unittest.TestCase):
    def test_detected_ranges_are_checked_without_explicit_strings(self):
        text = "نص ﴿آيةٌ﴾ 12 EPSG:4326"
        ranges = find_protected_ranges(text)
        self.assertTrue(verify_protected_ranges(text, text, ranges))
        self.assertFalse(verify_protected_ranges(text, text.replace("آيةٌ", "آية"), ranges))
        self.assertFalse(verify_protected_ranges(text, text.replace("12", "13"), ranges))

    def test_remove_returns_original_on_protected_change(self):
        text = "نص ﴿آيةٌ﴾"
        with patch("scripts.diacritization.operations.strip_ordinary_diacritics", return_value=text.replace("آيةٌ", "آية")):
            result = run_dia_operation(text, {"operation": "REMOVE"})
        self.assertEqual(result["output_text"], text)
        self.assertFalse(result["protected_spans_preserved"])
        self.assertEqual(result["policy_guard"], "BLOCKED_ORIGINAL_RETURNED")
