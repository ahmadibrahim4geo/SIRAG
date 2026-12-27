#!/usr/bin/env python3
"""SIRAG Native Word Hybrid Review Engine (Track Changes + RTL Comments + Modern Comments + Decision Audit).

Produces genuine Microsoft Word OOXML review deliverables on a new copy (never mutating the original):
- Direct textual corrections (spelling, punctuation, explicit grammar, requested diacritization,
  optional redundancy/padding) -> exact span-level OOXML Track Changes (w:del / w:ins) supporting
  multiple edits per paragraph/run, cross-run uniform spans, pure deletions, pure insertions,
  and table cells, with optional linked rationale comments.
- Substantive/methodological/evidence/claim-strength/citation/style notes -> anchored RTL Word
  comments (w:comment) only, without mutating manuscript wording (safe even under Word's Accept All).
- Clean researcher-facing Arabic comments (no leaked internal enum codes, proper w:bidi/w:rtl/ar-SA).
- Safe preservation of existing supervisor comments and Modern Comments extension parts
  (word/commentsExtended.xml, word/commentsIds.xml).
- Round-trip researcher decision audit & pre-submission cleanliness gate.
"""
from __future__ import annotations

import copy
import hashlib
import json
import posixpath
import re
import secrets
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from lxml import etree

from docx_review import NS, digest, load_main, parser, safe_members, tag
from academic_docx import R_ORDER, props, setprop

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W14_NS = "http://schemas.microsoft.com/office/word/2010/wordml"
W15_NS = "http://schemas.microsoft.com/office/word/2012/wordml"
W16CID_NS = "http://schemas.microsoft.com/office/word/2016/wordml/cid"
R_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

W_REL_COMMENTS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments"
W_REL_COMMENTS_EXT = "http://schemas.microsoft.com/office/2011/relationships/commentsExtended"
W_REL_SETTINGS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings"

COMMENT_PART_KINDS = frozenset(("comments", "commentsExtended", "commentsIds", "commentsExtensible", "people"))
COMMENT_MARKERS = {tag(name) for name in ("commentRangeStart", "commentRangeEnd", "commentReference", "annotationRef")}
PENDING_REVISION_NAMES = (
    "ins", "del", "moveFrom", "moveTo", "moveFromRangeStart", "moveFromRangeEnd",
    "moveToRangeStart", "moveToRangeEnd", "cellIns", "cellDel", "cellMerge", "numberingChange",
    "customXmlInsRangeStart", "customXmlInsRangeEnd", "customXmlDelRangeStart", "customXmlDelRangeEnd",
    "customXmlMoveFromRangeStart", "customXmlMoveFromRangeEnd", "customXmlMoveToRangeStart", "customXmlMoveToRangeEnd",
    "rPrChange", "pPrChange", "sectPrChange", "tblPrChange", "tblGridChange", "tblPrExChange", "trPrChange", "tcPrChange",
)
PENDING_REVISION_TAGS = {tag(name) for name in PENDING_REVISION_NAMES}
PENDING_REVISION_TAGS.update(f"{{{W14_NS}}}{name}" for name in ("conflictIns", "conflictDel"))


def strip_submission_markup(z: zipfile.ZipFile, changed: dict[str, bytes]) -> tuple[set[str], int]:
    """Strip Word review comments across the package. Require explicit resolution of tracked edits."""
    names = set(z.namelist())
    removed = {f"word/{kind}.xml" for kind in COMMENT_PART_KINDS} & names
    marker_count = 0

    def load_part(name):
        raw = changed[name] if name in changed else z.read(name)
        if b"<!DOCTYPE" in raw.upper():
            raise ValueError("DTD not allowed in DOCX review parts")
        return etree.fromstring(raw, parser())

    def save_part(name, root):
        changed[name] = etree.tostring(root, encoding="UTF-8", xml_declaration=True, standalone=True)

    for name in z.namelist():
        if not name.endswith(".rels"):
            continue
        root = load_part(name)
        relationships = [node for node in root if node.get("Type", "").rsplit("/", 1)[-1] in COMMENT_PART_KINDS]
        for node in relationships:
            if node.get("TargetMode") != "External":
                target = unquote(node.get("Target", ""))
                owner_dir = posixpath.dirname(posixpath.dirname(name))
                part = posixpath.normpath(posixpath.join(owner_dir, target)).lstrip("/")
                if part in names and part not in removed:
                    kind = node.get("Type").rsplit("/", 1)[-1]
                    expected_root = "commentsEx" if kind == "commentsExtended" else kind
                    if etree.QName(load_part(part)).localname != expected_root:
                        raise ValueError("Unsupported comment relationship target in submission copy")
                    removed.add(part)
            root.remove(node)
        if relationships:
            save_part(name, root)
    removed &= names
    removed.update(posixpath.join(posixpath.dirname(name), "_rels", posixpath.basename(name) + ".rels")
                   for name in tuple(removed))
    types = load_part("[Content_Types].xml")
    overrides = [node for node in types if unquote(node.get("PartName", "")).lstrip("/") in removed]
    for node in overrides:
        types.remove(node)
    if overrides:
        save_part("[Content_Types].xml", types)

    for name in z.namelist():
        if name in removed or not name.startswith("word/") or not name.endswith(".xml"):
            continue
        root = load_part(name)
        if any(el.tag in PENDING_REVISION_TAGS for el in root.iter()):
            raise ValueError("Resolve existing tracked revisions before creating a clean submission copy")
        markers = [el for el in root.iter() if el.tag in COMMENT_MARKERS]
        marker_count += len(markers)
        for el in markers:
            parent = el.getparent()
            parent.remove(el)
            if parent.tag == tag("r") and all(child.tag == tag("rPr") for child in parent):
                parent.getparent().remove(parent)
        tracking = root.find(tag("trackRevisions")) if root.tag == tag("settings") else None
        if tracking is not None:
            root.remove(tracking)
        if markers or tracking is not None:
            save_part(name, root)
    return removed, marker_count

EXT_NS = {
    "w": W_NS,
    "w14": W14_NS,
    "w15": W15_NS,
    "w16cid": W16CID_NS,
}

# Categories eligible for native OOXML Track Changes when an exact replacement exists
DIRECT_TRACK_CATEGORIES = frozenset({
    "spelling",
    "grammar",
    "punctuation",
    "diacritization",
    "redundancy",
    "padding",
    "digression",
})

# Categories that MUST ALWAYS remain Comments-only (never auto-tracked into body text)
COMMENT_ONLY_CATEGORIES = frozenset({
    "scientific",
    "scientific_hedging",
    "citation",
    "methodology",
    "evidence",
    "claim",
    "style",
    "terminology",
})

CATEGORY_LABELS_AR = {
    "spelling": "خطأ إملائي",
    "grammar": "خطأ نحوي/صرفي",
    "punctuation": "علامات الترقيم",
    "diacritization": "تشكيل وضبط",
    "redundancy": "حشو وتكرار",
    "padding": "حشو إنشائي",
    "digression": "استطراد غير وظيفي",
    "style": "صياغة وأسلوب",
    "terminology": "مصطلحات وتوحيد معجمي",
    "scientific_hedging": "تحوّط علمي ومعايرة ادعاء",
    "scientific": "ملاحظة علمية ومنهجية",
    "methodology": "ملاحظة منهجية",
    "evidence": "كفاية الدليل العلمي",
    "claim": "قوة الادعاء العلمي",
    "citation": "توثيق ومراجع",
}

AUTHOR_BY_CATEGORY_AR = {
    "spelling": ("SIRAG - إملاء وترقيم", "Sإ"),
    "punctuation": ("SIRAG - إملاء وترقيم", "Sإ"),
    "grammar": ("SIRAG - نحو وصرف", "Sن"),
    "diacritization": ("SIRAG - تشكيل وضبط", "Sت"),
    "redundancy": ("SIRAG - إيجاز وحشو", "Sح"),
    "padding": ("SIRAG - إيجاز وحشو", "Sح"),
    "digression": ("SIRAG - إيجاز وحشو", "Sح"),
    "scientific": ("SIRAG - منهج وأدلة", "Sع"),
    "scientific_hedging": ("SIRAG - منهج وأدلة", "Sع"),
    "methodology": ("SIRAG - منهج وأدلة", "Sع"),
    "evidence": ("SIRAG - منهج وأدلة", "Sع"),
    "claim": ("SIRAG - منهج وأدلة", "Sع"),
    "citation": ("SIRAG - مراجع وتوثيق", "Sم"),
    "style": ("SIRAG - صياغة وأسلوب", "Sأ"),
    "terminology": ("SIRAG - مصطلحات", "Sص"),
}

