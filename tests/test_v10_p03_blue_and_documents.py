"""P03-R03, P03-R06, V5-R03, AW-R03, E02, E03, E18, AW-T005 tests:
Blue (#DDEBFF) citation annotation, PDF text-layer/scanned detection, OOXML/PDF/MD readback,
#C00000 red separation, Track Changes preservation, and opt-in V10 CLI policy.
"""
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from docx import Document
from docx.shared import RGBColor
try:
    import pymupdf as fitz
except ImportError:
    import fitz

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)

from scripts.blue_citation_annotator import (
    BLUE_FILL_HEX,
    annotate_docx_blue,
    annotate_markdown_blue,
    annotate_pdf_blue,
    inspect_pdf_text_layer,
    sha256_file,
    verify_blue_annotations,
)
from word_revisions import track


class V10P03BlueAndDocumentTests(unittest.TestCase):
    def test_e03_aw_t005_docx_blue_shading_comment_readback_and_red_separation(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            src = root / "manuscript.docx"
            tgt = root / "manuscript_blue.docx"

            doc = Document()
            p1 = doc.add_paragraph()
            r_red = p1.add_run("خطأ إملائي ")
            r_red.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)
            p1.add_run("عند EPSG:4326 بنسبة 45.2% (انظر: كتاب مصور قديم، ص 88).")
            doc.save(src)
            orig_sha = sha256_file(src)

            items = [{
                "citation_id": "CIT-E03",
                "anchor_text": "(انظر: كتاب مصور قديم، ص 88)",
                "reason": "ملف PDF مصور دون طبقة نصية ولا يتوفر محرك OCR معتمد",
                "available_source": "ملف محلي مصور ص 88",
                "locator": "p.88",
            }]

            # Negative: write_approved=False MUST refuse
            with self.assertRaisesRegex(ValueError, "write_approved"):
                annotate_docx_blue(src, tgt, items, write_approved=False)
            self.assertFalse(tgt.exists())

            # Positive: write_approved=True writes new copy with #DDEBFF + anchored comment
            res = annotate_docx_blue(src, tgt, items, write_approved=True)
            self.assertEqual(res["status"], "BLUE_ANNOTATED_NEW_COPY")
            self.assertEqual(res["source_sha256"], orig_sha)
            self.assertEqual(sha256_file(src), orig_sha)

            # Independent OOXML readback check
            rb = verify_blue_annotations(tgt, src, items)
            self.assertEqual(rb["status"], "READBACK_VERIFIED")
            self.assertEqual(rb["base_text_identical"], True)
            self.assertGreaterEqual(rb["blue_shading_nodes"], 1)

            # Confirm red #C00000 linguistic review color remained untouched in OOXML
            with zipfile.ZipFile(tgt, "r") as z:
                doc_xml = z.read("word/document.xml").decode("utf-8")
                self.assertIn('w:val="C00000"', doc_xml)
                self.assertIn(f'w:fill="{BLUE_FILL_HEX}"', doc_xml)

            # Negative: overwrite existing target MUST refuse
            with self.assertRaisesRegex(ValueError, "already exists"):
                annotate_docx_blue(src, tgt, items, write_approved=True)

    def test_e02_e03_pdf_text_layer_detection_and_blue_annotation_readback(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            src_pdf = root / "mixed_source.pdf"
            tgt_pdf = root / "mixed_source_blue.pdf"

            pdf = fitz.open()
            p1 = pdf.new_page()
            p1.insert_text((72, 72), "Page 1 digital text: Recharge = 42 mm/yr (EPSG:4326).")
            pdf.new_page()  # Page 2: empty/scanned page without digital text layer
            pdf.save(src_pdf)
            pdf.close()
            orig_sha = sha256_file(src_pdf)

            insp = inspect_pdf_text_layer(src_pdf)
            self.assertEqual(insp["physical_pages"], 2)
            self.assertEqual(insp["text_layer_pages"], 1)
            self.assertEqual(insp["scanned_or_empty_pages"], [2])
            self.assertEqual(insp["requires_manual_blue_marking"], True)
            self.assertEqual(insp["pages"][0]["extraction_method"], "NATIVE_TEXT")
            self.assertEqual(insp["pages"][1]["extraction_method"], "NONE")

            items = [
                {
                    "citation_id": "CIT-PDF-1",
                    "physical_page": 1,
                    "anchor_text": "Recharge = 42 mm/yr",
                    "reason": "تعارض طبعة المصدر",
                    "available_source": "p.1",
                },
                {
                    "citation_id": "CIT-PDF-2",
                    "physical_page": 2,
                    "reason": "صفحة مصورة دون طبقة نصية",
                    "available_source": "p.2 (image-only)",
                },
            ]
            ann = annotate_pdf_blue(src_pdf, tgt_pdf, items, write_approved=True)
            self.assertEqual(ann["applied_count"], 2)
            self.assertEqual(sha256_file(src_pdf), orig_sha)

            rb = verify_blue_annotations(tgt_pdf, src_pdf, items)
            self.assertEqual(rb["status"], "READBACK_VERIFIED")
            self.assertEqual(rb["verified_citation_ids"], ["CIT-PDF-1", "CIT-PDF-2"])

    def test_markdown_blue_marker_and_integrity_report_and_cli_v10_contract(self):
        md = "ذكرت الدراسة (المصدر أ، ص 14) أن الأمطار بلغت 120 مم."
        items = [{"citation_id": "CIT-MD-1", "anchor_text": "(المصدر أ، ص 14)", "reason": "الطبعة غير مطابقة", "available_source": "ص 14"}]
        out = annotate_markdown_blue(md, items)
        self.assertIn("[MANUAL_CHECK:CIT-MD-1] 🔵", out["output_text"])
        self.assertIn("120 مم", out["output_text"])
        self.assertIn("CIT-MD-1", out["integrity_report_md"])

        # CLI --v10-contract negative test (write denied)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            src = root / "s.docx"
            tgt = root / "t.docx"
            it_file = root / "items.json"
            c_file = root / "c.json"
            doc = Document()
            doc.add_paragraph("نص اختباري (مرجع 1).")
            doc.save(src)
            it_file.write_text(json.dumps([{"citation_id": "C1", "anchor_text": "(مرجع 1)", "reason": "مصور"}]), encoding="utf-8")
            c_file.write_text(json.dumps({
                "allowed_actions": ["read", "run"],
                "forbidden_actions": ["write"],
                "action_approvals": ["run"],
                "permissions_v10": {"read_authorized_local": True, "run": True, "write_local": False},
                "input_paths": [str(src), str(it_file)],
                "output_paths_v10": [str(tgt)],
            }), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-B", str(ROOT / "scripts/blue_citation_annotator.py"), "annotate-docx", str(src), str(tgt), str(it_file), "--write-approved", "--v10-contract", str(c_file)],
                capture_output=True, text=True, encoding="utf-8", check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertFalse(tgt.exists())

    def test_e18_single_paragraph_track_changes_preserves_original_sha(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            src = root / "orig.docx"
            tgt = root / "tracked.docx"
            doc = Document()
            doc.add_paragraph("هذا نص اختبارى 2026.")
            doc.save(src)
            before = sha256_file(src)
            res = track(str(src), str(tgt), [{
                "index": 0, "category": "spelling",
                "original": "هذا نص اختبارى 2026.",
                "replacement": "هذا نص اختباري 2026.",
                "explanation": "الياء المنقوطة",
            }], "spelling")
            self.assertEqual(sha256_file(src), before)
            self.assertTrue(tgt.exists())
            with zipfile.ZipFile(tgt, "r") as z:
                xml_txt = z.read("word/document.xml").decode("utf-8")
                self.assertIn("w:del", xml_txt)
                self.assertIn("w:ins", xml_txt)
            self.assertIn("output_sha256", res)


if __name__ == "__main__":
    unittest.main()
