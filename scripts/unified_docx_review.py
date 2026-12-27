"""Unified Arabic/English academic manuscript audit and DOCX redline/comment/revision engine.

Reuses docx_review, arabic_proofread, academic_docx, review_modes, cross_run_review,
word_revisions, and advisory_paragraphs while adding cross-run #C00000 marking,
word/comments.xml anchoring, shared rhetoric/syntax rules, overlap resolution,
external AI contextual finding merging, and SHA-256 original-file protection.
"""
import argparse
import copy
import json
import re
import zipfile
from pathlib import Path
from lxml import etree

from docx_review import NS, tag, safe_members, load_main, digest, parser
from academic_docx import P_ORDER, R_ORDER, SECT_ORDER, T_ORDER, TR_ORDER, setprop, props
from arabic_proofread import CATS, PROTECT, detect as ortho_detect, protect_ranges
from cross_run_review import apply_spans, run_fragment
from word_revisions import track as track_revisions, eligible as track_eligible
from word_native_review import (
    _update_settings_for_native_review,
    append_structured_comment,
    apply_native_word_review,
    audit_reviewed_docx_decisions,
    find_colored_citation_spans,
    format_researcher_comment_lines,
    normalize_colored_citations_to_black,
    prepare_comments_parts_safe,
    resolve_review_author,
    sanitize_researcher_rationale,
    strip_submission_markup,
    translate_morph_diagnosis_ar,
)
import advisory_paragraphs as ap
from diacritization.quran_verifier import find_quotations, verify_quotations
from diacritization.morph_syntax_analyzer import AR_WORD_RE
from diacritization.neural_backend import BackendUnavailable, OnnxDiacritizer
from diacritization.protected_spans import verify_protected_ranges
from diacritization.selective_engine import apply_mode_diacritization
from diacritization.unicode_contract import explain_diacritic_diff, strip_word_marks
from manuscript_citations import audit_document_citations, audit_text_document_citations, citation_review_notes

ROOT = Path(__file__).resolve().parents[1]
RHETORIC_RULES_PATH = ROOT / "knowledge" / "terminology" / "arabic-rhetoric-syntax-rules.json"
W_REL_COMMENTS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments"
R_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"

CLASSIFICATIONS = ("CONFIRMED_ERROR", "LIKELY_ERROR", "STYLE_SUGGESTION", "SCIENTIFIC_REVIEW")
CLASS_RANK = {"CONFIRMED_ERROR": 3, "LIKELY_ERROR": 2, "SCIENTIFIC_REVIEW": 2, "STYLE_SUGGESTION": 1}

FINDING_STATUS_MAP = {
    "CONFIRMED_ERROR": "CONFIRMED_ERROR",
    "LIKELY_ERROR": "LIKELY_ISSUE",
    "STYLE_SUGGESTION": "STYLE_OPTION",
    "SCIENTIFIC_REVIEW": "AUTHOR_INPUT_REQUIRED",
}

SIRAG_REVIEW_BLOCK_MARKERS = (
    "[صياغة مقترحة",
    "[مقترح اختصار",
    "[مقترح حذف",
    "[ملاحظة استكمال بيانات",
    "[تنبيه علمي/دلالي",
    "[مفتاح الألوان",
    "[Color Legend & Category Summary — SIRAG]",
    "السبب والدليل:",
    "[SIRAG-REVIEW-BLOCK",
)
DIAGNOSTIC_LEGEND_BOOKMARK = "SIRAG_DiagnosticColorKey"

CATEGORY_PALETTE = {
    "spelling": {"color": "C00000", "label_ar": "خطأ إملائي", "label_en": "Spelling error", "sample_ar": "إلى ← الى", "sample_en": "recieve -> receive", "strike": False},
    "grammar": {"color": "1D4ED8", "label_ar": "خطأ نحوي/صرفي", "label_en": "Grammar / morphology", "sample_ar": "المؤلفون ← المؤلفين", "sample_en": "data shows -> data show", "strike": False},
    "punctuation": {"color": "4D7C0F", "label_ar": "علامات الترقيم", "label_en": "Punctuation", "sample_ar": "، . ؛", "sample_en": ", . ;", "strike": False},
    "style": {"color": "0E7490", "label_ar": "ركاكة وتحسين أسلوب", "label_en": "Academic style", "sample_ar": "حُلّلت ← تم عمل تحليل", "sample_en": "analyzed -> did an analysis", "strike": False},
    "redundancy": {"color": "7C3AED", "label_ar": "حشو وتكرار يُستغنى عنه", "label_en": "Redundancy / padding", "sample_ar": "الإجمالي الكلي", "sample_en": "total overall sum", "strike": True},
    "padding": {"color": "7C3AED", "label_ar": "حشو يُستغنى عنه", "label_en": "Filler padding", "sample_ar": "ومن الجدير بالذكر أن", "sample_en": "it is worth noting that", "strike": True},
    "digression": {"color": "7C3AED", "label_ar": "استطراد غير وظيفي", "label_en": "Digression", "sample_ar": "استطراد زائد", "sample_en": "off-topic aside", "strike": True},
    "diacritization": {"color": "0B4D2C", "label_ar": "التشكيل والضبط (للعربية)", "label_en": "Diacritization (Arabic text)", "sample_ar": "عِلْم / عَلَم", "sample_en": "Arabic text only", "strike": False},
    "terminology": {"color": "0F766E", "label_ar": "مصطلحات وتوحيد معجمي", "label_en": "Terminology consistency", "sample_ar": "الاستشعار عن بُعد", "sample_en": "remote sensing", "strike": False},
    "methodology": {"color": "334155", "label_ar": "ملاحظة منهجية", "label_en": "Methodology note", "sample_ar": "توضيح حجم العينة", "sample_en": "clarify sample size", "strike": False},
    "scientific_hedging": {"color": "334155", "label_ar": "تحوّط علمي ومعايرة ادعاء", "label_en": "Scientific hedging", "sample_ar": "يرتبط ← يثبت سببيًا", "sample_en": "suggests -> proves", "strike": False},
    "scientific": {"color": "DB2777", "label_ar": "تنبيه علمي/دلالي", "label_en": "Scientific / semantic alert", "sample_ar": "تعارض رقمي/مرجعي", "sample_en": "numeric/source conflict", "strike": False},
    "citation": {"color": "A84300", "label_ar": "تنبيه توثيق ومراجع", "label_en": "Citation / bibliography alert", "sample_ar": "(الأحمد، 2023)", "sample_en": "(Al-Ahmad, 2023)", "strike": False},
}


AR_CHAR_RE = re.compile(r"[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff]")
LAT_CHAR_RE = re.compile(r"[A-Za-z]")


def _detect_paragraph_direction(text_val: str, default_dir: str = "rtl") -> str:
    """Detect per-paragraph direction ('rtl' vs 'ltr') from its own Arabic vs Latin letter counts."""
    ar_cnt = len(AR_CHAR_RE.findall(text_val or ""))
    lat_cnt = len(LAT_CHAR_RE.findall(text_val or ""))
    if ar_cnt == 0 and lat_cnt == 0:
        return default_dir
    if lat_cnt > 0 and ar_cnt == 0:
        return "ltr"
    if ar_cnt > 0 and lat_cnt == 0:
        return "rtl"
    return "rtl" if ar_cnt >= lat_cnt else "ltr"


def _detect_document_language(root) -> str:
    """Detect manuscript dominant language ('ar' or 'en') using paragraph-majority with char fallback."""
    body = root.find(tag("body"))
    if body is None:
        return "ar"
    ar_paras = 0
    en_paras = 0
    for p_el in body.xpath(".//w:p", namespaces=NS):
        txt = "".join(p_el.xpath(".//w:t/text()", namespaces=NS)).strip()
        if not txt:
            continue
        ar_c = len(AR_CHAR_RE.findall(txt))
        lat_c = len(LAT_CHAR_RE.findall(txt))
        if ar_c == 0 and lat_c == 0:
            continue
        if ar_c >= lat_c:
            ar_paras += 1
        else:
            en_paras += 1
    if ar_paras > 0 or en_paras > 0:
        return "ar" if ar_paras >= en_paras else "en"
    full_text = "".join(body.xpath(".//w:p//w:t/text()", namespaces=NS))
    return "ar" if _detect_paragraph_direction(full_text, default_dir="rtl") == "rtl" else "en"


def _apply_academic_docx_formatting_in_place(root, *, arabic_font: str = "Traditional Arabic",
                                            latin_font: str = "Times New Roman", paragraph_indices=None) -> dict:
    """Apply academic formatting, per-paragraph RTL/LTR bidi, non-overlapping images, and table headers.

    Used strictly for File 2 (`applied-formatted-comments`) and File 3 (`clean-revised-copy` with
    `format_academically=True`). Never called on File 1 diagnostic copies so original layout stays untouched.
    """
    body = root.find(tag("body"))
    if body is None:
        return {"paragraphs_formatted": 0, "rtl_paragraphs": 0, "ltr_paragraphs": 0, "tables_formatted": 0, "drawings_normalized": 0}

    doc_lang = _detect_document_language(root)
    doc_dir = "rtl" if doc_lang == "ar" else "ltr"
    wp_ns = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"

    p_count = 0
    rtl_count = 0
    ltr_count = 0
    drawings_normalized = 0
    tables_formatted = 0
    all_paragraphs = root.xpath(".//w:body//w:p", namespaces=NS)
    selected = {all_paragraphs[i] for i in paragraph_indices} if paragraph_indices is not None else None

    def _format_paragraph_bidi_and_spacing(p_el, *, in_table: bool = False):
        nonlocal p_count, rtl_count, ltr_count, drawings_normalized
        if selected is not None and p_el not in selected:
            return
        # Do not mutate tracked revisions or field/math-heavy paragraphs beyond safe bidi/drawing checks
        if p_el.xpath(".//w:ins|.//w:del|.//w:pPrChange|.//w:rPrChange", namespaces=NS):
            return
        txt = "".join(p_el.xpath(".//w:t/text()", namespaces=NS))
        has_drawing = bool(p_el.xpath(".//w:drawing", namespaces=NS))
        p_dir = _detect_paragraph_direction(txt, default_dir=doc_dir)
        is_rtl = (p_dir == "rtl")
        pp = props(p_el, "pPr")
        setprop(pp, "bidi", {"val": "1" if is_rtl else "0"}, P_ORDER)
        setprop(pp, "widowControl", {"val": "1"}, P_ORDER)

        # Detect heading / title / caption by styleId or outlineLvl
        style_el = pp.find(tag("pStyle"))
        style_val = (style_el.get(tag("val")) or "") if style_el is not None else ""
        is_heading = bool(pp.find(tag("outlineLvl")) is not None or re.match(r"^(?:Heading|SIRAGHeading|SIRAGAbstractHeading)", style_val, re.I))
        is_caption = bool(re.match(r"^(?:Caption|Title|SIRAGTitle)", style_val, re.I))

        if has_drawing:
            # Ensure images never overlap text and stay attached to their caption
            setprop(pp, "jc", {"val": "center"}, P_ORDER)
            setprop(pp, "keepNext", {"val": "1"}, P_ORDER)
            for anchor in p_el.xpath(".//*[local-name()='anchor']"):
                anchor.set("behindDoc", "0")
                anchor.set("allowOverlap", "0")
                for wrap_tag in ("wrapNone", "wrapSquare", "wrapTight", "wrapThrough"):
                    for w_el in list(anchor.findall(f"{{{wp_ns}}}{wrap_tag}")):
                        idx_w = list(anchor).index(w_el)
                        anchor.remove(w_el)
                        anchor.insert(idx_w, etree.Element(f"{{{wp_ns}}}wrapTopAndBottom"))
                        drawings_normalized += 1
        elif is_caption:
            setprop(pp, "jc", {"val": "center"}, P_ORDER)
        elif is_heading:
            setprop(pp, "jc", {"val": "start" if is_rtl else "left"}, P_ORDER)
            setprop(pp, "keepNext", {"val": "1"}, P_ORDER)
            setprop(pp, "keepLines", {"val": "1"}, P_ORDER)
            setprop(pp, "spacing", {"before": "240", "after": "120", "line": "276", "lineRule": "auto"}, P_ORDER)
        elif not in_table:
            setprop(pp, "jc", {"val": "start" if is_rtl else "left"}, P_ORDER)
            setprop(pp, "spacing", {"before": "0", "after": "120", "line": "276", "lineRule": "auto"}, P_ORDER)
        else:
            setprop(pp, "jc", {"val": "start" if is_rtl else "left"}, P_ORDER)

        # Per-run bidi & font consistency (Arabic CS font vs Latin ASCII/hAnsi font)
        for run in p_el.findall(tag("r")):
            if not run.findall(tag("t")):
                continue
            r_txt = "".join(t.text or "" for t in run.findall(tag("t")))
            rp = props(run, "rPr")
            fonts = setprop(rp, "rFonts", {"ascii": latin_font, "hAnsi": latin_font, "cs": arabic_font}, R_ORDER)
            for attr_k in ("asciiTheme", "hAnsiTheme", "cstheme", "csTheme", "eastAsiaTheme"):
                fonts.attrib.pop(tag(attr_k), None)
            has_ar = bool(AR_CHAR_RE.search(r_txt))
            has_lat = bool(LAT_CHAR_RE.search(r_txt))
            if has_ar and not has_lat:
                setprop(rp, "rtl", {"val": "1"}, R_ORDER)
                setprop(rp, "lang", {"val": "en-US", "bidi": "ar-EG"}, R_ORDER)
            elif has_lat and not has_ar:
                setprop(rp, "rtl", {"val": "0"}, R_ORDER)
                setprop(rp, "lang", {"val": "en-US"}, R_ORDER)
            elif is_rtl and has_ar:
                setprop(rp, "rtl", {"val": "1"}, R_ORDER)
                setprop(rp, "lang", {"val": "en-US", "bidi": "ar-EG"}, R_ORDER)
            else:
                setprop(rp, "rtl", {"val": "0"}, R_ORDER)
                setprop(rp, "lang", {"val": "en-US"}, R_ORDER)

        p_count += 1
        if is_rtl:
            rtl_count += 1
        else:
            ltr_count += 1

    for p_el in body.findall(tag("p")):
        _format_paragraph_bidi_and_spacing(p_el, in_table=False)

    for tbl in body.findall(tag("tbl")):
        if tbl.xpath(".//w:tblPrChange|.//w:trPrChange|.//w:tcPrChange|.//w:ins|.//w:del", namespaces=NS):
            continue
        table_paragraphs = tbl.xpath("./w:tr/w:tc/w:p", namespaces=NS)
        if selected is not None and not set(table_paragraphs) <= selected:
            for cp in table_paragraphs:
                _format_paragraph_bidi_and_spacing(cp, in_table=True)
            continue
        tbl_txt = "".join(tbl.xpath(".//w:t/text()", namespaces=NS))
        tbl_is_rtl = _detect_paragraph_direction(tbl_txt, default_dir=doc_dir) == "rtl"
        tp = props(tbl, "tblPr")
        if tbl_is_rtl and tp.find(tag("bidiVisual")) is None:
            setprop(tp, "bidiVisual", {"val": "1"}, T_ORDER)
        rows = tbl.findall(tag("tr"))
        if rows:
            setprop(props(rows[0], "trPr"), "tblHeader", {"val": "1"}, TR_ORDER)
            for rnode in rows[1:]:
                setprop(props(rnode, "trPr"), "cantSplit", {"val": "1"}, TR_ORDER)
        for cp in table_paragraphs:
            _format_paragraph_bidi_and_spacing(cp, in_table=True)
        tables_formatted += 1

    return {
        "document_dominant_language": doc_lang,
        "paragraphs_formatted": p_count,
        "rtl_paragraphs": rtl_count,
        "ltr_paragraphs": ltr_count,
        "tables_formatted": tables_formatted,
        "drawings_normalized": drawings_normalized,
    }


def _palette_category(category: str, classification: str = "") -> str:
    if classification == "SCIENTIFIC_REVIEW" and category not in {"scientific_hedging", "citation", "methodology"}:
        return "scientific"
    return category if category in CATEGORY_PALETTE else "style"


def _category_style(category: str, classification: str = "", *, color_by_category: bool = False) -> tuple[str, bool, str]:
    info = CATEGORY_PALETTE[_palette_category(category, classification)]
    if not color_by_category:
        return "C00000", False, info["label_ar"]
    return info["color"], bool(info["strike"]), info["label_ar"]


