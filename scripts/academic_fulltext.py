"""Extract local, rights-scoped passages and bind locators to exact document bytes."""

import hashlib
import io
import json
import posixpath
import re
import sys
from collections import defaultdict
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from lxml import etree


XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
MAX_DOCUMENT_BYTES = 64 * 1024 * 1024
MAX_MARKUP_BYTES = 8 * 1024 * 1024
MAX_PAGES = 500
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")
HTTPS = re.compile(r"https://[^\s<>]+")


def text_of(node):
    return " ".join("".join(node.itertext()).split())


def parse_xml(raw):
    if len(raw) > MAX_MARKUP_BYTES:
        raise ValueError("Markup exceeds the local extraction limit")
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False)
    document = etree.fromstring(raw, parser)
    if document.getroottree().docinfo.doctype:
        raise ValueError("DTD declarations are outside the extraction scope")
    return document


def markup_passages(root, member=None):
    tree = root.getroottree()
    names = {"p": "paragraph", "caption": "caption", "figcaption": "caption", "note": "note",
             "td": "table-cell", "th": "table-header", "cell": "table-cell"}
    excluded = {"front", "head", "script", "style", "template", "nav", "teiHeader", "abstract"}
    table_cells = {}
    for element in root.iter():
        if not isinstance(element.tag, str) or etree.QName(element).localname not in names:
            continue
        parents = [parent for parent in element.iterancestors() if isinstance(parent.tag, str)]
        if any(etree.QName(parent).localname in excluded or parent.get("hidden") is not None for parent in parents):
            continue
        if element.get("hidden") is not None:
            continue
        hierarchy = []
        for parent in reversed(parents):
            if etree.QName(parent).localname in {"sec", "section", "div"}:
                heading = next((child for child in parent if isinstance(child.tag, str) and
                                etree.QName(child).localname in {"title", "head", "h1", "h2", "h3", "h4"}), None)
                if heading is not None:
                    hierarchy.append(text_of(heading))
        # Exclude script, style and template subtrees from extracted evidence.
        fragments = element.xpath(".//text()[not(ancestor::*[local-name()='script' or local-name()='style' or local-name()='template'])]")
        text = " ".join("".join(fragments).split())
        if text:
            locator = {"member": member, "xpath": tree.getpath(element),
                       "anchor": element.get(XML_ID) or element.get("id"), "section_path": hierarchy,
                       "kind": names[etree.QName(element).localname]}
            if locator["kind"] in {"table-cell", "table-header"}:
                table = next((parent for parent in parents if etree.QName(parent).localname == "table"), None)
                if table is not None:
                    table_id = tree.getpath(table)
                    if table_id not in table_cells:
                        table_cells[table_id] = _table_locators(table, tree)
                    locator.update(table_cells[table_id].get(locator["xpath"], {}))
            lang = next((v for node in [element, *parents] if (v := node.get(XML_LANG) or node.get("lang"))), None)
            yield locator, text, lang


def _table_locators(table, tree):
    inherited = defaultdict(set)
    indexed, headers = {}, {}
    rows = [row for row in table.xpath(".//*[local-name()='tr' or local-name()='row']")
            if row.xpath("ancestor::*[local-name()='table'][1]") == [table]]
    for row_index, row in enumerate(rows[:500]):
        col = 0
        for cell in row.xpath("./*[local-name()='td' or local-name()='th' or local-name()='cell']")[:200]:
            while col < 200 and col in inherited[row_index]:
                col += 1
            if col >= 200:
                break
            width = min(_table_span(cell.get("colspan") or cell.get("cols")), 200 - col)
            height = _table_span(cell.get("rowspan") or cell.get("rows"))
            xpath = tree.getpath(cell)
            key = cell.get(XML_ID) or cell.get("id")
            if key:
                headers[key] = xpath
            indexed[xpath] = {"table_xpath":tree.getpath(table), "row_index":row_index, "column_index":col,
                              "row_span":height,"column_span":width,"index_base":0,
                              "declared_header_ids":(cell.get("headers") or "").split(),
                              "declared_unit":cell.get("data-unit") or cell.get("unit")}
            for future in range(row_index + 1, row_index + height):
                inherited[future].update(range(col, col + width))
            col += width
    for cell in indexed.values():
        cell["header_xpaths"] = [headers[key] for key in cell["declared_header_ids"] if key in headers]
    return indexed


