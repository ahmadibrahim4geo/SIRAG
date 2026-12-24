"""Document-format adapters for DIA preserving DOCX OOXML, TXT, MD, HTML, CSV/XLSX, PDF read-only."""
import copy
import csv
import html
import io
import re
import zipfile
from pathlib import Path

import defusedxml.ElementTree as DET
import lxml.etree as LET

from scripts.docx_review import NS, parser, safe_members, tag
from scripts.academic_docx import R_ORDER, props, setprop
from .morph_syntax_analyzer import AR_WORD_RE
from .operations import run_dia_operation
from .protected_spans import find_protected_ranges, is_span_protected
from .unicode_contract import explain_diacritic_diff, strip_word_marks

W_T = tag("t")
W_P = tag("p")
W_R = tag("r")
W_INSTR = tag("instrText")
W_FIELD_CHAR = tag("fldChar")
W_REL_COMMENTS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments"
R_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"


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


def _rpr_sig(run) -> bytes:
    rp = run.find(tag("rPr"))
    if rp is None or (not len(rp) and not rp.attrib):
        return b""
    return LET.tostring(rp, method="c14n", exclusive=True)


def _slice_run(template_run, value: str, *, color_hex: str | None = None):
    r = copy.deepcopy(template_run)
    t = r.find(W_T)
    if t is None:
        t = LET.SubElement(r, W_T)
    t.text = value
    if value != value.strip():
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    else:
        t.attrib.pop("{http://www.w3.org/XML/1998/namespace}space", None)
    if color_hex:
        rp = props(r, "rPr")
        c = setprop(rp, "color", {"val": color_hex.upper()}, R_ORDER)
        for k in list(c.attrib):
            if k != tag("val"):
                del c.attrib[k]
    return r


def _prepare_dia_comments_part(z, namelist):
    if any(re.search(r"word/comments(?:Extended|Extensible|Ids)|word/people", n, re.I) for n in namelist):
        raise ValueError("Modern comment extensions present; preserve manually in native Word")
    rels = LET.fromstring(z.read("word/_rels/document.xml.rels"), parser())
    types = LET.fromstring(z.read("[Content_Types].xml"), parser())
    rel_existing = [x for x in rels if x.get("Type") == W_REL_COMMENTS]
    extra_parts = {}
    if rel_existing:
        if (len(rel_existing) != 1 or rel_existing[0].get("Target") != "comments.xml"
                or rel_existing[0].get("TargetMode") == "External" or "word/comments.xml" not in namelist):
            raise ValueError("Unsupported existing comments relationship")
        comments = LET.fromstring(z.read("word/comments.xml"), parser())
    else:
        if "word/comments.xml" in namelist or any(x.get("PartName") == "/word/comments.xml" for x in types):
            raise ValueError("Orphan comments part in DOCX")
        comments = LET.Element(tag("comments"), nsmap=NS)
        existing_ids = {x.get("Id") for x in rels}
        n = 1
        while f"rId{n}" in existing_ids:
            n += 1
        LET.SubElement(rels, f"{{{R_NS}}}Relationship", Id=f"rId{n}", Type=W_REL_COMMENTS, Target="comments.xml")
        LET.SubElement(
            types,
            f"{{{CT_NS}}}Override",
            PartName="/word/comments.xml",
            ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml",
        )
        extra_parts["word/_rels/document.xml.rels"] = LET.tostring(rels, encoding="UTF-8", xml_declaration=True, standalone=True)
        extra_parts["[Content_Types].xml"] = LET.tostring(types, encoding="UTF-8", xml_declaration=True, standalone=True)
    cid = max([int(x) for x in comments.xpath("//@w:id", namespaces=NS) if x.isdigit()], default=-1) + 1
    return comments, cid, extra_parts