def build_categorized_report_markdown(audit_result: dict) -> str:
    """Render all findings grouped into 5 clear Arabic researcher sections + optional scientific alerts."""
    findings = list(audit_result.get("findings") or [])
    buckets: dict[str, list[dict]] = {
        "diacritization": [],
        "spelling": [],
        "grammar": [],
        "style": [],
        "redundancy": [],
        "scientific_hedging": [],
        "scientific": [],
    }
    for f in findings:
        cat = f.get("category", "style")
        if cat == "scientific_hedging":
            buckets["scientific_hedging"].append(f)
        elif f.get("classification") == "SCIENTIFIC_REVIEW":
            buckets["scientific"].append(f)
        elif cat == "diacritization":
            buckets["diacritization"].append(f)
        elif cat == "spelling":
            buckets["spelling"].append(f)
        elif cat in ("grammar", "punctuation"):
            buckets["grammar"].append(f)
        elif cat in ("redundancy", "padding", "digression"):
            buckets["redundancy"].append(f)
        else:
            buckets["style"].append(f)

    saved_words = sum(
        max(0, len((f.get("original") or "").split()) - len((f.get("suggestion") or "").split()))
        for f in buckets["redundancy"]
    )
    sections = [
        ("diacritization", "1. تغييرات التشكيل والضبط (#0B4D2C — أخضر زمردي)"),
        ("spelling", "2. الأخطاء الإملائية القطعية (#C00000 — أحمر)"),
        ("grammar", "3. الأخطاء النحوية والصرفية والترقيم (#1D4ED8 — أزرق)"),
        ("style", "4. العبارات الركيكة وتصحيحها الأسلوبي (#0E7490 — تركواز داكن)"),
        ("redundancy", f"5. الحشو والتكرار القابل للاستغناء عنه (#7C3AED — بنفسجي مشطوب | وفر تقديري: {saved_words} كلمة)"),
        ("scientific_hedging", "6. التحوّط العلمي ومعايرة قوة الادعاء (#334155 — رمادي أردوازي)"),
        ("scientific", "7. التنبيهات العلمية والدلالية (#DB2777 — وردي/بينك)"),
    ]
    lines = [
        "# التقرير اللغوي المفروز — سِرَاج (SIRAG Categorized Review Report)",
        "",
        f"- بصمة الأصل (`SHA-256`): `{audit_result.get('source_sha256', '')}`",
        f"- إجمالي الملاحظات: `{len(findings)}`",
        "",
    ]
    for key, heading in sections:
        items = buckets[key]
        if key == "scientific" and not items:
            continue
        lines.append(f"## {heading} — ({len(items)})")
        if not items:
            lines.append("- لا توجد ملاحظات في هذه الفئة ضمن النطاق المفحوص.")
            lines.append("")
            continue
        for item in items:
            loc = item.get("location", {})
            p_lbl = f"P{loc.get('paragraph_index', 0):03d}" if "paragraph_index" in loc else "N/A"
            orig = item.get("original", "")
            sugg = item.get("suggestion")
            sugg_str = "حذف مقترح" if sugg == "" else (sugg if sugg is not None else "مراجعة دون استبدال تلقائي")
            diff_note = ""
            dd = item.get("diacritic_diff")
            if isinstance(dd, dict) and dd.get("summary_ar"):
                diff_note = f" | تفصيل الحركات: {dd['summary_ar']}"
            lines.append(
                f"- **[{item.get('finding_id', '')}] ({p_lbl})** «{orig}» ← «{sugg_str}» — {item.get('rationale', '')} (`{item.get('rule_id', '')}`){diff_note}"
            )
        lines.append("")
    return "\n".join(lines)


def _make_legend_run(
    text: str,
    *,
    color_hex: str | None = None,
    bold: bool = False,
    strike: bool = False,
    rtl: bool = True,
) -> etree._Element:
    """Create a schema-clean RTL/ar-SA legend run with w:noProof (no red spellcheck squiggles)."""
    r_el = etree.Element(tag("r"))
    r_pr = etree.SubElement(r_el, tag("rPr"))
    if bold:
        etree.SubElement(r_pr, tag("b"))
        etree.SubElement(r_pr, tag("bCs"))
    if strike:
        etree.SubElement(r_pr, tag("strike"), {tag("val"): "1"})
    etree.SubElement(r_pr, tag("noProof"))
    if color_hex:
        etree.SubElement(r_pr, tag("color"), {tag("val"): color_hex.upper()})
    if rtl:
        etree.SubElement(r_pr, tag("rtl"))
        etree.SubElement(r_pr, tag("lang"), {tag("val"): "en-US", tag("bidi"): "ar-SA"})
    else:
        etree.SubElement(r_pr, tag("lang"), {tag("val"): "en-US"})
    t_el = etree.SubElement(r_el, tag("t"))
    t_el.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t_el.text = text
    return r_el


def _key_paragraph(*, rtl, size_pt=11, alignment=None, after=0):
    paragraph = etree.Element(tag("p"))
    properties = props(paragraph, "pPr")
    setprop(properties, "keepNext", {"val": 0}, P_ORDER)
    setprop(properties, "keepLines", {"val": 1}, P_ORDER)
    setprop(properties, "pageBreakBefore", {"val": 0}, P_ORDER)
    setprop(properties, "bidi", {"val": int(rtl)}, P_ORDER)
    setprop(properties, "jc", {"val": alignment or ("start" if rtl else "left")}, P_ORDER)
    setprop(properties, "spacing", {"before": 0, "after": after, "line": 240, "lineRule": "auto"}, P_ORDER)
    setprop(properties, "outlineLvl", {"val": 9}, P_ORDER)
    mark = setprop(properties, "rPr", {}, P_ORDER)
    for field in ("sz", "szCs"):
        setprop(mark, field, {"val": 2 * size_pt}, R_ORDER)
    return paragraph


def _key_run(text, *, rtl, size_pt=11, bold=False, category=None):
    palette = CATEGORY_PALETTE[category] if category else None
    run = _make_legend_run(text, rtl=rtl, bold=bold, color_hex=palette["color"] if palette else "17243A",
                           strike=bool(palette and palette["strike"]))
    properties = props(run, "rPr")
    setprop(properties, "rFonts", {"ascii": "Times New Roman", "hAnsi": "Times New Roman", "cs": "Arial"}, R_ORDER)
    setprop(properties, "rtl", {"val": int(rtl)}, R_ORDER)
    for field in ("sz", "szCs"):
        setprop(properties, field, {"val": 2 * size_pt}, R_ORDER)
    return run


def _diagnostic_color_table():
    table = etree.Element(tag("tbl"))
    properties = etree.SubElement(table, tag("tblPr"))
    widths = (4140, 1526, 4140)
    setprop(properties, "bidiVisual", {"val": 0}, T_ORDER)
    setprop(properties, "tblW", {"w": sum(widths), "type": "dxa"}, T_ORDER)
    borders = setprop(properties, "tblBorders", {}, T_ORDER)
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        etree.SubElement(borders, tag(side), {tag("val"): "single", tag("sz"): "4", tag("color"): "CFD8E5"})
    setprop(properties, "tblLayout", {"type": "fixed"}, T_ORDER)
    margins = setprop(properties, "tblCellMar", {}, T_ORDER)
    for side, width in (("top", 108), ("left", 128), ("bottom", 108), ("right", 128)):
        etree.SubElement(margins, tag(side), {tag("w"): str(width), tag("type"): "dxa"})
    grid = etree.SubElement(table, tag("tblGrid"))
    for width in widths:
        etree.SubElement(grid, tag("gridCol"), {tag("w"): str(width)})

    for category in (None, *CATEGORY_PALETTE):
        row = etree.SubElement(table, tag("tr"))
        row_properties = etree.SubElement(row, tag("trPr"))
        setprop(row_properties, "cantSplit", {"val": 1}, TR_ORDER)
        if category is None:
            setprop(row_properties, "tblHeader", {"val": 1}, TR_ORDER)
            labels = ("Review category", "Color", "فئة المراجعة")
        else:
            info = CATEGORY_PALETTE[category]
            labels = (info["label_en"], f'#{info["color"]}', info["label_ar"])
        for index, (width, label) in enumerate(zip(widths, labels)):
            cell = etree.SubElement(row, tag("tc"))
            cell_properties = etree.SubElement(cell, tag("tcPr"))
            etree.SubElement(cell_properties, tag("tcW"), {tag("w"): str(width), tag("type"): "dxa"})
            if category is None:
                etree.SubElement(cell_properties, tag("shd"), {tag("val"): "clear", tag("fill"): "EDF2F8"})
            rtl = index == 2
            paragraph = _key_paragraph(rtl=rtl, size_pt=12, alignment="center" if index == 1 else None)
            run = _key_run(label, rtl=rtl, size_pt=12, bold=category is None or index == 1,
                            category=category if index == 1 else None)
            if index == 1 and category:
                strike = run.find("w:rPr/w:strike", NS)
                if strike is not None:
                    strike.getparent().remove(strike)
            paragraph.append(run)
            cell.append(paragraph)
            if category is None and index == 1:
                arabic_header = _key_paragraph(rtl=True, size_pt=12, alignment="center")
                arabic_header.append(_key_run("اللون", rtl=True, size_pt=12, bold=True))
                cell.append(arabic_header)
    return table


def _prepend_diagnostic_color_key(root):
    """Insert a fixed bilingual first section and preserve the manuscript's numbering."""
    body = root.find(tag("body"))
    title_ar = _key_paragraph(rtl=True, size_pt=18, alignment="center", after=45)
    title_en = _key_paragraph(rtl=False, size_pt=15, alignment="center", after=175)
    bookmark_id = str(max((int(node.get(tag("id"))) for node in root.iter(tag("bookmarkStart"))
                           if (node.get(tag("id")) or "").isdigit()), default=-1) + 1)
    etree.SubElement(title_ar, tag("bookmarkStart"), {tag("id"): bookmark_id, tag("name"): DIAGNOSTIC_LEGEND_BOOKMARK})
    title_ar.append(_key_run("مفتاح ألوان المراجعة", rtl=True, size_pt=18, bold=True))
    etree.SubElement(title_ar, tag("bookmarkEnd"), {tag("id"): bookmark_id})
    title_en.append(_key_run("Review Color Key", rtl=False, size_pt=15, bold=True))

    example_ar = _key_paragraph(rtl=True, after=65)
    setprop(props(example_ar, "pPr"), "spacing", {"before": 155}, P_ORDER)
    example_en = _key_paragraph(rtl=False, after=145)
    for paragraph, rtl, spans in (
        (example_ar, True, (("مثال بالعربية  ", None), ("في حقيقة الأمر، ", "padding"), ("إستلم", "spelling"),
                            (" ", None), ("الباحثين", "grammar"), (" العينة", None), (",", "punctuation"), (" ثم حللوها.", None))),
        (example_en, False, (("English example  ", None), ("In point of fact, ", "padding"), ("the researchers ", None),
                             ("recieved", "spelling"), (" the sample", None), (",", "punctuation"),
                             (" and ", None), ("analyze", "grammar"), (" it.", None))),
    ):
        for index, (text, category) in enumerate(spans):
            paragraph.append(_key_run(text, rtl=rtl, bold=index == 0, category=category))

    guide_ar = _key_paragraph(rtl=True, after=65)
    guide_en = _key_paragraph(rtl=False)
    guide_ar.append(_key_run("طريقة الاستخدام  ", rtl=True, bold=True))
    guide_ar.append(_key_run("افتح تعليق العبارة الملونة لقراءة الأصل والمقترح والسبب. للقبول أو الرفض استخدم تعقّب التغييرات في وورد.", rtl=True))
    guide_en.append(_key_run("How to use  ", rtl=False, bold=True))
    guide_en.append(_key_run("Open the marked passage’s comment to read the original wording, suggestion, and reason. Use the tracked Word copy to accept or reject edits.", rtl=False))

    first_section = next(iter(body.xpath("./w:p/w:pPr/w:sectPr | ./w:sectPr", namespaces=NS)), None)
    if first_section is None:
        first_section = etree.SubElement(body, tag("sectPr"))
    setprop(first_section, "type", {"val": "nextPage"}, SECT_ORDER)
    page_numbering = first_section.find(tag("pgNumType"))
    if page_numbering is None or page_numbering.get(tag("start")) is None:
        setprop(first_section, "pgNumType", {"start": 1}, SECT_ORDER)

    cover_section = etree.SubElement(props(guide_en, "pPr"), tag("sectPr"))
    setprop(cover_section, "type", {"val": "nextPage"}, SECT_ORDER)
    setprop(cover_section, "pgSz", {"w": 11906, "h": 16838, "orient": "portrait"}, SECT_ORDER)
    setprop(cover_section, "pgMar", {"top": 1050, "right": 1050, "bottom": 1050, "left": 1050,
                                     "header": 480, "footer": 480, "gutter": 0}, SECT_ORDER)
    page = (title_ar, title_en, _diagnostic_color_table(), example_ar, example_en, guide_ar, guide_en)
    for index, node in enumerate(page):
        body.insert(index, node)
    return sum(sum(1 for _ in node.iter(tag("p"))) for node in page)