def _table_span(value):
    return min(int(value), 32) if isinstance(value, str) and re.fullmatch(r"[1-9]\d{0,2}", value) else 1


def epub_passages(raw):
    with ZipFile(io.BytesIO(raw)) as archive:
        members = archive.infolist()
        if (len(members) > 1000 or sum(item.file_size for item in members) > MAX_DOCUMENT_BYTES or
                len({item.filename for item in members}) != len(members)):
            raise ValueError("EPUB archive limits exceeded")
        def book_member(name):
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name or "%" in name:
                raise ValueError("EPUB member is not a plain internal path")
            entry = archive.getinfo(name)
            if entry.file_size > MAX_MARKUP_BYTES or entry.flag_bits & 1:
                raise ValueError("EPUB member is oversized or encrypted")
            return parse_xml(archive.read(entry))

        if "META-INF/encryption.xml" in archive.namelist():
            raise ValueError("EPUB rights-managed content is outside the extraction scope")
        container = book_member("META-INF/container.xml")
        opf_path = container.xpath("string(//*[local-name()='rootfile'][1]/@full-path)")
        package = book_member(opf_path)
        manifest = {item.get("id"): item.get("href") for item in package.xpath(
            "//*[local-name()='manifest']/*[local-name()='item'][@media-type='application/xhtml+xml']")}
        for entry in package.xpath("//*[local-name()='spine']/*[local-name()='itemref']"):
            href = manifest.get(entry.get("idref"))
            if href:
                member = posixpath.join(posixpath.dirname(opf_path), href)
                yield from markup_passages(book_member(member), member)


def pdf_passages(raw, report, *, table_pages=(), ocr_pages=(), ocr_languages="ara+eng", ocr_engine="auto", ocr_profile="auto"):
    import pymupdf as fitz

    with fitz.open(stream=raw, filetype="pdf") as doc:
        if doc.needs_pass or len(doc) > MAX_PAGES:
            raise ValueError("PDF is encrypted or exceeds the page limit")
        if any(index >= len(doc) for index in (*table_pages, *ocr_pages)):
            raise ValueError("Requested PDF page index is outside the document")
        explicit_labels = bool(doc.get_page_labels())
        report["pdf_pages"] = len(doc)
        for page in doc:
            page_info = {"pdf_page_index":page.number,"pdf_label":page.get_label() if explicit_labels else None,"printed_page":None}
            native_count = 0
            for x0, y0, x1, y1, block, order, kind in page.get_text("blocks", sort=False):
                if kind == 0 and (text := " ".join(block.split())):
                    native_count += 1
                    yield {**page_info, "kind": "text-block",
                           "block_index": order, "bbox": [x0, y0, x1, y1]}, text, None
            if page.number in table_pages:
                if not callable(getattr(page, "find_tables", None)):
                    report["table_detection"].append({"page":page.number,"status":"TABLE_API_UNAVAILABLE"})
                else:
                    tables = page.find_tables().tables
                    report["table_detection"].append({"page":page.number,"status":"DETECTED_CANDIDATES","candidates":len(tables)})
                    for table_index, table in enumerate(tables[:32]):
                        header = getattr(table, "header", None)
                        headers = getattr(header, "cells", ()) or ()
                        for row_index, (values, row) in enumerate(zip(table.extract(), table.rows)):
                            for col_index, (text, rect) in enumerate(zip(values, row.cells)):
                                if text and rect is not None:
                                    header_rect = headers[col_index] if col_index < len(headers) else None
                                    header_text = " ".join(page.get_textbox(header_rect).split()) if header_rect else None
                                    yield {**page_info,"kind":"table-cell-candidate","bbox":list(rect),
                                           "table_index":table_index,"row_index":row_index,"column_index":col_index,
                                           "index_base":0,"table_bbox":list(table.bbox),
                                           "header_bbox":list(header_rect) if header_rect else None,
                                           "header_text_sha256":hashlib.sha256(header_text.encode()).hexdigest() if header_text else None,
                                           "layout_review":"NOT_RUN"}, " ".join(text.split()), None
            if page.number in ocr_pages:
                if native_count:
                    report["ocr"].append({"page":page.number,"status":"NATIVE_TEXT_PRESENT"})
                    continue
                result = _ocr_pdf_page(page, ocr_languages, ocr_engine=ocr_engine, ocr_profile=ocr_profile)
                report["ocr"].append({"page":page.number,"status":result["status"],"engine":result.get("engine"),"confidence":result.get("confidence")})
                if result.get("text"):
                    parts = result.get("parts") if isinstance(result.get("parts"), dict) else {}
                    body_text = (parts.get("body") or result["text"]).strip()
                    yield {**page_info,"kind":"ocr-page","extraction_method":"OCR","ocr_engine":result.get("engine"),
                           "bbox":list(page.rect),"ocr_confidence":result.get("confidence"),
                           "confidence_semantics":result.get("confidence_semantics"),"layout_review":"NOT_RUN"}, body_text, None
                    footnote_text = str(parts.get("footnotes") or "").strip()
                    if footnote_text:
                        yield {**page_info,"kind":"ocr-footnote","extraction_method":"OCR","ocr_engine":result.get("engine"),
                               "bbox":list(page.rect),"ocr_confidence":result.get("confidence"),
                               "layout_review":"NOT_RUN"}, footnote_text, None
                    for t_idx, tbl in enumerate(parts.get("tables") or []):
                        t_content = str(tbl.get("content") or "").strip() if isinstance(tbl, dict) else ""
                        if t_content:
                            yield {**page_info,"kind":"ocr-table-candidate","table_index":t_idx,"extraction_method":"OCR",
                                   "ocr_engine":result.get("engine"),"bbox":list(page.rect),
                                   "layout_review":"NOT_RUN"}, t_content, None
                    for f_idx, formula in enumerate(parts.get("formulas_latex") or []):
                        if isinstance(formula, str) and formula.strip():
                            yield {**page_info,"kind":"ocr-formula-latex","formula_index":f_idx,"extraction_method":"OCR",
                                   "ocr_engine":result.get("engine"),"bbox":list(page.rect),
                                   "layout_review":"NOT_RUN"}, formula.strip(), None


