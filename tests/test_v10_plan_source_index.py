"""Source index tests; the original owner archive remains external."""
import unittest
from scripts.v10_plan_source_index import matrix_rows, v3_sections

class PlanSourceIndexTests(unittest.TestCase):
    def test_preserves_exact_line_and_phase(self):
        line = "| V10-R01 | P01 | P0 | جرد | دليل | بوابة | NOT_STARTED |"
        rows = matrix_rows("# title\n" + line)
        self.assertEqual(rows[0]["line"], 2)
        self.assertEqual(rows[0]["phase"], "P01")
        self.assertEqual(rows[0]["source_text"], line)
        self.assertEqual(rows[0]["atomic_review"], "NOT_REVIEWED")

    def test_rejects_duplicate_and_empty(self):
        row = "| P01-R01 | P01 | audit |"
        with self.assertRaises(ValueError):
            matrix_rows(row + "\n" + row)
        with self.assertRaises(ValueError):
            matrix_rows("# empty")

    def test_legacy_section_boundaries(self):
        text = "\n".join("## " + str(n) + ". sample\ntext" for n in range(26))
        sections = v3_sections(text)
        self.assertEqual(len(sections), 26)
        self.assertEqual(sections[-1]["end_line"], 52)
        with self.assertRaises(ValueError):
            v3_sections("## 0. only")