def _prepend_legend_block(root, findings: list[dict], *, is_track_mode: bool = False, legend_language: str = "auto") -> int:
    """Prepend a language-matched (Arabic RTL or English LTR) shaded cover-sheet color legend
    with a concrete example for every color + one-time Word usage note + dedicated page break.

    Returns the exact number of w:p elements prepended to w:body (for manifest paragraph_index alignment).
    """
    body = root.find(tag("body"))
    if body is None:
        return 0
    resolved_lang = _detect_document_language(root) if legend_language == "auto" else ("en" if str(legend_language).lower().startswith("en") else "ar")
    is_rtl = resolved_lang == "ar"
    bidi_val = "1" if is_rtl else "0"

    counts: dict[str, int] = {}
    for f in findings:
        category = _palette_category(f.get("category", "style"), f.get("classification", ""))
        k = "redundancy" if category in ("padding", "digression") else category
        counts[k] = counts.get(k, 0) + 1

    ordered_cats = [
        cat
        for cat in (
            "spelling",
            "grammar",
            "punctuation",
            "style",
            "redundancy",
            "diacritization",
            "scientific",
            "scientific_hedging",
            "citation",
            "methodology",
            "terminology",
        )
        if counts.get(cat, 0) > 0
    ]

    # Header paragraph at w:body/w:p[1] (isolated on cover sheet; RTL for Arabic, LTR for English)
    p_head = etree.Element(tag("p"))
    p_pr = etree.SubElement(p_head, tag("pPr"))
    etree.SubElement(p_pr, tag("keepNext"))
    p_bdr = etree.SubElement(p_pr, tag("pBdr"))
    for side in ("top", "left", "right"):
        etree.SubElement(p_bdr, tag(side), {tag("val"): "single", tag("sz"): "6", tag("space"): "4", tag("color"): "CBD5E1"})
    etree.SubElement(p_pr, tag("shd"), {tag("val"): "clear", tag("color"): "auto", tag("fill"): "F1F5F9"})
    etree.SubElement(p_pr, tag("spacing"), {tag("before"): "60", tag("after"): "0"})
    etree.SubElement(p_pr, tag("bidi"), {tag("val"): bidi_val})
    head_text = (
        f"[مفتاح الألوان وملخص الفئات — SIRAG]  |  بطاقة مراجعة تمهيدية (تُحذف قبل التسليم)  |  إجمالي الملاحظات: {sum(counts.values())}"
        if is_rtl
        else f"[Color Legend & Category Summary — SIRAG]  |  Preliminary Review Cover Sheet (Remove Before Submission)  |  Total Findings: {sum(counts.values())}"
    )
    p_head.append(_make_legend_run(head_text, color_hex="0F172A", bold=True, rtl=is_rtl))

    if not ordered_cats:
        body.insert(0, p_head)
        return 1

    # 2-column bordered mini-table isolating every category cleanly with a colored sample per category
    tbl = etree.Element(tag("tbl"))
    tbl_pr = etree.SubElement(tbl, tag("tblPr"))
    etree.SubElement(tbl_pr, tag("tblW"), {tag("w"): "5000", tag("type"): "pct"})
    if is_rtl:
        etree.SubElement(tbl_pr, tag("bidiVisual"))
    tbl_bdr = etree.SubElement(tbl_pr, tag("tblBorders"))
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        etree.SubElement(tbl_bdr, tag(side), {tag("val"): "single", tag("sz"): "4", tag("space"): "0", tag("color"): "CBD5E1"})
    tbl_mar = etree.SubElement(tbl_pr, tag("tblCellMar"))
    for side, w_val in (("top", "70"), ("bottom", "70"), ("left", "120"), ("right", "120")):
        etree.SubElement(tbl_mar, tag(side), {tag("w"): w_val, tag("type"): "dxa"})

    table_cell_p_count = 0
    for idx in range(0, len(ordered_cats), 2):
        tr = etree.SubElement(tbl, tag("tr"))
        pair = ordered_cats[idx : idx + 2]
        while len(pair) < 2:
            pair.append(None)
        for cat in pair:
            tc = etree.SubElement(tr, tag("tc"))
            tc_pr = etree.SubElement(tc, tag("tcPr"))
            etree.SubElement(tc_pr, tag("tcW"), {tag("w"): "2500", tag("type"): "pct"})
            etree.SubElement(tc_pr, tag("shd"), {tag("val"): "clear", tag("color"): "auto", tag("fill"): "F8FAFC"})
            cp = etree.SubElement(tc, tag("p"))
            table_cell_p_count += 1
            cp_pr = etree.SubElement(cp, tag("pPr"))
            etree.SubElement(cp_pr, tag("spacing"), {tag("before"): "20", tag("after"): "20"})
            etree.SubElement(cp_pr, tag("bidi"), {tag("val"): bidi_val})
            if cat is not None:
                info = CATEGORY_PALETTE[cat]
                cnt = counts[cat]
                lbl = info["label_ar"] if is_rtl else info.get("label_en", info["label_ar"])
                sample = info.get("sample_ar", "") if is_rtl else info.get("sample_en", "")
                cp.append(_make_legend_run("■ ", color_hex=info["color"], bold=True, strike=False, rtl=is_rtl))
                cp.append(_make_legend_run(lbl, color_hex=info["color"], bold=True, strike=bool(info["strike"]), rtl=is_rtl))
                cp.append(_make_legend_run(f"  ({cnt})", color_hex="334155", bold=False, strike=False, rtl=is_rtl))
                if sample:
                    sep_lbl = "  |  مثال: " if is_rtl else "  |  Example: "
                    cp.append(_make_legend_run(sep_lbl, color_hex="64748B", bold=False, strike=False, rtl=is_rtl))
                    cp.append(_make_legend_run(sample, color_hex=info["color"], bold=False, strike=bool(info["strike"]), rtl=is_rtl))

    # One-time usage guide note directly beneath the color-legend table
    p_guide = etree.Element(tag("p"))
    gp_pr = etree.SubElement(p_guide, tag("pPr"))
    gp_bdr = etree.SubElement(gp_pr, tag("pBdr"))
    for side in ("left", "bottom", "right"):
        etree.SubElement(gp_bdr, tag(side), {tag("val"): "single", tag("sz"): "6", tag("space"): "4", tag("color"): "CBD5E1"})
    etree.SubElement(gp_pr, tag("shd"), {tag("val"): "clear", tag("color"): "auto", tag("fill"): "FFFFFF"})
    etree.SubElement(gp_pr, tag("spacing"), {tag("before"): "0", tag("after"): "80"})
    etree.SubElement(gp_pr, tag("bidi"), {tag("val"): bidi_val})
    if is_track_mode:
        if is_rtl:
            p_guide.append(_make_legend_run("طريقة التعامل مع التعديلات في Microsoft Word: ", color_hex="0F172A", bold=True, rtl=True))
            p_guide.append(_make_legend_run("التصحيحات المباشرة مفعّلة بنظام تتبع التغييرات؛ انقر بزر الفأرة الأيمن على أي كلمة معدّلة في المتن واختر (قبول/رفض) أو استخدم تبويب مراجعة (Review ← Accept / Reject) مع تفعيل عرض (All Markup). أما التعليقات الجانبية فللشرح والملاحظات العلمية فقط (زرا Reply/Resolve يغلقان التعليق ولا يُعدّلان المتن). وتبقى إحالات التوثيق داخل المتن باللون الأسود القياسي وفق المعايير الأكاديمية الدولية.", color_hex="334155", bold=False, rtl=True))
        else:
            p_guide.append(_make_legend_run("How to Review Tracked Changes in Microsoft Word: ", color_hex="0F172A", bold=True, rtl=False))
            p_guide.append(_make_legend_run("Direct edits use native Track Changes (Review -> Accept / Reject with All Markup visible). Margin comments explain scientific/method notes only, and all in-text citations are normalized to academic black (#000000).", color_hex="334155", bold=False, rtl=False))
    else:
        if is_rtl:
            p_guide.append(_make_legend_run("الملف 1 — نسخة التشخيص الملونة (المرحلة الأولى) على تنسيقك الأصلي: ", color_hex="0F172A", bold=True, rtl=True))
            p_guide.append(_make_legend_run("هذه نسخة تشخيصية تحفظ نصك الأصلي وتنسيقك كاملًا دون تعديل؛ كل موضع ملوّن مربوط بتعليق جانبي يعرض الأصل والمقترح والسبب. بعد موافقتك يصدر الملف 2 (معدَّل ومنسَّق بالكامل بدون ألوان مع تعليقات «كان ← أصبح» أو خيار تتبع التغييرات)، ثم الملف 3 (النسخة النهائية النظيفة والمنسَّقة بدون تعليقات).", color_hex="334155", bold=False, rtl=True))
        else:
            p_guide.append(_make_legend_run("File 1 — Diagnostic Color-Coded Copy (Original Layout Untouched): ", color_hex="0F172A", bold=True, rtl=False))
            p_guide.append(_make_legend_run("This diagnostic copy preserves your original wording and layout 100% untouched. Each colored span is anchored to a margin comment showing Original -> Suggestion + Reason. Upon approval, SIRAG produces File 2 (applied, academically formatted, no inline colors, with 'Was -> Now' comments or optional Track Changes), followed by File 3 (final clean formatted copy with no comments).", color_hex="334155", bold=False, rtl=False))

    # Dedicated page break isolating the cover-sheet review card from the manuscript's real cover page
    p_brk = etree.Element(tag("p"))
    brk_pr = etree.SubElement(p_brk, tag("pPr"))
    etree.SubElement(brk_pr, tag("spacing"), {tag("before"): "0", tag("after"): "0"})
    etree.SubElement(brk_pr, tag("bidi"), {tag("val"): bidi_val})
    r_brk = etree.SubElement(p_brk, tag("r"))
    etree.SubElement(r_brk, tag("br"), {tag("type"): "page"})

    body.insert(0, p_brk)
    body.insert(0, p_guide)
    body.insert(0, tbl)
    body.insert(0, p_head)
    return 1 + table_cell_p_count + 1 + 1

P14_REDUNDANCY_PATTERNS = (
    (
        r"العدد\s+الإجمالي\s+الكلي\s+لل",
        "إجمالي عدد ال",
        "redundancy",
        "ACR-R01-TOTAL-PLEONASM",
        "إزالة الترادف اللفظي («الإجمالي الكلي») مع حفظ العدد والوحدة.",
    ),
    (
        r"تم\s+القيام\s+بإجراء\s+عملية\s+تحليل",
        "حُلِّلت",
        "padding",
        "ACR-R01-LIGHT-VERB-CHAIN",
        "استبدال التراكم المصدري («تم القيام بإجراء عملية تحليل») بفعل علمي مباشر.",
    ),
    (
        r"تم\s+القيام\s+بعملية\s+تحليل",
        "حُلِّلت",
        "padding",
        "ACR-R01-LIGHT-VERB-SHORT",
        "استبدال التركيب المصدري المطوّل بفعل علمي مباشر.",
    ),
    (
        r"فيما\s+يتعلق\s+بموضوع\s+الدراسة\s+الحالية،?\s*فإن\s+الدراسة\s+الحالية\s+تتناول",
        "تتناول الدراسة",
        "redundancy",
        "ACR-R01-CURRENT-STUDY-DUP",
        "إزالة الحشو الاستهلالي وتكرار «الدراسة الحالية».",
    ),
    (
        r"ومن\s+الجدير\s+بالإشارة\s+في\s+هذا\s+الصدد\s+أن\s+",
        "",
        "padding",
        "ACR-R02-BOILERPLATE-INTRO",
        "حذف التمهيد الإنشائي غير الوظيفي («ومن الجدير بالإشارة في هذا الصدد أن»).",
    ),
    (
        r"في\s+ضوء\s+ما\s+سبق\s+ذكره\s+آنفًا،?\s*",
        "",
        "padding",
        "ACR-R02-PRIOR-MENTION",
        "حذف العبارة الاستهلالية المكررة دون تغيير المعنى أو الأرقام.",
    ),
    (
        r"بواسطة\s+استخدام",
        "باستخدام",
        "redundancy",
        "ACR-R01-INSTRUMENT-DUP",
        "إزالة الترادف الحرفي («بواسطة استخدام» ← «باستخدام»).",
    ),
    (
        r"مما\s+لا\s+شك\s+فيه\s+أن\s+",
        "",
        "padding",
        "ACR-R02-CERTAINTY-PADDING",
        "حذف عبارة التوكيد الإنشائية («مما لا شك فيه أن») في الكتابة العلمية المحايدة.",
    ),
    (
        r"ومن\s+الجدير\s+بالذكر\s+أن\s+",
        "",
        "padding",
        "ACR-R02-WORTH-MENTIONING",
        "حذف العبارة الاستهلالية الإنشائية («ومن الجدير بالذكر أن») والبدء بالمعلومة مباشرة.",
    ),
    (
        r"وتجدر\s+الإشارة\s+في\s+هذا\s+الإطار\s+إلى\s+أن\s+",
        "",
        "padding",
        "ACR-R02-CONTEXT-FRAME-PADDING",
        "حذف التمهيد الإنشائي («وتجدر الإشارة في هذا الإطار إلى أن»).",
    ),
    (
        r"في\s+حقيقة\s+الأمر،?\s*",
        "",
        "padding",
        "ACR-R02-IN-FACT-PADDING",
        "حذف الحشو البلاغي («في حقيقة الأمر») لعدم إضافته دلالة علمية.",
    ),
)

SUPPORTED_REVIEW_MODES = (
    "audit",
    "mark-red",
    "red-comments",
    "comments-only",
    "applied-formatted-comments",
    "red-corrected-copy",
    "annotated-full-copy",
    "track",
    "track-and-comments",
    "decision-audit",
    "corrected-copy",
    "clean-revised-copy",
    "corrected-paragraphs",
)
DIA_REVIEW_MODES = ("D1", "D2", "D3", "D4", "D5", "D5_FULL", "CRITICAL", "MEDIUM", "EVERY_WORD", "CASE_ENDINGS", "SHADDA_ONLY")
DIA_REVIEW_BACKENDS = ("auto", "selective_safe", "morph_rule_enhanced", "hybrid_neural_guarded")


def is_sirag_review_block_text(text: str) -> bool:
    s = (text or "").strip()
    return any(s.startswith(marker) for marker in SIRAG_REVIEW_BLOCK_MARKERS)


def load_shared_rhetoric_rules():
    return json.loads(RHETORIC_RULES_PATH.read_text(encoding="utf-8"))


def _fact_tokens(text):
    return re.findall(r"https?://\S+|10\.\d{4,9}/\S+|[+\-−]?\d+(?:[.,٫٬]\d+)*(?:[%٪])?", text)


def _merge_nonoverlapping(candidates):
    ordered = sorted(
        candidates,
        key=lambda x: (
            -CLASS_RANK.get(x["classification"], 0),
            x["start"],
            -(x["end"] - x["start"]),
            x["rule_id"],
        ),
    )
    chosen = []
    deferred = []
    for item in ordered:
        s, e = item["start"], item["end"]
        overlaps = [c for c in chosen if s < c["end"] and e > c["start"]]
        if overlaps:
            deferred.append({**item, "skipped_reason": f"overlaps:{overlaps[0]['rule_id']}"})
        else:
            chosen.append(item)
    chosen.sort(key=lambda x: (x["start"], x["end"], x["rule_id"]))
    return chosen, deferred


