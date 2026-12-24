"""Shared OOXML styles, BiDi alignment rules, caption schemes, and reference sorting for SIRAG DOCX builders.

Phase 0 (Microsoft Word 16, compatibilityMode=15) verified findings:
- RTL paragraphs (w:bidi=1) MUST use w:jc="start" for right alignment, NEVER w:jc="right"
  (Word 16 flips "right" to the visual left margin in BiDi paragraphs).
- LTR paragraphs (w:bidi=0) use w:jc="left" (or "start").
- Mixed Arabic+Latin runs inside RTL paragraphs MUST set w:rtl=1 (with URLs/DOIs split into
  dedicated w:rtl=0 runs) so neutral punctuation (: - .) does not reorder.
- Theme font attributes (asciiTheme/hAnsiTheme/csTheme/cstheme/eastAsiaTheme) must be stripped
  so Word does not replace configured Arabic/Latin fonts with theme defaults.
"""
from __future__ import annotations

import re
import unicodedata

from docx.oxml import OxmlElement
from docx.oxml.ns import qn

THEME_ATTRS = ("asciiTheme", "hAnsiTheme", "cstheme", "csTheme", "eastAsiaTheme")

EN_HEADING_AUTO_RE = re.compile(
    r"^\s*(?:abstract|keywords?|references?|bibliography|table\s+of\s+contents|"
    r"list\s+of\s+(?:tables|figures|maps|photos|charts|plates|equations|appendices|satellite\s+images)|"
    r"acknowledgements?|appendices|appendix\s+[a-z0-9]+)\s*[:\-–]?\s*$",
    re.I,
)
URL_DOI_RE = re.compile(
    r"(https?://\S+|www\.\S+|doi:\s*10\.\S+|10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)",
    re.I,
)
URL_DOI_NUM_RE = re.compile(
    r"(https?://\S+|www\.\S+|doi:\s*10\.\S+|10\.\d{4,9}/[-._;()/:A-Za-z0-9]+|\b\d+(?:[:\-–/]\d+)+\b)",
    re.I,
)
AR_CHAR_RE = re.compile(r"[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff]")
LAT_CHAR_RE = re.compile(r"[A-Za-z]")
DIACRITICS_RE = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06dc\u06df-\u06e8\u06ea-\u06ed\u0640]")
_HAMZA_RE = re.compile(r"[أإآٱ]")
_LEADING_AL_RE = re.compile(r"(^|\s)ال(?!له(?:\s|$))(?=\S)")
_URL_ONLY_RE = re.compile(r"^\s*https?://\S+\s*$")
_YEAR_PAREN_EXTRACT_RE = re.compile(r"\((\d{4})([a-zأ-ي]?)\)")
_YEAR_4DIG_RE = re.compile(r"\d{4}")
_MULTI_AUTHOR_RE = re.compile(r"(?:\b(?:وآخرون|و\s+آخرون|et\s+al\.?|and)\b|&|[،,]\s*و\s*\S)", re.I)
_EDGE_PUNCT = " \t\r\n.,:;،؛()[]\"'«»"

# Canonical caption labels and SEQ keys
BASE_LABELS_AR = {
    "table": "جدول",
    "figure": "شكل",
    "map": "خريطة",
    "photo": "صورة",
    "chart": "رسم بياني",
    "plate": "لوحة",
    "equation": "معادلة",
    "appendix": "ملحق",
    "satellite": "مرئية",
}
BASE_LABELS_EN = {
    "table": "Table",
    "figure": "Figure",
    "map": "Map",
    "photo": "Photo",
    "chart": "Chart",
    "plate": "Plate",
    "equation": "Equation",
    "appendix": "Appendix",
    "satellite": "Satellite Image",
}
BASE_SEQ_KEYS = {
    "table": "Table",
    "figure": "Figure",
    "map": "Map",
    "photo": "Photo",
    "chart": "Chart",
    "plate": "Plate",
    "equation": "Equation",
    "appendix": "Appendix",
    "satellite": "Satellite",
}
LIST_TYPES = {
    "tables": "table",
    "figures": "figure",
    "maps": "map",
    "photos": "photo",
    "charts": "chart",
    "plates": "plate",
    "equations": "equation",
    "appendices": "appendix",
    "satellites": "satellite",
}
SUPPORTED_CAPTION_SCHEMES = ("legacy", "modern_unified", "thesis_separated")
SUPPORTED_CAPTION_PLACEMENTS = ("modern_default", "apa7_top_caption", "traditional_source_above")
SUPPORTED_INDEX_LAYOUTS = ("classic_toc", "table")
SUPPORTED_REF_TITLE_EMPHASIS = ("none", "bold", "italic")

DOCUMENT_PRESETS = {
    "research_paper": {
        "caption_scheme": "modern_unified",
        "caption_placement": "modern_default",
        "reference_list_layout": "arabic_then_foreign",
        "reference_grouping": "none",
        "abstract_en_in_toc": True,
        "ignore_al": True,
        "embed_fonts_on_save": True,
        "omit_empty_lists": True,
        "index_layout": "classic_toc",
    },
    "geography_thesis": {
        "caption_scheme": "thesis_separated",
        "caption_placement": "modern_default",
        "reference_list_layout": "arabic_then_foreign",
        "reference_grouping": "by_type",
        "abstract_en_in_toc": True,
        "ignore_al": True,
        "embed_fonts_on_save": True,
        "omit_empty_lists": True,
        "index_layout": "classic_toc",
    },
}


def resolve_index_layout(list_key: str, index_layout="classic_toc") -> str:
    """Resolve index/list layout ('classic_toc' or 'table') globally or per list key."""
    if isinstance(index_layout, str):
        if index_layout not in SUPPORTED_INDEX_LAYOUTS:
            raise ValueError(f"Unsupported index_layout: {index_layout}")
        return index_layout
    if isinstance(index_layout, dict):
        val = index_layout.get(list_key, "classic_toc")
        if val not in SUPPORTED_INDEX_LAYOUTS:
            raise ValueError(f"Unsupported index_layout for {list_key}: {val}")
        return val
    raise ValueError("index_layout must be a supported string or per-list mapping")

STYLE_NAMES = {
    "body_en": "SIRAG Body EN",
    "title_en": "SIRAG Title EN",
    "front_heading": "SIRAG Front Heading",
    "heading_en_1": "SIRAG Heading EN 1",
    "heading_en_2": "SIRAG Heading EN 2",
    "heading_en_3": "SIRAG Heading EN 3",
    "abstract_heading_ar": "SIRAG Abstract Heading AR",
    "abstract_heading_en": "SIRAG Abstract Heading EN",
    "caption_table": "SIRAG Caption Table",
    "caption_figure": "SIRAG Caption Figure",
    "caption_chart": "SIRAG Caption Chart",
    "caption_map": "SIRAG Caption Map",
    "caption_photo": "SIRAG Caption Photo",
    "caption_plate": "SIRAG Caption Plate",
    "caption_equation": "SIRAG Caption Equation",
    "caption_appendix": "SIRAG Caption Appendix",
    "caption_satellite": "SIRAG Caption Satellite",
    "visual_source": "SIRAG Visual Source",
    "ref_ar": "SIRAG Reference AR",
    "ref_en": "SIRAG Reference EN",
    "ref_section_ar": "SIRAG Reference Section AR",
    "ref_section_en": "SIRAG Reference Section EN",
}