MORPH_TAG_AR = {
    "VERB": "فعل",
    "VERB_CANDIDATE": "فعل مرجّح سياقيًا",
    "NOUN": "اسم",
    "ADJ": "صفة",
    "NOMINAL": "اسم",
    "NOMINAL_CANDIDATE": "اسم مرجّح سياقيًا",
    "PRON": "ضمير",
    "PART": "أداة/حرف",
    "PROPN": "اسم علم",
    "UNKNOWN": "غير محدد",
}

MORPH_BASIS_AR = {
    "LEXICAL_READING": "القراءة المعجمية",
    "FIXED_PARADIGM": "الصيغة الصرفية الثابتة",
    "CLOSED_PARTICLE_LIST": "قائمة الحروف والأدوات",
    "GAZETTEER_CANDIDATE": "سجل الأعلام الجغرافية",
    "WRITTEN_TANWEEN": "التنوين المكتوب",
    "ATTESTED_FORM": "الصيغة الصرفية الموثّقة",
    "CLAUSE_INITIAL_LEXICAL_CANDIDATE": "الموقع في صدر الجملة",
    "ARTICLE_OR_NOMINAL_SUFFIX": "التعريف أو اللاحقة الاسمية",
    "PRECEDING_GOVERNOR": "العامل النحوي السابق",
    "TERM_OR_PRECEDING_GOVERNOR": "السياق الاصطلاحي أو العامل النحوي",
    "INSUFFICIENT_CONTEXT": "السياق الموضعي",
}

_ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")
_FACT_TOKENS_RE = re.compile(r"https?://\S+|10\.\d{4,9}/\S+|[+\-−]?\d+(?:[.,٫٬]\d+)*(?:[%٪])?")
_INTERNAL_MORPH_RE = re.compile(r"الوسم الصرفي السياقي\s+([A-Z_]+)\s+وأساسه\s+([A-Z_]+)\.?")
_IN_TEXT_CITATION_RE = re.compile(
    r"(?:"
    # Parenthetical citation with Latin (19xx/20xx) or Arabic-Indic (١٩xx/٢٠xx) year
    r"\([^()]{2,180}(?:(?:19|20)\d{2}|(?:١٩|٢٠)[٠-٩]{2})[a-zA-Zأ-ي]?(?:[^()]{0,60})?\)"
    r"|"
    # Parenthetical institutional / official / page-locator citation (even without year)
    r"\([^()]{0,180}(?:الهيئة\s+العامة|هيئة\s+الطاقة|الصفحة\s+الرسمية|الموقع\s+الرسمي|موقع\s+\S+|رئاسة\s+مجلس\s+الوزراء|مجلس\s+الوزراء|الجهاز\s+المركزي|وزارة\s+\S+|المركز\s+المصري|مرجع\s+سابق|المصدر\s+السابق|ص\s*[0-9٠-٩]+|pp?\.\s*\d+|et\s+al\.|ibid\.?)[^()]{0,80}\)"
    r"|"
    # Bracketed numeric citation [1], [1-3], [١٢]
    r"\[\s*[0-9٠-٩]+(?:\s*[-–—,،]\s*[0-9٠-٩]+)*\s*\]"
    r")"
)
_DARK_BLACK_HEX = frozenset({"", "AUTO", "000000", "0D0D0D", "111111", "1A1A1A", "1F2937", "0F172A", "222222"})


def is_nonstandard_citation_color(color_val: str | None) -> bool:
    """Return True if a run color is a non-black chromatic color (e.g., red/green) violating academic citation standards."""
    if not color_val:
        return False
    norm = str(color_val).strip().lstrip("#").upper()
    if norm in _DARK_BLACK_HEX:
        return False
    return bool(re.fullmatch(r"[0-9A-F]{6}", norm))


def _set_run_black_color(
    r: etree._Element,
    *,
    track_rpr_change: bool,
    author: str,
    timestamp: str,
    next_id: int,
) -> tuple[bool, int]:
    """Reset a run's non-black w:color to academic black #000000 (optionally with w:rPrChange)."""
    r_pr = r.find(tag("rPr"))
    if r_pr is None:
        return False, next_id
    c_el = r_pr.find(tag("color"))
    if c_el is None:
        return False, next_id
    if not is_nonstandard_citation_color(c_el.get(tag("val"))):
        return False, next_id
    if track_rpr_change:
        old_rpr = copy.deepcopy(r_pr)
        for existing_chg in old_rpr.findall(tag("rPrChange")):
            old_rpr.remove(existing_chg)
        c_el.attrib.clear()
        c_el.set(tag("val"), "000000")
        chg = etree.SubElement(
            r_pr,
            tag("rPrChange"),
            {tag("id"): str(next_id), tag("author"): author, tag("date"): timestamp},
        )
        next_id += 1
        chg.append(old_rpr)
    else:
        c_el.attrib.clear()
        c_el.set(tag("val"), "000000")
    return True, next_id


def find_colored_citation_spans(p: etree._Element) -> list[dict[str, Any]]:
    """Detect in-text citations (even split across multiple runs) that carry non-black chromatic color."""
    if p.xpath("ancestor::w:del|ancestor::w:ins|ancestor::w:fldSimple|ancestor::w:sdt", namespaces=NS):
        return []
    plain_runs: list[tuple[etree._Element, str, int, int]] = []
    pos = 0
    if p.xpath("ancestor::w:sdt|.//w:fldChar|.//w:instrText|.//w:fldSimple|.//w:hyperlink", namespaces=NS):
        return []
    for r in p.findall(tag("r")):
        t_el = r.find(tag("t"))
        if t_el is None or t_el.text is None:
            continue
        if len(r.findall(tag("t"))) != 1 or any(child.tag not in (tag("rPr"), tag("t")) for child in r):
            return []
        v = t_el.text
        plain_runs.append((r, v, pos, pos + len(v)))
        pos += len(v)
    if not plain_runs:
        return []
    full_text = "".join(v for _, v, _, _ in plain_runs)
    hits: list[dict[str, Any]] = []
    for m in _IN_TEXT_CITATION_RE.finditer(full_text):
        a, b = m.span()
        colored_hexes: list[str] = []
        for r, _v, lo, hi in plain_runs:
            if lo < b and hi > a:
                r_pr = r.find(tag("rPr"))
                c_el = r_pr.find(tag("color")) if r_pr is not None else None
                val = c_el.get(tag("val")) if c_el is not None else None
                if is_nonstandard_citation_color(val):
                    colored_hexes.append(str(val).upper())
        if colored_hexes:
            hits.append({"start": a, "end": b, "text": m.group(0), "colors": sorted(set(colored_hexes))})
    return hits


def normalize_colored_citations_to_black(
    root: etree._Element,
    *,
    track_rpr_change: bool = False,
    author: str = "SIRAG",
    timestamp: str | None = None,
    next_id: int = 1,
    paragraph_indices: set[int] | None = None,
) -> tuple[int, int]:
    """Normalize non-black (e.g., red/green) in-text citations across single or split runs to academic black (#000000).

    Per international academic publishing standards (APA 7th / Chicago / IEEE / Arab thesis rules),
    in-text citations must match standard body text black (#000000), never red or decorative colors.
    Returns (normalized_citation_count, updated_next_id).
    """
    ts = timestamp or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    normalized = 0
    for index, p in enumerate(root.xpath(".//w:body//w:p", namespaces=NS)):
        if paragraph_indices is not None and index not in paragraph_indices:
            continue
        hits = find_colored_citation_spans(p)
        if not hits:
            continue
        # Process spans in reverse order so boundary run splits keep earlier offsets intact
        for hit in reversed(hits):
            a, b = hit["start"], hit["end"]
            plain_runs: list[tuple[etree._Element, str, int, int]] = []
            pos = 0
            for r in p.findall(tag("r")):
                t_el = r.find(tag("t"))
                if t_el is None or t_el.text is None:
                    continue
                v = t_el.text
                plain_runs.append((r, v, pos, pos + len(v)))
                pos += len(v)
            overlapping = [(r, v, lo, hi) for (r, v, lo, hi) in plain_runs if lo < b and hi > a]
            if not overlapping:
                continue
            touched_any = False
            for r, v, lo, hi in reversed(overlapping):
                r_pr = r.find(tag("rPr"))
                c_el = r_pr.find(tag("color")) if r_pr is not None else None
                if c_el is None or not is_nonstandard_citation_color(c_el.get(tag("val"))):
                    continue
                seg_start = max(lo, a) - lo
                seg_end = min(hi, b) - lo
                if seg_start == 0 and seg_end == len(v):
                    ok, next_id = _set_run_black_color(
                        r, track_rpr_change=track_rpr_change, author=author, timestamp=ts, next_id=next_id
                    )
                    touched_any = touched_any or ok
                else:
                    # Split boundary run so only the citation slice is normalized to black
                    idx_r = p.index(r)
                    p.remove(r)
                    parts: list[etree._Element] = []
                    if seg_start > 0:
                        parts.append(_clone_run_for_revision(r, v[:seg_start], deleted=False))
                    mid = _clone_run_for_revision(r, v[seg_start:seg_end], deleted=False)
                    ok, next_id = _set_run_black_color(
                        mid, track_rpr_change=track_rpr_change, author=author, timestamp=ts, next_id=next_id
                    )
                    touched_any = touched_any or ok
                    parts.append(mid)
                    if seg_end < len(v):
                        parts.append(_clone_run_for_revision(r, v[seg_end:], deleted=False))
                    for off, node in enumerate(parts):
                        p.insert(idx_r + off, node)
            if touched_any:
                normalized += 1
    return normalized, next_id