def analyze_paragraph_text(text, p_index=0, categories=None, protected_terms=None, extra_findings=None, alkp_mode="OFF"):
    if not isinstance(text, str):
        raise ValueError("String text required")
    cats = list(categories or ("spelling", "grammar", "punctuation", "style"))
    if is_sirag_review_block_text(text):
        return [], []
    if str(alkp_mode or "OFF").upper() != "OFF":
        import sys
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from scripts.alkp.contextual_auditor import audit_arabic_text_contextual
        allowed_ops: list[str] = []
        if cats == ["spelling"]:
            allowed_ops = ["spelling_only"]
        elif cats == ["punctuation"]:
            allowed_ops = ["punctuation"]
        else:
            if "grammar" in cats:
                allowed_ops.append("grammar_morphology")
            if "punctuation" in cats:
                allowed_ops.append("punctuation")
            if any(c in cats for c in ("style", "redundancy", "padding", "digression")):
                allowed_ops.append("rhetoric_review")
            if "spelling" in cats:
                allowed_ops.append("comprehensive_linguistic_review")
        alkp_res = audit_arabic_text_contextual(
            text,
            turn_request={"alkp_mode": str(alkp_mode).upper(), "allowed_operations": allowed_ops or ["comprehensive_linguistic_review"]},
        )
        extra_findings = list(extra_findings or [])
        for af in alkp_res.get("findings", []):
            if "span" not in af:
                continue
            s, e = af["span"]
            cls_alkp = af.get("classification")
            if cls_alkp == "DEFINITE_ERROR" and af.get("suggested") is not None:
                cat_map = "spelling" if af["rule_id"].startswith("ALKP-ORT-") else "grammar"
                if cat_map in cats:
                    extra_findings.append({
                        "location": {"paragraph_index": p_index, "start": s, "end": e},
                        "original": af["original"],
                        "suggestion": af["suggested"],
                        "category": cat_map,
                        "classification": "CONFIRMED_ERROR",
                        "confidence": "high",
                        "rationale": f"{af['rationale']} [{af['source_locator']}]",
                        "rule_id": af["rule_id"],
                    })
            elif cls_alkp == "STYLE_PREFERENCE" and "style" in cats:
                extra_findings.append({
                    "location": {"paragraph_index": p_index, "start": s, "end": e},
                    "original": af["original"],
                    "suggestion": af.get("suggested"),
                    "category": "style",
                    "classification": "STYLE_SUGGESTION",
                    "confidence": "medium",
                    "rationale": f"{af['rationale']} [{af['source_locator']}]",
                    "rule_id": af["rule_id"],
                })
            elif cls_alkp == "SEMANTIC_RISK" and ("scientific" in cats or "style" in cats or "grammar" in cats):
                extra_findings.append({
                    "location": {"paragraph_index": p_index, "start": s, "end": e},
                    "original": af["original"],
                    "suggestion": None,
                    "category": "style" if "style" in cats else ("grammar" if "grammar" in cats else "scientific"),
                    "classification": "SCIENTIFIC_REVIEW",
                    "confidence": "context_required",
                    "rationale": f"{af['rationale']} [{af['source_locator']}]",
                    "rule_id": af["rule_id"],
                })
    supported_local = [c for c in cats if c in CATS]
    protected = protect_ranges(text, [], protected_terms or [])
    protected = [*protected, *((quote.start, quote.end) for quote in find_quotations(text))]
    raw = []

    if supported_local:
        ortho = ortho_detect(text, supported_local, protected_terms=protected_terms or [])
        for issue in ortho["issues"]:
            conf = issue.get("confidence", "CONTEXT_REVIEW")
            if issue["category"] in ("spelling", "punctuation") and conf == "HIGH_CANDIDATE":
                classification, norm_conf = "CONFIRMED_ERROR", "high"
            elif conf == "HIGH_CANDIDATE":
                classification, norm_conf = "LIKELY_ERROR", "high"
            else:
                classification, norm_conf = "LIKELY_ERROR", "medium"
            raw.append({
                "start": issue["start"],
                "end": issue["end"],
                "original": issue["original"],
                "suggestion": issue["suggestion"],
                "category": issue["category"],
                "classification": classification,
                "confidence": norm_conf,
                "rationale": issue["explanation"],
                "detector": "arabic-orthography",
                "rule_id": issue["rule_id"],
            })

    for rule in load_shared_rhetoric_rules():
        cat = rule.get("category", "style")
        if cat not in cats:
            continue
        flags = re.IGNORECASE if "i" in rule.get("flags", "") else 0
        for m in re.finditer(rule["pattern"], text, flags):
            s, e = m.span(rule.get("edit_group", 0))
            if s < 0 or s >= e or any(m.start() < b and m.end() > a for a, b in protected):
                continue
            replacement = rule.get("replacement")
            if "replacement_template" in rule:
                replacement = m.expand(rule["replacement_template"])
            raw.append({
                "start": s,
                "end": e,
                "original": text[s:e],
                "suggestion": replacement,
                "category": cat,
                "classification": rule.get("classification", "STYLE_SUGGESTION"),
                "confidence": rule.get("confidence", "context_required"),
                "rationale": rule.get("suggestion", ""),
                "detector": "rhetoric-shared",
                "rule_id": rule["code"],
                **({"rule_reference": rule["rule_reference"]} if "rule_reference" in rule else {}),
            })

    if "style" in cats:
        for pattern, code, label, msg in (
            (r"بالإضافة إلى ذلك|علاوة على ذلك", "AR_REPETITIVE_CONNECTOR", "ar", "تكرار متكرر لأدوات الربط؛ نوّع الصياغة بين الجمل"),
            (r"\b(?:moreover|furthermore)\b", "EN_REPETITIVE_CONNECTOR", "en", "Repeated mechanical transition connector; vary scholarly transitions"),
        ):
            hits = [m for m in re.finditer(pattern, text, re.IGNORECASE) if not any(m.start() < b and m.end() > a for a, b in protected)]
            if len(hits) >= 3:
                for m in hits[2:]:
                    raw.append({
                        "start": m.start(),
                        "end": m.end(),
                        "original": text[m.start():m.end()],
                        "suggestion": None,
                        "category": "style",
                        "classification": "STYLE_SUGGESTION",
                        "confidence": "context_required",
                        "rationale": msg,
                        "detector": "rhetoric-shared",
                        "rule_id": code,
                    })

    if "grammar" in cats:
        for m in re.finditer(r"\b(the|and|of|in|to|for)\s+\1\b", text, re.IGNORECASE):
            s, e = m.start(), m.end()
            if not any(s < b and e > a for a, b in protected):
                raw.append({
                    "start": s,
                    "end": e,
                    "original": text[s:e],
                    "suggestion": m.group(1),
                    "category": "grammar",
                    "classification": "LIKELY_ERROR",
                    "confidence": "medium",
                    "rationale": "Repeated consecutive English function word; verify typography/editing duplicate",
                    "detector": "english-grammar",
                    "rule_id": "EN_DUPLICATE_WORD",
                })

    if any(c in cats for c in ("redundancy", "padding", "digression")):
        for pat, repl, cat_name, code, msg in P14_REDUNDANCY_PATTERNS:
            if cat_name not in cats and not ("redundancy" in cats and cat_name == "padding"):
                continue
            for m in re.finditer(pat, text):
                s, e = m.span()
                if any(s < b and e > a for a, b in protected):
                    continue
                raw.append({
                    "start": s,
                    "end": e,
                    "original": text[s:e],
                    "suggestion": repl,
                    "category": cat_name if cat_name in cats else "redundancy",
                    "classification": "STYLE_SUGGESTION",
                    "confidence": "high",
                    "rationale": msg,
                    "detector": "acr-p14",
                    "rule_id": code,
                    "recommended_action": "CONDENSE",
                })

    for ext in (extra_findings or []):
        loc = ext.get("location") or {}
        category = ext.get("category", "style")
        ext_allowed = (category in cats) or (categories is None and category in CATEGORY_PALETTE)
        if loc.get("paragraph_index") != p_index or not ext_allowed:
            continue
        s, e = loc.get("start"), loc.get("end")
        unit = loc.get("offset_unit", ext.get("offset_unit", "codepoint"))
        if type(s) is not int or type(e) is not int or not 0 <= s < e:
            raise ValueError(f"Invalid external finding offset for paragraph {p_index}")
        if unit in ("utf16", "utf16_code_units"):
            encoded = text.encode("utf-16-le")
            if e * 2 > len(encoded):
                raise ValueError(f"UTF-16 finding offset outside paragraph {p_index}")
            try:
                s, e = (len(encoded[:offset * 2].decode("utf-16-le")) for offset in (s, e))
            except UnicodeDecodeError as exc:
                raise ValueError(f"UTF-16 finding splits a character in paragraph {p_index}") from exc
        elif unit != "codepoint":
            raise ValueError(f"Unsupported external finding offset unit: {unit}")
        if e > len(text):
            raise ValueError(f"Invalid external finding offset for paragraph {p_index}")
        if ext.get("original") != text[s:e]:
            raise ValueError(f"External finding mismatch at P{p_index:03d} [{s}:{e}]")
        is_citation_color_alert = ext.get("rule_id") == "CITATION-COLOR-NONSTANDARD" and ext.get("suggestion") is None
        if not is_citation_color_alert and any(s < b and e > a for a, b in protected):
            continue
        cls = ext.get("classification", "STYLE_SUGGESTION")
        if cls not in CLASSIFICATIONS:
            raise ValueError(f"Unsupported classification: {cls}")
        raw.append({
            "start": s,
            "end": e,
            "original": ext["original"],
            "suggestion": ext.get("suggestion"),
            "category": category,
            "classification": cls,
            "confidence": ext.get("confidence", "context_required"),
            "rationale": ext.get("rationale", "Contextual AI finding"),
            "detector": ext.get("detector", "ai-contextual"),
            "rule_id": ext.get("rule_id") or ext.get("finding_id") or "AI_CONTEXT",
        })

    active, deferred = _merge_nonoverlapping([
        item for item in raw
        if (item.get("rule_id") == "CITATION-COLOR-NONSTANDARD" and item.get("suggestion") is None)
        or not any(item["start"] < end and item["end"] > start for start, end in protected)
    ])
    findings = []
    for k, item in enumerate(active, start=1):
        fid = f"P{p_index:03d}-F{k:03d}"
        rec_action = item.get("recommended_action") or (
            "CONDENSE" if item["category"] in ("redundancy", "padding", "digression")
            else ("REPHRASE" if item["category"] == "style" else "CORRECT")
        )
        findings.append({
            "schema_version": "1.0",
            "finding_id": fid,
            "issue_id": fid,
            "location": {
                "part": "document",
                "paragraph_index": p_index,
                "paragraph_id": f"P{p_index:03d}",
                "start": item["start"],
                "end": item["end"],
                "offset_unit": "codepoint",
            },
            "paragraph_id": f"P{p_index:03d}",
            "original": item["original"],
            "original_excerpt": item["original"],
            "suggestion": item["suggestion"],
            "alternative_text": item["suggestion"],
            "category": item["category"],
            "classification": item["classification"],
            "finding_status": FINDING_STATUS_MAP.get(item["classification"], "LIKELY_ISSUE"),
            "context_gate": "SUFFICIENT_FOR_SCOPE",
            "confidence": item["confidence"],
            "rationale": item["rationale"],
            "problem": item["rationale"],
            "why_it_matters": item["rationale"],
            "evidence_refs": [item["rule_id"]],
            "recommended_action": rec_action,
            "detector": item["detector"],
            "rule_id": item["rule_id"],
            **({"rule_reference": item["rule_reference"]} if "rule_reference" in item else {}),
            "approval_state": "pending",
            "application_state": "not_applied",
            "verification_state": "pending",
            "decision": "pending",
        })
    return findings, deferred


def _eligible_paragraphs(root):
    paragraphs = root.xpath(".//w:body//w:p", namespaces=NS)
    eligible = {}
    excluded = []
    for i, p in enumerate(paragraphs):
        if p.xpath(
            "ancestor::w:sdt|ancestor::w:ins|ancestor::w:del|.//w:fldChar|.//w:instrText|"
            ".//w:fldSimple|.//w:sdt|.//w:ins|.//w:del|.//w:hyperlink|.//w:drawing|"
            ".//w:object|.//w:commentRangeStart|.//w:commentRangeEnd|.//w:commentReference|"
            ".//w:bookmarkStart|.//w:bookmarkEnd|.//w:footnoteReference|.//w:endnoteReference|"
            ".//*[local-name()='oMath' or local-name()='oMathPara']",
            namespaces=NS,
        ):
            excluded.append({"paragraph_index": i, "reason": "protected_xml_construct"})
            continue
        runs = p.findall(tag("r"))
        if any(len(r.findall(tag("t"))) != 1 or any(ch.tag not in (tag("rPr"), tag("t")) for ch in r) for r in runs) or any(ch.tag not in (tag("pPr"), tag("r"), tag("proofErr")) for ch in p):
            excluded.append({"paragraph_index": i, "reason": "complex_run_or_child"})
            continue
        eligible[i] = p
    return paragraphs, eligible, excluded


def _diacritization_findings(text, paragraph, index, config, backend):
    para_cfg = dict(config)
    prop_map = para_cfg.pop("proposed_paragraphs", None)
    if isinstance(prop_map, dict):
        p_val = prop_map.get(index) if index in prop_map else prop_map.get(str(index))
        if isinstance(p_val, str) and p_val.strip():
            para_cfg["proposed_text"] = p_val
    result = apply_mode_diacritization(text, para_cfg, neural_backend=backend)
    output = result["output_text"]
    if strip_word_marks(text) != strip_word_marks(output) or not verify_protected_ranges(text, output, result["protected_ranges"]):
        raise ValueError("Diacritization proposal changed base text or protected content")
    originals, proposals = list(AR_WORD_RE.finditer(text)), list(AR_WORD_RE.finditer(output))
    if len(originals) != len(proposals):
        raise ValueError("Diacritization proposal changed word boundaries")
    boundaries = set()
    offset = 0
    for run in paragraph.findall(tag("r")):
        offset += len(run.find(tag("t")).text or "")
        boundaries.add(offset)
    findings, deferred = [], []
    backend_name = result["backend_receipt"]["effective_backend"]
    analyses = {item["start"]:item for item in result["analyses"]}
    for original, proposal in zip(originals, proposals):
        previous, suggested = original[0], proposal[0]
        if previous == suggested:
            continue
        if strip_word_marks(previous) != strip_word_marks(suggested):
            raise ValueError("Diacritization proposal altered a word across runs")
        start, end = original.span()
        if any(start < boundary < end for boundary in boundaries):
            deferred.append({"paragraph_index":index, "start":start, "end":end, "skipped_reason":"word_crosses_runs"})
            continue
        analysis = analyses[start]
        resolved_mode = result.get("preset_resolved", config["mode"])
        rule_match = suggested == analysis["forms"].get(resolved_mode, suggested)
        detector = "morph_rule_enhanced" if rule_match and backend_name == "hybrid_neural_guarded" else backend_name
        if rule_match:
            diagnosis = "توافق الاقتراح مع مخرج قواعد الضبط والصرف المحلية في سياق الفقرة."
        else:
            diagnosis = "اقترح النموذج حركات إضافية واحتفظ الحارس بحروف الأصل."
        pos = analysis["contextual_pos"]
        if pos["tag"] != "UNKNOWN":
            diagnosis += " " + translate_morph_diagnosis_ar(pos["tag"], pos["basis"])
        findings.append({"location":{"paragraph_index":index, "start":start, "end":end},
                         "category":"diacritization", "original":previous, "suggestion":suggested,
                         "classification":"STYLE_SUGGESTION", "confidence":"context_required",
                         "detector":detector, "rule_id":f"DIA-{config['mode']}-{detector}",
                         "rationale":diagnosis,
                         "diacritic_diff":explain_diacritic_diff(previous, suggested)})
    return findings, deferred, result["backend_receipt"]


def audit_docx(source, categories=None, protected_terms=None, skip_paragraph_indices=None, extra_findings=None,
               paragraph_indices=None, expected_sha256=None, diacritization_mode=None, diacritization_backend="auto",
               alkp_mode="OFF", diacritization_proposed_paragraphs=None):
    s = Path(source).resolve(strict=True)
    if s.suffix.lower() != ".docx":
        raise ValueError("DOCX input required")
    before = digest(s)
    if expected_sha256 is not None and before != expected_sha256.lower():
        raise ValueError("Source SHA-256 differs from the authorized review version")
    is_dia_review = "diacritization" in (categories or ())
    if is_dia_review != (diacritization_mode is not None) or (is_dia_review and diacritization_mode not in DIA_REVIEW_MODES):
        raise ValueError("Diacritization review requires the category and an explicit supported mode")
    dia_review = None
    dia_backend = None
    if is_dia_review:
        if diacritization_backend not in DIA_REVIEW_BACKENDS or (
                diacritization_backend == "selective_safe"
                and diacritization_mode not in ("D1", "D2", "CRITICAL", "MEDIUM", "SHADDA_ONLY")):
            raise ValueError("Invalid diacritization review backend for the selected mode")
        dia_config = {
            "mode": diacritization_mode,
            "backend": diacritization_backend,
            "protected_spans": protected_terms or [],
            "alkp_mode": alkp_mode,
            "proposed_paragraphs": diacritization_proposed_paragraphs,
        }
        dia_review = {"mode":diacritization_mode, "requested_backend":diacritization_backend, "paragraph_backends":{}}
        if diacritization_backend == "hybrid_neural_guarded":
            try:
                dia_backend = OnnxDiacritizer.from_environment()
            except BackendUnavailable as exc:
                dia_config["backend"] = "morph_rule_enhanced"
                dia_review["fallback_reason"] = str(exc)
    skip = set(skip_paragraph_indices or [])
    findings = []
    deferred_overlaps = []
    located_quotes = []
    citation_audit = None
    with zipfile.ZipFile(s) as z:
        safe_members(z)
        root = load_main(z)
        paragraphs, eligible, excluded = _eligible_paragraphs(root)
        if paragraph_indices is not None:
            if (not isinstance(paragraph_indices, list) or not paragraph_indices
                    or any(type(i) is not int or not 0 <= i < len(paragraphs) for i in paragraph_indices)
                    or len(set(paragraph_indices)) != len(paragraph_indices)):
                raise ValueError("Invalid authorized paragraph indices")
            selected = set(paragraph_indices)
            eligible = {i: paragraph for i, paragraph in eligible.items() if i in selected}
            excluded = [row for row in excluded if row["paragraph_index"] in selected]
        if any(type(i) is not int or not 0 <= i < len(paragraphs) for i in skip):
            raise ValueError("Invalid skipped paragraph index")
        for idx in sorted(skip):
            if idx in eligible:
                del eligible[idx]
                excluded.append({"paragraph_index": idx, "reason": "explicitly_skipped"})
        for p_idx in sorted(eligible):
            p = eligible[p_idx]
            text = "".join((r.find(tag("t")).text or "") for r in p.findall(tag("r")))
            current_findings = extra_findings
            if not is_sirag_review_block_text(text):
                located_quotes.extend((p_idx, quote) for quote in find_quotations(text))
                if dia_review is not None:
                    dia_findings, skipped_spans, probe = _diacritization_findings(text, p, p_idx, dia_config, dia_backend)
                    current_findings = [*(current_findings or ()), *dia_findings]
                    deferred_overlaps.extend(skipped_spans)
                    dia_review["paragraph_backends"][p_idx] = probe
                if categories is None or "citation" in categories:
                    cit_color_hits = find_colored_citation_spans(p)
                    if cit_color_hits:
                        cit_color_findings = [
                            {
                                "location": {"paragraph_index": p_idx, "start": h["start"], "end": h["end"]},
                                "category": "citation",
                                "original": h["text"],
                                "suggestion": None,
                                "classification": "CONFIRMED_ERROR",
                                "confidence": "confirmed",
                                "detector": "citation-typography",
                                "rule_id": "CITATION-COLOR-NONSTANDARD",
                                "rationale": (
                                    f"التوثيق داخل المتن مكتوب بلون غير الأسود القياسي ({', '.join('#' + c for c in h['colors'])})؛ "
                                    "وفق المعايير الأكاديمية الدولية (APA / Chicago / IEEE) يجب أن يُكتب التوثيق باللون الأسود القياسي (#000000)."
                                ),
                            }
                            for h in cit_color_hits
                        ]
                        current_findings = [*(current_findings or ()), *cit_color_findings]
            f_list, d_list = analyze_paragraph_text(
                text,
                p_index=p_idx,
                categories=categories,
                protected_terms=protected_terms,
                extra_findings=current_findings,
                alkp_mode=alkp_mode,
            )
            findings.extend(f_list)
            for d in d_list:
                deferred_overlaps.append({"paragraph_index": p_idx, **d})
        unreviewed_parts = [n for n in z.namelist() if re.fullmatch(r"word/(?:header\d+|footer\d+|footnotes|endnotes|comments)\.xml", n)]
        if "citation" in (categories or ()):
            citation_audit = ({"status": "NOT_RUN", "reason": "REQUIRES_WHOLE_DOCUMENT_SCOPE"}
                              if paragraph_indices is not None or skip else
                              audit_document_citations(z, paragraphs, is_review_block=is_sirag_review_block_text))

    if digest(s) != before:
        raise RuntimeError("Source file unexpectedly mutated during audit")

    counts = {c: sum(1 for f in findings if f["classification"] == c) for c in CLASSIFICATIONS}
    result = {
        "status": "PARTIAL",
        "source_path": str(s),
        "source_sha256": before,
        "paragraphs_total": len(paragraphs),
        "paragraphs_covered": len(eligible),
        "authorized_paragraph_indices": paragraph_indices,
        "paragraphs_excluded": excluded,
        "unreviewed_parts": unreviewed_parts,
        "classification_counts": counts,
        "findings_count": len(findings),
        "findings": findings,
        "deferred_overlaps": deferred_overlaps,
        "native_rendering": "NOT_RUN",
        "limitations": (
            "Unified rule, shared Arabic/English rhetoric/syntax screening, and optional contextual findings on main-body plain paragraphs "
            "(including table cells). Protected fields, equations, footnotes, headers/footers, and quoted spans are preserved and reported explicitly."
        ),
    }
    if located_quotes:
        verification = verify_quotations([quote for _, quote in located_quotes])
        for row, (p_idx, _) in zip(verification["findings"], located_quotes):
            row["paragraph_index"] = p_idx
        verification["paragraphs_with_quotations"] = sorted({index for index, _ in located_quotes})
        result["quran_verification"] = verification
    if citation_audit is not None:
        result["manuscript_citation_graph"] = {**citation_audit, "source_sha256": before}
    if dia_review is not None:
        result["diacritization_review"] = dia_review
    return result


