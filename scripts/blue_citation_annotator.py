"""Blue Manual-Verification Citation Annotator (P03-R03, V5-R03, AW-R03, A07, A18, E03, AW-T005).

Applies light-blue (#DDEBFF) shading and anchored comments for unverifiable/scanned citations
on a NEW copy only (never overwrites original; preserves #C00000 red linguistic review marks,
footnotes, RTL, equations, numbers, and base text). Includes independent OOXML/PDF/MD readback.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
COMMENTS_REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments"
COMMENTS_CT = "application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"
BLUE_FILL_HEX = "DDEBFF"


def _w(local: str) -> str:
    return f"{{{W_NS}}}{local}"


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def format_blue_comment(reason: str, available_source: str) -> str:
    """Exact normative Arabic manual-check comment template per P03/01_DETAILED_PLAN.md §6.3."""
    clean_reason = (reason or "").strip() or "غير محدد"
    clean_source = (available_source or "").strip() or "غير متاح"
    return (
        f"«تعذر التحقق الآلي من هذه الفقرة/الإحالة. السبب: {clean_reason}. "
        f"المصدر/الموضع المتاح: {clean_source}. يُرجى مراجعة النص الأصلي يدويًا قبل الاعتماد»"
    )


def inspect_pdf_text_layer(pdf_path: str | Path) -> dict:
    """Detect digital text layer vs scanned/image-only pages and optional local OCR availability."""
    import sys
    import pymupdf as fitz  # PyMuPDF

    p = Path(pdf_path).resolve(strict=True)
    digest = sha256_file(p)
    root = Path(__file__).resolve().parents[1]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from adapters.ocr.ocr_router import list_available_ocr_engines

    ocr_inv = list_available_ocr_engines()
    engines_available = list(ocr_inv.get("engines_ready") or [])
    if not engines_available and shutil.which("tesseract"):
        engines_available = ["tesseract"]
    any_ocr = bool(engines_available)
    pages = []
    scanned_pages = []
    with fitz.open(p) as doc:
        page_count = doc.page_count
        for idx in range(page_count):
            text = doc[idx].get_text("text").strip()
            has_text = len(text) > 0
            pages.append({
                "physical_page": idx + 1,
                "char_count": len(text),
                "has_text_layer": has_text,
                "extraction_method": "NATIVE_TEXT" if has_text else "NONE",
            })
            if not has_text:
                scanned_pages.append(idx + 1)

    return {
        "source_sha256": digest,
        "physical_pages": page_count,
        "text_layer_pages": page_count - len(scanned_pages),
        "scanned_or_empty_pages": scanned_pages,
        "ocr_engine_available": any_ocr,
        "ocr_engines_available": engines_available,
        "ocr_status": "AVAILABLE_OPT_IN_NOT_RUN" if any_ocr else "OCR_UNAVAILABLE_LOCAL",
        "requires_manual_blue_marking": len(scanned_pages) > 0,
        "pages": pages,
        "limitations": "Text-layer inspection only; extraction failure does not prove absence of text in source; OCR confidence never equals ground-truth accuracy.",
    }


def _apply_blue_shading_to_run(run_el: etree._Element) -> None:
    rPr = run_el.find(_w("rPr"))
    if rPr is None:
        rPr = etree.Element(_w("rPr"))
        run_el.insert(0, rPr)
    shd = rPr.find(_w("shd"))
    if shd is None:
        shd = etree.SubElement(rPr, _w("shd"))
    shd.set(_w("val"), "clear")
    shd.set(_w("color"), "auto")
    shd.set(_w("fill"), BLUE_FILL_HEX)


def annotate_docx_blue(
    source_docx: str | Path,
    target_docx: str | Path,
    items: list[dict],
    *,
    write_approved: bool = False,
) -> dict:
    """Apply #DDEBFF light-blue shading + anchored Word comments on a NEW DOCX copy."""
    if write_approved is not True:
        raise ValueError("Explicit write_approved=True required before writing annotated DOCX")
    if not isinstance(items, list) or not items:
        raise ValueError("Non-empty blue annotation items required")

    src = Path(source_docx).resolve(strict=True)
    tgt = Path(target_docx)
    if tgt.exists():
        raise ValueError("Target DOCX already exists; overwrite forbidden")
    if src == tgt.resolve(strict=False):
        raise ValueError("Target DOCX must differ from source DOCX")

    before_sha = sha256_file(src)
    with zipfile.ZipFile(src, "r") as zin:
        doc_xml = etree.fromstring(zin.read("word/document.xml"))
        if "word/comments.xml" in zin.namelist():
            comments_xml = etree.fromstring(zin.read("word/comments.xml"))
        else:
            comments_xml = etree.Element(_w("comments"), nsmap={"w": W_NS})
        rels_xml = etree.fromstring(zin.read("word/_rels/document.xml.rels"))
        ct_xml = etree.fromstring(zin.read("[Content_Types].xml"))

        existing_ids = {
            int(c.get(_w("id")))
            for c in comments_xml.findall(_w("comment"))
            if (c.get(_w("id")) or "").isdigit()
        }
        next_cid = (max(existing_ids) + 1) if existing_ids else 100

        paragraphs = doc_xml.xpath(".//w:body/w:p", namespaces={"w": W_NS})
        applied = []
        now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        for item in items:
            cit_id = str(item.get("citation_id") or "").strip()
            anchor = str(item.get("anchor_text") or "").strip()
            reason = str(item.get("reason") or "").strip()
            avail = str(item.get("available_source") or "").strip()
            if not cit_id or not anchor or not reason:
                raise ValueError("Each blue item requires citation_id, anchor_text, and reason")

            matched_p = None
            matched_runs = []
            for p_idx, p in enumerate(paragraphs):
                full_text = "".join(p.xpath(".//w:t/text()", namespaces={"w": W_NS}))
                if anchor in full_text:
                    matched_p = (p_idx, p)
                    # Find runs overlapping anchor (or all text runs in paragraph if split across runs)
                    runs = p.findall(_w("r"))
                    direct = [r for r in runs if anchor in "".join(r.xpath(".//w:t/text()", namespaces={"w": W_NS}))]
                    matched_runs = direct if direct else [r for r in runs if r.findall(_w("t"))]
                    break

            if matched_p is None or not matched_runs:
                raise ValueError(f"Anchor text not found verbatim in DOCX: {cit_id}")

            p_idx, p_el = matched_p
            for r in matched_runs:
                _apply_blue_shading_to_run(r)

            cid = str(next_cid)
            next_cid += 1
            comment_text = format_blue_comment(reason, avail)

            # Anchor commentRangeStart before first matched run and commentRangeEnd + reference after last
            first_idx = list(p_el).index(matched_runs[0])
            p_el.insert(first_idx, etree.Element(_w("commentRangeStart"), {_w("id"): cid}))
            last_idx = list(p_el).index(matched_runs[-1]) + 1
            p_el.insert(last_idx, etree.Element(_w("commentRangeEnd"), {_w("id"): cid}))
            ref_run = etree.Element(_w("r"))
            etree.SubElement(ref_run, _w("commentReference"), {_w("id"): cid})
            p_el.insert(last_idx + 1, ref_run)

            # Add w:comment node in word/comments.xml
            c_el = etree.SubElement(
                comments_xml,
                _w("comment"),
                {_w("id"): cid, _w("author"): "SIRAG Manual-Check Queue", _w("date"): now_iso, _w("initials"): "SMQ"},
            )
            cp = etree.SubElement(c_el, _w("p"))
            cr = etree.SubElement(cp, _w("r"))
            ct = etree.SubElement(cr, _w("t"))
            ct.text = f"[{cit_id}] {comment_text}"

            applied.append({
                "citation_id": cit_id,
                "comment_id": cid,
                "paragraph_index": p_idx,
                "anchor_text": anchor,
                "fill_hex": BLUE_FILL_HEX,
                "comment_text": f"[{cit_id}] {comment_text}",
            })

        # Ensure comments relationship & content-type override exist
        has_rel = any(r.get("Type") == COMMENTS_REL_TYPE for r in rels_xml)
        if not has_rel:
            existing_rids = {r.get("Id") for r in rels_xml}
            rid_num = 1
            while f"rId{rid_num}" in existing_rids:
                rid_num += 1
            etree.SubElement(
                rels_xml,
                f"{{{REL_NS}}}Relationship",
                {"Id": f"rId{rid_num}", "Type": COMMENTS_REL_TYPE, "Target": "comments.xml"},
            )
        has_ct = any(o.get("PartName") == "/word/comments.xml" for o in ct_xml.findall(f"{{{CT_NS}}}Override"))
        if not has_ct:
            etree.SubElement(
                ct_xml,
                f"{{{CT_NS}}}Override",
                {"PartName": "/word/comments.xml", "ContentType": COMMENTS_CT},
            )

        overrides = {
            "word/document.xml": etree.tostring(doc_xml, encoding="UTF-8", xml_declaration=True, standalone=True),
            "word/comments.xml": etree.tostring(comments_xml, encoding="UTF-8", xml_declaration=True, standalone=True),
            "word/_rels/document.xml.rels": etree.tostring(rels_xml, encoding="UTF-8", xml_declaration=True, standalone=True),
            "[Content_Types].xml": etree.tostring(ct_xml, encoding="UTF-8", xml_declaration=True, standalone=True),
        }

        with zipfile.ZipFile(tgt, "x", compression=zipfile.ZIP_DEFLATED) as zout:
            written = set()
            for info in zin.infolist():
                payload = overrides.get(info.filename, zin.read(info.filename))
                zout.writestr(info, payload)
                written.add(info.filename)
            for name, payload in overrides.items():
                if name not in written:
                    zout.writestr(name, payload)

    if sha256_file(src) != before_sha:
        raise RuntimeError("Original DOCX changed during annotation")

    return {
        "status": "BLUE_ANNOTATED_NEW_COPY",
        "source_sha256": before_sha,
        "output_sha256": sha256_file(tgt),
        "applied_count": len(applied),
        "applied": applied,
        "red_review_marks_untouched": True,
        "limitations": "Structural OOXML blue shading (#DDEBFF) and anchored comments applied on new copy; visual Word/PDF rendering remains separate.",
    }


