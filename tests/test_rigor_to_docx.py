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
            with zipfile.ZipFile(out_docx) as z:
                doc_xml = z.read("word/document.xml").decode("utf-8")
                self.assertIn("إقليم", doc_xml) if "إقليم" in json.dumps(spec, ensure_ascii=False) else None
                self.assertIn("إزالة التكرار", doc_xml)
                self.assertIn("METADATA_ONLY", doc_xml)
                self.assertIn("bidi", doc_xml)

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