def _resolve_paragraph_proposed_text(paragraph_text: str, p_idx: int, config: dict, proposed_paragraphs: dict | None) -> str | None:
    if isinstance(proposed_paragraphs, dict):
        cand = proposed_paragraphs.get(p_idx) if p_idx in proposed_paragraphs else proposed_paragraphs.get(str(p_idx))
        if isinstance(cand, str) and strip_word_marks(cand) == strip_word_marks(paragraph_text):
            return cand
    raw_prop = config.get("proposed_text")
    if isinstance(raw_prop, str) and raw_prop.strip():
        bare_para = strip_word_marks(paragraph_text)
        if strip_word_marks(raw_prop) == bare_para:
            return raw_prop
        for line in raw_prop.splitlines():
            if line.strip() and strip_word_marks(line.strip()) == bare_para.strip():
                return line.strip()
    return None


def _prepend_dia_legend(tree, *, mode_label: str, words_updated: int, color_hex: str) -> None:
    body = tree.find(tag("body"))
    if body is None:
        return
    p_el = LET.Element(tag("p"))
    p_pr = LET.SubElement(p_el, tag("pPr"))
    LET.SubElement(p_pr, tag("bidi"), {tag("val"): "1"})
    r_head = LET.SubElement(p_el, W_R)
    rp_h = props(r_head, "rPr")
    LET.SubElement(rp_h, tag("b"))
    t_h = LET.SubElement(r_head, W_T)
    t_h.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t_h.text = f"[سِرَاج — نسخة الضبط والتشكيل | المستوى: {mode_label} | الكلمات المعدّلة: {words_updated}] "
    r_col = LET.SubElement(p_el, W_R)
    rp_c = props(r_col, "rPr")
    setprop(rp_c, "color", {"val": color_hex.upper()}, R_ORDER)
    t_c = LET.SubElement(r_col, W_T)
    t_c.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t_c.text = f"■ اللون الأخضر (#{color_hex.upper()}) يميّز الكلمات التي أُضيف إليها التشكيل فقط."
    body.insert(0, p_el)