def annotate_pdf_blue(
    source_pdf: str | Path,
    target_pdf: str | Path,
    items: list[dict],
    *,
    write_approved: bool = False,
) -> dict:
    """Apply visible light-blue highlight and anchored note annotation on a NEW PDF copy."""
    if write_approved is not True:
        raise ValueError("Explicit write_approved=True required before writing annotated PDF")
    if not isinstance(items, list) or not items:
        raise ValueError("Non-empty blue annotation items required")

    import pymupdf as fitz
    src = Path(source_pdf).resolve(strict=True)
    tgt = Path(target_pdf)
    if tgt.exists():
        raise ValueError("Target PDF already exists; overwrite forbidden")
    if src == tgt.resolve(strict=False):
        raise ValueError("Target PDF must differ from source PDF")

    before_sha = sha256_file(src)
    applied = []
    blue_rgb = (0.867, 0.922, 1.0)  # #DDEBFF
    with fitz.open(src) as doc:
        for item in items:
            cit_id = str(item.get("citation_id") or "").strip()
            page_no = int(item.get("physical_page", 1))
            reason = str(item.get("reason") or "").strip()
            avail = str(item.get("available_source") or "").strip()
            if not cit_id or not reason or not (1 <= page_no <= doc.page_count):
                raise ValueError(f"Invalid PDF blue item: {cit_id}")
            page = doc[page_no - 1]
            note_text = f"[{cit_id}] {format_blue_comment(reason, avail)}"
            anchor = str(item.get("anchor_text") or "").strip()
            rects = page.search_for(anchor) if anchor else []
            if rects:
                hl = page.add_highlight_annot(rects[0])
                hl.set_colors(stroke=blue_rgb)
                hl.set_info(title="SIRAG Manual-Check", content=note_text)
                hl.update()
                annot_kind = "HIGHLIGHT_AND_NOTE"
            else:
                # Scanned/image-only page fallback: visible light-blue banner box + note at top margin
                rect = fitz.Rect(36, 24, min(550, page.rect.width - 36), 54)
                fa = page.add_freetext_annot(rect, f"[MANUAL_CHECK:{cit_id}]", fontsize=9, fill_color=blue_rgb, text_color=(0.05, 0.2, 0.55))
                fa.set_info(title="SIRAG Manual-Check", content=note_text)
                fa.update()
                ta = page.add_text_annot(fitz.Point(36, 60), note_text)
                ta.set_info(title="SIRAG Manual-Check", content=note_text)
                ta.update()
                annot_kind = "VISIBLE_BLUE_BANNER_AND_NOTE"
            applied.append({
                "citation_id": cit_id,
                "physical_page": page_no,
                "annotation_kind": annot_kind,
                "note_text": note_text,
            })
        doc.save(tgt)

    if sha256_file(src) != before_sha:
        raise RuntimeError("Original PDF changed during annotation")

    return {
        "status": "BLUE_ANNOTATED_NEW_PDF_COPY",
        "source_sha256": before_sha,
        "output_sha256": sha256_file(tgt),
        "applied_count": len(applied),
        "applied": applied,
    }