def fact_tokens(text: str) -> list[str]:
    return _FACT_TOKENS_RE.findall(text or "")


def translate_morph_diagnosis_ar(pos_tag: str, basis: str) -> str:
    """Render morphological POS tag/basis in clean researcher-facing Arabic (no raw English enums)."""
    tag_ar = MORPH_TAG_AR.get(pos_tag, "كلمة عربية")
    basis_ar = MORPH_BASIS_AR.get(basis, "السياق اللغوي")
    return f"التصنيف الصرفي السياقي: {tag_ar} (اعتمادًا على {basis_ar})."


def sanitize_researcher_rationale(rationale: str) -> str:
    """Clean internal developer tokens out of researcher-facing Word comment text."""
    text = (rationale or "").strip()
    if not text:
        return "مراجعة لغوية وعلمية مقترحة وفق سياق الجملة."

    def _replace_morph(match: re.Match[str]) -> str:
        return translate_morph_diagnosis_ar(match.group(1), match.group(2))

    text = _INTERNAL_MORPH_RE.sub(_replace_morph, text)
    # Remove any accidental bracketed internal enum prefixes
    text = re.sub(
        r"^\[(?:STYLE_SUGGESTION|CONFIRMED_ERROR|LIKELY_ERROR|SCIENTIFIC_REVIEW)\s*\|[^\]]+\]\s*",
        "",
        text,
    )
    return text.strip()


def resolve_review_author(
    category: str,
    classification: str = "",
    *,
    author: str = "SIRAG",
    author_by_category: bool = False,
) -> tuple[str, str]:
    """Return (author_name, initials) for Word Track Changes & Comments."""
    if author_by_category:
        key = "scientific" if classification == "SCIENTIFIC_REVIEW" else category
        if key in AUTHOR_BY_CATEGORY_AR:
            return AUTHOR_BY_CATEGORY_AR[key]
        return ("SIRAG - مراجعة عامة", "SR")
    clean_author = (author or "SIRAG").strip() or "SIRAG"
    initials = "SR" if clean_author.upper().startswith("SIRAG") else clean_author[:2].upper()
    return (clean_author, initials)


def category_label_ar(category: str, classification: str = "") -> str:
    if classification == "SCIENTIFIC_REVIEW" and category not in CATEGORY_LABELS_AR:
        return CATEGORY_LABELS_AR["scientific"]
    return CATEGORY_LABELS_AR.get(category, "ملاحظة تحريرية")


def classify_finding_disposition(
    finding: dict[str, Any],
    *,
    track_categories: set[str] | frozenset[str] | None = None,
) -> str:
    """Decide whether a finding becomes a native Word Track Change ('track') or Comment-only ('comment')."""
    cat = str(finding.get("category", "style") or "style")
    classification = str(finding.get("classification", "") or "")
    suggestion = finding.get("suggestion")
    original = finding.get("original", "")

    if classification == "SCIENTIFIC_REVIEW":
        return "comment"
    if cat in COMMENT_ONLY_CATEGORIES:
        return "comment"
    if not isinstance(suggestion, str) or suggestion == original:
        return "comment"
    allowed = DIRECT_TRACK_CATEGORIES if track_categories is None else (DIRECT_TRACK_CATEGORIES & set(track_categories))
    if cat in allowed:
        return "track"
    return "comment"


def _is_rtl_text(text: str) -> bool:
    return bool(_ARABIC_RE.search(text or ""))


def _make_comment_paragraph(
    lines: list[tuple[str, str]],
    *,
    rtl: bool,
    para_id: str | None = None,
    accent_color: str | None = None,
) -> list[etree._Element]:
    """Build clean multi-paragraph OOXML comment content with proper RTL/bidi and language tags."""
    paragraphs: list[etree._Element] = []
    for idx, (label, body) in enumerate(lines):
        p_el = etree.Element(tag("p"))
        if para_id and idx == len(lines) - 1:
            p_el.set(f"{{{W14_NS}}}paraId", para_id)
            p_el.set(f"{{{W14_NS}}}textId", "77777777")
        p_pr = etree.SubElement(p_el, tag("pPr"))
        etree.SubElement(p_pr, tag("bidi"), {tag("val"): "1" if rtl else "0"})
        if label:
            r_lbl = etree.SubElement(p_el, tag("r"))
            r_pr_l = etree.SubElement(r_lbl, tag("rPr"))
            etree.SubElement(r_pr_l, tag("b"))
            etree.SubElement(r_pr_l, tag("bCs"))
            if idx == 0 and accent_color is not None:
                etree.SubElement(r_pr_l, tag("color"), {tag("val"): accent_color})
            if rtl:
                etree.SubElement(r_pr_l, tag("rtl"))
                etree.SubElement(r_pr_l, tag("lang"), {tag("val"): "en-US", tag("bidi"): "ar-SA"})
            else:
                etree.SubElement(r_pr_l, tag("lang"), {tag("val"): "en-US"})
            t_l = etree.SubElement(r_lbl, tag("t"))
            t_l.set(XML_SPACE, "preserve")
            t_l.text = label
        if body:
            r_body = etree.SubElement(p_el, tag("r"))
            r_pr_b = etree.SubElement(r_body, tag("rPr"))
            if rtl:
                etree.SubElement(r_pr_b, tag("rtl"))
                etree.SubElement(r_pr_b, tag("lang"), {tag("val"): "en-US", tag("bidi"): "ar-SA"})
            else:
                etree.SubElement(r_pr_b, tag("lang"), {tag("val"): "en-US"})
            t_b = etree.SubElement(r_body, tag("t"))
            t_b.set(XML_SPACE, "preserve")
            t_b.text = body
        paragraphs.append(p_el)
    return paragraphs


def format_researcher_comment_lines(
    finding: dict[str, Any],
    *,
    is_tracked_rationale: bool,
    fallback_reason: str | None = None,
    rtl: bool = True,
    english_category: str = "Review note",
) -> tuple[list[tuple[str, str]], bool]:
    """Return structured, human-readable (label, text) lines and rtl flag for a Word comment."""
    cat = str(finding.get("category", "style") or "style")
    classification = str(finding.get("classification", "") or "")
    lbl_ar = category_label_ar(cat, classification)
    rationale = sanitize_researcher_rationale(str(finding.get("rationale", "")))
    original = str(finding.get("original", ""))
    suggestion = finding.get("suggestion")
    dd = finding.get("diacritic_diff")
    diff_summary = dd.get("summary_ar") if isinstance(dd, dict) and dd.get("summary_ar") else ""

    lines: list[tuple[str, str]] = []
    if not rtl:
        heading = "Proposed edit" if is_tracked_rationale else "Review note"
        lines.append((f"{heading} — {english_category}", ""))
        if isinstance(suggestion, str) and suggestion != original:
            lines.append(("Original → Suggestion: ", f"“{original}” → “{suggestion}”" if suggestion else f"Delete “{original}”"))
        else:
            lines.append(("Action: ", "Review with the researcher."))
        lines.append(("Reason: ", rationale))
        if fallback_reason == "mixed_formatting_cross_run":
            lines.append(("Formatting: ", "Review the proposed change across differently formatted runs."))
        return lines, False
    if is_tracked_rationale:
        lines.append((f"تعديل مقترح — {lbl_ar}", ""))
        if suggestion == "":
            lines.append(("التغيير: ", f"حذف «{original}»"))
        elif original == "":
            lines.append(("التغيير: ", f"إدراج «{suggestion}»"))
        else:
            lines.append(("قبل ← بعد: ", f"«{original}» ← «{suggestion}»"))
        lines.append(("السبب: ", rationale))
        if diff_summary:
            lines.append(("تفصيل الضبط: ", diff_summary))
    else:
        lines.append((f"ملاحظة للمراجعة — {lbl_ar}", ""))
        if isinstance(suggestion, str) and suggestion != original:
            if suggestion == "":
                lines.append(("المقترح: ", f"حذف «{original}»"))
            elif original == "":
                lines.append(("المقترح: ", f"إدراج «{suggestion}»"))
            else:
                lines.append(("الأصل ← المقترح: ", f"«{original}» ← «{suggestion}»"))
        else:
            lines.append(("الإجراء المطلوب: ", "قرار الباحث دون تعديل تلقائي على متن النص."))
        lines.append(("السبب: ", rationale))
        if diff_summary:
            lines.append(("تفصيل الضبط: ", diff_summary))
        if fallback_reason == "mixed_formatting_cross_run":
            lines.append(("ملحوظة تقنية: ", "أُدرج الاقتراح كتعليق حفاظًا على التنسيق المركّب داخل العبارة."))
    return lines, rtl