REF_GROUP_ORDER = ("stats_reports", "maps_satellite", "articles_conferences", "theses", "books")
REF_GROUP_TITLES_AR = {
    "stats_reports": "الإحصاءات والتقارير والجرائد",
    "maps_satellite": "الخرائط والأطالس والمرئيات الفضائية",
    "articles_conferences": "الدوريات والمقالات وبحوث المؤتمرات",
    "theses": "الرسائل العلمية",
    "books": "الكتب والمراجع",
}
REF_GROUP_TITLES_EN = {
    "stats_reports": "Statistics, Reports, and Newspapers",
    "maps_satellite": "Maps, Atlases, and Satellite Imagery",
    "articles_conferences": "Journal Articles and Conference Papers",
    "theses": "Theses and Dissertations",
    "books": "Books and Monographs",
}
REF_TYPE_TO_GROUP = {
    "report": "stats_reports",
    "statistics": "stats_reports",
    "newspaper": "stats_reports",
    "data": "stats_reports",
    "map": "maps_satellite",
    "atlas": "maps_satellite",
    "satellite": "maps_satellite",
    "article": "articles_conferences",
    "journal": "articles_conferences",
    "conference": "articles_conferences",
    "thesis": "theses",
    "dissertation": "theses",
    "masters": "theses",
    "phd": "theses",
    "book": "books",
    "chapter": "books",
    "book_chapter": "books",
}
ARABIC_YEAR_SUFFIXES = "أبجدهوزحطيكلمنسعفصقرشتثخذضظغ"
LATIN_YEAR_SUFFIXES = "abcdefghijklmnopqrstuvwxyz"


def strip_theme_attrs(rfonts_el) -> None:
    if rfonts_el is None:
        return
    for attr in THEME_ATTRS:
        rfonts_el.attrib.pop(qn("w:" + attr), None)


def jc_for_direction(direction: str, logical_align: str) -> str:
    """Return OOXML w:jc value verified in Word 16 (compatibilityMode=15).

    In RTL (w:bidi=1), logical right-alignment MUST be encoded as "start", NOT "right".
    """
    if logical_align in ("center", "both"):
        return logical_align
    if direction == "rtl":
        if logical_align == "right":
            return "start"
        if logical_align == "left":
            return "end"
        return logical_align
    if logical_align == "start":
        return "left"
    return logical_align


def detect_heading_direction(title: str, doc_dir: str, explicit_dir: str | None = None) -> str:
    if explicit_dir in ("rtl", "ltr"):
        return explicit_dir
    if doc_dir == "rtl":
        if EN_HEADING_AUTO_RE.match(title or ""):
            return "ltr"
        if LAT_CHAR_RE.search(title or "") and not AR_CHAR_RE.search(title or ""):
            return "ltr"
    return doc_dir


def resolve_caption_target(
    kind: str,
    doc_dir: str,
    caption_scheme: str = "legacy",
    caption_labels: dict | None = None,
    merge_photos_into_figures: bool = False,
) -> tuple[str, str, str]:
    """Return (label_text, seq_key, style_name) for a caption block."""
    if caption_scheme not in SUPPORTED_CAPTION_SCHEMES:
        raise ValueError(f"Unsupported caption_scheme: {caption_scheme}")
    seq_kind = kind
    label_kind = kind
    if caption_scheme == "modern_unified":
        if kind in ("figure", "map", "chart"):
            seq_kind = "figure"
            label_kind = "figure"
        elif kind == "photo" and merge_photos_into_figures:
            seq_kind = "figure"
            label_kind = "figure"
    elif caption_scheme == "thesis_separated":
        if kind in ("figure", "map", "chart"):
            seq_kind = "figure"
            label_kind = "figure"
    base_labels = BASE_LABELS_EN if doc_dir == "ltr" else BASE_LABELS_AR
    label = base_labels[label_kind]
    if caption_labels and isinstance(caption_labels, dict):
        if kind in caption_labels:
            label = str(caption_labels[kind])
        elif label_kind in caption_labels:
            label = str(caption_labels[label_kind])
    style_name = STYLE_NAMES.get(f"caption_{kind}", "Caption")
    return label, BASE_SEQ_KEYS[seq_kind], style_name


def split_ltr_tokens(text: str, *, include_numeric_tokens: bool = False) -> list[tuple[str, bool]]:
    """Split text into [(segment, is_ltr_token), ...] so URLs/DOIs (and numeric ranges in refs) sit in pure LTR runs."""
    if not text:
        return []
    rx = URL_DOI_NUM_RE if include_numeric_tokens else URL_DOI_RE
    out: list[tuple[str, bool]] = []
    pos = 0
    for m in rx.finditer(text):
        if m.start() > pos:
            out.append((text[pos : m.start()], False))
        out.append((m.group(0), True))
        pos = m.end()
    if pos < len(text):
        out.append((text[pos:], False))
    return out


def set_compatibility_mode(doc, mode: int = 15, embed_fonts_on_save: bool = False) -> None:
    settings = doc.settings.element
    compat = settings.find(qn("w:compat"))
    if compat is None:
        compat = OxmlElement("w:compat")
        settings.append(compat)
    existing = None
    for cs in compat.findall(qn("w:compatSetting")):
        if cs.get(qn("w:name")) == "compatibilityMode":
            existing = cs
            break
    if existing is None:
        existing = OxmlElement("w:compatSetting")
        existing.set(qn("w:name"), "compatibilityMode")
        existing.set(qn("w:uri"), "http://schemas.microsoft.com/office/word")
        compat.append(existing)
    existing.set(qn("w:val"), str(mode))
    if embed_fonts_on_save:
        for tag_name in ("embedTrueTypeFonts", "saveSubsetFonts"):
            node = settings.find(qn("w:" + tag_name))
            if node is None:
                node = OxmlElement("w:" + tag_name)
                settings.append(node)


def set_section_bidi(section, is_rtl: bool) -> None:
    sect_pr = section._sectPr
    bidi = sect_pr.find(qn("w:bidi"))
    if is_rtl:
        if bidi is None:
            bidi = OxmlElement("w:bidi")
            sect_pr.append(bidi)
        bidi.set(qn("w:val"), "1")
    elif bidi is not None:
        sect_pr.remove(bidi)


def _upsert_style_el(styles_root, style_id: str, name: str, based_on: str | None = None, style_type: str = "paragraph"):
    for st in styles_root.findall(qn("w:style")):
        if st.get(qn("w:styleId")) == style_id:
            el = st
            break
    else:
        el = OxmlElement("w:style")
        el.set(qn("w:type"), style_type)
        el.set(qn("w:customStyle"), "1")
        el.set(qn("w:styleId"), style_id)
        styles_root.append(el)
    nm = el.find(qn("w:name"))
    if nm is None:
        nm = OxmlElement("w:name")
        el.insert(0, nm)
    nm.set(qn("w:val"), name)
    if based_on is not None:
        bo = el.find(qn("w:basedOn"))
        if bo is None:
            bo = OxmlElement("w:basedOn")
            el.append(bo)
        bo.set(qn("w:val"), based_on)
    elif style_id not in ("Normal",):
        bo = el.find(qn("w:basedOn"))
        if bo is not None:
            el.remove(bo)
    return el