def _clone_run_slice(run, value, mark_red=False, *, color_hex="C00000", strike=False):
    r = copy.deepcopy(run)
    t = r.find(tag("t"))
    t.text = value
    if value != value.strip():
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    else:
        t.attrib.pop("{http://www.w3.org/XML/1998/namespace}space", None)
    if mark_red:
        rp = props(r, "rPr")
        c = setprop(rp, "color", {"val": color_hex.upper()}, R_ORDER)
        for k in list(c.attrib):
            if k != tag("val"):
                del c.attrib[k]
        if strike:
            setprop(rp, "strike", {"val": "1"}, R_ORDER)
    return r


def _prepare_comments_part(z, namelist):
    if any(re.search(r"word/comments(?:Extended|Extensible|Ids)|word/people", n, re.I) for n in namelist):
        raise ValueError("Modern comment extensions present; preserve manually in native Word")
    rels = etree.fromstring(z.read("word/_rels/document.xml.rels"), parser())
    types = etree.fromstring(z.read("[Content_Types].xml"), parser())
    rel_existing = [x for x in rels if x.get("Type") == W_REL_COMMENTS]
    extra_parts = {}
    if rel_existing:
        if len(rel_existing) != 1 or rel_existing[0].get("Target") != "comments.xml" or rel_existing[0].get("TargetMode") == "External" or "word/comments.xml" not in namelist:
            raise ValueError("Unsupported existing comments relationship")
        comments = etree.fromstring(z.read("word/comments.xml"), parser())
    else:
        if "word/comments.xml" in namelist or any(x.get("PartName") == "/word/comments.xml" for x in types):
            raise ValueError("Orphan comments part in DOCX")
        comments = etree.Element(tag("comments"), nsmap=NS)
        existing_ids = {x.get("Id") for x in rels}
        n = 1
        while f"rId{n}" in existing_ids:
            n += 1
        etree.SubElement(rels, f"{{{R_NS}}}Relationship", Id=f"rId{n}", Type=W_REL_COMMENTS, Target="comments.xml")
        etree.SubElement(types, f"{{{CT_NS}}}Override", PartName="/word/comments.xml", ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml")
        extra_parts["word/_rels/document.xml.rels"] = etree.tostring(rels, encoding="UTF-8", xml_declaration=True, standalone=True)
        extra_parts["[Content_Types].xml"] = etree.tostring(types, encoding="UTF-8", xml_declaration=True, standalone=True)
    cid = max([int(x) for x in comments.xpath("//@w:id", namespaces=NS) if x.isdigit()], default=-1) + 1
    return comments, cid, extra_parts


def _populate_comment_paragraph(cp: etree._Element, text: str) -> None:
    """Populate a Word comment paragraph with proper RTL/bidi and ar-SA language hints when Arabic is present."""
    has_ar = bool(re.search(r"[\u0600-\u06FF]", text or ""))
    if has_ar:
        p_pr = etree.SubElement(cp, tag("pPr"))
        etree.SubElement(p_pr, tag("bidi"), {tag("val"): "1"})
    cr = etree.SubElement(cp, tag("r"))
    r_pr = etree.SubElement(cr, tag("rPr"))
    if has_ar:
        etree.SubElement(r_pr, tag("rtl"))
        etree.SubElement(r_pr, tag("lang"), {tag("val"): "en-US", tag("bidi"): "ar-SA"})
    else:
        etree.SubElement(r_pr, tag("lang"), {tag("val"): "en-US"})
    ct = etree.SubElement(cr, tag("t"))
    ct.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    ct.text = text


def _mark_paragraph_red_spans(
    p,
    spans,
    comments_el=None,
    next_cid=0,
    *,
    mark_red=True,
    comment_author="Reviewer",
    color_by_category=False,
    clean_bundle=None,
    author="SIRAG",
    author_by_category=False,
    timestamp=None,
    default_direction="rtl",
    fallback_reason=None,
):
    orig_text = "".join(p.xpath("./w:r/w:t/text()", namespaces=NS))
    limit = len(orig_text)
    applied_ids = []
    for f in sorted(spans, key=lambda x: x["location"]["start"], reverse=True):
        s, e = f["location"]["start"], f["location"]["end"]
        if e > limit or orig_text[s:e] != f["original"]:
            raise ValueError(f"Stale or overlapping target span in finding {f['finding_id']}")
        limit = s
        runs = p.findall(tag("r"))
        pos = 0
        overlapping = []
        for rr in runs:
            t_el = rr.find(tag("t"))
            if t_el is None:
                continue
            v = t_el.text or ""
            end = pos + len(v)
            if pos < e and end > s:
                overlapping.append((rr, v, pos, end))
            pos = end
        if not overlapping:
            raise ValueError(f"Unable to map runs for finding {f['finding_id']}")
        insert_at = p.index(overlapping[0][0])
        for rr, _, _, _ in overlapping:
            p.remove(rr)

        cat = str(f.get("category", "spelling") or "spelling")
        cls = str(f.get("classification", "") or "")
        hex_c, strike_flag, lbl_ar = _category_style(cat, cls, color_by_category=color_by_category)
        fragments = []
        first_target_idx = None
        last_target_idx = None
        for rr, v, lo, hi in overlapping:
            seg_start = max(lo, s) - lo
            seg_end = min(hi, e) - lo
            if seg_start > 0:
                fragments.append(_clone_run_slice(rr, v[:seg_start], mark_red=False))
            first_target_idx = len(fragments) if first_target_idx is None else first_target_idx
            fragments.append(_clone_run_slice(rr, v[seg_start:seg_end], mark_red=mark_red, color_hex=hex_c, strike=strike_flag))
            last_target_idx = len(fragments) - 1
            if seg_end < len(v):
                fragments.append(_clone_run_slice(rr, v[seg_end:], mark_red=False))

        nodes_to_insert = []
        cid_used = None
        if clean_bundle is not None or comments_el is not None:
            cid_used = next_cid
            next_cid += 1
            k_attr = {tag("id"): str(cid_used)}
            for idx_frag, frag in enumerate(fragments):
                if idx_frag == first_target_idx:
                    nodes_to_insert.append(etree.Element(tag("commentRangeStart"), k_attr))
                nodes_to_insert.append(frag)
                if idx_frag == last_target_idx:
                    nodes_to_insert.append(etree.Element(tag("commentRangeEnd"), k_attr))
                    ref_r = etree.Element(tag("r"))
                    etree.SubElement(ref_r, tag("commentReference"), k_attr)
                    nodes_to_insert.append(ref_r)
            if clean_bundle is not None:
                eff_author, eff_initials = resolve_review_author(
                    cat, cls, author=author, author_by_category=author_by_category
                )
                lines, rtl = format_researcher_comment_lines(
                    f, is_tracked_rationale=False, fallback_reason=fallback_reason,
                    rtl=_detect_paragraph_direction(orig_text, default_direction)=="rtl",
                    english_category=CATEGORY_PALETTE[_palette_category(cat, cls)]["label_en"],
                )
                append_structured_comment(
                    clean_bundle,
                    cid=cid_used,
                    author=eff_author,
                    initials=eff_initials,
                    timestamp=timestamp or "2026-01-01T00:00:00Z",
                    lines=lines,
                    rtl=rtl,
                    accent_color=hex_c if mark_red and color_by_category else None,
                )
            else:
                c_el = etree.SubElement(comments_el, tag("comment"), {**k_attr, tag("author"): comment_author})
                cp = etree.SubElement(c_el, tag("p"))
                sug = f" | البديل المقترح: {f['suggestion']}" if f.get("suggestion") is not None else ""
                diff_str = ""
                dd = f.get("diacritic_diff")
                if isinstance(dd, dict) and dd.get("summary_ar"):
                    diff_str = f" | تفصيل الحركات: {dd['summary_ar']}"
                _populate_comment_paragraph(cp, f"[{f['classification']} | {lbl_ar} | {f['category']}] {f['rationale']}{sug}{diff_str}")
        else:
            nodes_to_insert = fragments

        for offset, node in enumerate(nodes_to_insert):
            p.insert(insert_at + offset, node)
        applied_ids.append(f["finding_id"])

    after_text = "".join((r.find(tag("t")).text or "") for r in p.findall(tag("r")) if r.find(tag("t")) is not None)
    if after_text != orig_text:
        raise RuntimeError("mark-red / red-comments unexpectedly modified original wording")
    return list(reversed(applied_ids)), next_cid


def _comment_citation_graph(root, graph, original_paragraphs, eligible_indices, comments, next_id, selected, author):
    if graph is None:
        return next_id, {}
    annotations, deferred, occupied = [], [], {}
    output_indices = {p: index for index, p in enumerate(root.xpath(".//w:body//w:p", namespaces=NS))}
    for group in reversed(citation_review_notes(graph)):
        group = [(instance, reason) for instance, reason in group if selected is None or instance["instance_id"] in selected]
        if not group:
            continue
        instances = [instance for instance, _ in group]
        locator = instances[0]["original_locator"]
        issue_ids = [instance["instance_id"] for instance in instances]
        index = locator["paragraph_index"]
        if locator["part"] != "word/document.xml" or index not in eligible_indices:
            deferred.append({"instance_ids": issue_ids, "original_locator": locator, "reason": "ANCHOR_OUTSIDE_PLAIN_MAIN_STORY"})
            continue
        paragraph = original_paragraphs[index]
        start, end = locator["start"], locator["end"]
        if any(start < old_end and end > old_start for old_start, old_end in occupied.setdefault(index, [])):
            deferred.append({"instance_ids":issue_ids, "original_locator":locator, "reason":"OVERLAPPING_CITATION_ANCHOR"})
            continue
        text = "".join(paragraph.xpath("./w:r/w:t/text()", namespaces=NS))
        finding = {"finding_id": ", ".join(issue_ids), "location": {"start":start, "end":end},
                   "original":text[start:end], "classification":"SCIENTIFIC_REVIEW", "category":"citation",
                   "rationale":"، ".join(reason for _, reason in group) + ". حالة دعم الادعاء غير مفحوصة."}
        cid = next_id
        _, next_id = _mark_paragraph_red_spans(paragraph, [finding], comments, next_id,
                                              mark_red=False, comment_author=author)
        output_locator = {**locator, "xml_path":paragraph.getroottree().getpath(paragraph),
                          "paragraph_index":output_indices[paragraph], "word_comment_id":cid, "page_status":"NOT_RUN"}
        for instance in instances:
            instance["review_output_locator"] = output_locator
        annotations.append({"instance_ids":issue_ids, "original_locator":locator, "review_output_locator":output_locator})
        occupied[index].append((start, end))
    return next_id, {"citation_comment_count":len(annotations),
        "manuscript_citation_graph":{**graph, "annotations":annotations[::-1], "deferred_annotations":deferred[::-1]}}


def _build_red_proposal_paragraph(text: str, *, color_hex: str = "C00000", italic: bool = False) -> etree._Element:
    """Create a non-heading RTL w:p in red #C00000 (never Heading style so TOC/LOT/LOF stay clean)."""
    p_el = etree.Element(tag("p"))
    ppr = etree.SubElement(p_el, tag("pPr"))
    etree.SubElement(ppr, tag("bidi"))
    r_el = etree.SubElement(p_el, tag("r"))
    rpr = etree.SubElement(r_el, tag("rPr"))
    etree.SubElement(rpr, tag("rtl"))
    etree.SubElement(rpr, tag("color"), {tag("val"): color_hex})
    if italic:
        etree.SubElement(rpr, tag("i"))
        etree.SubElement(rpr, tag("iCs"))
    t_el = etree.SubElement(r_el, tag("t"))
    t_el.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t_el.text = text
    return p_el


def _attach_paragraph_comment(p_el: etree._Element, comments_el: etree._Element, cid: int, author: str, comment_text: str) -> None:
    """Attach a genuine Word comment anchored across all runs of p_el without mutating text."""
    k_attr = {tag("id"): str(cid)}
    runs = p_el.findall(tag("r"))
    if runs:
        p_el.insert(p_el.index(runs[0]), etree.Element(tag("commentRangeStart"), k_attr))
        end_pos = p_el.index(runs[-1]) + 1
        p_el.insert(end_pos, etree.Element(tag("commentRangeEnd"), k_attr))
        ref_r = etree.Element(tag("r"))
        etree.SubElement(ref_r, tag("commentReference"), k_attr)
        p_el.insert(end_pos + 1, ref_r)
    else:
        p_el.append(etree.Element(tag("commentRangeStart"), k_attr))
        p_el.append(etree.Element(tag("commentRangeEnd"), k_attr))
        ref_r = etree.Element(tag("r"))
        etree.SubElement(ref_r, tag("commentReference"), k_attr)
        p_el.append(ref_r)
    c_el = etree.SubElement(comments_el, tag("comment"), {**k_attr, tag("author"): author})
    cp = etree.SubElement(c_el, tag("p"))
    _populate_comment_paragraph(cp, comment_text)


def _write_review_package(z, target, changed, removed=()):
    with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED) as out:
        for item in z.infolist():
            if item.filename not in changed and item.filename not in removed:
                out.writestr(item, z.read(item.filename))
        for name, data in changed.items():
            if name not in removed:
                out.writestr(name, data)
    with zipfile.ZipFile(target) as check:
        safe_members(check)
        if check.testzip() is not None:
            raise RuntimeError("Invalid output DOCX package")


def _require_manuscript_body(root):
    if root.xpath(".//w:body//w:bookmarkStart[@w:name=$name]", namespaces=NS, name=DIAGNOSTIC_LEGEND_BOOKMARK):
        raise ValueError("Use the original manuscript for applying edits or the approved File 2 for finalization")
    for paragraph in root.xpath(".//w:body//w:p", namespaces=NS):
        text = "".join(paragraph.xpath(".//w:t/text()", namespaces=NS))
        if is_sirag_review_block_text(text):
            raise ValueError("Use the original manuscript for applying edits or the approved File 2 for finalization")


def _finalize_applied_docx(source, target, approved, expected_sha256):
    if approved is not True or not isinstance(expected_sha256, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha256):
        raise ValueError("Finalization requires approval and the SHA-256 of the reviewed File 2")
    s = Path(source).resolve(strict=True)
    t = Path(target) if target is not None else None
    if s.suffix.lower() != ".docx" or t is None or t.suffix.lower() != ".docx" or t.exists() or t.is_symlink():
        raise ValueError("Reviewed File 2 and new DOCX target required")
    if digest(s) != expected_sha256.lower():
        raise ValueError("Source SHA-256 differs from the approved File 2")
    with zipfile.ZipFile(s) as z:
        safe_members(z)
        _require_manuscript_body(load_main(z))
        changed = {}
        removed, markers = strip_submission_markup(z, changed)
        if digest(s) != expected_sha256.lower():
            raise RuntimeError("File 2 changed during finalization")
        _write_review_package(z, t, changed, removed)
    return {
        "status": "PARTIAL", "mode": "clean-revised-copy", "deliverable_profile": "clean-revised-copy",
        "workflow_stage": "file_3_clean_final", "finalized_from_applied_copy": True,
        "source_sha256": expected_sha256.lower(), "output_sha256": digest(t), "output_path": str(t),
        "applied_count": 0, "review_comment_markers_removed": markers,
        "pending_revisions": 0, "native_rendering": "NOT_RUN",
    }


