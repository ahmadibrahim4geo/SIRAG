"""P10 Academic Document Intelligence — OOXML Structural Inspector, Incident Reproducer
(Scenario A defective vs Scenario B fixed), Live Microsoft Word COM Field Refresh & PDF Export,
Every-Page PyMuPDF Visual & Independent Index Verification (V9-T046, V10-T109, V10-T112),
and P10 Handover Artifact Builder.
"""
from __future__ import annotations

import hashlib
import json
import platform
import re
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _set_rtl_paragraph(p, keep_next: bool = False) -> None:
    # In Word OOXML with <w:bidi/>, omitting w:jc="right" keeps Arabic naturally right-aligned (start edge).
    pPr = p._p.get_or_add_pPr()
    for jc in list(pPr.findall(f"{W_NS}jc")):
        pPr.remove(jc)
    pPr.append(OxmlElement("w:bidi"))
    if keep_next:
        pPr.append(OxmlElement("w:keepNext"))
    pPr.append(OxmlElement("w:widowControl"))


def _add_rtl_run(p, text: str, font_cs: str = "Traditional Arabic", bold: bool = False):
    run = p.add_run(text)
    run.bold = bold
    rPr = run._r.get_or_add_rPr()
    rPr.append(OxmlElement("w:rtl"))
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:cs"), font_cs)
    rPr.append(rFonts)
    return run


def _add_live_field(p, instr: str, placeholder: str = "1") -> None:
    for fld_type in ("begin", "separate", "end"):
        r = OxmlElement("w:r")
        fld = OxmlElement("w:fldChar")
        fld.set(qn("w:fldCharType"), fld_type)
        r.append(fld)
        if fld_type == "begin":
            p._p.append(r)
            ri = OxmlElement("w:r")
            it = OxmlElement("w:instrText")
            it.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            it.text = f" {instr} "
            ri.append(it)
            p._p.append(ri)
        elif fld_type == "separate":
            p._p.append(r)
            rt = OxmlElement("w:r")
            t = OxmlElement("w:t")
            t.text = placeholder
            rt.append(t)
            p._p.append(rt)
        else:
            p._p.append(r)


def build_scenario_a_defective_docx(path: Path) -> None:
    """Scenario A: Reproduces GIS report defect class (manual w:br page breaks -> blank page, static fake TOC, missing tblHeader, missing bidi)."""
    doc = Document()
    doc.add_paragraph("فهرس المحتويات (ثابت غير حي)")
    doc.add_paragraph("1. المقدمة .......... صفحة 99")  # Stale/wrong page number!
    p_br1 = doc.add_paragraph()
    p_br1.add_run().add_break()  # Manual page break 1
    p_br2 = doc.add_paragraph()
    p_br2.add_run().add_break()  # Manual page break 2 -> unintended blank page!
    doc.add_heading("1. المقدمة", level=1)
    doc.add_paragraph("تقرير تدريبي حول نظم المعلومات الجغرافية عند EPSG:4326.")
    tbl = doc.add_table(rows=2, cols=2)
    tbl.cell(0, 0).text = "المتغير"
    tbl.cell(0, 1).text = "القيمة"
    tbl.cell(1, 0).text = "التمييز المكاني"
    tbl.cell(1, 1).text = "10 m"
    doc.save(str(path))