def _set_style_props(
    el,
    *,
    direction: str,
    align: str,
    latin_font: str,
    arabic_font: str,
    size_pt: float,
    locale: str,
    bold: bool = False,
    italic: bool = False,
    color_hex: str | None = None,
    space_before_pt: float = 0,
    space_after_pt: float = 6,
    line_spacing: float = 1.5,
    outline_lvl: int | None = None,
    keep_with_next: bool = False,
    keep_together: bool = False,
    hanging_cm: float | None = None,
) -> None:
    ppr = el.find(qn("w:pPr"))
    if ppr is None:
        ppr = OxmlElement("w:pPr")
        el.append(ppr)
    for tag_name in ("bidi", "jc", "outlineLvl", "keepNext", "keepLines", "spacing", "ind"):
        old = ppr.find(qn("w:" + tag_name))
        if old is not None and tag_name in ("bidi", "jc", "outlineLvl", "spacing", "ind"):
            ppr.remove(old)
    bidi = OxmlElement("w:bidi")
    bidi.set(qn("w:val"), "1" if direction == "rtl" else "0")
    ppr.append(bidi)
    jc = OxmlElement("w:jc")
    jc.set(qn("w:val"), jc_for_direction(direction, align))
    ppr.append(jc)
    sp = OxmlElement("w:spacing")
    sp.set(qn("w:before"), str(round(space_before_pt * 20)))
    sp.set(qn("w:after"), str(round(space_after_pt * 20)))
    sp.set(qn("w:line"), str(round(line_spacing * 240)))
    sp.set(qn("w:lineRule"), "auto")
    ppr.append(sp)
    if hanging_cm is not None:
        twips = round(hanging_cm * 1440 / 2.54)
        ind = OxmlElement("w:ind")
        ind.set(qn("w:start" if direction == "rtl" else "w:left"), str(twips))
        ind.set(qn("w:hanging"), str(twips))
        ppr.append(ind)
    if keep_with_next and ppr.find(qn("w:keepNext")) is None:
        kn = OxmlElement("w:keepNext")
        kn.set(qn("w:val"), "1")
        ppr.append(kn)
    if keep_together and ppr.find(qn("w:keepLines")) is None:
        kl = OxmlElement("w:keepLines")
        kl.set(qn("w:val"), "1")
        ppr.append(kl)
    # Strip theme color attributes from any style borders (e.g., Title bottom border)
    ppr_bdr = ppr.find(qn("w:pBdr"))
    if ppr_bdr is not None:
        for side in ppr_bdr:
            for ta in ("themeColor", "themeShade", "themeTint"):
                side.attrib.pop(qn("w:" + ta), None)
            if color_hex and side.get(qn("w:color")):
                side.set(qn("w:color"), "333333")
    if outline_lvl is not None:
        ol = OxmlElement("w:outlineLvl")
        ol.set(qn("w:val"), str(outline_lvl))
        ppr.append(ol)

    rpr = el.find(qn("w:rPr"))
    if rpr is None:
        rpr = OxmlElement("w:rPr")
        el.append(rpr)
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    strip_theme_attrs(rf)
    rf.set(qn("w:ascii"), latin_font)
    rf.set(qn("w:hAnsi"), latin_font)
    rf.set(qn("w:cs"), arabic_font)
    for tname, val in (("sz", round(size_pt * 2)), ("szCs", round(size_pt * 2))):
        node = rpr.find(qn("w:" + tname))
        if node is None:
            node = OxmlElement("w:" + tname)
            rpr.append(node)
        node.set(qn("w:val"), str(val))
    for flag, btag, cstag in ((bold, "b", "bCs"), (italic, "i", "iCs")):
        for tn in (btag, cstag):
            node = rpr.find(qn("w:" + tn))
            if flag:
                if node is None:
                    node = OxmlElement("w:" + tn)
                    rpr.append(node)
                node.set(qn("w:val"), "1")
            elif node is not None:
                rpr.remove(node)
    if color_hex:
        col = rpr.find(qn("w:color"))
        if col is None:
            col = OxmlElement("w:color")
            rpr.append(col)
        for ta in ("themeColor", "themeShade", "themeTint"):
            col.attrib.pop(qn("w:" + ta), None)
        col.set(qn("w:val"), color_hex)
    lang = rpr.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        rpr.append(lang)
    if direction == "rtl":
        lang.set(qn("w:bidi"), locale)
    else:
        lang.set(qn("w:val"), "en-US")