def _apply_compound_spans_docx(
    source_path: Path,
    target_path: Path,
    findings: list[dict],
    *,
    red_mode: bool = False,
    with_comments: bool = False,
    applied_was_now_comments: bool = False,
    clean_submission: bool = False,
    format_academically: bool = False,
    review_run_id: str = "P14-RUN",
    color_by_category: bool = False,
    author: str = "SIRAG",
    author_by_category: bool = False,
    legend_language: str = "auto",
    formatting_indices: set[int] | None = None,
    expected_source_sha256: str | None = None,
) -> dict:
    """Apply multi-category approved span edits in a single atomic pass while keeping per-category evidence separated.

    When `applied_was_now_comments=True` (File 2 of the 3-file Reviewer pipeline):
    - Applies edits cleanly with NO inline category colors and NO legend cover page.
    - Attaches classic Word + Modern Comments ('كان ← أصبح + السبب' or 'Was -> Now + Reason').
    - Optionally applies full academic formatting + per-paragraph RTL/LTR (`format_academically=True`).
    """
    from cross_run_review import signature, run_fragment
    from datetime import datetime, timezone
    ts_now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with zipfile.ZipFile(source_path) as z:
        safe_members(z)
        root = load_main(z)
        if applied_was_now_comments or clean_submission:
            _require_manuscript_body(root)
        paragraphs = root.xpath(".//w:body//w:p", namespaces=NS)
        doc_lang = _detect_document_language(root)
        clean_bundle = prepare_comments_parts_safe(z) if applied_was_now_comments and findings else None
        if clean_bundle is not None:
            comments_el = None
            next_cid = clean_bundle["next_id"]
            extra_parts = dict(clean_bundle["extra_parts"])
        elif with_comments:
            comments_el, next_cid, extra_parts = _prepare_comments_part(z, z.namelist())
        else:
            comments_el, next_cid, extra_parts = None, 0, {}
        by_para: dict[int, list[dict]] = {}
        for f in findings:
            by_para.setdefault(f["location"]["paragraph_index"], []).append(f)

        applied_ids = []
        notes = []
        by_category: dict[str, list[str]] = {}
        for p_idx in sorted(by_para):
            p = paragraphs[p_idx]
            for pe in list(p.findall(tag("proofErr"))):
                p.remove(pe)
            orig_text = "".join(p.xpath("./w:r/w:t/text()", namespaces=NS))
            expected_text = orig_text
            for f in sorted(by_para[p_idx], key=lambda x: x["location"]["start"], reverse=True):
                a, b = f["location"]["start"], f["location"]["end"]
                if orig_text[a:b] != f["original"]:
                    raise ValueError(f"Span text mismatch for {f['finding_id']}")
                rep = f["suggestion"]
                hex_c, strike_flag, lbl_ar = _category_style(f.get("category", "spelling"), f.get("classification", ""), color_by_category=color_by_category)
                runs = p.findall(tag("r"))
                pos = 0
                overlapping = []
                for rr in runs:
                    t_el = rr.find(tag("t"))
                    if t_el is None:
                        continue
                    v = t_el.text or ""
                    end = pos + len(v)
                    if pos < b and end > a:
                        overlapping.append((rr, v, pos, end))
                    pos = end
                if not overlapping:
                    raise ValueError(f"Unable to map runs for {f['finding_id']}")
                sigs = {signature(rr) for rr, _, _, _ in overlapping}
                if applied_was_now_comments or clean_submission:
                    if (not isinstance(rep, str) or rep == f["original"] or f["classification"] == "SCIENTIFIC_REVIEW"
                            or f["category"] in {"scientific_hedging", "methodology", "citation"}):
                        deferred_reason = "researcher_review"
                    elif len(sigs) != 1:
                        deferred_reason = "mixed_formatting_cross_run"
                    elif _fact_tokens(expected_text) != _fact_tokens(expected_text[:a] + rep + expected_text[b:]):
                        deferred_reason = "protected_fact_token_guard"
                    else:
                        deferred_reason = None
                    if deferred_reason:
                        notes.append({"finding_id": f["finding_id"], "reason": deferred_reason})
                        if clean_bundle is not None:
                            _, next_cid = _mark_paragraph_red_spans(
                                p, [f], next_cid=next_cid, mark_red=False, clean_bundle=clean_bundle,
                                author=author, author_by_category=author_by_category, timestamp=ts_now,
                                default_direction="rtl" if doc_lang == "ar" else "ltr", fallback_reason=deferred_reason,
                            )
                        continue
                if len(sigs) != 1:
                    raise ValueError(f"Mixed-formatting cross-run span refused safely for {f['finding_id']}")
                # In color-by-category review markup a struck-through deletion retains its original text.
                disp_text = f["original"] if (red_mode and color_by_category and strike_flag and rep == "") else rep
                expected_text = expected_text[:a] + disp_text + expected_text[b:]
                first_run = overlapping[0][0]
                insert_at = p.index(first_run)
                lo = overlapping[0][2]
                prefix = overlapping[0][1][: a - lo]
                suffix = overlapping[-1][1][b - overlapping[-1][2] :]
                anchor_text, anchor_run = disp_text, first_run
                if clean_bundle is not None and rep == "":
                    # Anchor an executed deletion to the nearest surviving word.
                    following = re.match(r"\s*\S+", suffix)
                    preceding = re.search(r"\S+\s*$", prefix)
                    if following:
                        anchor_text, anchor_run = following.group(), overlapping[-1][0]
                        suffix = suffix[following.end():]
                    elif preceding:
                        anchor_text = preceding.group()
                        prefix = prefix[:preceding.start()]
                for rr, _, _, _ in overlapping:
                    p.remove(rr)
                nodes = []
                if prefix:
                    nodes.append(run_fragment(first_run, prefix, mode="clean"))
                frag_mode = "red" if red_mode else "clean"
                frag_color = hex_c if (red_mode and color_by_category) else None
                frag_strike = bool(red_mode and color_by_category and strike_flag)
                if clean_bundle is not None:
                    cid = next_cid
                    next_cid += 1
                    k_attr = {tag("id"): str(cid)}
                    nodes.append(etree.Element(tag("commentRangeStart"), k_attr))
                    if anchor_text:
                        nodes.append(run_fragment(anchor_run, anchor_text, mode="clean"))
                    nodes.append(etree.Element(tag("commentRangeEnd"), k_attr))
                    ref_r = etree.Element(tag("r"))
                    etree.SubElement(ref_r, tag("commentReference"), k_attr)
                    nodes.append(ref_r)
                    p_is_rtl = _detect_paragraph_direction(orig_text, default_dir="rtl" if doc_lang == "ar" else "ltr") == "rtl"
                    c_author, c_initials = resolve_review_author(f.get("category", "style"), f.get("classification", ""), author=author, author_by_category=author_by_category)
                    if p_is_rtl:
                        now_disp = "حُذف" if rep == "" else rep
                        c_lines = [
                            (f"تعديل مُنفَّذ — {lbl_ar}", ""),
                            ("كان ← أصبح: ", f"«{f['original']}» ← «{now_disp}»"),
                            ("السبب: ", sanitize_researcher_rationale(str(f.get("rationale", "")))),
                        ]
                    else:
                        cat_en = CATEGORY_PALETTE.get(f.get("category", "style"), {}).get("label_en", f.get("category", "style"))
                        now_disp = "[deleted]" if rep == "" else rep
                        c_lines = [
                            (f"Applied Edit — {cat_en}", ""),
                            ("Was -> Now: ", f"\"{f['original']}\" -> \"{now_disp}\""),
                            ("Reason: ", sanitize_researcher_rationale(str(f.get("rationale", "")))),
                        ]
                    append_structured_comment(clean_bundle, cid=cid, author=c_author, initials=c_initials, timestamp=ts_now, lines=c_lines, rtl=p_is_rtl)
                elif comments_el is not None:
                    cid = next_cid
                    next_cid += 1
                    k_attr = {tag("id"): str(cid)}
                    nodes.append(etree.Element(tag("commentRangeStart"), k_attr))
                    if disp_text:
                        nodes.append(run_fragment(first_run, disp_text, mode=frag_mode, color_hex=frag_color, strike=frag_strike))
                    nodes.append(etree.Element(tag("commentRangeEnd"), k_attr))
                    ref_r = etree.Element(tag("r"))
                    etree.SubElement(ref_r, tag("commentReference"), k_attr)
                    nodes.append(ref_r)
                    c_el = etree.SubElement(comments_el, tag("comment"), {**k_attr, tag("author"): f"SIRAG ({review_run_id})"})
                    cp = etree.SubElement(c_el, tag("p"))
                    diff_note = ""
                    dd = f.get("diacritic_diff")
                    if isinstance(dd, dict) and dd.get("summary_ar"):
                        diff_note = f" | تفصيل الحركات: {dd['summary_ar']}"
                    sugg_disp = "حذف الحشو" if rep == "" else rep
                    _populate_comment_paragraph(cp, f"[{f['finding_id']} | {lbl_ar} | {f['category']} | {f['rule_id']}] الأصل: «{f['original']}» ← التصحيح: «{sugg_disp}» | السبب: {f['rationale']}{diff_note}")
                else:
                    if disp_text:
                        nodes.append(run_fragment(first_run, disp_text, mode=frag_mode, color_hex=frag_color, strike=frag_strike))
                if suffix:
                    nodes.append(run_fragment(first_run, suffix, mode="clean"))
                for off, node in enumerate(nodes):
                    p.insert(insert_at + off, node)
                applied_ids.append(f["finding_id"])
                by_category.setdefault(f["category"], []).append(f["finding_id"])

            after_text = "".join(p.xpath("./w:r/w:t/text()", namespaces=NS))
            if after_text != expected_text:
                raise RuntimeError(f"Post-edit readback mismatch at paragraph {p_idx}")
            if _fact_tokens(orig_text) != _fact_tokens(after_text):
                raise ValueError(f"Protected numeric/URL/DOI token changed at paragraph {p_idx}")

        if red_mode and color_by_category:
            _prepend_legend_block(root, findings, legend_language=legend_language)
        citations_normalized_count = 0
        if not red_mode:
            citations_normalized_count, _ = normalize_colored_citations_to_black(
                root, track_rpr_change=False, paragraph_indices=formatting_indices)
        formatting_summary = None
        if format_academically:
            formatting_summary = _apply_academic_docx_formatting_in_place(root, paragraph_indices=formatting_indices)
        changed = {"word/document.xml": etree.tostring(root, encoding="UTF-8", xml_declaration=True, standalone=True), **extra_parts}
        if clean_bundle is not None and (applied_ids or notes):
            changed["word/comments.xml"] = etree.tostring(clean_bundle["comments"], encoding="UTF-8", xml_declaration=True, standalone=True)
            if clean_bundle["comments_ext"] is not None:
                changed["word/commentsExtended.xml"] = etree.tostring(clean_bundle["comments_ext"], encoding="UTF-8", xml_declaration=True, standalone=True)
            if clean_bundle["comments_ids"] is not None:
                changed["word/commentsIds.xml"] = etree.tostring(clean_bundle["comments_ids"], encoding="UTF-8", xml_declaration=True, standalone=True)
            changed.update(_update_settings_for_native_review(z, enable_track_revisions=False, enable_modern_comment_compat=True))
        elif comments_el is not None:
            changed["word/comments.xml"] = etree.tostring(comments_el, encoding="UTF-8", xml_declaration=True, standalone=True)
        removed, markers = strip_submission_markup(z, changed) if clean_submission else (set(), 0)
        source_digest = digest(source_path)
        if expected_source_sha256 is not None and source_digest != expected_source_sha256:
            raise RuntimeError("Original manuscript changed during review output assembly")
        _write_review_package(z, target_path, changed, removed)

    return {
        "status": "PARTIAL",
        "source_sha256": source_digest,
        "output_path": str(target_path),
        "output_sha256": digest(target_path),
        "applied_count": len(applied_ids),
        "applied_ids": applied_ids,
        **({"deferred_findings": notes, "deferred_count": len(notes)} if applied_was_now_comments or clean_submission else {}),
        **({"review_comment_markers_removed": markers, "pending_revisions": 0} if clean_submission else {}),
        "citations_normalized_to_black_count": citations_normalized_count,
        **({"academic_formatting": formatting_summary} if formatting_summary is not None else {}),
        "category_evidence_summary": {cat: {"count": len(ids), "finding_ids": ids} for cat, ids in sorted(by_category.items())},
        "native_rendering": "NOT_RUN",
    }