def _ocr_pdf_page(page, languages, *, ocr_engine="auto", ocr_profile="auto"):
    root = Path(__file__).resolve().parents[1]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from adapters.ocr.ocr_router import ocr_image as router_ocr_image, select_ocr_engine

    decision = select_ocr_engine(ocr_engine, langs=languages, profile=ocr_profile)
    if not decision.get("selected"):
        return {"status": "OCR_UNAVAILABLE", "engine": ocr_engine, "reason": decision.get("reason")}
    if page.rect.width * page.rect.height * 6.25 > 20_000_000:
        return {"status": "OCR_RASTER_LIMIT", "engine": decision.get("selected")}
    with TemporaryDirectory(prefix="sirag-p15-ocr-") as directory:
        from subprocess import TimeoutExpired
        image = Path(directory) / "page.png"
        page.get_pixmap(dpi=180, alpha=False).save(str(image))
        try:
            return router_ocr_image(image, langs=languages, engine=ocr_engine, profile=ocr_profile)
        except (OSError, TimeoutExpired, ValueError):
            return {"status": "OCR_FAILED", "engine": decision.get("selected")}


def _page_selection(value, limit):
    if not isinstance(value, list) or len(value) > limit or any(type(index) is not int or index < 0 for index in value):
        raise ValueError("Supply bounded zero-based PDF page indices")
    return tuple(sorted(set(value)))