def _alloc_hex_id(existing: set[str]) -> str:
    while True:
        val = f"{secrets.randbelow(0x7FFFFFFE) + 1:08X}"
        if val not in existing:
            existing.add(val)
            return val


def _collect_existing_ids(z: zipfile.ZipFile) -> tuple[int, set[str]]:
    max_num_id = 0
    para_ids: set[str] = set()
    for name in z.namelist():
        if name.startswith("word/") and name.endswith(".xml"):
            try:
                part = etree.fromstring(z.read(name), parser())
            except Exception:
                continue
            for v in part.xpath("//@w:id", namespaces=NS):
                if re.fullmatch(r"\d+", v):
                    max_num_id = max(max_num_id, int(v))
            for pid in part.xpath("//@*[local-name()='paraId']"):
                para_ids.add(str(pid).upper())
    return max_num_id + 1, para_ids


def prepare_comments_parts_safe(z: zipfile.ZipFile) -> dict[str, Any]:
    """Load or create word/comments.xml while safely preserving existing and Modern Comments parts."""
    namelist = set(z.namelist())
    rel_path = "word/_rels/document.xml.rels"
    rels = (etree.fromstring(z.read(rel_path), parser()) if rel_path in namelist else
            etree.Element(f"{{{R_NS}}}Relationships", nsmap={None: R_NS}))
    types = etree.fromstring(z.read("[Content_Types].xml"), parser())
    rel_existing = [x for x in rels if x.get("Type") == W_REL_COMMENTS]
    extra_parts: dict[str, bytes] = {}

    if rel_existing:
        target_rel = rel_existing[0].get("Target", "")
        if len(rel_existing) != 1 or target_rel not in ("comments.xml", "/word/comments.xml") or rel_existing[0].get("TargetMode") == "External" or "word/comments.xml" not in namelist:
            raise ValueError("Unsupported existing comments relationship")
        comments = etree.fromstring(z.read("word/comments.xml"), parser())
    else:
        if "word/comments.xml" in namelist or any(x.get("PartName") == "/word/comments.xml" for x in types):
            raise ValueError("Orphan comments part in DOCX")
        comments = etree.Element(tag("comments"), nsmap={"w": W_NS, "w14": W14_NS})
        existing_rids = {x.get("Id") for x in rels}
        n = 1
        while f"rId{n}" in existing_rids:
            n += 1
        etree.SubElement(rels, f"{{{R_NS}}}Relationship", Id=f"rId{n}", Type=W_REL_COMMENTS, Target="comments.xml")
        etree.SubElement(
            types,
            f"{{{CT_NS}}}Override",
            PartName="/word/comments.xml",
            ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml",
        )
        extra_parts["word/_rels/document.xml.rels"] = etree.tostring(rels, encoding="UTF-8", xml_declaration=True, standalone=True)
        extra_parts["[Content_Types].xml"] = etree.tostring(types, encoding="UTF-8", xml_declaration=True, standalone=True)

    had_modern_comments = ("word/commentsExtended.xml" in namelist) or ("word/commentsIds.xml" in namelist)
    if "word/commentsExtended.xml" in namelist:
        comments_ext = etree.fromstring(z.read("word/commentsExtended.xml"), parser())
    else:
        comments_ext = etree.Element(f"{{{W15_NS}}}commentsEx", nsmap={"w15": W15_NS})
        if not any(x.get("Type") == W_REL_COMMENTS_EXT for x in rels):
            existing_rids = {x.get("Id") for x in rels}
            n = 1
            while f"rId{n}" in existing_rids:
                n += 1
            etree.SubElement(
                rels,
                f"{{{R_NS}}}Relationship",
                Id=f"rId{n}",
                Type=W_REL_COMMENTS_EXT,
                Target="commentsExtended.xml",
            )
            extra_parts["word/_rels/document.xml.rels"] = etree.tostring(
                rels, encoding="UTF-8", xml_declaration=True, standalone=True
            )
        if not any(x.get("PartName") == "/word/commentsExtended.xml" for x in types):
            etree.SubElement(
                types,
                f"{{{CT_NS}}}Override",
                PartName="/word/commentsExtended.xml",
                ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.commentsExtended+xml",
            )
            extra_parts["[Content_Types].xml"] = etree.tostring(
                types, encoding="UTF-8", xml_declaration=True, standalone=True
            )
    comments_ids = etree.fromstring(z.read("word/commentsIds.xml"), parser()) if "word/commentsIds.xml" in namelist else None
    next_id, used_para_ids = _collect_existing_ids(z)

    return {
        "comments": comments,
        "comments_ext": comments_ext,
        "comments_ids": comments_ids,
        "next_id": next_id,
        "used_para_ids": used_para_ids,
        "extra_parts": extra_parts,
        "had_modern_comments": had_modern_comments,
    }


def append_structured_comment(
    bundle: dict[str, Any],
    *,
    cid: int,
    author: str,
    initials: str,
    timestamp: str,
    lines: list[tuple[str, str]],
    rtl: bool,
    accent_color: str | None = None,
) -> str:
    """Append a structured RTL/LTR comment and synchronize Modern Comments parts if present."""
    comments_el = bundle["comments"]
    para_id = _alloc_hex_id(bundle["used_para_ids"])
    c_el = etree.SubElement(
        comments_el,
        tag("comment"),
        {
            tag("id"): str(cid),
            tag("author"): author,
            tag("initials"): initials,
            tag("date"): timestamp,
        },
    )
    for p_el in _make_comment_paragraph(lines, rtl=rtl, para_id=para_id, accent_color=accent_color):
        c_el.append(p_el)

    if bundle["comments_ext"] is not None:
        etree.SubElement(
            bundle["comments_ext"],
            f"{{{W15_NS}}}commentEx",
            {f"{{{W15_NS}}}paraId": para_id, f"{{{W15_NS}}}done": "0"},
        )
    if bundle["comments_ids"] is not None:
        durable_id = _alloc_hex_id(bundle["used_para_ids"])
        etree.SubElement(
            bundle["comments_ids"],
            f"{{{W16CID_NS}}}commentId",
            {f"{{{W16CID_NS}}}paraId": para_id, f"{{{W16CID_NS}}}durableId": durable_id},
        )
    return para_id


def _update_settings_for_native_review(
    z: zipfile.ZipFile,
    *,
    enable_track_revisions: bool,
    enable_modern_comment_compat: bool,
) -> dict[str, bytes]:
    """Ensure <w:trackRevisions/> and Word 2013+ compatibilityMode=15 (for native Comment Resolve) in word/settings.xml."""
    if "word/settings.xml" not in z.namelist():
        return {}
    settings = etree.fromstring(z.read("word/settings.xml"), parser())
    modified = False
    if enable_track_revisions:
        following = {tag(name) for name in (
            "doNotTrackMoves", "doNotTrackFormatting", "documentProtection", "autoFormatOverride", "styleLockTheme",
            "styleLockQFSet", "defaultTabStop", "autoHyphenation", "characterSpacingControl", "savePreviewPicture",
            "updateFields", "footnotePr", "endnotePr", "compat", "docVars", "rsids", "mathPr", "themeFontLang",
        )}
        tracking = settings.find(tag("trackRevisions"))
        if tracking is None:
            item = etree.Element(tag("trackRevisions"))
            successor = next((child for child in settings if child.tag in following), None)
            settings.insert(settings.index(successor) if successor is not None else len(settings), item)
            modified = True
        elif tracking.get(tag("val")) in ("0", "false", "off"):
            tracking.set(tag("val"), "1")
            modified = True
        rev_view = settings.find(tag("revisionView"))
        if rev_view is None:
            rev_view = etree.Element(
                tag("revisionView"),
                {tag("markup"): "1", tag("comments"): "1", tag("insDel"): "1", tag("formatting"): "1"},
            )
            settings.insert(settings.index(settings.find(tag("trackRevisions"))), rev_view)
            modified = True
        else:
            for attr in ("markup", "comments", "insDel"):
                if rev_view.get(tag(attr)) == "0":
                    rev_view.set(tag(attr), "1")
                    modified = True
    if enable_modern_comment_compat:
        compat = settings.find(tag("compat"))
        if compat is None:
            compat = etree.SubElement(settings, tag("compat"))
        mode_el = None
        for cs in compat.findall(tag("compatSetting")):
            if cs.get(tag("name")) == "compatibilityMode":
                mode_el = cs
                break
        if mode_el is None:
            etree.SubElement(
                compat,
                tag("compatSetting"),
                {
                    tag("name"): "compatibilityMode",
                    tag("uri"): "http://schemas.microsoft.com/office/word",
                    tag("val"): "15",
                },
            )
            modified = True
        else:
            cur_val = mode_el.get(tag("val"), "0")
            if cur_val.isdigit() and int(cur_val) < 15:
                mode_el.set(tag("val"), "15")
                modified = True
    if not modified:
        return {}
    return {"word/settings.xml": etree.tostring(settings, encoding="UTF-8", xml_declaration=True, standalone=True)}