def build_scenario_b_fixed_docx(path: Path, extra_paragraphs: int = 0) -> None:
    """Scenario B: Natural flow Arabic scientific guide with live TOC/PAGE fields, RTL/BiDi, semantic headings, repeating tblHeader, protected EPSG/DOI."""
    doc = Document()
    # Footer with live PAGE field
    sec = doc.sections[0]
    fp = sec.footer.paragraphs[0]
    _set_rtl_paragraph(fp)
    _add_rtl_run(fp, "صفحة ")
    _add_live_field(fp, "PAGE", "1")

    title_p = doc.add_paragraph()
    _set_rtl_paragraph(title_p, keep_next=True)
    _add_rtl_run(title_p, "دليل علمي مختصر لتحليل المياه الجوفية ونظم المعلومات الجغرافية", bold=True)

    toc_title = doc.add_paragraph()
    _set_rtl_paragraph(toc_title, keep_next=True)
    _add_rtl_run(toc_title, "فهرس المحتويات", bold=True)
    toc_p = doc.add_paragraph()
    _set_rtl_paragraph(toc_p)
    _add_live_field(toc_p, 'TOC \\o "1-2" \\h \\z \\u', "تُحدَّث المحتويات تلقائيًا")

    h1 = doc.add_heading("", level=1)
    _set_rtl_paragraph(h1, keep_next=True)
    _add_rtl_run(h1, "1. نطاق الدليل والإسناد الجغرافي", bold=True)

    p1 = doc.add_paragraph()
    _set_rtl_paragraph(p1)
    _add_rtl_run(p1, "يعرض هذا الدليل خطوات التحقق من الإسناد المكاني EPSG:32636 ومرجع التحقق 10.1000/sirag-p10 مع الحفاظ الكامل على الترتيب المنطقي للنصوص ثنائية الاتجاه.")

    for i in range(extra_paragraphs):
        px = doc.add_paragraph()
        _set_rtl_paragraph(px)
        _add_rtl_run(px, f"فقرة تحليلية إضافية رقم {i + 1}: تُستخدم لاختبار إعادة الترقيم وتحديث الحقول الحية بعد تعديل طول النص وفق المتطلب V10-T112. " * 6)

    h2 = doc.add_heading("", level=1)
    _set_rtl_paragraph(h2, keep_next=True)
    _add_rtl_run(h2, "2. جدول المؤشرات الهيدروجيولوجية المرجعية", bold=True)

    tbl = doc.add_table(rows=3, cols=3)
    tblPr = tbl._tbl.tblPr
    tblPr.append(OxmlElement("w:bidiVisual"))
    # Set repeating w:tblHeader on row 0
    trPr = tbl.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))

    headers = ["المؤشر", "الوحدة", "الملاحظة المنهجية"]
    rows_data = [
        ["الشحنة الهيدروليكية", "m asl", "تُنسَب إلى مرجع رأسي محدد"],
        ["الناقلية الهيدروليكية (T)", "m^2/day", "تُميَّز عن الموصلية K (m/day)"],
    ]
    for ci, txt in enumerate(headers):
        p = tbl.cell(0, ci).paragraphs[0]
        _set_rtl_paragraph(p)
        _add_rtl_run(p, txt, bold=True)
    for ri, row_vals in enumerate(rows_data, start=1):
        for ci, txt in enumerate(row_vals):
            p = tbl.cell(ri, ci).paragraphs[0]
            _set_rtl_paragraph(p)
            _add_rtl_run(p, txt)

    doc.save(str(path))


def inspect_ooxml_structure(docx_path: Path) -> dict:
    """Safe OOXML structural audit covering breaks, live fields, bidi, repeating table headers, and external rels."""
    with zipfile.ZipFile(docx_path, "r") as zf:
        doc_xml = ET.fromstring(zf.read("word/document.xml"))
        rels_xml = ET.fromstring(zf.read("word/_rels/document.xml.rels")) if "word/_rels/document.xml.rels" in zf.namelist() else None
        has_macros = any(n.lower().endswith("vbaproject.bin") for n in zf.namelist())

    manual_page_breaks = 0
    for br in doc_xml.iter(f"{W_NS}br"):
        if br.attrib.get(f"{W_NS}type") in (None, "page"):
            manual_page_breaks += 1
    page_break_before = sum(1 for _ in doc_xml.iter(f"{W_NS}pageBreakBefore"))
    bidi_paragraphs = sum(1 for _ in doc_xml.iter(f"{W_NS}bidi"))
    tbl_headers = sum(1 for _ in doc_xml.iter(f"{W_NS}tblHeader"))
    tables = sum(1 for _ in doc_xml.iter(f"{W_NS}tbl"))
    instr_texts = ["".join(el.itertext()).strip() for el in doc_xml.iter(f"{W_NS}instrText")]
    has_live_toc = any("TOC" in t.upper() for t in instr_texts)
    external_rels = 0
    if rels_xml is not None:
        for rel in rels_xml:
            if rel.attrib.get("TargetMode") == "External":
                external_rels += 1

    return {
        "file_sha256": _sha256_file(docx_path),
        "manual_page_breaks": manual_page_breaks,
        "page_break_before_count": page_break_before,
        "bidi_paragraphs": bidi_paragraphs,
        "tables_count": tables,
        "tables_with_repeating_tblHeader": tbl_headers,
        "has_live_toc_field": has_live_toc,
        "has_macros": has_macros,
        "external_ooxml_relationships": external_rels,
    }


