import importlib.util
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import rigor_to_docx as rtd  # noqa: E402


@unittest.skipUnless(importlib.util.find_spec("docx"), "Optional python-docx unavailable")
class RigorToDocxTests(unittest.TestCase):
    def test_phase3_fixture_generates_rtl_docx_and_checks_budget(self):
        spec = json.loads((ROOT / "examples" / "phase3-institute-paper-fixture.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            out_docx = Path(tmp) / "phase3_report.docx"
            res = rtd.convert_to_docx(spec, out_docx)
            self.assertEqual(res["status"], "PARTIAL")
            self.assertTrue(res["all_declared_sections_complete"])
            self.assertEqual(res["native_rendering"], "NOT_RUN")
            self.assertTrue(out_docx.is_file())
            self.assertTrue(res["budget_check"]["within_prose_budget"])
            self.assertFalse(res["budget_check"]["actual_rendered_pages_verified"])
            self.assertEqual(res["font_availability_notice"]["status"], "NOT_VERIFIED_ON_HOST")
            with zipfile.ZipFile(out_docx) as z:
                doc_xml = z.read("word/document.xml").decode("utf-8")
                self.assertIn("إزالة التكرار", doc_xml)
                self.assertIn("METADATA_ONLY", doc_xml)
                self.assertIn("bidi", doc_xml)

    def test_e10_e11_multiple_profiles_adobe_notice_and_english_ltr(self):
        spec = json.loads((ROOT / "examples" / "phase3-institute-paper-fixture.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            # E10: Traditional Arabic 16pt profile
            trad_docx = Path(tmp) / "trad.docx"
            r_trad = rtd.convert_to_docx(spec, trad_docx, profile_id="egyptian-thesis-traditional")
            self.assertEqual(r_trad["font_availability_notice"]["requested_arabic_font"], "Traditional Arabic")
            with zipfile.ZipFile(trad_docx) as z:
                xml = z.read("word/document.xml").decode("utf-8")
                self.assertIn("Traditional Arabic", xml)
                self.assertIn('w:szCs w:val="32"', xml)

            # E11: Adobe Arabic notice without bundling binary or claiming installation
            adobe_docx = Path(tmp) / "adobe.docx"
            r_adobe = rtd.convert_to_docx(spec, adobe_docx, profile_id="arabic-adobe-academic")
            self.assertEqual(r_adobe["font_availability_notice"]["requested_arabic_font"], "Adobe Arabic")
            self.assertFalse(r_adobe["font_availability_notice"]["system_checked"])

            # Custom overrides + English LTR APA typography
            en_spec = {
                "creation_approved": True,
                "content_approved": True,
                "genre": "research-paper",
                "language": "en",
                "profile_id": "english-academic-apa",
                "font_overrides": {"body_pt": 11},
                "title": "Synthetic English Test Paper",
                "source_ids": ["S1"],
                "sections": [
                    {"id": "s1", "heading": "1. Introduction", "level": 1, "body": "Synthetic LTR test text."}
                ],
                "references": ["[S1] Synthetic Reference (2026)."],
            }
            en_docx = Path(tmp) / "en_apa.docx"
            r_en = rtd.convert_to_docx(en_spec, en_docx)
            self.assertEqual(r_en["font_availability_notice"]["body_pt"], 11)
            with zipfile.ZipFile(en_docx) as z:
                en_xml = z.read("word/document.xml").decode("utf-8")
                self.assertIn("Times New Roman", en_xml)
                self.assertIn("References", en_xml)

    def test_refuses_unapproved_or_existing_overwrite(self):
        spec = json.loads((ROOT / "examples" / "phase3-institute-paper-fixture.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            out_docx = Path(tmp) / "existing.docx"
            out_docx.write_bytes(b"original")
            with self.assertRaises(ValueError):
                rtd.convert_to_docx(spec, out_docx)
            bad = dict(spec)
            bad["creation_approved"] = False
            with self.assertRaises(ValueError):
                rtd.convert_to_docx(bad, Path(tmp) / "new.docx")


if __name__ == "__main__":
    unittest.main()