def run_unified_review(
    source,
    mode="audit",
    target=None,
    categories=None,
    finding_ids=None,
    include_style=False,
    approved=False,
    protected_terms=None,
    skip_paragraph_indices=None,
    extra_findings=None,
    paragraph_indices=None,
    expected_sha256=None,
    review_run_id="SIRAG-P14",
    diacritization_mode=None,
    diacritization_backend="auto",
    color_by_category=False,
    categorized_report=None,
    alkp_mode="OFF",
    diacritization_proposed_paragraphs=None,
    author="SIRAG",
    author_by_category=False,
    attach_rationale_comments=True,
    review_manifest=None,
    track_categories=None,
    format_academically=False,
    legend_language="auto",
    finalize_applied=False,
):
    if mode not in SUPPORTED_REVIEW_MODES:
        raise ValueError(f"Unsupported review mode: {mode}")
    if finalize_applied:
        if mode != "clean-revised-copy" or any((categories, finding_ids, paragraph_indices, skip_paragraph_indices,
                                                extra_findings, diacritization_mode, format_academically, categorized_report)):
            raise ValueError("File 2 finalization accepts no new review or formatting instructions")
        return _finalize_applied_docx(source, target, approved, expected_sha256)
    if mode == "decision-audit":
        if target is not None:
            raise ValueError("decision-audit is read-only and does not accept a target path")
        return {
            "mode": "decision-audit",
            **audit_reviewed_docx_decisions(source, manifest_path=review_manifest),
        }
    if Path(source).suffix.lower() in {".pdf", ".md", ".markdown"}:
        if mode != "audit" or set(categories or ()) != {"citation"} or target is not None or paragraph_indices is not None or skip_paragraph_indices:
            raise ValueError("PDF and Markdown support read-only, whole-document citation audit")
        graph = audit_text_document_citations(source, expected_sha256)
        return {"mode":"audit", "status":graph["status"], "source_sha256":graph["source_sha256"],
                "manuscript_citation_graph":graph, "native_rendering":"NOT_RUN"}
    if mode != "audit" and paragraph_indices is not None and expected_sha256 is None:
        raise ValueError("A scoped output requires the SHA-256 of the reviewed source")
    if mode != "audit" and diacritization_mode is not None and expected_sha256 is None:
        raise ValueError("Diacritization output requires the SHA-256 of the reviewed source")
    audit = audit_docx(
        source,
        categories=categories,
        protected_terms=protected_terms,
        skip_paragraph_indices=skip_paragraph_indices,
        extra_findings=extra_findings,
        paragraph_indices=paragraph_indices,
        expected_sha256=expected_sha256,
        diacritization_mode=diacritization_mode,
        diacritization_backend=diacritization_backend,
        alkp_mode=alkp_mode,
        diacritization_proposed_paragraphs=diacritization_proposed_paragraphs,
    )
    categorized_report_written = None
    if categorized_report is not None:
        cr_path = Path(categorized_report)
        if cr_path.exists() or cr_path.is_symlink():
            raise ValueError(f"New non-existing path required for categorized report: {cr_path}")
        if cr_path.suffix.lower() == ".json":
            payload_cr = json.dumps({"source_sha256": audit["source_sha256"], "findings": audit["findings"], "markdown": build_categorized_report_markdown(audit)}, ensure_ascii=False, indent=2)
        else:
            payload_cr = build_categorized_report_markdown(audit)
        with cr_path.open("x", encoding="utf-8") as cr_fh:
            cr_fh.write(payload_cr)
        categorized_report_written = str(cr_path)
    if mode == "audit":
        res_aud = {"mode": "audit", **audit}
        if categorized_report_written:
            res_aud["categorized_report_path"] = categorized_report_written
        return res_aud

    if target is None:
        raise ValueError("Target output path required for non-audit output mode")
    s = Path(source).resolve(strict=True)
    if digest(s) != audit["source_sha256"]:
        raise RuntimeError("Source changed after review audit")
    t = Path(target)
    if t.exists() or t.is_symlink() or t.resolve() == s:
        raise ValueError("New non-existing output path required; never overwrite original")

    selected_set = set(finding_ids) if finding_ids is not None else None
    citation_graph = audit.get("manuscript_citation_graph")
    citation_report = {"manuscript_citation_graph": citation_graph} if citation_graph is not None else {}
    eligible_findings = []
    formatting_indices = None
    if paragraph_indices is not None or skip_paragraph_indices:
        formatting_indices = set(paragraph_indices if paragraph_indices is not None else range(audit["paragraphs_total"]))
        formatting_indices.difference_update(skip_paragraph_indices or ())
    for f in audit["findings"]:
        if selected_set is not None:
            if f["finding_id"] in selected_set:
                eligible_findings.append(f)
        else:
            if (
                f["classification"] in ("CONFIRMED_ERROR", "LIKELY_ERROR", "SCIENTIFIC_REVIEW")
                or f["category"] in ("redundancy", "padding", "digression", "scientific_hedging")
                or (diacritization_mode is not None and f["category"] == "diacritization")
                or (include_style and f["classification"] == "STYLE_SUGGESTION")
            ):
                eligible_findings.append(f)

    if mode == "annotated-full-copy":
        if t.suffix.lower() != ".docx":
            raise ValueError("DOCX output path required for annotated-full-copy")
        with zipfile.ZipFile(s) as z:
            safe_members(z)
            root = load_main(z)
            paragraphs = root.xpath(".//w:body//w:p", namespaces=NS)
            citation_eligible = set(_eligible_paragraphs(root)[1]) if citation_graph is not None else set()
            comments_el, next_cid, extra_parts = _prepare_comments_part(z, z.namelist())
            by_para = {}
            for f in eligible_findings:
                by_para.setdefault(f["location"]["paragraph_index"], []).append(f)

            inserted_records = []
            # Process bottom-up so original paragraph indices stay exact while inserting below each target paragraph
            cumulative_shift = 0
            para_shifts = {}
            for p_idx in sorted(by_para):
                para_shifts[p_idx] = cumulative_shift
                cumulative_shift += 2  # 1 proposal line + 1 reason/evidence line

            for p_idx in sorted(by_para, reverse=True):
                p = paragraphs[p_idx]
                orig_text = "".join(p.xpath("./w:r/w:t/text()", namespaces=NS))
                group = by_para[p_idx]
                # Idempotency check: skip if next sibling is already a SIRAG review block
                nxt = p.getnext()
                if nxt is not None and nxt.tag == tag("p"):
                    nxt_txt = "".join(nxt.xpath(".//w:t/text()", namespaces=NS))
                    if is_sirag_review_block_text(nxt_txt):
                        continue

                # Build full coherent proposed paragraph preserving all untouched parts
                replaceable_group = [f for f in group if isinstance(f.get("suggestion"), str) and f["suggestion"] != f["original"]]
                issue_ids = [f["finding_id"] for f in group]
                id_tag = ", ".join(issue_ids)
                cats_in_para = sorted({f["category"] for f in group})
                is_delete_prop = any(f.get("recommended_action") == "DELETE" for f in group)
                is_missing_data = any(f.get("finding_status") == "AUTHOR_INPUT_REQUIRED" and not isinstance(f.get("suggestion"), str) for f in group)

                if is_delete_prop:
                    proposal_line = f"[مقترح حذف — لم يُنفَّذ — {id_tag}] يبقى الأصل في النسخة التشخيصية؛ لا يُحذف إلا بموافقة صريحة."
                elif is_missing_data and not replaceable_group:
                    proposal_line = f"[ملاحظة استكمال بيانات — {id_tag}] يلزم استكمال الدليل أو المصدر قبل تقديم بديل نصي."
                elif replaceable_group:
                    proposed_full = orig_text
                    for f in sorted(replaceable_group, key=lambda x: x["location"]["start"], reverse=True):
                        a, b = f["location"]["start"], f["location"]["end"]
                        proposed_full = proposed_full[:a] + f["suggestion"] + proposed_full[b:]
                    proposed_full = re.sub(r"\s{2,}", " ", proposed_full).strip()
                    label = "مقترح اختصار" if any(c in ("redundancy", "padding", "digression") for c in cats_in_para) else "صياغة مقترحة"
                    proposal_line = f"[{label} — {id_tag}] {proposed_full}"
                else:
                    proposal_line = f"[تنبيه علمي/دلالي — لم تُبدَّل الصياغة — {id_tag}] {group[0]['rationale']}"

                reasons = "؛ ".join(f"{f['finding_id']} ({f['category']}/{f['rule_id']}): {f['rationale']}" for f in group)
                reason_line = f"السبب والدليل: {reasons}"

                dom_cat = cats_in_para[0] if len(cats_in_para) == 1 else "style"
                prop_hex, _, _ = _category_style(dom_cat, group[0].get("classification", ""), color_by_category=color_by_category)
                p_prop = _build_red_proposal_paragraph(proposal_line, color_hex=prop_hex if color_by_category else "C00000", italic=False)
                p_reason = _build_red_proposal_paragraph(reason_line, color_hex="DB2777" if color_by_category else "8B0000", italic=True)
                p.addnext(p_reason)
                p.addnext(p_prop)

                cid = next_cid
                next_cid += 1
                comment_body = f"{id_tag} | فئات: {', '.join(cats_in_para)} | {reasons}"
                _attach_paragraph_comment(p, comments_el, cid, f"SIRAG ({review_run_id})", comment_body)

                inserted_records.append({
                    "issue_ids": issue_ids,
                    "categories": cats_in_para,
                    "original_locator": {
                        "paragraph_index": p_idx,
                        "paragraph_id": f"P{p_idx:03d}",
                        "page_number_status": "رقم الصفحة غير متحقق",
                    },
                    "review_output_locator": {
                        "original_paragraph_index_in_review": p_idx + para_shifts[p_idx],
                        "proposal_paragraph_index_in_review": p_idx + para_shifts[p_idx] + 1,
                        "comment_id": cid,
                        "page_number_status": "رقم الصفحة غير متحقق",
                    },
                    "proposal_preview": proposal_line[:240],
                })

            inserted_records.reverse()
            _, citation_report = _comment_citation_graph(root, citation_graph, paragraphs, citation_eligible,
                comments_el, next_cid, selected_set, f"SIRAG ({review_run_id})")
            if color_by_category:
                _prepend_legend_block(root, eligible_findings)
            doc_bytes = etree.tostring(root, encoding="UTF-8", xml_declaration=True, standalone=True)
            changed = {
                "word/document.xml": doc_bytes,
                "word/comments.xml": etree.tostring(comments_el, encoding="UTF-8", xml_declaration=True, standalone=True),
                **extra_parts,
            }
            with zipfile.ZipFile(t, "x", compression=zipfile.ZIP_DEFLATED) as out:
                for item in z.infolist():
                    if item.filename not in changed:
                        out.writestr(item, z.read(item.filename))
                for fname, payload in changed.items():
                    out.writestr(fname, payload)

        with zipfile.ZipFile(t) as check_z:
            if check_z.testzip() is not None:
                raise RuntimeError("Invalid output DOCX package")

        cat_summary = {}
        for f in eligible_findings:
            cat_summary.setdefault(f["category"], []).append(f["finding_id"])

        return {
            "status": "PARTIAL",
            "mode": "annotated-full-copy",
            "deliverable_profile": "annotated-full-copy",
            "review_run_id": review_run_id,
            "color_by_category": color_by_category,
            **({"categorized_report_path": categorized_report_written} if categorized_report_written else {}),
            "source_sha256": audit["source_sha256"],
            "output_path": str(t),
            "output_sha256": digest(t),
            "original_text_preserved": True,
            "annotated_paragraphs_count": len(inserted_records),
            "annotations": inserted_records,
            **citation_report,
            "category_evidence_summary": {k: {"count": len(v), "finding_ids": v} for k, v in sorted(cat_summary.items())},
            "unreviewed_parts": audit["unreviewed_parts"],
            "paragraphs_excluded": audit["paragraphs_excluded"],
            "native_rendering": "NOT_RUN",
            "limitations": "Full original document preserved in black; non-heading red #C00000 proposals & Word comments inserted below each target paragraph. Page numbers require native Word/PDF rendering.",
        }

    if mode == "comments-only":
        if t.suffix.lower() != ".docx":
            raise ValueError("DOCX output path required for comments-only")
        with zipfile.ZipFile(s) as z:
            safe_members(z)
            root = load_main(z)
            paragraphs = root.xpath(".//w:body//w:p", namespaces=NS)
            citation_eligible = set(_eligible_paragraphs(root)[1]) if citation_graph is not None else set()
            comments_el, next_cid, extra_parts = _prepare_comments_part(z, z.namelist())
            commented_ids = []
            for f in eligible_findings:
                p = paragraphs[f["location"]["paragraph_index"]]
                cid = next_cid
                next_cid += 1
                sug = f" | البديل المقترح: {f['suggestion']}" if f.get("suggestion") is not None else ""
                _attach_paragraph_comment(p, comments_el, cid, f"SIRAG ({review_run_id})", f"[{f['finding_id']} | {f['finding_status']} | {f['category']}] {f['rationale']}{sug}")
                commented_ids.append(f["finding_id"])
            _, citation_report = _comment_citation_graph(root, citation_graph, paragraphs, citation_eligible,
                comments_el, next_cid, selected_set, f"SIRAG ({review_run_id})")
            changed = {
                "word/document.xml": etree.tostring(root, encoding="UTF-8", xml_declaration=True, standalone=True),
                "word/comments.xml": etree.tostring(comments_el, encoding="UTF-8", xml_declaration=True, standalone=True),
                **extra_parts,
            }
            with zipfile.ZipFile(t, "x", compression=zipfile.ZIP_DEFLATED) as out:
                for item in z.infolist():
                    if item.filename not in changed:
                        out.writestr(item, z.read(item.filename))
                for fname, payload in changed.items():
                    out.writestr(fname, payload)
        return {
            "status": "PARTIAL",
            "mode": "comments-only",
            "deliverable_profile": "comments-only",
            **({"categorized_report_path": categorized_report_written} if categorized_report_written else {}),
            "source_sha256": audit["source_sha256"],
            "output_path": str(t),
            "output_sha256": digest(t),
            "original_text_preserved": True,
            "commented_count": len(commented_ids),
            "commented_finding_ids": commented_ids,
            **citation_report,
            "word_actionability_note": "Passive comments-only mode: clicking Reply or Resolve in Microsoft Word does not edit manuscript text. Use mode='track-and-comments' for native Word Accept/Reject Track Changes.",
            "native_rendering": "NOT_RUN",
        }

    if mode in ("mark-red", "red-comments"):
        if t.suffix.lower() != ".docx":
            raise ValueError("DOCX output path required")
        diagnostic = mode == "red-comments"
        effective_author = "Reviewer" if diagnostic and not (color_by_category or author_by_category) and author == "SIRAG" else author
        color_by_category = diagnostic or color_by_category
        with zipfile.ZipFile(s) as z:
            safe_members(z)
            root = load_main(z)
            if diagnostic:
                _require_manuscript_body(root)
            paragraphs = root.xpath(".//w:body//w:p", namespaces=NS)
            clean_bundle = prepare_comments_parts_safe(z) if diagnostic and eligible_findings else None
            next_cid = clean_bundle["next_id"] if clean_bundle else 0
            extra_parts = clean_bundle["extra_parts"] if clean_bundle else {}
            from datetime import datetime, timezone
            ts_now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            by_para = {}
            for f in eligible_findings:
                by_para.setdefault(f["location"]["paragraph_index"], []).append(f)
            marked_ids = []
            default_direction = "rtl" if _detect_document_language(root) == "ar" else "ltr"
            for p_idx in sorted(by_para):
                ids_done, next_cid = _mark_paragraph_red_spans(
                    paragraphs[p_idx],
                    by_para[p_idx],
                    next_cid=next_cid,
                    color_by_category=color_by_category,
                    clean_bundle=clean_bundle,
                    author=effective_author,
                    author_by_category=author_by_category,
                    timestamp=ts_now,
                    default_direction=default_direction,
                )
                marked_ids.extend(ids_done)
            legend_offset = 0
            if diagnostic:
                legend_offset = _prepend_diagnostic_color_key(root)
            elif color_by_category and marked_ids:
                _prepend_legend_block(root, eligible_findings, is_track_mode=False, legend_language=legend_language)
            doc_bytes = etree.tostring(root, encoding="UTF-8", xml_declaration=True, standalone=True)
            changed = {"word/document.xml": doc_bytes, **extra_parts}
            if clean_bundle is not None and marked_ids:
                changed["word/comments.xml"] = etree.tostring(clean_bundle["comments"], encoding="UTF-8", xml_declaration=True, standalone=True)
                if clean_bundle["comments_ext"] is not None:
                    changed["word/commentsExtended.xml"] = etree.tostring(clean_bundle["comments_ext"], encoding="UTF-8", xml_declaration=True, standalone=True)
                if clean_bundle["comments_ids"] is not None:
                    changed["word/commentsIds.xml"] = etree.tostring(clean_bundle["comments_ids"], encoding="UTF-8", xml_declaration=True, standalone=True)
            if digest(s) != audit["source_sha256"]:
                raise RuntimeError("Original manuscript changed during diagnostic output assembly")
            _write_review_package(z, t, changed)
        return {
            "status": "PARTIAL",
            "mode": mode,
            "color_by_category": color_by_category,
            **({"legend_language": "ar-en", "legend_categories": list(CATEGORY_PALETTE),
                "legend_paragraph_offset": legend_offset} if diagnostic else {}),
            **({"categorized_report_path": categorized_report_written} if categorized_report_written else {}),
            "source_sha256": audit["source_sha256"],
            "output_path": str(t),
            "output_sha256": digest(t),
            "original_text_preserved": True,
            "marked_count": len(marked_ids),
            "marked_finding_ids": marked_ids,
            **citation_report,
            "unreviewed_parts": audit["unreviewed_parts"],
            "paragraphs_excluded": audit["paragraphs_excluded"],
            "native_rendering": "NOT_RUN",
            "word_actionability_note": "Passive visual/comment mode: clicking Reply or Resolve in Microsoft Word does not edit manuscript text. Use mode='track-and-comments' for native Word Accept/Reject Track Changes.",
            "limitations": ("The fixed bilingual diagnostic key precedes the manuscript. Review annotations preserve original wording. Verify pagination in the intended editor."
                            if diagnostic else "Visual marks preserve original wording. Verify pagination in the intended editor."),
        }

    if mode == "applied-formatted-comments":
        if approved is not True or t.suffix.lower() != ".docx":
            raise ValueError("Explicit approved=True and new DOCX target required for applied-formatted-comments")
        res = _apply_compound_spans_docx(
            s,
            t,
            eligible_findings,
            red_mode=False,
            with_comments=False,
            applied_was_now_comments=True,
            format_academically=True,
            review_run_id=review_run_id,
            color_by_category=False,
            author=author,
            author_by_category=author_by_category,
            legend_language=legend_language,
            formatting_indices=formatting_indices,
            expected_source_sha256=audit["source_sha256"],
        )
        if categorized_report_written:
            res["categorized_report_path"] = categorized_report_written
        return {
            "mode": "applied-formatted-comments",
            "workflow_stage": "file_2_applied_formatted_comments",
            "deliverable_profile": "applied-formatted-comments",
            "inline_colors_present": False,
            "comments_format": "was_to_now",
            "contains_sirag_proposals": False,
            **citation_report,
            **({"diacritization_review": audit["diacritization_review"]} if "diacritization_review" in audit else {}),
            **res,
        }

    if mode in ("corrected-copy", "clean-revised-copy", "red-corrected-copy"):
        if approved is not True or t.suffix.lower() != ".docx":
            raise ValueError(f"Explicit approved=True and new DOCX target required for {mode}")
        replaceable = [f for f in eligible_findings if isinstance(f.get("suggestion"), str) and f["suggestion"] != f["original"]]
        if not replaceable and mode != "clean-revised-copy":
            raise ValueError("No eligible replacement edits found within requested selection")
        distinct_cats = sorted({f["category"] for f in replaceable})
        if mode == "corrected-copy" and not format_academically and len(distinct_cats) == 1 and distinct_cats[0] in CATS:
            first_cat = distinct_cats[0]
            edits_payload = [{
                "id": f["finding_id"],
                "paragraph_index": f["location"]["paragraph_index"],
                "start": f["location"]["start"],
                "end": f["location"]["end"],
                "original": f["original"],
                "replacement": f["suggestion"],
                "rationale": f["rationale"],
                "meaning_reviewed": True,
            } for f in replaceable]
            res = apply_spans(str(s), str(t), {
                "approved": True,
                "source_sha256": audit["source_sha256"],
                "category": first_cat,
                "mode": "clean",
                "edits": edits_payload,
            })
            return {
                "mode": mode,
                "deliverable_profile": "clean-revised-copy",
                "applied_count": len(edits_payload),
                "category_evidence_summary": {first_cat: {"count": len(edits_payload), "finding_ids": [e["id"] for e in edits_payload]}},
                **citation_report,
                **res,
            }
        # Compound multi-category single pass (F-04) or red-corrected-copy / clean-revised-copy (File 3)
        res = _apply_compound_spans_docx(
            s,
            t,
            eligible_findings if mode == "clean-revised-copy" else replaceable,
            red_mode=(mode == "red-corrected-copy"),
            with_comments=(mode == "red-corrected-copy"),
            clean_submission=(mode == "clean-revised-copy"),
            format_academically=bool(format_academically and mode != "red-corrected-copy"),
            review_run_id=review_run_id,
            color_by_category=color_by_category,
            legend_language=legend_language,
            formatting_indices=formatting_indices,
            expected_source_sha256=audit["source_sha256"],
        )
        if categorized_report_written:
            res["categorized_report_path"] = categorized_report_written
        return {
            "mode": mode,
            "deliverable_profile": "red-corrected-copy" if mode == "red-corrected-copy" else "clean-revised-copy",
            "contains_sirag_proposals": False,
            **citation_report,
            **({"diacritization_review":audit["diacritization_review"]} if "diacritization_review" in audit else {}),
            **res,
        }

    if mode == "track-and-comments":
        if t.suffix.lower() != ".docx":
            raise ValueError("DOCX target required for track-and-comments mode")
        res = apply_native_word_review(
            s,
            t,
            eligible_findings,
            hybrid=True,
            attach_rationale_comments=attach_rationale_comments,
            author=author,
            author_by_category=author_by_category,
            track_categories=set(track_categories) if track_categories is not None else None,
            review_run_id=review_run_id,
            manifest_path=review_manifest,
            citation_graph=citation_graph,
            selected_citation_ids=selected_set,
            color_by_category=color_by_category,
            category_palette=CATEGORY_PALETTE,
            legend_builder=_prepend_legend_block,
            format_document=(lambda root: _apply_academic_docx_formatting_in_place(root, paragraph_indices=formatting_indices))
            if format_academically else None,
            paragraph_indices=formatting_indices,
        )
        if categorized_report_written:
            res["categorized_report_path"] = categorized_report_written
        if "diacritization_review" in audit:
            res["diacritization_review"] = audit["diacritization_review"]
        return {**citation_report, **res}

    if mode == "track":
        if approved is not True or t.suffix.lower() != ".docx":
            raise ValueError("Explicit approved=True and new DOCX target required for track mode")
        replaceable = [f for f in eligible_findings if isinstance(f.get("suggestion"), str) and f["suggestion"] != f["original"]]
        if not replaceable:
            raise ValueError("No eligible replacement findings for Track Changes")
        res = apply_native_word_review(
            s,
            t,
            replaceable,
            hybrid=False,
            attach_rationale_comments=attach_rationale_comments,
            author=author,
            author_by_category=author_by_category,
            track_categories=set(track_categories) if track_categories is not None else None,
            review_run_id=review_run_id,
            manifest_path=review_manifest,
            color_by_category=color_by_category,
            category_palette=CATEGORY_PALETTE,
            legend_builder=_prepend_legend_block,
            paragraph_indices=formatting_indices,
        )
        if res["tracked_count"] == 0:
            raise ValueError("No eligible edits available for Track Changes")
        if categorized_report_written:
            res["categorized_report_path"] = categorized_report_written
        if "diacritization_review" in audit:
            res["diacritization_review"] = audit["diacritization_review"]
        return {
            "skipped_cross_run_or_multi": [x.get("finding_id") for x in res.get("skipped_items", [])],
            **citation_report,
            **res,
        }

    # corrected-paragraphs mode
    if approved is not True or t.suffix.lower() not in (".docx", ".html", ".json"):
        raise ValueError("Explicit approved=True and .docx/.html/.json target required for corrected-paragraphs")
    with zipfile.ZipFile(s) as z:
        body_ps = load_main(z).xpath(".//w:body//w:p", namespaces=NS)
    by_p = {}
    for f in eligible_findings:
        if isinstance(f.get("suggestion"), str) and f["suggestion"] != f["original"]:
            by_p.setdefault(f["location"]["paragraph_index"], []).append(f)
    rows = []
    for order_i, p_idx in enumerate(sorted(by_p)):
        orig = "".join(body_ps[p_idx].xpath("./w:r/w:t/text()", namespaces=NS))
        rep = orig
        for f in sorted(by_p[p_idx], key=lambda x: x["location"]["start"], reverse=True):
            a, b = f["location"]["start"], f["location"]["end"]
            rep = rep[:a] + f["suggestion"] + rep[b:]
        direction = "rtl" if re.search(r"[\u0600-\u06ff]", orig) else "ltr"
        p_cats = [f.get("category", "paragraph") for f in by_p[p_idx]]
        dom_cat = p_cats[0] if len(set(p_cats)) == 1 and p_cats[0] in ap.LANGUAGE else "paragraph"
        rows.append({"id": f"P{p_idx:03d}", "order": order_i, "category": dom_cat, "direction": direction, "original": orig, "replacement": rep})
    prepared = ap.prepare(rows)
    if t.suffix.lower() == ".docx":
        ap.as_docx(prepared, t, color_by_category=color_by_category)
    elif t.suffix.lower() == ".html":
        with t.open("x", encoding="utf-8") as f_out:
            f_out.write(ap.as_html(prepared, color_by_category=color_by_category))
    else:
        with t.open("x", encoding="utf-8") as f_out:
            f_out.write(json.dumps(prepared, ensure_ascii=False, indent=2))
    res_cp = {"status": "PARTIAL", "mode": "corrected-paragraphs", "source_sha256": audit["source_sha256"], "output_path": str(t), "paragraphs_written": len(prepared), **citation_report}
    if categorized_report_written:
        res_cp["categorized_report_path"] = categorized_report_written
    return res_cp