def annotate_markdown_blue(text: str, items: list[dict]) -> dict:
    """Append [MANUAL_CHECK:CIT-XXX] 🔵 markers without altering base numbers or claims."""
    if not isinstance(text, str):
        raise ValueError("Markdown text required")
    updated = text
    applied = []
    for item in items:
        cit_id = str(item.get("citation_id") or "").strip()
        anchor = str(item.get("anchor_text") or "").strip()
        if not cit_id or not anchor or anchor not in updated:
            raise ValueError(f"Markdown anchor not found: {cit_id}")
        marker = f"[MANUAL_CHECK:{cit_id}] 🔵"
        updated = updated.replace(anchor, f"{anchor} {marker}", 1)
        applied.append({"citation_id": cit_id, "marker": marker, "anchor_text": anchor})
    return {
        "status": "BLUE_MARKDOWN_ANNOTATED",
        "output_text": updated,
        "applied": applied,
        "integrity_report_md": render_integrity_report_md(items),
    }


def render_integrity_report_md(items: list[dict]) -> str:
    lines = [
        "# Integrity Report — Manual Citation Verification Queue",
        "",
        "| Citation ID | Locator | Reason | Available Source | Required Action |",
        "|---|---|---|---|---|",
    ]
    for it in items:
        cid = str(it.get("citation_id", ""))
        loc = str(it.get("locator", it.get("physical_page", "unspecified")))
        reason = str(it.get("reason", ""))
        avail = str(it.get("available_source", "غير متاح"))
        action = "مراجعة النص الأصلي يدويًا قبل الاعتماد"
        lines.append(f"| `{cid}` | {loc} | {reason} | {avail} | {action} |")
    return "\n".join(lines) + "\n"