def process_docx_copy(
    in_docx: str | Path,
    out_docx: str | Path,
    brief: dict | None = None,
    *,
    highlight_changes: bool = False,
    color_hex: str = "0B4D2C",
    add_comments: bool = False,
    include_legend: bool = False,
    proposed_paragraphs: dict | None = None,
) -> dict:
    """Apply DIA selectively with full-paragraph context across DOCX OOXML runs, highlighting only changed words."""
    if not re.fullmatch(r"[0-9A-Fa-f]{6}", str(color_hex)):
        raise ValueError(f"Invalid hex color: {color_hex}")
    ip, op = Path(in_docx), Path(out_docx)
    if ip.resolve() == op.resolve():
        raise ValueError("Refusing to overwrite original input DOCX; specify a distinct output path.")

    config = dict(brief or {})
    mode_label = str(config.get("mode", "D1")).upper()
    preset_resolved = mode_label
    paragraphs_updated = 0
    runs_updated = 0
    words_updated = 0
    skipped_protected_elems = 0
    skipped_cross_run_words = 0
    comments_added = 0
    diacritic_diffs: list[dict] = []

    with zipfile.ZipFile(ip, "r") as zin:
        safe_members(zin)
        xml_parser = parser()
        updated_parts = {}
        comments_el, next_cid, extra_comment_parts = (
            _prepare_dia_comments_part(zin, zin.namelist()) if add_comments else (None, 0, {})
        )

        for name in ("word/document.xml", "word/footnotes.xml", "word/endnotes.xml"):
            if name not in zin.namelist():
                continue
            raw = zin.read(name)
            DET.fromstring(raw)
            tree = LET.fromstring(raw, xml_parser)
            part_changed = False

            for p_idx, p in enumerate(tree.iter(W_P)):
                paragraphs_updated += 1
                if p.find(f".//{W_FIELD_CHAR}") is not None:
                    skipped_protected_elems += 1
                    continue

                chunks = [t for t in p.iter(W_T) if next(t.iterancestors(W_P), None) is p and t.text]
                if not chunks:
                    continue

                chunk_meta = []
                cursor = 0
                for t in chunks:
                    txt = t.text or ""
                    run = t.getparent()
                    editable = run is not None and run.tag == W_R and run.getparent() is p and run.find(W_INSTR) is None
                    if not editable:
                        skipped_protected_elems += 1
                    chunk_meta.append([t, run, txt, cursor, cursor + len(txt), editable])
                    cursor += len(txt)

                paragraph_text = "".join(item[2] for item in chunk_meta)
                ranges = find_protected_ranges(
                    paragraph_text,
                    config.get("protected_spans", []) or [],
                    protect_quotes=config.get("protect_quotes", True),
                )
                para_cfg = dict(config)
                matched_prop = _resolve_paragraph_proposed_text(paragraph_text, p_idx, config, proposed_paragraphs)
                if matched_prop is not None:
                    para_cfg["proposed_text"] = matched_prop
                else:
                    para_cfg.pop("proposed_text", None)

                res = run_dia_operation(paragraph_text, para_cfg)
                preset_resolved = res.get("preset_resolved", preset_resolved)
                out_para = res["output_text"]
                q_changes = res.get("quran_canonicalizations") or []
                if out_para == paragraph_text:
                    continue
                if q_changes and strip_word_marks(out_para) != strip_word_marks(paragraph_text):
                    # Apply exact Quranic canonicalization spans (verbatim Tanzil + ﴿...﴾ brackets) directly to runs
                    applied_q = False
                    for qc in reversed(q_changes):
                        qa, qb = qc["start"], qc["end"]
                        qrepl = qc["replacement"]
                        overlapping = [cm for cm in chunk_meta if cm[5] and cm[3] < qb and cm[4] > qa]
                        if not overlapping:
                            continue
                        first_t, first_run, first_txt, first_lo, _, _ = overlapping[0]
                        _, _, last_txt, last_lo, _, _ = overlapping[-1]
                        head = first_txt[: qa - first_lo]
                        tail = last_txt[qb - last_lo :]
                        new_txt = head + qrepl + tail
                        first_t.text = new_txt
                        if new_txt != new_txt.strip():
                            first_t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
                        else:
                            first_t.attrib.pop("{http://www.w3.org/XML/1998/namespace}space", None)
                        overlapping[0][2] = new_txt
                        if len(overlapping) > 1:
                            for extra_cm in overlapping[1:]:
                                p.remove(extra_cm[1])
                                extra_cm[5] = False
                        runs_updated += 1
                        words_updated += len(qrepl.split())
                        part_changed = True
                        applied_q = True
                    if applied_q:
                        continue
                if strip_word_marks(out_para) != strip_word_marks(paragraph_text):
                    continue

                orig_tokens = list(AR_WORD_RE.finditer(paragraph_text))
                out_tokens = list(AR_WORD_RE.finditer(out_para))
                if len(orig_tokens) != len(out_tokens):
                    continue

                edits = []
                for om, nm in zip(orig_tokens, out_tokens):
                    ow, nw = om.group(0), nm.group(0)
                    if ow == nw or strip_word_marks(ow) != strip_word_marks(nw):
                        continue
                    a, b = om.span()
                    if is_span_protected(a, b, ranges):
                        skipped_protected_elems += 1
                        continue
                    overlapping = [cm for cm in chunk_meta if cm[3] < b and cm[4] > a]
                    if not overlapping or any(not cm[5] for cm in overlapping):
                        skipped_protected_elems += 1
                        continue
                    if len({_rpr_sig(cm[1]) for cm in overlapping}) != 1:
                        skipped_cross_run_words += 1
                        continue
                    edits.append((a, b, ow, nw, overlapping))

                if not edits:
                    continue

                # Record diffs in natural forward order, apply OOXML splices right-to-left
                para_diffs = []
                for a, b, ow, nw, overlapping in edits:
                    diff = explain_diacritic_diff(ow, nw)
                    if diff["changed_count"]:
                        para_diffs.append((a, b, ow, nw, diff, overlapping))

                # Group word replacements cleanly right-to-left while keeping offsets valid per chunk
                for a, b, ow, nw, diff, overlapping in reversed(para_diffs):
                    first_t, first_run, first_txt, first_lo, _, _ = overlapping[0]
                    _, _, last_txt, last_lo, _, _ = overlapping[-1]
                    head = first_txt[: a - first_lo]
                    tail = last_txt[b - last_lo :]

                    if not highlight_changes and not (add_comments and name == "word/document.xml"):
                        # Fast in-place text update without splitting runs
                        new_txt = head + nw + tail
                        first_t.text = new_txt
                        if new_txt != new_txt.strip():
                            first_t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
                        else:
                            first_t.attrib.pop("{http://www.w3.org/XML/1998/namespace}space", None)
                        overlapping[0][2] = new_txt
                        if len(overlapping) > 1:
                            for extra_cm in overlapping[1:]:
                                p.remove(extra_cm[1])
                                extra_cm[5] = False
                        runs_updated += 1
                    else:
                        insert_at = p.index(first_run)
                        for _, rr, _, _, _, _ in overlapping:
                            p.remove(rr)
                        nodes = []
                        if head:
                            nodes.append(_slice_run(first_run, head))
                        if comments_el is not None and name == "word/document.xml":
                            cid = next_cid
                            next_cid += 1
                            k_attr = {tag("id"): str(cid)}
                            nodes.append(LET.Element(tag("commentRangeStart"), k_attr))
                            nodes.append(_slice_run(first_run, nw, color_hex=color_hex if highlight_changes else None))
                            nodes.append(LET.Element(tag("commentRangeEnd"), k_attr))
                            ref_r = LET.Element(W_R)
                            LET.SubElement(ref_r, tag("commentReference"), k_attr)
                            nodes.append(ref_r)
                            c_el = LET.SubElement(
                                comments_el,
                                tag("comment"),
                                {**k_attr, tag("author"): "SIRAG (DIA)"},
                            )
                            cp = LET.SubElement(c_el, W_P)
                            cr = LET.SubElement(cp, W_R)
                            ct = LET.SubElement(cr, W_T)
                            ct.text = f"[تشكيل | {mode_label}] «{ow}» ← «{nw}» | {diff['summary_ar']}"
                            comments_added += 1
                        else:
                            nodes.append(_slice_run(first_run, nw, color_hex=color_hex if highlight_changes else None))
                        if tail:
                            nodes.append(_slice_run(first_run, tail))
                        for off, node in enumerate(nodes):
                            p.insert(insert_at + off, node)
                        runs_updated += 1
                        # Update chunk metadata offsets/refs if another earlier word shares the head chunk
                        if head and len(overlapping) == 1:
                            overlapping[0][0] = nodes[0].find(W_T)
                            overlapping[0][1] = nodes[0]
                            overlapping[0][2] = head
                            overlapping[0][4] = a
                        elif not head and len(overlapping) == 1:
                            overlapping[0][5] = False

                    words_updated += 1
                    part_changed = True

                for _, _, ow, nw, diff, _ in para_diffs:
                    diacritic_diffs.append({
                        "part": name,
                        "paragraph_index": p_idx,
                        "original": ow,
                        "suggested": nw,
                        **diff,
                    })

            if name == "word/document.xml" and include_legend:
                _prepend_dia_legend(tree, mode_label=mode_label, words_updated=words_updated, color_hex=color_hex)
                part_changed = True
            if part_changed:
                updated_parts[name] = LET.tostring(tree, xml_declaration=True, encoding="UTF-8")

        if comments_el is not None and comments_added > 0:
            updated_parts.update(extra_comment_parts)
            updated_parts["word/comments.xml"] = LET.tostring(comments_el, xml_declaration=True, encoding="UTF-8", standalone=True)

        with zipfile.ZipFile(op, "x", compression=zipfile.ZIP_DEFLATED) as zout:
            for name in zin.namelist():
                zout.writestr(name, updated_parts[name] if name in updated_parts else zin.read(name))
            for fname, payload in updated_parts.items():
                if fname not in zin.namelist():
                    zout.writestr(fname, payload)

    return {
        "input": str(ip),
        "output": str(op),
        "mode": mode_label,
        "preset_resolved": preset_resolved,
        "paragraphs_scanned": paragraphs_updated,
        "runs_updated": runs_updated,
        "words_updated": words_updated,
        "protected_xml_elements_preserved": skipped_protected_elems,
        "skipped_cross_run_words": skipped_cross_run_words,
        "highlighted_color": color_hex.upper() if highlight_changes else None,
        "comments_added": comments_added,
        "legend_included": bool(include_legend),
        "diacritic_diffs": diacritic_diffs,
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
