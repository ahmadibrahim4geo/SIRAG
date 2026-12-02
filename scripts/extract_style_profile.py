"""Extract explicit style and typography settings from an institutional guide or sample DOCX.

Never fabricates missing values: records exact source locators, distinction between
observed DOCX sample formatting and written institutional rules, confidence, and gaps.
"""
import argparse
import json
import re
import zipfile
from pathlib import Path

KNOWN_FONTS = (
    "Traditional Arabic",
    "Simplified Arabic",
    "Sakkal Majalla",
    "Adobe Arabic",
    "Times New Roman",
    "Arial",
    "Amiri",
    "Cairo",
    "Tajawal",
    "Calibri",
    "Cambria",
    "Liberation Serif",
    "Noto Naskh Arabic",
)

ALL_PROFILE_KEYS = (
    "arabic_font",
    "latin_font",
    "body_pt",
    "heading_pts",
    "line_spacing",
    "page_margins_cm",
    "page_size_cm",
    "locale",
)


def extract_from_guide_text(text: str, source_label: str = "guide-text") -> dict:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Non-empty guide text required")
    extracted = {}
    evidence = []

    for idx, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        loc = f"{source_label}:line:{idx}"

        for font in KNOWN_FONTS:
            if re.search(rf"\b{re.escape(font)}\b", stripped, re.IGNORECASE):
                is_latin = font in ("Times New Roman", "Calibri", "Cambria", "Liberation Serif")
                key = "latin_font" if is_latin else "arabic_font"
                if key not in extracted:
                    extracted[key] = font
                    evidence.append({"field": key, "value": font, "locator": loc, "excerpt": stripped[:140], "confidence": "explicit_text"})

        m_body = re.search(r"(?:المتن|النص|الخط الأساسي|body(?:\s+text)?)[^.\n]{0,40}?(?:حجم|بنط|size|pt)?\s*[:=]?\s*(\d{1,2}(?:\.\d)?)\s*(?:pt|نقطة|بنط)?", stripped, re.IGNORECASE)
        if not m_body and not re.search(r"عنوان|heading", stripped, re.IGNORECASE):
            m_body = re.search(r"(?:بنط|حجم الخط)\s*(\d{1,2}(?:\.\d)?)", stripped)
        if m_body and "body_pt" not in extracted:
            val = float(m_body.group(1))
            val = int(val) if val.is_integer() else val
            if 8 <= val <= 36:
                extracted["body_pt"] = val
                evidence.append({"field": "body_pt", "value": val, "locator": loc, "excerpt": stripped[:140], "confidence": "explicit_text"})

        m_head = re.search(r"(?:العناوين|العنوان الرئيسي|headings?)[^.\n]{0,40}?\s(\d{1,2}(?:\.\d)?)\s*(?:pt|نقطة|بنط)?", stripped, re.IGNORECASE)
        if m_head and "heading_1_pt" not in extracted:
            val = float(m_head.group(1))
            val = int(val) if val.is_integer() else val
            if 8 <= val <= 36:
                extracted["heading_1_pt"] = val
                evidence.append({"field": "heading_1_pt", "value": val, "locator": loc, "excerpt": stripped[:140], "confidence": "explicit_text"})

        m_sp = re.search(r"(?:تباعد الأسطر|line\s+spacing|مسافة بين الأسطر)[^.\n]{0,30}?(1(?:\.\d+)?|2(?:\.0)?)", stripped, re.IGNORECASE)
        if m_sp and "line_spacing" not in extracted:
            sp = float(m_sp.group(1))
            if 1.0 <= sp <= 2.5:
                extracted["line_spacing"] = sp
                evidence.append({"field": "line_spacing", "value": sp, "locator": loc, "excerpt": stripped[:140], "confidence": "explicit_text"})

        margins = {}
        for key_m, pat in (
            ("right", r"(?:الهامش الأيمن|يمين|تجليد|right)\s*[:=]?\s*(\d(?:\.\d+)?)\s*(?:سم|cm)"),
            ("left", r"(?:الهامش الأيسر|يسار|left)\s*[:=]?\s*(\d(?:\.\d+)?)\s*(?:سم|cm)"),
            ("top", r"(?:الهامش العلوي|أعلى|top)\s*[:=]?\s*(\d(?:\.\d+)?)\s*(?:سم|cm)"),
            ("bottom", r"(?:الهامش السفلي|أسفل|bottom)\s*[:=]?\s*(\d(?:\.\d+)?)\s*(?:سم|cm)"),
        ):
            mm = re.search(pat, stripped, re.IGNORECASE)
            if mm:
                margins[key_m] = float(mm.group(1))
        if margins:
            extracted.setdefault("page_margins_cm", {}).update(margins)
            evidence.append({"field": "page_margins_cm", "value": margins, "locator": loc, "excerpt": stripped[:140], "confidence": "explicit_text"})

        if re.search(r"\bA4\b", stripped):
            extracted["page_size_cm"] = [21, 29.7]
            evidence.append({"field": "page_size_cm", "value": [21, 29.7], "locator": loc, "excerpt": stripped[:140], "confidence": "explicit_text"})

    missing = [k for k in ALL_PROFILE_KEYS if k not in extracted and not (k == "heading_pts" and "heading_1_pt" in extracted)]
    return {
        "source_type": "written_guideline_text",
        "institutional_mandate": True,
        "extracted_settings": extracted,
        "evidence": evidence,
        "missing_fields": missing,
        "limitations": "Rule-based extraction of explicit values from supplied guideline text only; absent settings remain missing rather than guessed.",
    }