def apply_styles_to_xml_element(
    styles_root,
    profile: dict,
    doc_dir: str,
    *,
    abstract_en_in_toc: bool = True,
) -> dict[str, str]:
    """Merge SIRAG semantic academic styles directly into an existing word/styles.xml element.

    Preserves all unrelated custom/university styles already present in styles_root.
    """
    ar_font = profile["arabic_font"]
    lat_font = profile["latin_font"]
    locale = profile["locale"]
    body_pt = profile["body_pt"]
    heading_pts = profile["heading_pts"]
    caption_pt = profile["caption_pt"]
    line_sp = profile["line_spacing"]
    after_pt = profile["space_after_pt"]
    body_align = profile["body_alignment"] if doc_dir == "rtl" else ("both" if profile["body_alignment"] == "both" else "left")

    # Strip theme overrides from docDefaults as well
    defaults = styles_root.find(qn("w:docDefaults"))
    if defaults is not None:
        for rf in defaults.findall(".//" + qn("w:rFonts")):
            strip_theme_attrs(rf)
            rf.set(qn("w:ascii"), lat_font)
            rf.set(qn("w:hAnsi"), lat_font)
            rf.set(qn("w:cs"), ar_font)

    style_map: dict[str, str] = {}

    normal_el = _upsert_style_el(styles_root, "Normal", "Normal")
    _set_style_props(
        normal_el,
        direction=doc_dir,
        align=body_align,
        latin_font=lat_font,
        arabic_font=ar_font,
        size_pt=body_pt,
        locale=locale,
        space_after_pt=after_pt,
        line_spacing=line_sp,
    )
    style_map["normal"] = "Normal"

    body_en_el = _upsert_style_el(styles_root, "SIRAGBodyEN", STYLE_NAMES["body_en"], based_on="Normal")
    _set_style_props(
        body_en_el,
        direction="ltr",
        align="both" if body_align == "both" else "left",
        latin_font=lat_font,
        arabic_font=ar_font,
        size_pt=body_pt,
        locale="en-US",
        space_after_pt=after_pt,
        line_spacing=line_sp,
    )
    style_map["body_en"] = "SIRAGBodyEN"

    title_el = _upsert_style_el(styles_root, "Title", "Title", based_on="Normal")
    _set_style_props(
        title_el,
        direction=doc_dir,
        align="center",
        latin_font=lat_font,
        arabic_font=ar_font,
        size_pt=heading_pts[0],
        locale=locale,
        bold=True,
        color_hex="000000",
        space_after_pt=after_pt,
        line_spacing=line_sp,
        keep_with_next=True,
        keep_together=True,
    )
    style_map["title"] = "Title"

    title_en_el = _upsert_style_el(styles_root, "SIRAGTitleEN", STYLE_NAMES["title_en"], based_on="Title")
    _set_style_props(
        title_en_el,
        direction="ltr",
        align="center",
        latin_font=lat_font,
        arabic_font=ar_font,
        size_pt=heading_pts[0],
        locale="en-US",
        bold=True,
        color_hex="000000",
        space_after_pt=after_pt,
        line_spacing=line_sp,
        keep_with_next=True,
        keep_together=True,
    )
    style_map["title_en"] = "SIRAGTitleEN"

    front_el = _upsert_style_el(styles_root, "SIRAGFrontHeading", STYLE_NAMES["front_heading"], based_on="Normal")
    _set_style_props(
        front_el,
        direction=doc_dir,
        align="center",
        latin_font=lat_font,
        arabic_font=ar_font,
        size_pt=heading_pts[0],
        locale=locale,
        bold=True,
        color_hex="000000",
        space_before_pt=12,
        space_after_pt=after_pt,
        line_spacing=line_sp,
        outline_lvl=9,  # explicitly excluded from TOC \o "1-9"
        keep_with_next=True,
        keep_together=True,
    )
    style_map["front_heading"] = "SIRAGFrontHeading"

    for lvl in range(1, 10):
        sid = f"Heading{lvl}"
        h_el = _upsert_style_el(styles_root, sid, f"heading {lvl}", based_on="Normal")
        _set_style_props(
            h_el,
            direction=doc_dir,
            align="right" if doc_dir == "rtl" else "left",
            latin_font=lat_font,
            arabic_font=ar_font,
            size_pt=heading_pts[lvl - 1],
            locale=locale,
            bold=True,
            color_hex="000000",
            space_before_pt=12 if lvl == 1 else 8,
            space_after_pt=after_pt,
            line_spacing=line_sp,
            outline_lvl=lvl - 1,
            keep_with_next=True,
            keep_together=True,
        )
        style_map[f"heading_{lvl}"] = sid

    for lvl in (1, 2, 3):
        sid = f"SIRAGHeadingEN{lvl}"
        he_el = _upsert_style_el(styles_root, sid, STYLE_NAMES[f"heading_en_{lvl}"], based_on=f"Heading{lvl}")
        _set_style_props(
            he_el,
            direction="ltr",
            align="left",
            latin_font=lat_font,
            arabic_font=ar_font,
            size_pt=heading_pts[lvl - 1],
            locale="en-US",
            bold=True,
            color_hex="000000",
            space_before_pt=12 if lvl == 1 else 8,
            space_after_pt=after_pt,
            line_spacing=line_sp,
            outline_lvl=lvl - 1,
            keep_with_next=True,
            keep_together=True,
        )
        style_map[f"heading_en_{lvl}"] = sid

    abs_ar_el = _upsert_style_el(styles_root, "SIRAGAbstractHeadingAR", STYLE_NAMES["abstract_heading_ar"], based_on="Heading1")
    _set_style_props(
        abs_ar_el,
        direction="rtl",
        align="right",
        latin_font=lat_font,
        arabic_font=ar_font,
        size_pt=heading_pts[0],
        locale="ar-EG" if not locale.startswith("ar") else locale,
        bold=True,
        color_hex="000000",
        space_before_pt=12,
        space_after_pt=after_pt,
        line_spacing=line_sp,
        outline_lvl=0,
        keep_with_next=True,
        keep_together=True,
    )
    style_map["abstract_heading_ar"] = "SIRAGAbstractHeadingAR"

    # Crucial OOXML detail: if abstract_en_in_toc is False, base on Normal AND set outlineLvl=9
    # so it does NOT inherit outlineLvl=0 from Heading1 into TOC \o "1-9" \h \z \u.
    abs_en_base = "Heading1" if abstract_en_in_toc else "Normal"
    abs_en_el = _upsert_style_el(styles_root, "SIRAGAbstractHeadingEN", STYLE_NAMES["abstract_heading_en"], based_on=abs_en_base)
    _set_style_props(
        abs_en_el,
        direction="ltr",
        align="left",
        latin_font=lat_font,
        arabic_font=ar_font,
        size_pt=heading_pts[0],
        locale="en-US",
        bold=True,
        color_hex="000000",
        space_before_pt=12,
        space_after_pt=after_pt,
        line_spacing=line_sp,
        outline_lvl=0 if abstract_en_in_toc else 9,
        keep_with_next=True,
        keep_together=True,
    )
    style_map["abstract_heading_en"] = "SIRAGAbstractHeadingEN"

    cap_el = _upsert_style_el(styles_root, "Caption", "Caption", based_on="Normal")
    _set_style_props(
        cap_el,
        direction=doc_dir,
        align="center",
        latin_font=lat_font,
        arabic_font=ar_font,
        size_pt=caption_pt,
        locale=locale,
        bold=True,
        color_hex="000000",
        space_before_pt=4,
        space_after_pt=3,
        line_spacing=1.15,
        keep_with_next=True,
    )
    style_map["caption"] = "Caption"

    for kind in ("table", "figure", "chart", "map", "photo", "plate", "equation", "appendix", "satellite"):
        key = f"caption_{kind}"
        sid = f"SIRAGCaption{kind.capitalize()}"
        c_el = _upsert_style_el(styles_root, sid, STYLE_NAMES[key], based_on="Caption")
        _set_style_props(
            c_el,
            direction=doc_dir,
            align="center",
            latin_font=lat_font,
            arabic_font=ar_font,
            size_pt=caption_pt,
            locale=locale,
            bold=True,
            color_hex="000000",
            space_before_pt=4,
            space_after_pt=3,
            line_spacing=1.15,
            keep_with_next=True,
        )
        style_map[key] = sid

    src_el = _upsert_style_el(styles_root, "SIRAGVisualSource", STYLE_NAMES["visual_source"], based_on="Normal")
    _set_style_props(
        src_el,
        direction=doc_dir,
        align="center",
        latin_font=lat_font,
        arabic_font=ar_font,
        size_pt=max(8, caption_pt - 1),
        locale=locale,
        italic=False,
        color_hex="333333",
        space_before_pt=0,
        space_after_pt=after_pt,
        line_spacing=1.15,
    )
    style_map["visual_source"] = "SIRAGVisualSource"

    for lang_key, direction, loc, align in (
        ("ar", "rtl", locale if locale.startswith("ar") else "ar-EG", "right"),
        ("en", "ltr", "en-US", "left"),
    ):
        rsid = f"SIRAGReference{lang_key.upper()}"
        r_el = _upsert_style_el(styles_root, rsid, STYLE_NAMES[f"ref_{lang_key}"], based_on="Normal")
        _set_style_props(
            r_el,
            direction=direction,
            align=align,
            latin_font=lat_font,
            arabic_font=ar_font,
            size_pt=body_pt - 1 if body_pt >= 12 else body_pt,
            locale=loc,
            space_before_pt=0,
            space_after_pt=4,
            line_spacing=1.25,
            hanging_cm=1.27,
        )
        style_map[f"ref_{lang_key}"] = rsid

        hsid = f"SIRAGReferenceSection{lang_key.upper()}"
        hs_el = _upsert_style_el(styles_root, hsid, STYLE_NAMES[f"ref_section_{lang_key}"], based_on="Normal")
        _set_style_props(
            hs_el,
            direction=direction,
            align=align,
            latin_font=lat_font,
            arabic_font=ar_font,
            size_pt=heading_pts[1],
            locale=loc,
            bold=True,
            color_hex="000000",
            space_before_pt=8,
            space_after_pt=4,
            line_spacing=1.2,
            outline_lvl=9,
            keep_with_next=True,
        )
        style_map[f"ref_section_{lang_key}"] = hsid

    return style_map


def ensure_academic_styles(
    doc,
    profile: dict,
    doc_dir: str,
    *,
    abstract_en_in_toc: bool = True,
    compatibility_mode: int = 15,
    embed_fonts_on_save: bool = False,
) -> dict[str, str]:
    """Ensure full bilingual SIRAG academic style hierarchy in word/styles.xml.

    Returns mapping from logical style key to actual OOXML styleId.
    """
    set_compatibility_mode(doc, mode=compatibility_mode, embed_fonts_on_save=embed_fonts_on_save)
    return apply_styles_to_xml_element(
        doc.styles.element,
        profile,
        doc_dir,
        abstract_en_in_toc=abstract_en_in_toc,
    )


def _normalize_sort_token(s: str, *, ignore_al: bool = True, lang: str = "ar") -> str:
    s = unicodedata.normalize("NFKC", s or "").strip()
    if lang == "ar":
        s = DIACRITICS_RE.sub("", s)
        # Strip bare definite article "ال" BEFORE hamza normalization so "إلهام" / "ألمانيا" / "إلكتروني" / "عبد الله" are NEVER mangled!
        if ignore_al:
            s = _LEADING_AL_RE.sub(r"\1", s)
        s = _HAMZA_RE.sub("ا", s)
        s = s.replace("ة", "ه").replace("ى", "ي")
    return " ".join(s.casefold().split())


def detect_ref_lang(item) -> str:
    if isinstance(item, dict) and item.get("lang") in ("ar", "en", "url"):
        return item["lang"]
    txt = item.get("text", "") if isinstance(item, dict) else str(item or "")
    if _URL_ONLY_RE.match(txt):
        return "url"
    return "ar" if AR_CHAR_RE.search(txt) else "en"


def _extract_year_num(item) -> tuple[int, str]:
    raw = ""
    if isinstance(item, dict):
        raw = str(item.get("year") or "").strip()
        if not raw:
            m = _YEAR_PAREN_EXTRACT_RE.search(item.get("text", ""))
            raw = m.group(1) if m else ""
    else:
        m = _YEAR_PAREN_EXTRACT_RE.search(str(item))
        raw = m.group(1) if m else ""
    m_num = _YEAR_4DIG_RE.search(raw)
    return (0, "") if not m_num else (int(m_num.group(0)), raw)