def _clone_run_for_revision(
    template_run: etree._Element,
    text_value: str,
    *,
    deleted: bool = False,
    color_hex: str | None = None,
    strike: bool = False,
) -> etree._Element:
    r = etree.Element(tag("r"))
    r_pr = template_run.find(tag("rPr"))
    if r_pr is not None:
        r.append(copy.deepcopy(r_pr))
    if color_hex or strike:
        rp = props(r, "rPr")
        if color_hex:
            c_el = setprop(rp, "color", {"val": color_hex.upper()}, R_ORDER)
            for k in list(c_el.attrib):
                if k != tag("val"):
                    del c_el.attrib[k]
        if strike:
            setprop(rp, "strike", {"val": "1"}, R_ORDER)
    t_tag = tag("delText") if deleted else tag("t")
    t_el = etree.SubElement(r, t_tag)
    t_el.text = text_value
    if text_value != text_value.strip() or not text_value:
        t_el.set(XML_SPACE, "preserve")
    return r


def _run_format_signature(run: etree._Element) -> bytes:
    r_pr = run.find(tag("rPr"))
    return b"" if r_pr is None else etree.tostring(r_pr, method="c14n")


def _paragraph_visible_texts(p: etree._Element) -> tuple[str, str]:
    """Compute (text_if_all_rejected, text_if_all_accepted) for a paragraph with w:del/w:ins."""
    rejected_parts: list[str] = []
    accepted_parts: list[str] = []
    for child in p:
        if child.tag == tag("r"):
            t_el = child.find(tag("t"))
            if t_el is not None and t_el.text:
                rejected_parts.append(t_el.text)
                accepted_parts.append(t_el.text)
        elif child.tag == tag("del"):
            for dt in child.findall(f".//{tag('delText')}"):
                if dt.text:
                    rejected_parts.append(dt.text)
        elif child.tag == tag("ins"):
            for it in child.findall(f".//{tag('t')}"):
                if it.text:
                    accepted_parts.append(it.text)
    return "".join(rejected_parts), "".join(accepted_parts)


