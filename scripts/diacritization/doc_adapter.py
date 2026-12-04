"""Document-format adapters for DIA preserving DOCX OOXML, TXT, MD, HTML, CSV/XLSX, PDF read-only."""
import csv
import html
import io
import zipfile
from pathlib import Path

import defusedxml.ElementTree as DET
import lxml.etree as LET

from scripts.docx_review import NS, parser, safe_members, tag
from .operations import run_dia_operation

W_T = tag("t")
W_P = tag("p")
W_R = tag("r")
W_HL = f"{{{NS['w']}}}hyperlink"
W_FLD = f"{{{NS['w']}}}fldSimple"
W_INSTR = f"{{{NS['w']}}}instrText"


def process_plain_text(text: str, brief: dict | None = None) -> dict:
    return run_dia_operation(text, brief)


def process_markdown(md_text: str, brief: dict | None = None) -> dict:
    return run_dia_operation(md_text, brief)


def process_html_text(html_text: str, brief: dict | None = None) -> dict:
    """Process text outside HTML tags without mutating markup, attributes, or code blocks."""
    # Protect every HTML tag/script/style/code block transparently
    import re
    tags = [m.group(0) for m in re.finditer(r"<(?:script|style|code|pre)[\s\S]*?</(?:script|style|code|pre)>|<[^>]+>", html_text, re.IGNORECASE)]
    cfg = dict(brief or {})
    cfg["protected_spans"] = list(cfg.get("protected_spans", []) or []) + tags
    return run_dia_operation(html_text, cfg)


def process_csv_file(in_path: str | Path, out_path: str | Path, target_columns: list[str], brief: dict | None = None) -> dict:
    """Diacritize only designated text columns in CSV while keeping coordinate/numeric columns untouched."""
    ip, op = Path(in_path), Path(out_path)
    rows = list(csv.DictReader(ip.read_text(encoding="utf-8").splitlines()))
    if not rows:
        op.write_text("", encoding="utf-8")
        return {"rows": 0, "columns_updated": []}
    fieldnames = list(rows[0].keys())
    for row in rows:
        for col in target_columns:
            if col in row and row[col]:
                row[col] = run_dia_operation(row[col], brief)["output_text"]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    op.write_text(buf.getvalue(), encoding="utf-8")
    return {"rows": len(rows), "columns_updated": target_columns}


def process_docx_copy(in_docx: str | Path, out_docx: str | Path, brief: dict | None = None) -> dict:
    """Apply DIA selectively across editable OOXML w:t runs in a new DOCX copy while preserving links, fields, equations, and styles."""
    ip, op = Path(in_docx), Path(out_docx)
    if ip.resolve() == op.resolve():
        raise ValueError("Refusing to overwrite original input DOCX; specify a distinct output path.")

    paragraphs_updated = 0
    runs_updated = 0
    skipped_protected_elems = 0

    with zipfile.ZipFile(ip, "r") as zin, zipfile.ZipFile(op, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        safe_members(zin)
        xml_parser = parser()
        for name in zin.namelist():
            raw = zin.read(name)
            if name in ("word/document.xml", "word/footnotes.xml", "word/endnotes.xml", "word/comments.xml"):
                # Safe parse validation first via defusedxml
                DET.fromstring(raw)
                tree = LET.fromstring(raw, xml_parser)
                for p in tree.iter(W_P):
                    for r in p.findall(f".//{W_R}"):
                        parent = r.getparent()
                        # Preserve hyperlinks, equations (m:), instrText fields, and field chars untouched
                        if parent is not None and (parent.tag == W_HL or parent.tag == W_FLD or "math" in str(parent.tag)):
                            skipped_protected_elems += 1
                            continue
                        if r.find(W_INSTR) is not None:
                            skipped_protected_elems += 1
                            continue
                        t_el = r.find(W_T)
                        if t_el is not None and t_el.text:
                            res = run_dia_operation(t_el.text, brief)
                            if res["output_text"] != t_el.text:
                                t_el.text = res["output_text"]
                                runs_updated += 1
                    paragraphs_updated += 1
                raw = LET.tostring(tree, xml_declaration=True, encoding="UTF-8")
            zout.writestr(name, raw)

    return {
        "input": str(ip),
        "output": str(op),
        "paragraphs_scanned": paragraphs_updated,
        "runs_updated": runs_updated,
        "protected_xml_elements_preserved": skipped_protected_elems,
    }


def process_xlsx_copy(in_xlsx: str | Path, out_xlsx: str | Path, brief: dict | None = None) -> dict:
    """Apply DIA to non-formula Arabic text cells in XLSX without altering formulas, numbers, or codes."""
    import re
    import openpyxl

    ip, op = Path(in_xlsx), Path(out_xlsx)
    if ip.resolve() == op.resolve():
        raise ValueError("Refusing to overwrite original input XLSX.")
    wb = openpyxl.load_workbook(ip)
    updated_cells = 0
    preserved_formulas = 0
    ar_re = re.compile(r"[\u0621-\u064a]")
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                val = cell.value
                if isinstance(val, str):
                    if val.startswith("="):
                        preserved_formulas += 1
                    elif ar_re.search(val):
                        res = run_dia_operation(val, brief)
                        if res["output_text"] != val:
                            cell.value = res["output_text"]
                            updated_cells += 1
    wb.save(op)
    return {"output": str(op), "updated_cells": updated_cells, "preserved_formulas": preserved_formulas}


def extract_pdf_for_dia(pdf_path: str | Path) -> dict:
    """Read-only PDF extraction with image/scanned-page OCR warning (never claims layout-exact PDF editing)."""
    import pymupdf

    doc = pymupdf.open(str(pdf_path))
    pages = []
    scanned_pages = []
    for idx, page in enumerate(doc, 1):
        txt = page.get_text("text").strip()
        pages.append({"page": idx, "char_count": len(txt), "text": txt})
        if not txt and page.get_images(full=True):
            scanned_pages.append(idx)
    warning = (
        f"Pages {scanned_pages} appear image-only / scanned; OCR is NOT installed or auto-run without consent."
        if scanned_pages
        else None
    )
    return {"page_count": len(pages), "pages": pages, "scanned_pages": scanned_pages, "warning": warning}