def _is_multi_author(item) -> bool:
    if isinstance(item, dict) and "authors" in item and isinstance(item["authors"], list):
        return len(item["authors"]) > 1
    txt = item.get("text", "") if isinstance(item, dict) else str(item or "")
    head = txt.split("(")[0]
    return bool(_MULTI_AUTHOR_RE.search(head))


def _author_key(item, *, ignore_al: bool, lang: str) -> str:
    if isinstance(item, dict):
        if item.get("sort_name"):
            return _normalize_sort_token(str(item["sort_name"]), ignore_al=ignore_al, lang=lang)
        if isinstance(item.get("authors"), list) and item["authors"]:
            first = str(item["authors"][0])
        else:
            first = str(item.get("author") or item.get("text", "").split("(")[0])
    else:
        first = str(item).split("(")[0]
    # Strip trailing multi-author markers so single-author & co-authored works share the same lead-author key
    first = re.sub(r"\s*(?:وآخرون|و\s+آخرون|et\s+al\.?).*$", "", first, flags=re.I).strip(_EDGE_PUNCT)
    if lang == "en" and "," not in first and not any(w in first.lower() for w in ("university", "ministry", "institute", "organization", "agency", "center", "department")):
        parts = [p for p in first.split() if p]
        if 2 <= len(parts) <= 3 and all(p[0].isalpha() for p in parts):
            first = f"{parts[-1]}, {' '.join(parts[:-1])}"
    return _normalize_sort_token(first, ignore_al=ignore_al, lang=lang)


def _title_key(item, *, ignore_al: bool, lang: str) -> str:
    if isinstance(item, dict) and item.get("title"):
        return _normalize_sort_token(str(item["title"]), ignore_al=ignore_al, lang=lang)
    txt = item.get("text", "") if isinstance(item, dict) else str(item or "")
    return _normalize_sort_token(txt, ignore_al=ignore_al, lang=lang)


def format_structured_reference(item: dict) -> tuple[str, list[str], str | None]:
    """Format a structured reference entry without inventing missing fields.

    Returns (formatted_text, missing_fields, title_text).
    """
    if item.get("text"):
        return str(item["text"]), [], (str(item["title"]) if item.get("title") else None)
    rtype = str(item.get("type") or "book").lower()
    lang = detect_ref_lang(item)
    missing: list[str] = []
    raw_author = item.get("author") or item.get("agency") or (
        ("، " if lang == "ar" else ", ").join(item["authors"])
        if isinstance(item.get("authors"), list) and item["authors"]
        else ""
    )
    author_clean = str(raw_author).rstrip().rstrip(".")
    year_val = item.get("year") or item.get("date") or item.get("capture_date")
    year = str(year_val).strip() if year_val else ("د.ت." if lang == "ar" else "n.d.")
    title = str(item.get("title") or "").strip()

    if rtype in ("thesis", "dissertation", "masters", "phd"):
        if not author_clean:
            missing.append("author")
        if not year_val:
            missing.append("year")
        if not title:
            missing.append("title")
        degree = item.get("degree") or ("رسالة علمية" if lang == "ar" else "Unpublished thesis")
        inst = str(item.get("institution") or "").strip()
        if not inst:
            missing.append("institution")
        parts = [f"{author_clean}." if author_clean else "", f"({year}).", f"{title} [{degree}]." if title else f"[{degree}].", f"{inst}." if inst else ""]
    elif rtype in ("article", "journal"):
        if not author_clean:
            missing.append("author")
        if not year_val:
            missing.append("year")
        if not title:
            missing.append("title")
        journal = str(item.get("journal") or "").strip()
        if not journal:
            missing.append("journal")
        vol = str(item.get("volume") or "").strip()
        issue = f"({item['issue']})" if item.get("issue") else ""
        pages = str(item.get("pages") or "").strip()
        tail = ", ".join(x for x in (f"{vol}{issue}".strip(), pages) if x)
        parts = [f"{author_clean}." if author_clean else "", f"({year}).", f"{title}." if title else "", f"{journal}{(', ' + tail) if tail else ''}." if journal else ""]
    elif rtype in ("chapter", "book_chapter"):
        if not author_clean:
            missing.append("author")
        if not year_val:
            missing.append("year")
        if not title:
            missing.append("title")
        editor = str(item.get("editor") or "").strip()
        book_title = str(item.get("book_title") or "").strip()
        pages = str(item.get("pages") or "").strip()
        publisher = str(item.get("publisher") or "").strip()
        if not editor:
            missing.append("editor")
        if not book_title:
            missing.append("book_title")
        if not pages:
            missing.append("pages")
        in_lbl = "في" if lang == "ar" else "In"
        pp_lbl = "ص" if lang == "ar" else "pp."
        parts = [
            f"{author_clean}." if author_clean else "",
            f"({year}).",
            f"{title}." if title else "",
            f"{in_lbl} {editor}," if editor else "",
            f"{book_title}" if book_title else "",
            f"({pp_lbl} {pages})." if pages else "",
            f"{publisher}." if publisher else "",
        ]
    elif rtype == "conference":
        if not author_clean:
            missing.append("author")
        if not year_val:
            missing.append("year")
        if not title:
            missing.append("title")
        conf = str(item.get("conference") or "").strip()
        loc = str(item.get("location") or "").strip()
        pages = str(item.get("pages") or "").strip()
        if not conf:
            missing.append("conference")
        parts = [
            f"{author_clean}." if author_clean else "",
            f"({year}).",
            f"{title}." if title else "",
            f"{conf}." if conf else "",
            f"{loc}." if loc else "",
            (f"ص {pages}." if lang == "ar" else f"pp. {pages}.") if pages else "",
        ]
    elif rtype == "newspaper":
        if not year_val:
            missing.append("date")
        if not title:
            missing.append("title")
        paper = str(item.get("newspaper") or "").strip()
        if not paper:
            missing.append("newspaper")
        pages = str(item.get("pages") or "").strip()
        if author_clean:
            parts = [
                f"{author_clean}.",
                f"({year}).",
                f"{title}." if title else "",
                f"{paper}." if paper else "",
                (f"ص {pages}." if lang == "ar" else f"p. {pages}.") if pages else "",
            ]
        else:
            # APA 7 & Arabic academic style: authorless newspaper article leads with title
            parts = [
                f"{title}." if title else "",
                f"({year}).",
                f"{paper}." if paper else "",
                (f"ص {pages}." if lang == "ar" else f"p. {pages}.") if pages else "",
            ]
    elif rtype in ("report", "statistics", "data"):
        if not author_clean:
            missing.append("agency")
        if not year_val:
            missing.append("year")
        if not title:
            missing.append("title")
        rep_no = str(item.get("report_number") or "").strip()
        parts = [
            f"{author_clean}." if author_clean else "",
            f"({year}).",
            f"{title}." if title else "",
            (f"(تقرير رقم {rep_no})." if lang == "ar" else f"(Report No. {rep_no}).") if rep_no else "",
        ]
    elif rtype in ("map", "atlas"):
        if not author_clean:
            missing.append("agency")
        if not year_val:
            missing.append("year")
        if not title:
            missing.append("title")
        scale = str(item.get("scale") or "").strip()
        sheet = str(item.get("sheet") or "").strip()
        if not scale:
            missing.append("scale")
        parts = [
            f"{author_clean}." if author_clean else "",
            f"({year}).",
            f"{title}." if title else "",
            (f"مقياس {scale}." if lang == "ar" else f"Scale {scale}.") if scale else "",
            (f"لوحة {sheet}." if lang == "ar" else f"Sheet {sheet}.") if sheet else "",
        ]
    elif rtype == "satellite":
        sat = str(item.get("satellite") or "").strip()
        sensor = str(item.get("sensor") or "").strip()
        res = str(item.get("resolution") or "").strip()
        provider = str(item.get("provider") or author_clean).strip()
        if not sat:
            missing.append("satellite")
        if not sensor:
            missing.append("sensor")
        if not year_val:
            missing.append("capture_date")
        if not res:
            missing.append("resolution")
        if not provider:
            missing.append("provider")
        meta_bits = [b for b in (sat, sensor, f"دقة {res}" if (res and lang == "ar") else res) if b]
        display_title = title or " / ".join(meta_bits)
        title = display_title
        parts = [
            f"{provider}." if provider else "",
            f"({year}).",
            f"{display_title}." if display_title else "",
        ]
    elif rtype in ("website", "url"):
        if not author_clean:
            missing.append("author")
        if not year_val:
            missing.append("year")
        if not title:
            missing.append("title")
        site = str(item.get("site_name") or "").strip()
        url = str(item.get("url") or "").strip()
        if not url:
            missing.append("url")
        accessed = str(item.get("accessed") or "").strip()
        parts = [f"{author_clean}." if author_clean else "", f"({year}).", f"{title}." if title else "", f"{site}." if site else "", url, (f"(تاريخ الاطلاع: {accessed})" if lang == "ar" else f"(Accessed: {accessed})") if accessed else ""]
    else:
        if not author_clean:
            missing.append("author")
        if not year_val:
            missing.append("year")
        if not title:
            missing.append("title")
        publisher = str(item.get("publisher") or item.get("agency") or "").strip()
        edition = str(item.get("edition") or "").strip()
        parts = [f"{author_clean}." if author_clean else "", f"({year}).", f"{title}." if title else "", f"({edition})." if edition else "", f"{publisher}." if publisher else ""]

    if item.get("doi") and rtype not in ("website", "url"):
        doi = str(item["doi"]).strip()
        if not doi.lower().startswith("http"):
            doi = f"https://doi.org/{doi.lstrip('/')}"
        parts.append(doi)
    elif item.get("url") and rtype not in ("website", "url"):
        parts.append(str(item["url"]).strip())
    return " ".join(p for p in parts if p).strip(), missing, (title or None)