def extract_local(request):
    rights = request.get("rights") or {}
    terms = rights.get("terms_url", "")
    if rights.get("local_read") is not True or not isinstance(terms, str) or not HTTPS.fullmatch(terms):
        return {"status": "BLOCKED_EXTERNAL", "reason": "LOCAL_RIGHTS_RECORD_REQUIRED"}
    ids = {key: request.get(key, "") for key in ("work_id", "edition_id", "digital_copy_id")}
    if any(not isinstance(value, str) or not ID.fullmatch(value) for value in ids.values()):
        raise ValueError("Stable work, edition and digital copy identifiers are required")
    limit = request.get("limit", 25)
    if type(limit) is not int or not 1 <= limit <= 250:
        raise ValueError("Passage inventory limit must be 1–250")
    quote = request.get("quote")
    if quote is not None and (not isinstance(quote, str) or not 3 <= len(quote.strip()) <= 300):
        raise ValueError("Quote lookup requires 3–300 characters")
    path = Path(request["source_path"])
    with path.open("rb") as handle:
        raw = handle.read(MAX_DOCUMENT_BYTES + 1)
    if len(raw) > MAX_DOCUMENT_BYTES:
        raise ValueError("Document exceeds the local extraction limit")
    digest = hashlib.sha256(raw).hexdigest()
    if request.get("expected_sha256") not in (None, digest):
        return {"status": "FAIL", "reason": "SOURCE_CHANGED", "sha256": digest}

    suffix = path.suffix.lower()
    report = {"table_detection":[],"ocr":[]}
    if suffix in {".jats", ".xml", ".tei"}:
        passages = markup_passages(parse_xml(raw))
    elif suffix in {".htm", ".html", ".xhtml"}:
        if len(raw) > MAX_MARKUP_BYTES:
            raise ValueError("HTML exceeds the local extraction limit")
        html = etree.HTML(raw, etree.HTMLParser(no_network=True))
        passages = markup_passages(html) if html is not None else ()
    elif suffix == ".epub":
        passages = epub_passages(raw)
    elif suffix == ".pdf":
        table_pages = _page_selection(request.get("pdf_table_pages", []), 24)
        ocr_pages = _page_selection(request.get("pdf_ocr_pages", []), 8)
        ocr_languages = request.get("ocr_languages", "ara+eng")
        ocr_engine = request.get("ocr_engine", "auto")
        ocr_profile = request.get("ocr_profile", "auto")
        if ocr_engine not in {"auto", "waraqa", "waraqa-py", "waraqa-rs", "paddleocr-vl", "tesseract"}:
            raise ValueError("Unsupported OCR engine")
        if ocr_profile not in {"auto", "arabic_turath", "scientific_complex", "multilingual_light"}:
            raise ValueError("Unsupported OCR profile")
        if ocr_pages and (rights.get("local_ocr") is not True or not isinstance(ocr_languages, str) or
                          not re.fullmatch(r"[a-z]{3}(?:\+[a-z]{3}){0,3}", ocr_languages)):
            raise ValueError("OCR pages require explicit local OCR rights and configured language codes")
        passages = pdf_passages(raw, report, table_pages=table_pages, ocr_pages=ocr_pages,
                                ocr_languages=ocr_languages, ocr_engine=ocr_engine, ocr_profile=ocr_profile)
    else:
        return {"status": "NOT_RUN", "reason": "FORMAT_UNSUPPORTED", "sha256": digest}

    matches = []
    passage_count = match_count = 0
    needle = " ".join(quote.split()) if quote else None
    for locator, text, language in passages:
        passage_count += 1
        start = text.find(needle) if needle else None
        if start == -1:
            continue
        match_count += 1
        if len(matches) >= limit:
            continue
        identifier = hashlib.sha256(json.dumps([ids, digest, locator], sort_keys=True).encode()).hexdigest()
        row = {"passage_id": f"p-{identifier}", "locator": locator, "language": language,
               "text_sha256": hashlib.sha256(text.encode("utf8")).hexdigest()}
        if needle:
            row["quote_match"] = {"offsets_in_extracted_whitespace_view": [start, start + len(needle)],
                                  "occurrences": text.count(needle)}
        if request.get("include_text") is True and rights.get("local_text_return") is True:
            excerpt_limit = rights.get("excerpt_max_chars")
            if type(excerpt_limit) is int and 1 <= excerpt_limit <= 2500:
                row["excerpt"] = text[(start or 0):(start or 0) + excerpt_limit]
        matches.append(row)
    return {**ids, "sha256": digest, "status": "PARTIAL" if passage_count else "NOT_RUN",
            "access_level": "LOCAL_TEXT_EXTRACTED" if passage_count else "NO_SUPPORTED_TEXT",
            "format": suffix.lstrip("."), "passage_count": passage_count, "matched_passage_count": match_count,
            "extraction_details": report,
            "passages": matches, "full_document_review": "NOT_RUN", "claim_support": "NOT_CHECKED",
            "rights": {"terms_url": terms, "permission_source": "USER_AUTHORIZED_LOCAL_RIGHTS_RECORD"}}


if __name__ == "__main__":
    try:
        result = extract_local(json.load(sys.stdin))
    except ImportError:
        result = {"status": "BLOCKED_EXTERNAL", "reason": "OPTIONAL_LOCAL_READER_MISSING"}
    print(json.dumps(result, ensure_ascii=False))