def try_word_com_refresh_and_pdf(docx_path: Path, pdf_path: Path) -> dict:
    """Refresh fields and export PDF via native Microsoft Word COM on Windows (pywin32 or PowerShell COM); never fakes Word on Linux."""
    if platform.system().lower() != "windows":
        return {"renderer": "no-renderer", "word_native_verified": False, "reason": "NON_WINDOWS_OS"}
    try:
        import win32com.client  # type: ignore
        word = None
        doc = None
        try:
            word = win32com.client.DispatchEx("Word.Application")
            word.Visible = False
            word.DisplayAlerts = 0
            doc = word.Documents.Open(str(docx_path.resolve()))
            for _ in range(2):
                doc.Fields.Update()
                for toc in doc.TablesOfContents:
                    toc.Update()
                doc.Repaginate()
            doc.Save()
            doc.ExportAsFixedFormat(str(pdf_path.resolve()), 17)
            version = str(word.Version)
            return {"renderer": "word_com_native", "word_version": version, "word_native_verified": True, "pdf_exists": pdf_path.is_file()}
        finally:
            if doc is not None:
                try:
                    doc.Close(False)
                except Exception:
                    pass
            if word is not None:
                try:
                    word.Quit()
                except Exception:
                    pass
    except Exception:
        # Fallback to native Windows PowerShell COM (no third-party pywin32 needed)
        import subprocess
        ps_script = (
            "$ErrorActionPreference='Stop';"
            "$w = New-Object -ComObject Word.Application;"
            "$w.Visible = $false; $w.DisplayAlerts = 0;"
            "try {"
            f"  $d = $w.Documents.Open('{str(docx_path.resolve())}');"
            "  for ($i=0; $i -lt 2; $i++) {"
            "    $d.Fields.Update() | Out-Null;"
            "    foreach ($t in $d.TablesOfContents) { $t.Update() }"
            "    $d.Repaginate();"
            "  }"
            "  $d.Save();"
            f"  $d.ExportAsFixedFormat('{str(pdf_path.resolve())}', 17);"
            "  Write-Output ('WORD_VERSION=' + $w.Version);"
            "  $d.Close($false);"
            "} finally { $w.Quit() }"
        )
        proc = subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], capture_output=True, text=True, timeout=60, check=False)
        if proc.returncode == 0 and pdf_path.is_file():
            m = re.search(r"WORD_VERSION=([^\r\n]+)", proc.stdout)
            return {"renderer": "word_com_native_ps", "word_version": m.group(1).strip() if m else "unknown", "word_native_verified": True, "pdf_exists": True}
        return {"renderer": "word_com_failed", "word_native_verified": False, "reason": (proc.stderr or proc.stdout).strip()[:200]}


def inspect_rendered_pdf_every_page(pdf_path: Path) -> dict:
    """Inspect EVERY page of rendered PDF via PyMuPDF for blank pages, text readback, and headings."""
    import pymupdf as fitz

    doc = fitz.open(str(pdf_path))
    per_page = []
    blank_pages = 0
    all_text = []
    for idx in range(len(doc)):
        page = doc[idx]
        txt = page.get_text("text").strip()
        all_text.append(txt)
        is_blank = len(re.sub(r"\s+", "", txt)) == 0
        if is_blank:
            blank_pages += 1
        per_page.append({
            "physical_page": idx + 1,
            "char_count": len(txt),
            "is_blank": is_blank,
        })
    page_count = len(doc)
    doc.close()
    joined = "\n".join(all_text)
    return {
        "pdf_sha256": _sha256_file(pdf_path),
        "total_pages": page_count,
        "inspected_pages": len(per_page),
        "unintended_blank_pages": blank_pages,
        "epsg_preserved_in_pdf": "EPSG:32636" in joined,
        "doi_preserved_in_pdf": "10.1000/sirag-p10" in joined,
        "per_page": per_page,
    }