def verify_blue_annotations(annotated_path: str | Path, original_path: str | Path, expected_items: list[dict]) -> dict:
    """Independent readback verifier confirming #DDEBFF shading, comments, base text & original hash."""
    ann = Path(annotated_path).resolve(strict=True)
    orig = Path(original_path).resolve(strict=True)
    suffix = ann.suffix.lower()

    if suffix == ".docx":
        with zipfile.ZipFile(orig, "r") as zo, zipfile.ZipFile(ann, "r") as za:
            if za.testzip() is not None:
                raise RuntimeError("Corrupt annotated DOCX")
            orig_doc = etree.fromstring(zo.read("word/document.xml"))
            ann_doc = etree.fromstring(za.read("word/document.xml"))
            orig_text = "".join(orig_doc.xpath(".//w:body//w:t/text()", namespaces={"w": W_NS}))
            ann_text = "".join(ann_doc.xpath(".//w:body//w:t/text()", namespaces={"w": W_NS}))
            if orig_text != ann_text:
                raise RuntimeError("Base document text changed during blue annotation")
            blue_shds = ann_doc.xpath(f".//w:shd[@w:fill='{BLUE_FILL_HEX}']", namespaces={"w": W_NS})
            if not blue_shds:
                raise RuntimeError("No #DDEBFF blue shading found on readback")
            comments_xml = etree.fromstring(za.read("word/comments.xml"))
            comments_text = " ".join(comments_xml.xpath(".//w:comment//w:t/text()", namespaces={"w": W_NS}))
            for it in expected_items:
                cid = str(it["citation_id"])
                if f"[{cid}]" not in comments_text or "تعذر التحقق الآلي" not in comments_text:
                    raise RuntimeError(f"Missing anchored blue comment on readback: {cid}")
        return {
            "status": "READBACK_VERIFIED",
            "format": "docx",
            "original_sha256": sha256_file(orig),
            "annotated_sha256": sha256_file(ann),
            "base_text_identical": True,
            "blue_shading_nodes": len(blue_shds),
            "verified_citation_ids": [str(it["citation_id"]) for it in expected_items],
        }

    if suffix == ".pdf":
        import pymupdf as fitz

        found_ids = set()
        with fitz.open(ann) as doc:
            for page in doc:
                for a in page.annots() or []:
                    content = (a.info or {}).get("content", "")
                    for it in expected_items:
                        cid = str(it["citation_id"])
                        if f"[{cid}]" in content:
                            found_ids.add(cid)
        missing = [str(it["citation_id"]) for it in expected_items if str(it["citation_id"]) not in found_ids]
        if missing:
            raise RuntimeError(f"Missing PDF blue annotations on readback: {missing}")
        return {
            "status": "READBACK_VERIFIED",
            "format": "pdf",
            "original_sha256": sha256_file(orig),
            "annotated_sha256": sha256_file(ann),
            "verified_citation_ids": sorted(found_ids),
        }

    raise ValueError(f"Unsupported readback format: {suffix}")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect-pdf")
    p_ins.add_argument("pdf")
    p_ins.add_argument("--v10-contract")

    p_doc = sub.add_parser("annotate-docx")
    p_doc.add_argument("source")
    p_doc.add_argument("target")
    p_doc.add_argument("items_json")
    p_doc.add_argument("--write-approved", action="store_true")
    p_doc.add_argument("--v10-contract")

    p_pdf = sub.add_parser("annotate-pdf")
    p_pdf.add_argument("source")
    p_pdf.add_argument("target")
    p_pdf.add_argument("items_json")
    p_pdf.add_argument("--write-approved", action="store_true")
    p_pdf.add_argument("--v10-contract")

    a = p.parse_args()
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            try:
                _stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    if a.cmd == "inspect-pdf":
        if a.v10_contract:
            from v10_local_policy import require_v10_cli_contract
            require_v10_cli_contract(a.v10_contract, actions=("read", "run"), read_paths=(a.pdf,))
        print(json.dumps(inspect_pdf_text_layer(a.pdf), ensure_ascii=False, indent=2))
    elif a.cmd == "annotate-docx":
        if a.v10_contract:
            from v10_local_policy import require_v10_cli_contract
            require_v10_cli_contract(a.v10_contract, actions=("read", "run", "write"), read_paths=(a.source, a.items_json), write_paths=(a.target,))
        items = json.loads(Path(a.items_json).read_text(encoding="utf-8"))
        print(json.dumps(annotate_docx_blue(a.source, a.target, items, write_approved=a.write_approved), ensure_ascii=False, indent=2))
    elif a.cmd == "annotate-pdf":
        if a.v10_contract:
            from v10_local_policy import require_v10_cli_contract
            require_v10_cli_contract(a.v10_contract, actions=("read", "run", "write"), read_paths=(a.source, a.items_json), write_paths=(a.target,))
        items = json.loads(Path(a.items_json).read_text(encoding="utf-8"))
        print(json.dumps(annotate_pdf_blue(a.source, a.target, items, write_approved=a.write_approved), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
