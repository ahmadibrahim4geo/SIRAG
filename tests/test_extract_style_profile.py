import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import extract_style_profile as esp  # noqa: E402


class StyleExtractorTests(unittest.TestCase):
    def test_e12_extracts_explicit_institutional_guide_text_without_guessing_missing(self):
        guide = (
            "1. يكتب المتن العربي بخط Traditional Arabic بحجم 16pt والمصطلحات الإنجليزية بخط Times New Roman.\n"
            "2. تباعد الأسطر 1.5، الهامش الأيمن 3.5 سم، الهامش الأيسر 2.5 سم، على ورق A4.\n"
        )
        res = esp.extract_from_guide_text(guide, source_label="faculty-guide")
        self.assertEqual(res["source_type"], "written_guideline_text")
        self.assertEqual(res["extracted_settings"]["arabic_font"], "Traditional Arabic")
        self.assertEqual(res["extracted_settings"]["latin_font"], "Times New Roman")
        self.assertEqual(res["extracted_settings"]["body_pt"], 16)
        self.assertEqual(res["extracted_settings"]["line_spacing"], 1.5)
        self.assertEqual(res["extracted_settings"]["page_margins_cm"]["right"], 3.5)
        self.assertEqual(res["extracted_settings"]["page_size_cm"], [21, 29.7])
        self.assertTrue(any(e["locator"].startswith("faculty-guide:line:") for e in res["evidence"]))
        self.assertIn("locale", res["missing_fields"])

    @unittest.skipUnless(all(importlib.util.find_spec(x) for x in ("docx", "lxml")), "Optional Word libraries unavailable")
    def test_e12_extracts_observed_docx_sample_settings(self):
        from docx import Document
        from docx.oxml.ns import qn
        from docx.shared import Cm, Pt

        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sample_thesis.docx"
            d = Document()
            d.sections[0].right_margin = Cm(3.5)
            d.sections[0].left_margin = Cm(2.5)
            para = d.add_paragraph()
            run = para.add_run("نص نموذجي للدراسة")
            run.font.name = "Times New Roman"
            run.font.size = Pt(16)
            run._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:cs"), "Traditional Arabic")
            d.save(p)

            res = esp.extract_profile(p)
            self.assertEqual(res["source_type"], "sample_docx")
            self.assertFalse(res["institutional_mandate"])
            self.assertEqual(res["extracted_settings"]["arabic_font"], "Traditional Arabic")
            self.assertEqual(res["extracted_settings"]["body_pt"], 16)
            self.assertAlmostEqual(res["extracted_settings"]["page_margins_cm"]["right"], 3.5, places=1)


if __name__ == "__main__":
    unittest.main()