def sort_and_group_references(
    references: list,
    *,
    layout: str = "arabic_then_foreign",
    grouping: str = "none",
    ignore_al: bool = True,
    citation_style: str = "author_date",
    sort_free_text: bool = True,
    doc_dir: str = "rtl",
) -> dict:
    """Sort references deterministically without mutating original free text or inventing metadata."""
    normalized = []
    seen_texts: dict[str, int] = {}
    duplicates = []
    missing_fields = []
    unparseable_free_text = []
    for pos, raw in enumerate(references):
        if isinstance(raw, dict):
            txt, missing, title_text = format_structured_reference(raw)
            if missing:
                missing_fields.append({"index": pos, "type": raw.get("type"), "missing": missing})
            lang = detect_ref_lang(raw)
            rtype = str(raw.get("type") or "").lower()
            is_web = rtype in ("website", "url") or lang == "url"
            group = REF_TYPE_TO_GROUP.get(rtype, "books")
            is_free = bool(raw.get("text"))
        else:
            txt = str(raw)
            title_text = None
            lang = detect_ref_lang(raw)
            is_web = lang == "url"
            group = "books"
            is_free = True
        if is_free and not is_web and _extract_year_num(raw)[0] == 0 and "(" not in txt:
            unparseable_free_text.append({"index": pos, "text": txt[:120], "reason": "No parenthetical year detected; preserved as free text"})
        norm_key = _normalize_sort_token(txt, ignore_al=ignore_al, lang="ar" if lang == "ar" else "en")
        if norm_key in seen_texts:
            duplicates.append({"first_index": seen_texts[norm_key], "duplicate_index": pos, "text": txt[:120]})
        else:
            seen_texts[norm_key] = pos
        normalized.append({"raw": raw, "text": txt, "title_text": title_text, "lang": "en" if lang == "url" else lang, "is_web": is_web, "is_free": is_free, "group": group, "orig_pos": pos})

    def _entry_sort_key(e: dict):
        el = "ar" if e["lang"] == "ar" else "en"
        return (
            _author_key(e["raw"], ignore_al=ignore_al, lang=el),
            1 if _is_multi_author(e["raw"]) else 0,
            _extract_year_num(e["raw"])[0],
            _title_key(e["raw"], ignore_al=ignore_al, lang=el),
            e["orig_pos"],
        )

    def _disambiguate_same_year(entries: list[dict]) -> None:
        if citation_style == "numeric":
            return
        counts: dict[tuple[str, str, int], list[dict]] = {}
        for e in entries:
            yr = _extract_year_num(e["raw"])[0]
            if yr > 0:
                el = "ar" if e["lang"] == "ar" else "en"
                k = (el, _author_key(e["raw"], ignore_al=ignore_al, lang=el), yr)
                counts.setdefault(k, []).append(e)
        for (el, _, yr), items in counts.items():
            if len(items) > 1:
                items.sort(key=_entry_sort_key)
                alpha = ARABIC_YEAR_SUFFIXES if el == "ar" else LATIN_YEAR_SUFFIXES
                for idx, e in enumerate(items):
                    sfx = alpha[idx] if idx < len(alpha) else str(idx + 1)
                    ys = f"{yr}{sfx}"
                    e["year_suffix"] = ys
                    e["text"] = re.sub(rf"\({yr}\)", f"({ys})", e["text"], count=1)

    def _sort_entries(entries: list[dict]) -> list[dict]:
        if citation_style == "numeric":
            return entries
        if not sort_free_text and all(e["is_free"] for e in entries):
            return entries
        return sorted(entries, key=_entry_sort_key)

    def _build_lang_sections(items: list[dict], lang: str, section_heading: str | None) -> list[dict]:
        if not items:
            return []
        # Disambiguate same-author/same-year across the ENTIRE language partition BEFORE grouping by type
        _disambiguate_same_year(items)
        out = []
        if grouping == "by_type":
            titles = REF_GROUP_TITLES_AR if lang == "ar" else REF_GROUP_TITLES_EN
            first = True
            for g in REF_GROUP_ORDER:
                grp_items = [e for e in items if e["group"] == g]
                if not grp_items:
                    continue
                grp_items = _sort_entries(grp_items)
                out.append({
                    "lang": lang,
                    "group": g,
                    "section_heading": section_heading if first else None,
                    "heading": titles[g],
                    "entries": [{"text": e["text"], "title_text": e.get("title_text"), "lang": lang, "index": i + 1, "year_suffix": e.get("year_suffix")} for i, e in enumerate(grp_items)],
                })
                first = False
        else:
            sorted_items = _sort_entries(items)
            out.append({
                "lang": lang,
                "group": None,
                "section_heading": section_heading,
                "heading": None,
                "entries": [{"text": e["text"], "title_text": e.get("title_text"), "lang": lang, "index": i + 1, "year_suffix": e.get("year_suffix")} for i, e in enumerate(sorted_items)],
            })
        return out

    sections: list[dict] = []
    if layout == "single_apa" or citation_style == "numeric":
        _disambiguate_same_year(normalized)
        all_sorted = _sort_entries(normalized)
        sections.append({
            "lang": "en" if all(e["lang"] == "en" for e in all_sorted) else "ar",
            "group": None,
            "section_heading": None,
            "heading": None,
            "entries": [{"text": e["text"], "title_text": e.get("title_text"), "lang": e["lang"], "index": i + 1, "year_suffix": e.get("year_suffix")} for i, e in enumerate(all_sorted)],
        })
    else:
        ar_items = [e for e in normalized if e["lang"] == "ar" and not e["is_web"]]
        en_items = [e for e in normalized if e["lang"] == "en" and not e["is_web"]]
        web_items = [e for e in normalized if e["is_web"]]
        non_empty_buckets = sum(1 for b in (ar_items, en_items, web_items) if b)
        ordinals_ar = ("أولاً", "ثانياً", "ثالثاً")
        ordinals_en = ("First", "Second", "Third")
        ord_idx = 0
        def _sec_title(ar_lbl: str, en_lbl: str) -> str | None:
            nonlocal ord_idx
            if non_empty_buckets <= 1:
                return None
            lbl = f"{ordinals_en[ord_idx]}: {en_lbl}" if doc_dir == "ltr" else f"{ordinals_ar[ord_idx]}: {ar_lbl}"
            ord_idx += 1
            return lbl
        if ar_items:
            sections.extend(_build_lang_sections(ar_items, "ar", _sec_title("المراجع العربية", "Arabic References")))
        if en_items:
            sections.extend(_build_lang_sections(en_items, "en", _sec_title("المراجع الأجنبية", "Foreign References")))
        if web_items:
            _disambiguate_same_year(web_items)
            web_sorted = _sort_entries(web_items)
            sections.append({
                "lang": "en" if all(e["lang"] == "en" for e in web_sorted) else "ar",
                "group": "websites",
                "section_heading": _sec_title("المواقع الإلكترونية", "Websites and Online Resources"),
                "heading": None,
                "entries": [{"text": e["text"], "title_text": e.get("title_text"), "lang": e["lang"], "index": i + 1, "year_suffix": e.get("year_suffix")} for i, e in enumerate(web_sorted)],
            })
    return {
        "sections": sections,
        "audit": {
            "total": len(normalized),
            "duplicates": duplicates,
            "missing_fields": missing_fields,
            "unparseable_free_text": unparseable_free_text,
        },
    }