def apply_native_word_review(
    source_path: str | Path,
    target_path: str | Path,
    findings: list[dict[str, Any]],
    *,
    hybrid: bool = True,
    attach_rationale_comments: bool = True,
    author: str = "SIRAG",
    author_by_category: bool = False,
    track_categories: set[str] | frozenset[str] | None = None,
    enable_track_revisions_setting: bool = True,
    review_run_id: str = "SIRAG-NATIVE",
    manifest_path: str | Path | None = None,
    citation_graph: dict[str, Any] | None = None,
    selected_citation_ids: set[str] | None = None,
    color_by_category: bool = False,
    category_palette: dict[str, dict[str, Any]] | None = None,
    legend_builder: Any = None,
    normalize_citation_colors: bool = True,
    format_document=None,
    paragraph_indices: set[int] | None = None,
) -> dict[str, Any]:
    """Generate a native Microsoft Word review copy with span-level Track Changes + RTL Comments."""
    s = Path(source_path).resolve(strict=True)
    t = Path(target_path)
    if s.suffix.lower() != ".docx" or t.suffix.lower() != ".docx":
        raise ValueError("DOCX source and new DOCX target required")
    if t.exists() or t.is_symlink() or t.resolve() == s:
        raise ValueError("Target must be a new DOCX path distinct from the original")

    before_sha = digest(s)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    by_para: dict[int, list[dict[str, Any]]] = {}
    for f in findings:
        loc = f.get("location") or {}
        if "paragraph_index" not in loc:
            continue
        by_para.setdefault(int(loc["paragraph_index"]), []).append(f)

    manifest_items: list[dict[str, Any]] = []
    tracked_ids: list[str] = []
    comment_only_ids: list[str] = []
    skipped_items: list[dict[str, Any]] = []
    table_paragraphs_touched: set[int] = set()
    applied_findings_for_legend: list[dict[str, Any]] = []
    citations_normalized_to_black = 0
    legend_p_offset = 0

    def _resolve_cat_color(cat_name: str, cls_name: str) -> tuple[str | None, bool]:
        if not color_by_category or not category_palette:
            return None, False
        # International academic standard: never color in-text citations red/decorative
        if cat_name == "citation":
            return None, False
        if cls_name == "SCIENTIFIC_REVIEW" and cat_name != "scientific_hedging":
            info = category_palette.get("scientific")
        else:
            info = category_palette.get(cat_name)
        if not info:
            return None, False
        return str(info["color"]), bool(info.get("strike", False))

    with zipfile.ZipFile(s) as z:
        safe_members(z)
        root = load_main(z)
        formatting_summary = format_document(root) if format_document is not None else None
        paragraphs = root.xpath(".//w:body//w:p", namespaces=NS)
        bundle = prepare_comments_parts_safe(z)
        next_id = bundle["next_id"]
        comments_used = False

        for p_idx in sorted(by_para):
            if not (0 <= p_idx < len(paragraphs)):
                raise ValueError(f"Paragraph index out of range: {p_idx}")
            p = paragraphs[p_idx]
            # Strip benign Word spell/grammar squiggle markers on touched paragraphs so splicing runs stays schema-clean
            for pe in list(p.findall(tag("proofErr"))):
                p.remove(pe)
            in_table = bool(p.xpath("ancestor::w:tbl", namespaces=NS))
            orig_text = "".join(p.xpath("./w:r/w:t/text()", namespaces=NS))
            expected_accepted = orig_text

            # Guard against overlapping spans within the same paragraph (reverse order processing)
            ordered = sorted(by_para[p_idx], key=lambda x: (x["location"]["start"], x["location"]["end"]), reverse=True)
            limit = len(orig_text)

            for f in ordered:
                a = int(f["location"]["start"])
                b = int(f["location"]["end"])
                orig_span = str(f.get("original", ""))
                if b > limit or a < 0 or orig_text[a:b] != orig_span:
                    skipped_items.append({"finding_id": f.get("finding_id"), "reason": "overlap_or_stale_span"})
                    continue
                limit = a

                disposition = classify_finding_disposition(f, track_categories=track_categories)
                if not hybrid and disposition != "track":
                    skipped_items.append({"finding_id": f.get("finding_id"), "reason": "non_track_in_track_only_mode"})
                    continue

                # Locate overlapping plain w:r runs inside p (only scanning plain w:r before our reverse cursor)
                plain_runs = p.findall(tag("r"))
                pos = 0
                overlapping: list[tuple[etree._Element, str, int, int]] = []
                for rr in plain_runs:
                    t_el = rr.find(tag("t"))
                    if t_el is None:
                        continue
                    v = t_el.text or ""
                    end = pos + len(v)
                    if pos < b and end > a:
                        overlapping.append((rr, v, pos, end))
                    pos = end

                if not overlapping:
                    skipped_items.append({"finding_id": f.get("finding_id"), "reason": "unmapped_runs"})
                    continue

                sigs = {_run_format_signature(rr) for rr, _, _, _ in overlapping}
                fallback_reason = None
                if disposition == "track" and len(sigs) > 1:
                    if hybrid:
                        disposition = "comment"
                        fallback_reason = "mixed_formatting_cross_run"
                    else:
                        skipped_items.append({"finding_id": f.get("finding_id"), "reason": "mixed_formatting_cross_run"})
                        continue

                cat = str(f.get("category", "style") or "style")
                classification = str(f.get("classification", "") or "")
                comment_rtl = len(_ARABIC_RE.findall(orig_text)) >= len(re.findall(r"[A-Za-z]", orig_text))
                english_category = (category_palette or {}).get(cat, {}).get("label_en", "Review note")
                eff_author, eff_initials = resolve_review_author(
                    cat, classification, author=author, author_by_category=author_by_category
                )

                if disposition == "track":
                    sugg = str(f["suggestion"])
                    # Verify protected fact tokens are preserved for this edit
                    candidate_accepted = expected_accepted[:a] + sugg + expected_accepted[b:]
                    if fact_tokens(orig_text) != fact_tokens(candidate_accepted):
                        if hybrid:
                            disposition = "comment"
                            fallback_reason = "protected_fact_token_guard"
                        else:
                            skipped_items.append({"finding_id": f.get("finding_id"), "reason": "protected_fact_token_guard"})
                            continue

                if disposition == "track":
                    sugg = str(f["suggestion"])
                    expected_accepted = expected_accepted[:a] + sugg + expected_accepted[b:]
                    first_run = overlapping[0][0]
                    insert_at = p.index(first_run)
                    lo = overlapping[0][2]
                    prefix = overlapping[0][1][: a - lo]
                    suffix = overlapping[-1][1][b - overlapping[-1][2] :]
                    for rr, _, _, _ in overlapping:
                        p.remove(rr)

                    nodes: list[etree._Element] = []
                    if prefix:
                        nodes.append(_clone_run_for_revision(first_run, prefix, deleted=False))

                    cid_used: int | None = None
                    para_id_used: str | None = None
                    if attach_rationale_comments:
                        cid_used = next_id
                        next_id += 1
                        k_attr = {tag("id"): str(cid_used)}
                        nodes.append(etree.Element(tag("commentRangeStart"), k_attr))

                    rev_ids: list[int] = []
                    cat_hex, cat_strike = _resolve_cat_color(cat, classification)
                    if orig_span:
                        del_id = next_id
                        next_id += 1
                        rev_ids.append(del_id)
                        del_el = etree.Element(
                            tag("del"),
                            {tag("id"): str(del_id), tag("author"): eff_author, tag("date"): timestamp},
                        )
                        # Apply exact category color to the flagged deleted span while keeping accepted w:ins clean body color
                        del_el.append(
                            _clone_run_for_revision(
                                first_run,
                                orig_span,
                                deleted=True,
                                color_hex=cat_hex,
                                strike=cat_strike,
                            )
                        )
                        nodes.append(del_el)

                    if sugg:
                        ins_id = next_id
                        next_id += 1
                        rev_ids.append(ins_id)
                        ins_el = etree.Element(
                            tag("ins"),
                            {tag("id"): str(ins_id), tag("author"): eff_author, tag("date"): timestamp},
                        )
                        ins_el.append(_clone_run_for_revision(first_run, sugg, deleted=False))
                        nodes.append(ins_el)

                    if cid_used is not None:
                        k_attr = {tag("id"): str(cid_used)}
                        nodes.append(etree.Element(tag("commentRangeEnd"), k_attr))
                        ref_r = etree.Element(tag("r"))
                        etree.SubElement(ref_r, tag("commentReference"), k_attr)
                        nodes.append(ref_r)
                        lines, rtl = format_researcher_comment_lines(f, is_tracked_rationale=True, rtl=comment_rtl,
                                                                     english_category=english_category)
                        para_id_used = append_structured_comment(
                            bundle,
                            cid=cid_used,
                            author=eff_author,
                            initials=eff_initials,
                            timestamp=timestamp,
                            lines=lines,
                            rtl=rtl,
                        )
                        comments_used = True

                    if suffix:
                        nodes.append(_clone_run_for_revision(first_run, suffix, deleted=False))

                    for offset, node in enumerate(nodes):
                        p.insert(insert_at + offset, node)

                    tracked_ids.append(str(f.get("finding_id")))
                    applied_findings_for_legend.append(f)
                    if in_table:
                        table_paragraphs_touched.add(p_idx)
                    manifest_items.append({
                        "finding_id": f.get("finding_id"),
                        "disposition": "track",
                        "category": cat,
                        "classification": classification,
                        "rule_id": f.get("rule_id"),
                        "paragraph_index": p_idx,
                        "in_table": in_table,
                        "start": a,
                        "end": b,
                        "original": orig_span,
                        "suggestion": sugg,
                        "author": eff_author,
                        "revision_ids": rev_ids,
                        "comment_id": cid_used,
                        "comment_para_id": para_id_used,
                    })
                else:
                    # Comment-only: anchor exactly to target span without changing wording or formatting
                    insert_at = p.index(overlapping[0][0])
                    for rr, _, _, _ in overlapping:
                        p.remove(rr)

                    fragments: list[etree._Element] = []
                    first_target_idx = None
                    last_target_idx = None
                    cat_hex, cat_strike = _resolve_cat_color(cat, classification)
                    for rr, v, lo_r, hi_r in overlapping:
                        seg_start = max(lo_r, a) - lo_r
                        seg_end = min(hi_r, b) - lo_r
                        if seg_start > 0:
                            fragments.append(_clone_run_for_revision(rr, v[:seg_start], deleted=False))
                        if first_target_idx is None:
                            first_target_idx = len(fragments)
                        fragments.append(
                            _clone_run_for_revision(
                                rr,
                                v[seg_start:seg_end],
                                deleted=False,
                                color_hex=cat_hex,
                                strike=cat_strike,
                            )
                        )
                        last_target_idx = len(fragments) - 1
                        if seg_end < len(v):
                            fragments.append(_clone_run_for_revision(rr, v[seg_end:], deleted=False))

                    cid_used = next_id
                    next_id += 1
                    k_attr = {tag("id"): str(cid_used)}
                    nodes_c: list[etree._Element] = []
                    for idx_frag, frag in enumerate(fragments):
                        if idx_frag == first_target_idx:
                            nodes_c.append(etree.Element(tag("commentRangeStart"), k_attr))
                        nodes_c.append(frag)
                        if idx_frag == last_target_idx:
                            nodes_c.append(etree.Element(tag("commentRangeEnd"), k_attr))
                            ref_r = etree.Element(tag("r"))
                            etree.SubElement(ref_r, tag("commentReference"), k_attr)
                            nodes_c.append(ref_r)

                    lines, rtl = format_researcher_comment_lines(
                        f, is_tracked_rationale=False, fallback_reason=fallback_reason, rtl=comment_rtl,
                        english_category=english_category,
                    )
                    para_id_used = append_structured_comment(
                        bundle,
                        cid=cid_used,
                        author=eff_author,
                        initials=eff_initials,
                        timestamp=timestamp,
                        lines=lines,
                        rtl=rtl,
                    )
                    comments_used = True
                    for offset, node in enumerate(nodes_c):
                        p.insert(insert_at + offset, node)

                    comment_only_ids.append(str(f.get("finding_id")))
                    applied_findings_for_legend.append(f)
                    if in_table:
                        table_paragraphs_touched.add(p_idx)
                    manifest_items.append({
                        "finding_id": f.get("finding_id"),
                        "disposition": "comment",
                        "fallback_reason": fallback_reason,
                        "category": cat,
                        "classification": classification,
                        "rule_id": f.get("rule_id"),
                        "paragraph_index": p_idx,
                        "in_table": in_table,
                        "start": a,
                        "end": b,
                        "original": orig_span,
                        "suggestion": f.get("suggestion"),
                        "author": eff_author,
                        "revision_ids": [],
                        "comment_id": cid_used,
                        "comment_para_id": para_id_used,
                    })

            # Mathematical dual-readback invariant per touched paragraph
            rej_text, acc_text = _paragraph_visible_texts(p)
            if rej_text != orig_text:
                raise RuntimeError(f"Reject-all invariant violated at paragraph {p_idx}")
            if acc_text != expected_accepted:
                raise RuntimeError(f"Accept-all invariant violated at paragraph {p_idx}")
            if fact_tokens(orig_text) != fact_tokens(acc_text):
                raise ValueError(f"Protected numeric/URL/DOI token changed at paragraph {p_idx}")

        # Optional citation graph comments (always comment-only!)
        citation_notes_added = 0
        if citation_graph is not None and hybrid:
            from manuscript_citations import citation_review_notes

            cit_author, cit_initials = resolve_review_author(
                "citation", "SCIENTIFIC_REVIEW", author=author, author_by_category=author_by_category
            )
            for group in citation_review_notes(citation_graph):
                filtered = [
                    (inst, reason)
                    for inst, reason in group
                    if selected_citation_ids is None or inst["instance_id"] in selected_citation_ids
                ]
                if not filtered:
                    continue
                first_inst = filtered[0][0]
                p_idx = int(first_inst["original_locator"]["paragraph_index"])
                if not (0 <= p_idx < len(paragraphs)):
                    continue
                p_el = paragraphs[p_idx]
                cid_used = next_id
                next_id += 1
                k_attr = {tag("id"): str(cid_used)}
                p_el.insert(0 if p_el.find(tag("pPr")) is None else 1, etree.Element(tag("commentRangeStart"), k_attr))
                p_el.append(etree.Element(tag("commentRangeEnd"), k_attr))
                ref_r = etree.Element(tag("r"))
                etree.SubElement(ref_r, tag("commentReference"), k_attr)
                p_el.append(ref_r)
                reasons_txt = "؛ ".join(f"{inst.get('raw', '')}: {reason}" for inst, reason in filtered)
                lines = [
                    ("ملاحظة للمراجعة — توثيق ومراجع", ""),
                    ("المشكلة والسبب: ", reasons_txt),
                    ("الإجراء المطلوب: ", "التحقق من مطابقة الإحالة المرجعية وقائمة المراجع يدويًا."),
                ]
                para_id_used = append_structured_comment(
                    bundle,
                    cid=cid_used,
                    author=cit_author,
                    initials=cit_initials,
                    timestamp=timestamp,
                    lines=lines,
                    rtl=True,
                )
                comments_used = True
                citation_notes_added += 1
                manifest_items.append({
                    "finding_id": ",".join(inst["instance_id"] for inst, _ in filtered),
                    "disposition": "comment",
                    "category": "citation",
                    "classification": "SCIENTIFIC_REVIEW",
                    "paragraph_index": p_idx,
                    "original": first_inst.get("raw", ""),
                    "suggestion": None,
                    "author": cit_author,
                    "revision_ids": [],
                    "comment_id": cid_used,
                    "comment_para_id": para_id_used,
                })

        # International academic standard: normalize any non-black (e.g., red) in-text citations to standard black (#000000)
        if normalize_citation_colors:
            cit_norm_author, _ = resolve_review_author(
                "citation", "", author=author, author_by_category=author_by_category
            )
            citations_normalized_to_black, next_id = normalize_colored_citations_to_black(
                root,
                track_rpr_change=True,
                author=cit_norm_author,
                timestamp=timestamp,
                next_id=next_id,
                paragraph_indices=paragraph_indices,
            )

        # Optional top RTL color-legend mini-table + one-time Word usage guide (never repeated in comments)
        if color_by_category and legend_builder is not None and applied_findings_for_legend:
            legend_p_offset = int(legend_builder(root, applied_findings_for_legend, is_track_mode=True) or 0)
            if legend_p_offset > 0:
                for item in manifest_items:
                    item["paragraph_index"] = int(item["paragraph_index"]) + legend_p_offset
                table_paragraphs_touched = {idx + legend_p_offset for idx in table_paragraphs_touched}

        changed: dict[str, bytes] = {
            "word/document.xml": etree.tostring(root, encoding="UTF-8", xml_declaration=True, standalone=True),
        }
        if comments_used:
            changed["word/comments.xml"] = etree.tostring(
                bundle["comments"], encoding="UTF-8", xml_declaration=True, standalone=True
            )
            changed.update(bundle["extra_parts"])
            if bundle["comments_ext"] is not None:
                changed["word/commentsExtended.xml"] = etree.tostring(
                    bundle["comments_ext"], encoding="UTF-8", xml_declaration=True, standalone=True
                )
            if bundle["comments_ids"] is not None:
                changed["word/commentsIds.xml"] = etree.tostring(
                    bundle["comments_ids"], encoding="UTF-8", xml_declaration=True, standalone=True
                )
        if (enable_track_revisions_setting and tracked_ids) or comments_used:
            changed.update(
                _update_settings_for_native_review(
                    z,
                    enable_track_revisions=bool(enable_track_revisions_setting and tracked_ids),
                    enable_modern_comment_compat=bool(comments_used),
                )
            )

        with zipfile.ZipFile(t, "x", compression=zipfile.ZIP_DEFLATED) as out:
            for item in z.infolist():
                if item.filename not in changed:
                    out.writestr(item, z.read(item.filename))
            for fname, payload in changed.items():
                out.writestr(fname, payload)

    if digest(s) != before_sha:
        raise RuntimeError("Original source file unexpectedly changed during native Word review")
    with zipfile.ZipFile(t) as check_z:
        if check_z.testzip() is not None:
            raise RuntimeError("Output DOCX failed ZIP CRC integrity check")

    out_sha = digest(t)
    manifest_payload = {
        "schema_version": "1.0.0",
        "engine": "SIRAG-Native-Word-Review",
        "review_run_id": review_run_id,
        "generated_at": timestamp,
        "mode": "track-and-comments" if hybrid else "track",
        **({"academic_formatting": formatting_summary} if formatting_summary is not None else {}),
        "source_path": str(s),
        "source_sha256": before_sha,
        "output_path": str(t),
        "output_sha256": out_sha,
        "author_by_category": author_by_category,
        "attach_rationale_comments": attach_rationale_comments,
        "color_by_category": color_by_category,
        "legend_paragraph_offset": legend_p_offset,
        "citations_normalized_to_black_count": citations_normalized_to_black,
        "modern_comments_preserved": bundle["had_modern_comments"],
        "tracked_count": len(tracked_ids),
        "comment_only_count": len(comment_only_ids) + citation_notes_added,
        "table_paragraphs_reviewed": sorted(table_paragraphs_touched),
        "items": list(reversed(manifest_items)),
        "skipped": skipped_items,
    }

    written_manifest = None
    if manifest_path is not None:
        mp = Path(manifest_path)
        if mp.exists() or mp.is_symlink():
            raise ValueError("Manifest target must be a new file path")
        mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_text(json.dumps(manifest_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        written_manifest = str(mp)

    return {
        "status": "PARTIAL",
        "mode": "track-and-comments" if hybrid else "track",
        "deliverable_profile": "native-word-hybrid-review" if hybrid else "native-word-track-changes",
        **({"academic_formatting": formatting_summary} if formatting_summary is not None else {}),
        "review_run_id": review_run_id,
        "source_sha256": before_sha,
        "output_path": str(t),
        "output_sha256": out_sha,
        "original_text_preserved": True,
        "tracked_count": len(tracked_ids),
        "tracked_finding_ids": list(reversed(tracked_ids)),
        "comment_only_count": len(comment_only_ids) + citation_notes_added,
        "comment_only_finding_ids": list(reversed(comment_only_ids)),
        "skipped_count": len(skipped_items),
        "skipped_items": skipped_items,
        "table_paragraphs_reviewed": sorted(table_paragraphs_touched),
        "modern_comments_preserved": bundle["had_modern_comments"],
        "revision_markup": "w:del and w:ins (span-level cross-run)",
        "author_by_category": author_by_category,
        "attach_rationale_comments": attach_rationale_comments,
        "color_by_category": color_by_category,
        "citations_normalized_to_black_count": citations_normalized_to_black,
        **({"review_manifest_path": written_manifest} if written_manifest else {}),
        "review_manifest": manifest_payload,
        "native_rendering": "NOT_RUN",
        "limitations": (
            "OOXML span-level tracked revisions and RTL comments written to new copy; original untouched. "
            "Native Microsoft Word interactive Accept/Reject/Resolve verification requires Windows Word COM runner."
        ),
    }


def audit_reviewed_docx_decisions(
    reviewed_docx_path: str | Path,
    *,
    manifest_path: str | Path | None = None,
) -> dict[str, Any]:
    """Read a researcher-reviewed DOCX to audit accepted/rejected/pending revisions, resolved/open comments, and submission readiness."""
    p = Path(reviewed_docx_path).resolve(strict=True)
    if p.suffix.lower() != ".docx":
        raise ValueError("DOCX input required for decision audit")

    manifest = None
    if manifest_path is not None:
        manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))

    with zipfile.ZipFile(p) as z:
        safe_members(z)
        root = load_main(z)
        paragraphs = root.xpath(".//w:body//w:p", namespaces=NS)

        pending_revisions: list[dict[str, Any]] = []
        pending_by_para: dict[int, list[dict[str, Any]]] = {}
        for p_idx, para in enumerate(paragraphs):
            for el in para.xpath(".//w:del|.//w:ins", namespaces=NS):
                rid_raw = el.get(tag("id"), "")
                rid = int(rid_raw) if rid_raw.isdigit() else None
                kind = "del" if el.tag == tag("del") else "ins"
                txt = "".join(el.xpath(".//w:delText/text()" if kind == "del" else ".//w:t/text()", namespaces=NS))
                row_rev = {
                    "revision_id": rid,
                    "type": kind,
                    "author": el.get(tag("author"), ""),
                    "date": el.get(tag("date"), ""),
                    "paragraph_index": p_idx,
                    "text": txt,
                }
                pending_revisions.append(row_rev)
                pending_by_para.setdefault(p_idx, []).append(row_rev)

        done_by_paraid: dict[str, bool] = {}
        if "word/commentsExtended.xml" in z.namelist():
            ext_root = etree.fromstring(z.read("word/commentsExtended.xml"), parser())
            for ce in ext_root.xpath(".//*[local-name()='commentEx']"):
                pid = ce.get(f"{{{W15_NS}}}paraId") or ce.get("paraId")
                done_val = ce.get(f"{{{W15_NS}}}done") or ce.get("done") or "0"
                if pid:
                    done_by_paraid[str(pid).upper()] = str(done_val) in ("1", "true", "True")

        # Map comment ID -> paragraph index in document.xml (immune to Word re-numbering w:id on save)
        comment_para_map: dict[int, int] = {}
        for p_idx, para in enumerate(paragraphs):
            for crs in para.xpath(".//w:commentRangeStart", namespaces=NS):
                cid_raw = crs.get(tag("id"), "")
                if cid_raw.isdigit():
                    comment_para_map[int(cid_raw)] = p_idx

        comments_summary: list[dict[str, Any]] = []
        comments_by_id: dict[int, dict[str, Any]] = {}
        comments_by_paraid: dict[str, dict[str, Any]] = {}
        comments_by_doc_para: dict[int, list[dict[str, Any]]] = {}
        if "word/comments.xml" in z.namelist():
            c_root = etree.fromstring(z.read("word/comments.xml"), parser())
            for c_el in c_root.findall(tag("comment")):
                cid_raw = c_el.get(tag("id"), "")
                cid = int(cid_raw) if cid_raw.isdigit() else None
                c_ps = c_el.findall(tag("p"))
                para_ids = [
                    str(cp.get(f"{{{W14_NS}}}paraId")).upper()
                    for cp in c_ps
                    if cp.get(f"{{{W14_NS}}}paraId")
                ]
                resolved = any(done_by_paraid.get(pid, False) for pid in para_ids)
                c_text = "\n".join("".join(cp.xpath(".//w:t/text()", namespaces=NS)) for cp in c_ps).strip()
                doc_p_idx = comment_para_map.get(cid) if cid is not None else None
                row = {
                    "comment_id": cid,
                    "author": c_el.get(tag("author"), ""),
                    "resolved": resolved,
                    "paragraph_index": doc_p_idx,
                    "para_ids": para_ids,
                    "text_full": c_text,
                    "text_preview": c_text[:160],
                }
                comments_summary.append({k: v for k, v in row.items() if k not in ("para_ids", "text_full")})
                if cid is not None:
                    comments_by_id[cid] = row
                for pid in para_ids:
                    comments_by_paraid[pid] = row
                if doc_p_idx is not None:
                    comments_by_doc_para.setdefault(doc_p_idx, []).append(row)

        para_plain_texts = ["".join(para.xpath("./w:r/w:t/text()", namespaces=NS)) for para in paragraphs]

    unresolved_comments = [c for c in comments_summary if not c["resolved"]]
    resolved_comments = [c for c in comments_summary if c["resolved"]]

    decisions: list[dict[str, Any]] = []
    accepted_ids: list[str] = []
    rejected_ids: list[str] = []
    pending_finding_ids: list[str] = []
    resolved_finding_ids: list[str] = []
    open_comment_finding_ids: list[str] = []

    if isinstance(manifest, dict) and isinstance(manifest.get("items"), list):
        for item in manifest["items"]:
            fid = str(item.get("finding_id", ""))
            disp = item.get("disposition")
            p_idx = int(item.get("paragraph_index", -1))
            p_txt = para_plain_texts[p_idx] if 0 <= p_idx < len(para_plain_texts) else ""

            if disp == "track":
                orig = str(item.get("original", ""))
                sugg = str(item.get("suggestion", ""))
                p_revs = pending_by_para.get(p_idx, [])
                # Content-based match in target paragraph (immune to Word re-numbering w:id on save!)
                del_still_pending = bool(orig) and any(r["type"] == "del" and r["text"] == orig for r in p_revs)
                ins_still_pending = bool(sugg) and any(r["type"] == "ins" and r["text"] == sugg for r in p_revs)
                still_pending = del_still_pending or ins_still_pending
                if still_pending:
                    state = "PENDING"
                    pending_finding_ids.append(fid)
                else:
                    if sugg and sugg in p_txt and (not orig or orig not in p_txt or orig in sugg):
                        state = "ACCEPTED"
                        accepted_ids.append(fid)
                    elif sugg == "" and orig and orig not in p_txt:
                        state = "ACCEPTED"
                        accepted_ids.append(fid)
                    elif orig and orig in p_txt:
                        state = "REJECTED"
                        rejected_ids.append(fid)
                    else:
                        state = "MODIFIED_BY_RESEARCHER"
                decisions.append({
                    "finding_id": fid,
                    "disposition": "track",
                    "category": item.get("category"),
                    "paragraph_index": p_idx,
                    "decision": state,
                })
            else:
                c_info = None
                cpid = str(item.get("comment_para_id") or "").upper()
                if cpid and cpid in comments_by_paraid:
                    c_info = comments_by_paraid[cpid]
                if c_info is None:
                    # Match by anchored paragraph + author (immune to Word re-numbering w:id & paraId on save)
                    cand_list = comments_by_doc_para.get(p_idx, [])
                    item_author = str(item.get("author") or "")
                    for cand in cand_list:
                        if not item_author or cand["author"] == item_author:
                            c_info = cand
                            break
                    if c_info is None and cand_list:
                        c_info = cand_list[0]
                if c_info is None:
                    cid = item.get("comment_id")
                    if isinstance(cid, int) and cid in comments_by_id:
                        cand = comments_by_id[cid]
                        if not item.get("author") or cand["author"] == item.get("author"):
                            c_info = cand
                if c_info is None:
                    c_state = "DELETED_OR_RESOLVED"
                    resolved_finding_ids.append(fid)
                elif c_info["resolved"]:
                    c_state = "RESOLVED"
                    resolved_finding_ids.append(fid)
                else:
                    c_state = "OPEN"
                    open_comment_finding_ids.append(fid)
                orig = str(item.get("original", ""))
                decisions.append({
                    "finding_id": fid,
                    "disposition": "comment",
                    "category": item.get("category"),
                    "paragraph_index": p_idx,
                    "decision": c_state,
                    "researcher_edited_anchor": bool(orig and orig not in p_txt),
                })

    submission_ready = (len(pending_revisions) == 0) and (len(unresolved_comments) == 0)
    blockers: list[str] = []
    if pending_revisions:
        blockers.append(f"يوجد {len(pending_revisions)} تعديل متعقّب (Track Change) لم يُقبل أو يُرفض بعد.")
    if unresolved_comments:
        blockers.append(f"يوجد {len(unresolved_comments)} تعليق مراجعة مفتوح لم يُغلق (Unresolved) بعد.")

    return {
        "status": "PASS" if submission_ready else "NEEDS_RESEARCHER_CLOSURE",
        "reviewed_docx_path": str(p),
        "reviewed_docx_sha256": digest(p),
        "submission_ready": submission_ready,
        "pre_submission_blockers": blockers,
        "pending_revisions_count": len(pending_revisions),
        "pending_revisions": pending_revisions,
        "comments_total": len(comments_summary),
        "resolved_comments_count": len(resolved_comments),
        "unresolved_comments_count": len(unresolved_comments),
        "unresolved_comments": unresolved_comments,
        "manifest_matched": manifest is not None,
        "accepted_finding_ids": accepted_ids,
        "rejected_finding_ids": rejected_ids,
        "pending_finding_ids": pending_finding_ids,
        "resolved_finding_ids": resolved_finding_ids,
        "open_comment_finding_ids": open_comment_finding_ids,
        "decisions": decisions,
    }


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_aud = sub.add_parser("decision-audit", help="Audit researcher decisions and pre-submission readiness on a reviewed DOCX")
    p_aud.add_argument("reviewed_docx")
    p_aud.add_argument("--manifest", help="Optional review_manifest.json path from track-and-comments run")
    args = ap.parse_args()
    if args.cmd == "decision-audit":
        out = audit_reviewed_docx_decisions(args.reviewed_docx, manifest_path=args.manifest)
        print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