def extract_from_docx_sample(path: str | Path) -> dict:
    from lxml import etree
    from docx_review import NS, safe_members, load_main, parser, digest

    p = Path(path).resolve(strict=True)
    if p.suffix.lower() != ".docx":
        raise ValueError("DOCX input required")
    sha = digest(p)
    extracted = {}
    evidence = []

    with zipfile.ZipFile(p) as z:
        safe_members(z)
        root = load_main(z)
        styles_root = etree.fromstring(z.read("word/styles.xml"), parser()) if "word/styles.xml" in z.namelist() else None

        if styles_root is not None:
            for st in styles_root.findall(f"{{{NS['w']}}}style"):
                if st.get(f"{{{NS['w']}}}styleId") == "Normal":
                    rf = st.find(".//w:rFonts", NS)
                    if rf is not None:
                        cs = rf.get(f"{{{NS['w']}}}cs")
                        asc = rf.get(f"{{{NS['w']}}}ascii")
                        if cs:
                            extracted["arabic_font"] = cs
                            evidence.append({"field": "arabic_font", "value": cs, "locator": "word/styles.xml:style[@styleId='Normal']", "confidence": "observed_from_docx_sample"})
                        if asc:
                            extracted["latin_font"] = asc
                            evidence.append({"field": "latin_font", "value": asc, "locator": "word/styles.xml:style[@styleId='Normal']", "confidence": "observed_from_docx_sample"})
                    sz_cs = st.find(".//w:szCs", NS) or st.find(".//w:sz", NS)
                    if sz_cs is not None and sz_cs.get(f"{{{NS['w']}}}val", "").isdigit():
                        pt = round(int(sz_cs.get(f"{{{NS['w']}}}val")) / 2, 1)
                        extracted["body_pt"] = int(pt) if pt.is_integer() else pt
                        evidence.append({"field": "body_pt", "value": extracted["body_pt"], "locator": "word/styles.xml:style[@styleId='Normal']", "confidence": "observed_from_docx_sample"})

        for idx, para in enumerate(root.xpath(".//w:body//w:p", namespaces=NS)):
            rf = para.find(".//w:r/w:rPr/w:rFonts", NS)
            if rf is not None:
                cs = rf.get(f"{{{NS['w']}}}cs")
                asc = rf.get(f"{{{NS['w']}}}ascii")
                if cs and "arabic_font" not in extracted:
                    extracted["arabic_font"] = cs
                    evidence.append({"field": "arabic_font", "value": cs, "locator": f"word/document.xml:p[{idx}]", "confidence": "observed_from_docx_sample"})
                if asc and "latin_font" not in extracted:
                    extracted["latin_font"] = asc
                    evidence.append({"field": "latin_font", "value": asc, "locator": f"word/document.xml:p[{idx}]", "confidence": "observed_from_docx_sample"})
            sz = para.find(".//w:r/w:rPr/w:szCs", NS) or para.find(".//w:r/w:rPr/w:sz", NS)
            if sz is not None and sz.get(f"{{{NS['w']}}}val", "").isdigit() and "body_pt" not in extracted:
                pt = round(int(sz.get(f"{{{NS['w']}}}val")) / 2, 1)
                extracted["body_pt"] = int(pt) if pt.is_integer() else pt
                evidence.append({"field": "body_pt", "value": extracted["body_pt"], "locator": f"word/document.xml:p[{idx}]", "confidence": "observed_from_docx_sample"})
            if "arabic_font" in extracted and "body_pt" in extracted:
                break

        sect = root.find(".//w:sectPr", NS)
        if sect is not None:
            pgsz = sect.find(f"{{{NS['w']}}}pgSz", NS)
            if pgsz is not None:
                wv, hv = pgsz.get(f"{{{NS['w']}}}w"), pgsz.get(f"{{{NS['w']}}}h")
                if wv and hv and wv.isdigit() and hv.isdigit():
                    dims = [round(int(wv) * 2.54 / 1440, 2), round(int(hv) * 2.54 / 1440, 2)]
                    extracted["page_size_cm"] = dims
                    evidence.append({"field": "page_size_cm", "value": dims, "locator": "word/document.xml:sectPr/pgSz", "confidence": "observed_from_docx_sample"})
            pgmar = sect.find(f"{{{NS['w']}}}pgMar", NS)
            if pgmar is not None:
                mar = {}
                for side in ("top", "bottom", "left", "right"):
                    raw = pgmar.get(f"{{{NS['w']}}}{side}")
                    if raw and raw.isdigit():
                        mar[side] = round(int(raw) * 2.54 / 1440, 2)
                if mar:
                    extracted["page_margins_cm"] = mar
                    evidence.append({"field": "page_margins_cm", "value": mar, "locator": "word/document.xml:sectPr/pgMar", "confidence": "observed_from_docx_sample"})

    missing = [k for k in ALL_PROFILE_KEYS if k not in extracted]
    return {
        "source_type": "sample_docx",
        "institutional_mandate": False,
        "source_sha256": sha,
        "extracted_settings": extracted,
        "evidence": evidence,
        "missing_fields": missing,
        "limitations": "Observed settings from a sample DOCX do not by themselves establish an official institutional mandate; ask researcher or confirm written guide.",
    }


def extract_profile(path: str | Path) -> dict:
    p = Path(path).resolve(strict=True)
    if p.suffix.lower() == ".docx":
        return extract_from_docx_sample(p)
    return extract_from_guide_text(p.read_text(encoding="utf-8"), source_label=p.name)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input_path")
    args = ap.parse_args()
    print(json.dumps(extract_profile(args.input_path), ensure_ascii=False, indent=2))