_SRC_ID_RE = re.compile(r"\[(SRC-[A-Za-z0-9_.\-]+)\]")
_YEAR_PAREN_RE = re.compile(r"\(([^()]{1,60}?)[,،]\s*((?:19|20)\d{2}[a-zأ-ي]?)\s*(?:[,،][^()]*)?\)")


def audit_in_text_vs_references(body_texts: list[str], sorted_sections: list[dict]) -> dict:
    """Fast O(C + R) conservative cross-check between in-text citations and bibliography entries.

    Does NOT invent, alter, or delete references. Pre-indexes entries by year and strips
    trailing punctuation from author heads so matches like 'Author0. (2000)' <-> '(Author0, 2000)'
    resolve accurately without false positives.
    """
    corpus = "\n".join(body_texts or [])
    corpus_norm = _normalize_sort_token(corpus, ignore_al=True, lang="ar")
    all_entries = [e for sec in sorted_sections for e in sec.get("entries", [])]

    cited_src_ids = set(_SRC_ID_RE.findall(corpus))
    cited_author_years: list[tuple[str, str, str]] = []
    cited_by_year: dict[str, set[str]] = {}
    for m in _YEAR_PAREN_RE.finditer(corpus):
        raw_auth = m.group(1).strip(_EDGE_PUNCT)
        raw_yr = m.group(2).strip()
        yr_4 = raw_yr[:4]
        auth_norm = _normalize_sort_token(raw_auth, ignore_al=True, lang="ar")
        if auth_norm and yr_4:
            cited_author_years.append((raw_auth, raw_yr, auth_norm))
            bucket = cited_by_year.setdefault(yr_4, set())
            bucket.add(auth_norm)
            for tok in auth_norm.split():
                if len(tok) >= 3:
                    bucket.add(tok)

    # Pre-index references by 4-digit year once: O(R)
    bib_src_ids: set[str] = set()
    bib_by_year_text: dict[str, list[str]] = {}
    bib_by_year_tokens: dict[str, set[str]] = {}
    uncited: list[str] = []
    for e in all_entries:
        txt = e.get("text", "")
        src_matches = _SRC_ID_RE.findall(txt)
        yr_m = _YEAR_PAREN_EXTRACT_RE.search(txt)
        yr_4 = yr_m.group(1) if yr_m else ""
        lang = "ar" if e.get("lang") == "ar" else "en"
        txt_norm = _normalize_sort_token(txt, ignore_al=True, lang="ar")
        if yr_4:
            bib_by_year_text.setdefault(yr_4, []).append(txt_norm)
            toks = bib_by_year_tokens.setdefault(yr_4, set())
            for tok in txt_norm.split():
                tok_clean = tok.strip(_EDGE_PUNCT)
                if len(tok_clean) >= 3:
                    toks.add(tok_clean)
        if src_matches:
            bib_src_ids.update(src_matches)
            if not any(sid in cited_src_ids for sid in src_matches):
                uncited.append(txt[:120])
            continue
        head_raw = txt.split("(", 1)[0].split("،", 1)[0].split(",", 1)[0].strip(_EDGE_PUNCT)
        head_norm = _normalize_sort_token(head_raw, ignore_al=True, lang=lang)
        if head_norm and yr_4:
            year_cited_auths = cited_by_year.get(yr_4)
            is_cited = False
            if year_cited_auths:
                if head_norm in year_cited_auths:
                    is_cited = True
                elif any(tok in year_cited_auths for tok in head_norm.split() if len(tok) >= 3):
                    is_cited = True
            if not is_cited and (head_norm in corpus_norm and yr_4 in corpus):
                is_cited = True
            if not is_cited:
                uncited.append(txt[:120])

    missing_in_bib: list[str] = [f"[{sid}]" for sid in sorted(cited_src_ids - bib_src_ids)]
    seen_missing = set(missing_in_bib)
    for raw_auth, raw_yr, auth_norm in cited_author_years:
        yr_4 = raw_yr[:4]
        year_toks = bib_by_year_tokens.get(yr_4)
        matched = False
        if year_toks:
            if auth_norm in year_toks or any(tok in year_toks for tok in auth_norm.split() if len(tok) >= 3):
                matched = True
            else:
                year_texts = bib_by_year_text.get(yr_4, ())
                if any(auth_norm in t for t in year_texts):
                    matched = True
        if not matched:
            token = f"({raw_auth}, {raw_yr})"
            if token not in seen_missing:
                seen_missing.add(token)
                missing_in_bib.append(token)
    ambiguous_year_suffix: list[str] = []
    suffixed_years_by_author: dict[tuple[str, str], set[str]] = {}
    for e in all_entries:
        ys = e.get("year_suffix")
        if ys and len(ys) > 4:
            yr4 = ys[:4]
            head_raw = e.get("text", "").split("(", 1)[0].split("،", 1)[0].split(",", 1)[0].strip(_EDGE_PUNCT)
            hnorm = _normalize_sort_token(head_raw, ignore_al=True, lang="ar" if e.get("lang") == "ar" else "en")
            if hnorm:
                suffixed_years_by_author.setdefault((hnorm, yr4), set()).add(ys)
                for tok in hnorm.split():
                    if len(tok) >= 3:
                        suffixed_years_by_author.setdefault((tok, yr4), set()).add(ys)
    for raw_auth, raw_yr, auth_norm in cited_author_years:
        if len(raw_yr) == 4:
            matched_sfx = suffixed_years_by_author.get((auth_norm, raw_yr))
            if not matched_sfx:
                for tok in auth_norm.split():
                    if len(tok) >= 3 and (tok, raw_yr) in suffixed_years_by_author:
                        matched_sfx = suffixed_years_by_author[(tok, raw_yr)]
                        break
            if matched_sfx and len(matched_sfx) > 1:
                token = f"({raw_auth}, {raw_yr}) -> {', '.join(sorted(matched_sfx))}"
                if token not in ambiguous_year_suffix:
                    ambiguous_year_suffix.append(token)
    return {
        "uncited_references": uncited,
        "missing_in_bibliography": missing_in_bib,
        "ambiguous_year_suffix": ambiguous_year_suffix,
    }