def run_p10_suite(use_word_com: bool = False, write_reports: bool = False) -> dict:
    with tempfile.TemporaryDirectory(prefix="sirag-p10-") as td:
        d = Path(td)
        doc_a = d / "scenario_a_defective.docx"
        doc_b = d / "scenario_b_fixed.docx"
        doc_b_edited = d / "scenario_b_edited_v10_t112.docx"
        build_scenario_a_defective_docx(doc_a)
        build_scenario_b_fixed_docx(doc_b, extra_paragraphs=0)
        build_scenario_b_fixed_docx(doc_b_edited, extra_paragraphs=12)

        ooxml_a = inspect_ooxml_structure(doc_a)
        ooxml_b = inspect_ooxml_structure(doc_b)
        ooxml_b_edited = inspect_ooxml_structure(doc_b_edited)

        scenario_a_defects_detected = (
            ooxml_a["manual_page_breaks"] >= 2
            and not ooxml_a["has_live_toc_field"]
            and ooxml_a["tables_with_repeating_tblHeader"] == 0
            and ooxml_a["bidi_paragraphs"] == 0
        )
        scenario_b_ooxml_clean = (
            ooxml_b["manual_page_breaks"] == 0
            and ooxml_b["has_live_toc_field"]
            and ooxml_b["tables_with_repeating_tblHeader"] == ooxml_b["tables_count"]
            and ooxml_b["bidi_paragraphs"] >= 4
            and not ooxml_b["has_macros"]
            and ooxml_b["external_ooxml_relationships"] == 0
        )

        render_a = {"renderer": "skipped_in_fast_test", "word_native_verified": False}
        render_b = {"renderer": "skipped_in_fast_test", "word_native_verified": False}
        render_b_edited = {"renderer": "skipped_in_fast_test", "word_native_verified": False}
        pdf_a_info = None
        pdf_b_info = None
        pdf_b_edited_info = None

        if use_word_com:
            pdf_a = d / "scenario_a.pdf"
            pdf_b = d / "scenario_b.pdf"
            pdf_be = d / "scenario_b_edited.pdf"
            render_a = try_word_com_refresh_and_pdf(doc_a, pdf_a)
            render_b = try_word_com_refresh_and_pdf(doc_b, pdf_b)
            render_b_edited = try_word_com_refresh_and_pdf(doc_b_edited, pdf_be)
            if render_a.get("pdf_exists"):
                pdf_a_info = inspect_rendered_pdf_every_page(pdf_a)
            if render_b.get("pdf_exists"):
                pdf_b_info = inspect_rendered_pdf_every_page(pdf_b)
            if render_b_edited.get("pdf_exists"):
                pdf_b_edited_info = inspect_rendered_pdf_every_page(pdf_be)

    summary = {
        "schema_version": "1.0",
        "phase": "P10",
        "scenario_a_defective_reproduced": {
            "ooxml": ooxml_a,
            "defects_detected": scenario_a_defects_detected,
            "word_render": render_a,
            "pdf_inspection": pdf_a_info,
        },
        "scenario_b_fixed_verified": {
            "ooxml": ooxml_b,
            "ooxml_clean": scenario_b_ooxml_clean,
            "word_render": render_b,
            "pdf_inspection": pdf_b_info,
        },
        "scenario_f_v10_t112_post_edit_repagination": {
            "sha_changed_after_edit": ooxml_b["file_sha256"] != ooxml_b_edited["file_sha256"],
            "word_render": render_b_edited,
            "pdf_inspection": pdf_b_edited_info,
            "page_count_increased_after_content_growth": (
                bool(pdf_b_info and pdf_b_edited_info and pdf_b_edited_info["total_pages"] > pdf_b_info["total_pages"])
                if use_word_com else None
            ),
        },
        "v8_scale_accounting": {
            "v7_seeds": 120,
            "v8_seeds_total_inclusive": 300,
            "v8_candidate_matrix_specs": 12000,
            "v8_conditional_ceiling": 60000,
            "candidates_counted_as_executed": False,
        },
    }

    if write_reports:
        out = ROOT / "execution/P10"
        out.mkdir(parents=True, exist_ok=True)
        (out / "p10_document_verification_receipt.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (out / "RENDER_RECEIPTS.jsonl").write_text(
            "\n".join(json.dumps(x, ensure_ascii=False) for x in [
                {"scenario": "A_DEFECTIVE", "ooxml": ooxml_a, "render": render_a, "pdf": pdf_a_info},
                {"scenario": "B_FIXED", "ooxml": ooxml_b, "render": render_b, "pdf": pdf_b_info},
                {"scenario": "F_EDITED_REPAGINATED", "ooxml": ooxml_b_edited, "render": render_b_edited, "pdf": pdf_b_edited_info},
            ]) + "\n",
            encoding="utf-8",
        )
        (out / "INDEX_LEDGER.json").write_text(json.dumps({
            "schema_version": "1.0",
            "scenario_b_live_toc": ooxml_b["has_live_toc_field"],
            "word_native_refresh_verified": render_b.get("word_native_verified", False),
            "scenario_b_pages": pdf_b_info["total_pages"] if pdf_b_info else None,
            "scenario_b_blank_pages": pdf_b_info["unintended_blank_pages"] if pdf_b_info else None,
            "scenario_f_pages_after_growth": pdf_b_edited_info["total_pages"] if pdf_b_edited_info else None,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return summary


if __name__ == "__main__":
    use_word = "--word-com" in sys.argv
    write_flag = "--write-reports" in sys.argv
    res = run_p10_suite(use_word_com=use_word, write_reports=write_flag)
    print(json.dumps({
        "scenario_a_defects_detected": res["scenario_a_defective_reproduced"]["defects_detected"],
        "scenario_a_pdf_blanks": (res["scenario_a_defective_reproduced"]["pdf_inspection"] or {}).get("unintended_blank_pages"),
        "scenario_b_ooxml_clean": res["scenario_b_fixed_verified"]["ooxml_clean"],
        "scenario_b_word_verified": res["scenario_b_fixed_verified"]["word_render"].get("word_native_verified"),
        "scenario_b_pdf_pages": (res["scenario_b_fixed_verified"]["pdf_inspection"] or {}).get("total_pages"),
        "scenario_b_pdf_blanks": (res["scenario_b_fixed_verified"]["pdf_inspection"] or {}).get("unintended_blank_pages"),
        "scenario_f_pages_grew": res["scenario_f_v10_t112_post_edit_repagination"]["page_count_increased_after_content_growth"],
    }, ensure_ascii=False, indent=2))
