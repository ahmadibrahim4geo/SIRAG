"""Document-format, Word COM, PDF/TXT/MD/HTML/CSV/XLSX, GIS map label, and long-context tests."""
import hashlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import docx
import lxml.etree as LET
import openpyxl
import pymupdf

from scripts.diacritization.doc_adapter import (
    extract_pdf_for_dia,
    process_csv_file,
    process_docx_copy,
    process_html_text,
    process_markdown,
    process_xlsx_copy,
)
from scripts.translation.doc_pipeline import audit_long_document_chunks, extract_docx_segments
from scripts.translation.cli import main as translation_cli

WORD_EXE = Path(r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE")
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _add_hyperlink(paragraph, url: str, text: str):
    part = paragraph.part
    r_id = part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    hl = LET.Element(f"{{{W_NS}}}hyperlink", {f"{{{part.element.nsmap['r']}}}id": r_id})
    run = LET.SubElement(hl, f"{{{W_NS}}}r")
    t = LET.SubElement(run, f"{{{W_NS}}}t")
    t.text = text
    paragraph._p.append(hl)


class TestTrDiaDocuments(unittest.TestCase):
    def test_docx_preserves_original_hyperlinks_fields_equations_and_tables(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            src = p / "src.docx"
            out = p / "out.docx"
            doc = docx.Document()
            p1 = doc.add_paragraph("يعد البعد المكاني مؤشرا رئيسيا في التحليل.")
            p_link = doc.add_paragraph("مرجع الرابط: ")
            _add_hyperlink(p_link, "https://example.org/sirag", "EPSG:32636")
            doc.add_paragraph("Equation span: $NDVI=(NIR-R)/(NIR+R)$ remains fixed.")
            tbl = doc.add_table(rows=2, cols=2)
            tbl.cell(0, 0).text = "المدينة"
            tbl.cell(0, 1).text = "الحرارة"
            tbl.cell(1, 0).text = "القاهرة"
            tbl.cell(1, 1).text = "31.2 °C"
            doc.save(src)
            before_sha = hashlib.sha256(src.read_bytes()).hexdigest()

            res = process_docx_copy(src, out, {"operation": "ADD", "mode": "D1", "protected_spans": ["EPSG:32636"]})
            self.assertEqual(hashlib.sha256(src.read_bytes()).hexdigest(), before_sha)
            self.assertGreaterEqual(res["runs_updated"], 1)

            out_doc = docx.Document(out)
            full_txt = "\n".join(par.text for par in out_doc.paragraphs)
            self.assertIn("يُعَدّ البُعْد", full_txt)
            self.assertIn("$NDVI=(NIR-R)/(NIR+R)$", full_txt)
            # Check hyperlink XML survived intact
            doc_xml = zipfile.ZipFile(out).read("word/document.xml").decode("utf-8")
            self.assertIn("hyperlink", doc_xml)
            self.assertIn("EPSG:32636", doc_xml)

            segs = extract_docx_segments(out)
            self.assertGreaterEqual(len(segs), 3)

    @unittest.skipIf(os.getenv("SIRAG_VALIDATION_DEFER_WORD_COM") == "1", "Desktop Word COM host test deferred for this run")
    @unittest.skipUnless(WORD_EXE.exists(), "Microsoft Word 16 not installed on this host")
    def test_microsoft_word_com_opens_and_exports_diacritized_docx(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            src = p / "src_com.docx"
            out = p / "dia_com.docx"
            pdf = p / "dia_com.pdf"
            doc = docx.Document()
            doc.add_paragraph("يعد البعد المكاني مؤشرا رئيسيا عند EPSG:32636.")
            doc.save(src)
            process_docx_copy(src, out, {"operation": "ADD", "mode": "D1", "protected_spans": ["EPSG:32636"]})

            ps_cmd = (
                "$w = New-Object -ComObject Word.Application; "
                "$w.Visible = $false; "
                "$w.DisplayAlerts = 0; "
                f"$d = $w.Documents.Open('{str(out)}', $false, $true); "
                f"$d.ExportAsFixedFormat('{str(pdf)}', 17); "
                "$d.Close($false); "
                "$w.Quit()"
            )
            proc = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True, timeout=45)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(pdf.exists())
            pdf_doc = pymupdf.open(str(pdf))
            self.assertGreaterEqual(len(pdf_doc), 1)
            extracted = pdf_doc[0].get_text("text")
            pdf_doc.close()
            self.assertIn("EPSG:32636", extracted)
            self.assertTrue("ي" in extracted)

    def test_pdf_text_extraction_and_scanned_warning(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            txt_pdf = p / "text.pdf"
            doc = pymupdf.open()
            pg = doc.new_page()
            pg.insert_text((50, 50), "Spatial resolution is 10 m at EPSG:32636.")
            doc.save(str(txt_pdf))
            doc.close()
            ext = extract_pdf_for_dia(txt_pdf)
            self.assertIsNone(ext["warning"])
            self.assertIn("EPSG:32636", ext["pages"][0]["text"])

            # Empty page simulating image-only scan with embedded pixmap
            scan_pdf = p / "scan.pdf"
            sdoc = pymupdf.open()
            spg = sdoc.new_page()
            pix = pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.IRect(0, 0, 16, 16), False)
            pix.clear_with(200)
            spg.insert_image(pymupdf.Rect(0, 0, 100, 100), pixmap=pix)
            sdoc.save(str(scan_pdf))
            sdoc.close()
            sext = extract_pdf_for_dia(scan_pdf)
            self.assertEqual(sext["scanned_pages"], [1])
            self.assertIn("OCR is NOT installed", sext["warning"])

    def test_markdown_html_csv_xlsx_and_map_labels(self):
        md = "```python\nx = 1\n```\nيعد البعد المكاني مؤشرا رئيسيا."
        md_res = process_markdown(md, {"operation": "ADD", "mode": "D1"})
        self.assertIn("```python\nx = 1\n```", md_res["output_text"])
        self.assertIn("يُعَدّ", md_res["output_text"])

        htm = "<p>يعد البعد المكاني مؤشرا.</p><code>y = 2</code>"
        h_res = process_html_text(htm, {"operation": "ADD", "mode": "D1"})
        self.assertIn("<code>y = 2</code>", h_res["output_text"])
        self.assertIn("يُعَدّ", h_res["output_text"])

        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            c_in, c_out = p / "map.csv", p / "map_dia.csv"
            c_in.write_text("crs,lat,label\nEPSG:32636,30.1,مصب النهر\n", encoding="utf-8")
            process_csv_file(c_in, c_out, ["label"], {"operation": "ADD", "mode": "D2"})
            csv_txt = c_out.read_text(encoding="utf-8")
            self.assertIn("EPSG:32636,30.1,", csv_txt)
            self.assertIn("مَصَبّ", csv_txt)

            x_in, x_out = p / "tbl.xlsx", p / "tbl_dia.xlsx"
            wb = openpyxl.Workbook()
            ws = wb.active
            ws["A1"] = "يعد البعد المكاني مؤشرا."
            ws["B1"] = "=SUM(C1:C5)"
            ws["C1"] = 12.5
            wb.save(x_in)
            xres = process_xlsx_copy(x_in, x_out, {"operation": "ADD", "mode": "D1"})
            self.assertEqual(xres["preserved_formulas"], 1)
            wb2 = openpyxl.load_workbook(x_out, data_only=False)
            self.assertEqual(wb2.active["B1"].value, "=SUM(C1:C5)")
            self.assertIn("يُعَدّ", wb2.active["A1"].value)

    def test_long_context_checkpoint_and_resume(self):
        with tempfile.TemporaryDirectory() as td:
            ck = Path(td) / "tr_ck.json"
            src = [{"segment_id": f"s-{i}", "text": f"Cairo value is {10 + i}.5 mm."} for i in range(12)]
            tgt = [{"segment_id": f"s-{i}", "text": f"قيمة القاهرة {10 + i}.5 mm."} for i in range(12)]
            r1 = audit_long_document_chunks(src[:5], tgt[:5], "en-ar", checkpoint_path=ck, resume=False)
            self.assertEqual(r1["segments_audited"], 5)
            r2 = audit_long_document_chunks(src, tgt, "en-ar", checkpoint_path=ck, resume=True)
            self.assertEqual(r2["segments_audited"], 12)
            self.assertEqual(r2["segments_reused"], 5)
            self.assertEqual(r2["critical_segments"], 0)

    def test_long_context_pairs_ids_and_invalidates_changed_inputs(self):
        with tempfile.TemporaryDirectory() as td:
            ck = Path(td) / "audit.json"
            source = [{"segment_id": "one", "text": "The value is 10 mm."},
                      {"segment_id": "two", "text": "The value is 20 mm."},
                      {"segment_id": "missing", "text": "Additional paragraph."}]
            target = [{"segment_id": "two", "text": "القيمة 20 mm."},
                      {"segment_id": "one", "text": "القيمة 10 mm."},
                      {"segment_id": "unpaired", "text": "فقرة إضافية."}]

            initial = audit_long_document_chunks(source, target, checkpoint_path=ck)
            self.assertEqual(initial["status"], "PARTIAL")
            self.assertEqual(initial["source_only_ids"], ["missing"])
            self.assertEqual(initial["target_only_ids"], ["unpaired"])
            self.assertEqual(initial["critical_segments"], 0)
            self.assertEqual([result["segment_id"] for result in initial["results"]], ["one", "two"])

            target[0]["text"] = "القيمة 90 mm."
            changed = audit_long_document_chunks(source, target, checkpoint_path=ck, resume=True)
            self.assertEqual(changed["status"], "FAIL")
            self.assertEqual(changed["segments_reused"], 1)
            self.assertEqual(changed["critical_segments"], 1)
            changed_direction = audit_long_document_chunks(source, target, "fr-ar", ck, resume=True)
            self.assertEqual(changed_direction["segments_reused"], 0)
            with self.assertRaisesRegex(ValueError, "unique"):
                audit_long_document_chunks(source, target + target[:1])

    def test_document_command_covers_body_tables_headers_footers_and_preserves_inputs(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source, target = root / "source.docx", root / "target.docx"
            for path, label in ((source, "Value"), (target, "القيمة")):
                document = docx.Document()
                document.add_paragraph(f"{label}\t12 mm")
                document.add_table(rows=1, cols=1).cell(0, 0).text = f"{label} 17 mm"
                document.sections[0].header.paragraphs[0].text = label
                document.sections[0].footer.paragraphs[0].text = label
                document.save(path)
            before = tuple(path.read_bytes() for path in (source, target))
            command = ["document", "--source", str(source), "--target", str(target)]
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                self.assertEqual(translation_cli(command), 0)
            result = json.loads(stdout.getvalue())
            self.assertEqual(result["segments_audited"], 4)
            self.assertEqual({result["segment_id"].split("#")[0] for result in result["results"]},
                             {"word/document.xml", "word/header1.xml", "word/footer1.xml"})
            self.assertIn("\t12 mm", extract_docx_segments(source)[0]["text"])
            stderr = io.StringIO()
            with redirect_stderr(stderr), self.assertRaises(SystemExit) as rejected:
                translation_cli(command + ["--checkpoint", str(source)])
            self.assertEqual(rejected.exception.code, 2)
            self.assertIn("separate from both input documents", stderr.getvalue())
            self.assertEqual(tuple(path.read_bytes() for path in (source, target)), before)


if __name__ == "__main__":
    unittest.main()