_AR_TRANSLIT_MAP = {
    "ا": "a", "أ": "a", "إ": "i", "آ": "aa", "ٱ": "a", "ب": "b", "ت": "t", "ث": "th",
    "ج": "j", "ح": "h", "خ": "kh", "د": "d", "ذ": "dh", "ر": "r", "ز": "z", "س": "s",
    "ش": "sh", "ص": "s", "ض": "d", "ط": "t", "ظ": "z", "ع": "a", "غ": "gh", "ف": "f",
    "ق": "q", "ك": "k", "ل": "l", "م": "m", "ن": "n", "ه": "h", "ة": "a", "و": "w",
    "ؤ": "u", "ي": "y", "ى": "a", "ئ": "i", "ء": "'",
}


def suggest_transliteration(text: str) -> dict:
    """Return a deterministic, review-only draft Latin transliteration for Arabic text.

    Never auto-mutates bibliography entries; intended purely as a starting suggestion
    for human verification (e.g., APA 7 Arabic reference guidelines).
    """
    src = unicodedata.normalize("NFKC", str(text or ""))
    clean = DIACRITICS_RE.sub("", src)
    out = []
    for word in clean.split():
        if word.startswith("ال") and len(word) > 2 and AR_CHAR_RE.search(word):
            body = "".join(_AR_TRANSLIT_MAP.get(ch, ch) for ch in word[2:])
            out.append("al-" + body)
        else:
            out.append("".join(_AR_TRANSLIT_MAP.get(ch, ch) for ch in word))
    return {
        "original": src,
        "suggested": " ".join(out),
        "status": "SUGGESTION_REQUIRES_REVIEW",
        "auto_applied": False,
    }


def check_pdf_embedded_fonts(pdf_path) -> dict:
    """Inspect PDF font embedding status via PyMuPDF (no external pdffonts binary required)."""
    import pymupdf
    fonts = {}
    with pymupdf.open(str(pdf_path)) as doc:
        for page in doc:
            for info in page.get_fonts(full=True):
                xref, _ext, ftype, basefont, _name, _encoding, *_ = info
                if xref in fonts:
                    continue
                try:
                    _bname, _fext, _ftype, buf = doc.extract_font(xref)
                    embedded = bool(buf)
                except Exception:
                    embedded = False
                fonts[xref] = {
                    "basefont": basefont,
                    "type": ftype,
                    "embedded": embedded,
                }
    items = list(fonts.values())
    all_embedded = bool(items) and all(f["embedded"] for f in items)
    return {
        "tool": "pymupdf",
        "font_count": len(items),
        "all_embedded": all_embedded,
        "fonts": items,
    }


class FootnoteManager:
    """Minimal ECMA-376-compliant OOXML word/footnotes.xml manager for python-docx."""

    W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes"
    CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"

    def __init__(self, doc, profile: dict):
        from docx.opc.packuri import PackURI
        from docx.opc.part import Part
        from lxml import etree

        self.doc = doc
        self.profile = profile
        self._etree = etree
        self._next_id = 1
        self._root = etree.Element(f"{{{self.W_NS}}}footnotes", nsmap={"w": self.W_NS})
        # ECMA-376 required separator (-1) and continuationSeparator (0)
        for fid, ftype, child_tag in (("-1", "separator", "separator"), ("0", "continuationSeparator", "continuationSeparator")):
            fn = etree.SubElement(self._root, f"{{{self.W_NS}}}footnote")
            fn.set(f"{{{self.W_NS}}}type", ftype)
            fn.set(f"{{{self.W_NS}}}id", fid)
            fp = etree.SubElement(fn, f"{{{self.W_NS}}}p")
            fr = etree.SubElement(fp, f"{{{self.W_NS}}}r")
            etree.SubElement(fr, f"{{{self.W_NS}}}{child_tag}")

        self._part = Part(
            PackURI("/word/footnotes.xml"),
            self.CONTENT_TYPE,
            b"",
            doc.part.package,
        )
        doc.part.relate_to(self._part, self.REL_TYPE)
        self._sync()

    def _sync(self) -> None:
        self._part._blob = self._etree.tostring(
            self._root, encoding="UTF-8", xml_declaration=True, standalone=True
        )

    def add_footnote(self, run_parent_p, text_val: str, direction: str = "rtl") -> int:
        fid = self._next_id
        self._next_id += 1
        fn = self._etree.SubElement(self._root, f"{{{self.W_NS}}}footnote")
        fn.set(f"{{{self.W_NS}}}id", str(fid))
        fp = self._etree.SubElement(fn, f"{{{self.W_NS}}}p")
        ppr = self._etree.SubElement(fp, f"{{{self.W_NS}}}pPr")
        bidi = self._etree.SubElement(ppr, f"{{{self.W_NS}}}bidi")
        bidi.set(f"{{{self.W_NS}}}val", "1" if direction == "rtl" else "0")
        jc = self._etree.SubElement(ppr, f"{{{self.W_NS}}}jc")
        jc.set(f"{{{self.W_NS}}}val", "start" if direction == "rtl" else "left")

        # Footnote mark run
        r_ref = self._etree.SubElement(fp, f"{{{self.W_NS}}}r")
        rpr_ref = self._etree.SubElement(r_ref, f"{{{self.W_NS}}}rPr")
        va = self._etree.SubElement(rpr_ref, f"{{{self.W_NS}}}vertAlign")
        va.set(f"{{{self.W_NS}}}val", "superscript")
        self._etree.SubElement(r_ref, f"{{{self.W_NS}}}footnoteRef")

        # Content run
        fn_sz = max(16, round((self.profile["body_pt"] - 2) * 2))
        for seg, is_url in split_ltr_tokens(" " + text_val):
            r_txt = self._etree.SubElement(fp, f"{{{self.W_NS}}}r")
            rpr = self._etree.SubElement(r_txt, f"{{{self.W_NS}}}rPr")
            rf = self._etree.SubElement(rpr, f"{{{self.W_NS}}}rFonts")
            rf.set(f"{{{self.W_NS}}}ascii", self.profile["latin_font"])
            rf.set(f"{{{self.W_NS}}}hAnsi", self.profile["latin_font"])
            rf.set(f"{{{self.W_NS}}}cs", self.profile["arabic_font"])
            for sname in ("sz", "szCs"):
                sz = self._etree.SubElement(rpr, f"{{{self.W_NS}}}{sname}")
                sz.set(f"{{{self.W_NS}}}val", str(fn_sz))
            rtl_el = self._etree.SubElement(rpr, f"{{{self.W_NS}}}rtl")
            rtl_el.set(f"{{{self.W_NS}}}val", "0" if (is_url or direction == "ltr") else "1")
            lang_el = self._etree.SubElement(rpr, f"{{{self.W_NS}}}lang")
            if is_url or direction == "ltr":
                lang_el.set(f"{{{self.W_NS}}}val", "en-US")
            else:
                loc = self.profile.get("locale", "ar-EG")
                lang_el.set(f"{{{self.W_NS}}}bidi", loc if loc.startswith("ar") else "ar-EG")
            t_el = self._etree.SubElement(r_txt, f"{{{self.W_NS}}}t")
            t_el.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            t_el.text = seg

        # Anchor inside body paragraph
        anchor_r = OxmlElement("w:r")
        anchor_rpr = OxmlElement("w:rPr")
        anchor_va = OxmlElement("w:vertAlign")
        anchor_va.set(qn("w:val"), "superscript")
        anchor_rpr.append(anchor_va)
        anchor_r.append(anchor_rpr)
        fn_ref = OxmlElement("w:footnoteReference")
        fn_ref.set(qn("w:id"), str(fid))
        anchor_r.append(fn_ref)
        run_parent_p._p.append(anchor_r)

        self._sync()
        return fid