def evaluate_precision_recall(cases, categories=None):
    """Evaluate labeled text fixtures cleanly without fabricating accuracy metrics."""
    tp = fp = fn = 0
    details = []
    for case in cases:
        text = case["text"]
        expected = {(x["original"], x["classification"]) for x in case.get("expected", [])}
        findings, _ = analyze_paragraph_text(text, p_index=0, categories=categories)
        predicted = {(f["original"], f["classification"]) for f in findings}
        case_tp = len(expected & predicted)
        case_fp = len(predicted - expected)
        case_fn = len(expected - predicted)
        tp += case_tp
        fp += case_fp
        fn += case_fn
        details.append({"id": case.get("id"), "tp": case_tp, "fp": sorted(predicted - expected), "fn": sorted(expected - predicted)})
    precision = round(tp / (tp + fp), 4) if (tp + fp) else None
    recall = round(tp / (tp + fn), 4) if (tp + fn) else None
    return {"cases": len(cases), "tp": tp, "fp": fp, "fn": fn, "precision": precision, "recall": recall, "details": details}


def evaluate_review_spans(cases):
    """Measure exact span/category and optional correction matches on an annotated corpus."""
    categories = ("spelling", "grammar", "punctuation", "style")
    if not isinstance(cases, list) or not cases or len(cases) > 5000:
        raise ValueError("Expected 1–5000 annotated cases")
    totals = {category: {"tp": 0, "fp": 0, "fn": 0} for category in categories}
    corrections = {category: {"expected": 0, "exact": 0, "wrong": 0, "undetected": 0} for category in categories}
    clean_cases = 0
    clean_cases_with_alerts = 0
    ids = set()
    details = []
    for case in cases:
        ident, text, labels = case["id"], case["text"], case["labels"]
        if not isinstance(ident, str) or not ident or ident in ids or not isinstance(text, str) or not isinstance(labels, list):
            raise ValueError("Unique case ID, text and explicit labels required")
        ids.add(ident)
        expected = set()
        expected_corrections = {}
        for label in labels:
            fragment, category = label["text"], label["category"]
            occurrence = label.get("occurrence")
            if not isinstance(fragment, str) or not fragment or category not in categories:
                raise ValueError("A nonempty fragment and a supported category are required")
            matches = list(re.finditer(re.escape(fragment), text))
            if occurrence is None and len(matches) == 1:
                occurrence = 1
            if type(occurrence) is not int or not 1 <= occurrence <= len(matches):
                raise ValueError("An unambiguous annotated occurrence is required in " + ident)
            key = (*matches[occurrence - 1].span(), category)
            if key in expected:
                raise ValueError("Duplicate label in " + ident)
            expected.add(key)
            if "replacement" in label:
                value = label["replacement"]
                if value is not None and not isinstance(value, str):
                    raise ValueError("A replacement must be a string or null")
                expected_corrections[key] = value
        findings, _ = analyze_paragraph_text(text, categories=categories)
        proposals = {(row["location"]["start"], row["location"]["end"], row["category"]): row["suggestion"] for row in findings}
        detected = set(proposals)
        if not expected:
            clean_cases += 1
            clean_cases_with_alerts += bool(detected)
        mismatches = []
        for span, replacement in expected_corrections.items():
            a, b, category = span
            counters = corrections[category]
            counters["expected"] += 1
            if span not in proposals:
                counters["undetected"] += 1
            elif proposals[span] == replacement:
                counters["exact"] += 1
            else:
                counters["wrong"] += 1
                mismatches.append({"start": a, "end": b, "category": category, "expected": replacement, "suggested": proposals[span]})
        parts = {"tp": expected & detected, "fp": detected - expected, "fn": expected - detected}
        for key, spans in parts.items():
            for _, _, category in spans:
                totals[category][key] += 1
        details.append({"id": ident, "replacement_mismatches": mismatches, **{
            key: [{"start": a, "end": b, "category": cat, "text": text[a:b]} for a, b, cat in sorted(spans)]
            for key, spans in parts.items() if key != "tp"
        }})
    f0_5_by_category = {}
    for category, counts in totals.items():
        tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]
        counts["precision"] = round(tp / (tp + fp), 4) if tp + fp else None
        counts["recall"] = round(tp / (tp + fn), 4) if tp + fn else None
        weighted = 5 * tp + 4 * fp + fn
        f0_5_by_category[category] = round(5 * tp / weighted, 4) if weighted else None
    return {"status": "BENCHMARK_FIXTURE_ONLY", "cases": len(cases), "by_category": totals,
            "exact_span_f0_5_by_category": f0_5_by_category,
            "clean_case_evaluation": {
                "cases": clean_cases,
                "cases_with_alerts": clean_cases_with_alerts,
                "rate": round(clean_cases_with_alerts / clean_cases, 4) if clean_cases else None,
            },
            "replacement_by_category": corrections, "details": details}


def evaluate_m2_corpus(corpus):
    """Compare local spelling and grammar proposals with single-annotator M2 edits."""
    blocks = re.split(r"\n[ \t]*\n", corpus.strip())
    if not 1 <= len(blocks) <= 5000:
        raise ValueError("Expected 1–5000 M2 sentences or documents")
    totals = {"tokens": 0, "reference_edits": 0}
    by_category = {
        name: {"exact": 0, "different": 0, "overlap": 0, "unmatched": 0}
        for name in ("spelling", "grammar")
    }
    for block in blocks:
        lines = block.splitlines()
        if not lines or not lines[0].startswith("S "):
            raise ValueError("Each M2 block must start with a source line")
        text = lines[0][2:]
        tokens = list(re.finditer(r"\S+", text))
        reference = {}
        annotators = set()
        for line in lines[1:]:
            fields = line.split("|||")
            if len(fields) != 6 or not fields[0].startswith("A "):
                raise ValueError("Invalid M2 annotation row")
            offsets, kind, replacement, _, _, annotator = fields
            if kind.lower() == "noop":
                continue
            start, end = map(int, offsets[2:].split())
            if not 0 <= start <= end <= len(tokens):
                raise ValueError("M2 token offsets outside source")
            annotators.add(annotator)
            totals["reference_edits"] += 1
            if start == end:
                continue
            a, b = tokens[start].start(), tokens[end-1].end()
            if (a, b) in reference:
                raise ValueError("Only one reference edit per M2 span is supported")
            reference[a, b] = "" if replacement == "-NONE-" else replacement
        if len(annotators) > 1:
            raise ValueError("Provide a single reference annotation per M2 block")
        totals["tokens"] += len(tokens)
        findings, _ = analyze_paragraph_text(text, categories=list(by_category))
        for finding in findings:
            candidate = finding["suggestion"]
            if candidate is None:
                continue
            a, b = finding["location"]["start"], finding["location"]["end"]
            span = (a, b)
            if span in reference:
                match = "exact" if candidate == reference[span] else "different"
            elif any(a < end and start < b for start, end in reference):
                match = "overlap"
            else:
                match = "unmatched"
            by_category[finding["category"]][match] += 1
    return {"status": "M2_EXACT_EDIT_COMPARISON", "blocks": len(blocks), **totals, "by_category": by_category}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source")
    p.add_argument("--mode", default="audit", choices=SUPPORTED_REVIEW_MODES)
    p.add_argument("--target")
    p.add_argument("--categories", nargs="+")
    p.add_argument("--include-style", action="store_true")
    p.add_argument("--approved", action="store_true")
    p.add_argument("--findings")
    p.add_argument("--finding-ids", nargs="+")
    p.add_argument("--paragraph-indices", type=int, nargs="+")
    p.add_argument("--expected-sha256")
    p.add_argument("--diacritization-mode", choices=DIA_REVIEW_MODES)
    p.add_argument("--diacritization-backend", choices=DIA_REVIEW_BACKENDS, default="auto")
    p.add_argument("--color-by-category", action="store_true", help="Color-code Word/HTML review outputs by category with legend header")
    p.add_argument("--categorized-report", help="Optional new .md/.json path for 5-section categorized Arabic findings report")
    p.add_argument("--alkp-mode", choices=("OFF", "AUTO", "LITE", "STANDARD", "EXPERT"), default="OFF",
                   help="Optional ALKP contextual Arabic rule auditing mode")
    p.add_argument("--dia-proposed-json", help="Optional JSON file mapping paragraph indices to guarded candidate vocalized text")
    p.add_argument("--author", default="SIRAG", help="Author name for native Word Track Changes and Comments")
    p.add_argument("--author-by-category", action="store_true", help="Tag Word revisions/comments by Arabic category author for Show Markup filtering")
    p.add_argument("--no-rationale-comments", action="store_true", help="Do not attach linked rationale comments to tracked revisions")
    p.add_argument("--review-manifest", help="Path to write (track/track-and-comments) or read (decision-audit) review_manifest.json")
    p.add_argument("--track-categories", nargs="+", help="Optional subset of direct categories allowed for Track Changes (others stay comments)")
    p.add_argument("--format-academically", action="store_true", help="Apply full academic DOCX formatting & per-paragraph RTL/LTR (File 2 / File 3)")
    p.add_argument("--finalize-applied", action="store_true", help="Create File 3 from the exact approved File 2 without running review again")
    p.add_argument("--legend-language", choices=("auto", "ar", "en"), default="auto", help="Language/direction for File 1 color legend page")
    p.add_argument("--benchmark", action="store_true", help="Evaluate a local JSON corpus of annotated text spans")
    p.add_argument("--m2-benchmark", action="store_true", help="Compare exact suggestions with local single-annotator M2 edits")
    p.add_argument("--v10-contract", help="Optional V10 task contract JSON enforcing local permissions and paths")
    a = p.parse_args()
    import sys
    for _stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            try:
                _stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    if a.v10_contract:
        from v10_local_policy import require_v10_cli_contract
        actions = ("read", "run", "write") if a.target else ("read", "run")
        reads = [x for x in (a.source, a.findings) if x and x != "-"]
        require_v10_cli_contract(a.v10_contract, actions=actions, read_paths=reads, write_paths=(a.target,) if a.target else ())
    if a.benchmark or a.m2_benchmark:
        source = Path(a.source)
        suffix = ".m2" if a.m2_benchmark else ".json"
        if (a.benchmark and a.m2_benchmark or source.suffix.lower() != suffix or
                source.stat().st_size > 10 * 1024 * 1024 or a.target or a.findings or a.finding_ids
                or a.paragraph_indices is not None or a.expected_sha256 is not None or a.mode != "audit"):
            p.error("Select one benchmark with a bounded local input and read-only mode")
        corpus = source.read_text(encoding="utf-8-sig")
        result = evaluate_m2_corpus(corpus) if a.m2_benchmark else evaluate_review_spans(json.loads(corpus))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if a.source == "-":
        if a.diacritization_mode is not None or "diacritization" in (a.categories or ()):
            p.error("Diacritization manuscript review requires a DOCX source")
        if a.mode != "audit" or a.target or a.findings or a.finding_ids or a.paragraph_indices is not None or a.expected_sha256 is not None or a.finalize_applied:
            p.error("Stdin supports read-only text audit")
        import sys
        text = sys.stdin.read(1_000_001)
        if len(text) > 1_000_000:
            p.error("Text audit limit is 1,000,000 characters")
        findings, deferred = analyze_paragraph_text(text, categories=a.categories, alkp_mode=a.alkp_mode)
        print(json.dumps({"findings": findings, "deferred": deferred}, ensure_ascii=False))
        return
    extra = json.loads(Path(a.findings).read_text(encoding="utf-8")) if a.findings else None
    dia_prop = json.loads(Path(a.dia_proposed_json).read_text(encoding="utf-8")) if a.dia_proposed_json else None
    out = run_unified_review(
        a.source,
        mode=a.mode,
        target=a.target,
        categories=a.categories,
        finding_ids=a.finding_ids,
        include_style=a.include_style,
        approved=a.approved,
        extra_findings=extra,
        paragraph_indices=a.paragraph_indices,
        expected_sha256=a.expected_sha256,
        diacritization_mode=a.diacritization_mode,
        diacritization_backend=a.diacritization_backend,
        color_by_category=a.color_by_category,
        categorized_report=a.categorized_report,
        alkp_mode=a.alkp_mode,
        diacritization_proposed_paragraphs=dia_prop,
        author=a.author,
        author_by_category=a.author_by_category,
        attach_rationale_comments=not a.no_rationale_comments,
        review_manifest=a.review_manifest,
        track_categories=a.track_categories,
        format_academically=a.format_academically,
        legend_language=a.legend_language,
        finalize_applied=a.finalize_applied,
    )
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
