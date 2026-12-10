"""SIRAG P13 WP-21 — Automated font/layout audit + rendered page PNGs for ar-EG and en-US."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import tempfile
from pathlib import Path
import pymupdf as fitz
from docx import Document
from docx.oxml import OxmlElement

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from v10_p10_academic_doc_runner import _add_live_field, _add_rtl_run, try_word_com_refresh_and_pdf  # type: ignore


def _set_true_rtl_paragraph(p) -> None:
    """In Word OOXML with <w:bidi/>, omitting w:jc=right (or setting w:jc=start) aligns Arabic cleanly to the right margin."""
    pPr = p._p.get_or_add_pPr()
    for jc in list(pPr.findall("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}jc")):
        pPr.remove(jc)
    pPr.append(OxmlElement("w:bidi"))
    pPr.append(OxmlElement("w:widowControl"))


def _set_rtl_table(tbl) -> None:
    tblPr = tbl._tbl.tblPr
    tblPr.append(OxmlElement("w:bidiVisual"))
    for row in tbl.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                _set_true_rtl_paragraph(p)
                for r in p.runs:
                    r._r.get_or_add_rPr().append(OxmlElement("w:rtl"))


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _build_doc(path: Path, locale: str) -> list[str]:
    is_ar = locale.startswith("ar")
    doc = Document()
    expected = []
    title = "تقرير علمي تجريبي: تحليل المياه الجوفية في الصحراء الشرقية" if is_ar else "Academic Sample Report: Groundwater Assessment in the Eastern Desert"
    expected.append("المياه الجوفية" if is_ar else "Groundwater Assessment")
    h0 = doc.add_heading("", level=0)
    if is_ar:
        _set_true_rtl_paragraph(h0)
        _add_rtl_run(h0, title, bold=True)
    else:
        h0.add_run(title)
    p_meta = doc.add_paragraph()
    meta_txt = "إعداد: نظام سِرَاج | 2026 | مرجع الإحداثيات: EPSG:32636" if is_ar else "Prepared by: SIRAG | 2026 | CRS: EPSG:32636"
    if is_ar:
        _set_true_rtl_paragraph(p_meta)
        _add_rtl_run(p_meta, meta_txt)
    else:
        p_meta.add_run(meta_txt)
    doc.add_page_break()

    h_toc = doc.add_heading("", level=1)
    toc_title = "فهرس المحتويات" if is_ar else "Table of Contents"
    if is_ar:
        _set_true_rtl_paragraph(h_toc)
        _add_rtl_run(h_toc, toc_title, bold=True)
    else:
        h_toc.add_run(toc_title)
    p_toc = doc.add_paragraph()
    if is_ar:
        _set_true_rtl_paragraph(p_toc)
    _add_live_field(p_toc, 'TOC \\o "1-2" \\h \\z \\u', "1")
    doc.add_page_break()

    for idx in (1, 2):
        sec_t = f"المبحث {idx}: المنهجية والنتائج الهيدروجيولوجية" if is_ar else f"Section {idx}: Hydrogeological Methodology and Results"
        h = doc.add_heading("", level=1)
        if is_ar:
            _set_true_rtl_paragraph(h)
            _add_rtl_run(h, sec_t, bold=True)
        else:
            h.add_run(sec_t)
        body = (
            f"بلغت قيمة الناقلية الهيدروليكية في القطاع {idx} نحو 152.7 م2/يوم وفق طريقة كوبر-جاكوب (USGS WSP 1536-E)، "
            f"مع المحافظة على دقة الوحدات والإحداثيات الجغرافية."
            if is_ar
            else f"Transmissivity in Sector {idx} reached 152.7 m2/day using the Cooper-Jacob method (USGS WSP 1536-E), preserving units and CRS."
        )
        bp = doc.add_paragraph()
        if is_ar:
            _set_true_rtl_paragraph(bp)
            _add_rtl_run(bp, body)
        else:
            bp.add_run(body)
    expected.append("152.7")

    tbl = doc.add_table(rows=3, cols=3)
    headers = ["البئر", "المنسوب (م)", "الملوحة (ملغم/ل)"] if is_ar else ["Well", "Depth (m)", "TDS (mg/L)"]
    for c, val in enumerate(headers):
        tbl.cell(0, c).text = val
    for r_i, row_vals in enumerate([("W-01", "14.2", "420"), ("W-02", "18.6", "510")], start=1):
        for c, val in enumerate(row_vals):
            tbl.cell(r_i, c).text = val
    if is_ar:
        _set_rtl_table(tbl)

    h_ref = doc.add_heading("", level=1)
    ref_t = "المراجع" if is_ar else "References"
    if is_ar:
        _set_true_rtl_paragraph(h_ref)
        _add_rtl_run(h_ref, ref_t, bold=True)
    else:
        h_ref.add_run(ref_t)
    pr = doc.add_paragraph("Ferris, J. G., Knowles, D. B., Brown, R. H., & Stallman, R. W. (1962). Theory of Aquifer Tests. USGS Water-Supply Paper 1536-E.")
    doc.save(path)
    return expected


def audit_locale(locale: str, png_dir: Path) -> dict:
    with tempfile.TemporaryDirectory(prefix=f"sirag_wp21_{locale}_") as td:
        docx_p = Path(td) / f"sample_{locale}.docx"
        pdf_p = Path(td) / f"sample_{locale}.pdf"
        expected = _build_doc(docx_p, locale)
        render = try_word_com_refresh_and_pdf(docx_p, pdf_p)
        if not (render.get("word_native_verified") and pdf_p.is_file()):
            return {"locale": locale, "status": "NOT_RUN_WORD_COM_UNAVAILABLE", "render": render}
        with fitz.open(str(pdf_p)) as doc:
            pages = len(doc)
            blank_pages = []
            tofu_hits = 0
            all_text = []
            fonts = set()
            rendered_pngs = []
            for i in range(pages):
                pg = doc[i]
                txt = (pg.get_text("text") or "").strip()
                all_text.append(txt)
                if len(txt) < 5:
                    blank_pages.append(i + 1)
                tofu_hits += txt.count("\ufffd")
                for f in pg.get_fonts():
                    fonts.add(f[3])
                if i < 3:
                    pix = pg.get_pixmap(dpi=120)
                    out_png = png_dir / f"{locale}_p{i + 1}.png"
                    pix.save(str(out_png))
                    rendered_pngs.append(str(out_png.relative_to(ROOT)).replace("\\", "/"))
            joined = " ".join("\n".join(all_text).split())
            missing_expected = [e for e in expected if e not in joined]
            ok = (len(blank_pages) == 0 and tofu_hits == 0 and len(missing_expected) == 0 and pages >= 3)
            return {
                "locale": locale,
                "status": "PASS_AUTOMATED_AND_RENDERED" if ok else "FAIL",
                "word_version": render.get("word_version"),
                "pages": pages,
                "blank_pages": blank_pages,
                "replacement_char_tofu_hits": tofu_hits,
                "missing_expected_strings": missing_expected,
                "embedded_fonts_count": len(fonts),
                "pdf_sha256": _sha256(pdf_p),
                "rendered_pngs": rendered_pngs,
            }


def main() -> int:
    png_dir = ROOT / "execution/P13/visual_samples"
    png_dir.mkdir(parents=True, exist_ok=True)
    res_ar = audit_locale("ar-EG", png_dir)
    res_en = audit_locale("en-US", png_dir)
    all_ok = res_ar.get("status") == "PASS_AUTOMATED_AND_RENDERED" and res_en.get("status") == "PASS_AUTOMATED_AND_RENDERED"
    out = {
        "wp": "WP-21",
        "blocker_id": "B-21",
        "delegation_id": "OWNER-DELEGATED-2026-12-10-P13",
        "executed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "status": "AI_VISUAL_CRITIC_READY" if all_ok else "PARTIAL",
        "tier": "AI_CRITIC_REVIEWED",
        "tier1_locales": {"ar-EG": res_ar, "en-US": res_en},
        "other_13_locales": "NOT_VISUALLY_VERIFIED",
    }
    (ROOT / "execution/P13/receipt_WP-21.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
