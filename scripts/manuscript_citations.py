"""Read-only citation graph for supported numeric, author-date and Word field candidates."""
import re
import unicodedata
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from lxml import etree

from docx_review import NS, parser, tag
from diacritization.protected_spans import find_protected_ranges, is_span_protected

_BIBLIOGRAPHY = re.compile(
    r"(?:references|bibliography|(?:قائمة\s+)?(?:المراجع|المصادر(?:\s+و\s*المراجع)?))\s*[:：]?", re.I)
_REFERENCE_NUMBER = re.compile(r"^\s*(?:\[(\d{1,5})\]|(\d{1,5})[.)])\s+\S")
_BRACKETS = re.compile(r"\[((?:\d{1,5}\s*(?:[-–،,;؛]\s*\d{1,5}\s*)*))\]")
_YEAR = r"(?<!\d)([12١٢۱۲]\d{3}[a-zأبجدهـ]?)(?!\d)"
_REF_YEAR = re.compile(rf"\(\s*{_YEAR}\s*\)|[.،,]\s*{_YEAR}\b", re.I)
_AUTHOR_DATE = re.compile(rf"^\s*(?P<name>[^\d,/()،]{{2,150}}?)\s*[,،]?\s*(?P<year>{_YEAR})(?:\s*[,،].*)?\s*$", re.I)
_PARENS = re.compile(r"\(([^()\n]{3,350})\)")
_NARRATIVE = re.compile(r"([\w'’.-]+)(?:\s+(?:et\s+al\.?|وآخرون))?\s*$", re.I)
_MANAGERS = (("ZOTERO_ITEM", "ZOTERO"), ("EN.CITE", "ENDNOTE"), ("MENDELEY", "MENDELEY"),
             ("CSL_CITATION", "CSL"), ("BIBLIOGRAPHY", "WORD_BIBLIOGRAPHY"), ("CITATION", "WORD_CITATION"))
_WORD_TAG = re.compile(r"[A-Za-z0-9._:-]{1,128}")
_DOI_TOKEN = re.compile(r"(?<![\w/])(?:https?://(?:dx\.)?doi\.org/|doi\s*:\s*)?(10\.\d{4,9}/[-._;()/:A-Z0-9]+)", re.I)
_FIELD_TOKEN = re.compile(r'"(?:[^"]|"")*"|[^\s"]+')
_WORD_BIBLIOGRAPHY_NAMESPACES = (
    "http://schemas.openxmlformats.org/officeDocument/2006/bibliography",
    "http://schemas.microsoft.com/office/word/2004/10/bibliography",
)


def _reference_numbers(token):
    numbers = []
    for part in re.split(r"[,;،؛]", token):
        ends = [int(value) for value in re.split(r"[-–]", part)]
        if len(ends) > 2 or ends[0] < 1 or not 0 <= ends[-1] - ends[0] < 50:
            return None
        numbers.extend(range(ends[0], ends[-1] + 1))
    return numbers if len(numbers) <= 50 else None


def _paragraph_text(paragraph):
    return "".join(text.text for text in paragraph.iter(tag("t"))
                   if text.text and next(text.iterancestors(tag("p")), None) is paragraph)


def _paragraph_field_ranges(paragraph):
    """Map complete inline fields onto the visible-text offsets used by citation locators."""
    depth = 0
    offset = 0
    ranges = []
    for node in paragraph.iter(tag("fldChar"), tag("instrText"), tag("t")):
        if next(node.iterancestors(tag("p")), None) is not paragraph:
            continue
        if node.tag == tag("fldChar"):
            kind = node.get(tag("fldCharType"))
            if kind == "begin":
                depth += 1
            elif kind in ("separate", "end"):
                if not depth:
                    return None
                depth -= kind == "end"
        elif node.tag == tag("instrText"):
            if not depth:
                return None
        else:
            stop = offset + len(node.text or "")
            if stop > offset and (depth or next(node.iterancestors(tag("fldSimple")), None) is not None):
                if ranges and ranges[-1][1] == offset:
                    ranges[-1] = (ranges[-1][0], stop)
                else:
                    ranges.append((offset, stop))
            offset = stop
    return None if depth else ranges


def _reference_section(document, paragraphs):
    headings = [i for i, text in enumerate(document) if _BIBLIOGRAPHY.fullmatch(text.strip())]
    body_headings = [i for i in headings if paragraphs[i].getparent() is not None
                     and paragraphs[i].getparent().tag == tag("body")]
    if body_headings:
        headings = body_headings
    if len(headings) != 1:
        return None, None
    start = headings[0]
    for index in range(start + 1, len(document)):
        style = paragraphs[index].find("w:pPr/w:pStyle", NS)
        if style is not None and re.match(r"^(Heading\d|Title)", style.get(tag("val"), "")):
            return start, index
    return start, len(document)


def _locator(part, index, paragraph):
    location = {"part": part, "paragraph_index": index}
    path = paragraph.getroottree().getpath(paragraph)
    location["xml_path"] = path
    for name in ("footnote", "endnote", "comment"):
        owner = next(paragraph.iterancestors(tag(name)), None)
        if owner is not None:
            location["container_id"] = owner.get(tag("id"))
    if next(paragraph.iterancestors(tag("tc")), None) is not None:
        location["container_kind"] = "table-cell"
    return location


def _relevant_parts(archive, main):
    parts = [("word/document.xml", main)]
    for name in ("word/footnotes.xml", "word/endnotes.xml", "word/comments.xml"):
        if name in archive.namelist():
            root = etree.fromstring(archive.read(name), parser())
            parts.append((name, list(enumerate(root.iter(tag("p"))))))
    return parts


def _author_key(text):
    text = unicodedata.normalize("NFC", text).casefold()
    text = re.sub(r"(?:\s+et\s+al\.?|\s+وآخرون)\s*$", "", text)
    text = re.sub(r"[\u0640\u064b-\u0652\u0670]", "", text)
    return " ".join(text.strip(" .،,:").split())


def _year_key(text):
    return "".join(str(unicodedata.decimal(char)) if char.isdecimal() else char.casefold() for char in text)


def _author_date_key(text):
    if number := _REFERENCE_NUMBER.match(text):
        text = text[number.end() - 1:]
    if not (year := _REF_YEAR.search(text)):
        return None
    name = _author_key(re.split(r"[,،]", text[:year.start()], maxsplit=1)[0])
    year_value = next(part for part in year.groups() if part is not None)
    return (name, _year_key(year_value)) if name else None


def _author_date_targets(document, start, end):
    targets = defaultdict(list)
    if start is None:
        return targets
    for index in range(start + 1, end):
        if key := _author_date_key(document[index].strip()):
            targets[key].append({"reference_id": f"R-AD-{index}",
                "original_locator": {"part": "word/document.xml", "paragraph_index": index}})
    return targets


def _word_fields(paragraph, base):
    instructions, stack = [], []
    for node in paragraph.iter(tag("fldSimple"), tag("fldChar"), tag("instrText")):
        if next(node.iterancestors(tag("p")), None) is not paragraph:
            continue
        if node.tag == tag("fldSimple"):
            if instruction := node.get(tag("instr")):
                instructions.append((instruction, True, node))
        elif node.tag == tag("instrText"):
            if stack and not stack[-1]["separated"]:
                stack[-1]["chunks"].append(node.text or "")
            elif not stack and node.text:
                instructions.append((node.text, False, node))
        elif node.get(tag("fldCharType")) == "begin":
            stack.append({"chunks":[],"separated":False,"node":node})
        elif stack and node.get(tag("fldCharType")) == "separate":
            stack[-1]["separated"] = True
        elif stack and node.get(tag("fldCharType")) == "end":
            field = stack.pop()
            instructions.append(("".join(field["chunks"]), True, field["node"]))
    instructions.extend(("".join(field["chunks"]), False, field["node"]) for field in stack)
    results = []
    for instruction, complete, node in instructions:
        command = re.split(r"[<{]", instruction, maxsplit=1)[0].upper()
        for indicator, name in _MANAGERS:
            if re.search(rf"(?<![A-Z0-9_]){re.escape(indicator)}(?![A-Z0-9_])", command):
                results.append({"manager":name,"original_locator":{**base,"field_xml_path":node.getroottree().getpath(node)},
                                "review_output_locator":None,"instruction_sha256":hashlib.sha256(instruction.encode()).hexdigest(),
                                **_field_candidates(name, instruction, complete)})
                break
    return results


def _field_candidates(manager, instruction, complete):
    unresolved = {"field_payload_status":"PRESERVED_NOT_PARSED", "candidate_reference_ids":[]}
    if not complete or len(instruction) > 32768:
        return {**unresolved,"field_payload_status":"INCOMPLETE_OR_OVERSIZED"}
    if manager == "WORD_CITATION":
        tokens = _FIELD_TOKEN.findall(instruction)
        if len(tokens) < 2 or tokens[0].upper() != "CITATION":
            return unresolved
        keys = [tokens[1], *(tokens[index + 1] for index in range(2, len(tokens) - 1) if tokens[index].lower() == r"\m")]
        unquoted = [key[1:-1] if key.startswith('"') else key for key in keys]
        if all(_WORD_TAG.fullmatch(key) for key in unquoted) and tokens[-1].lower() != r"\m":
            return {"field_payload_status":"CANDIDATE_WORD_SOURCE_TAG","candidate_reference_ids":list(dict.fromkeys(unquoted))}
        return unresolved
    if manager == "ENDNOTE":
        return _endnote_candidates(instruction, unresolved)
    if manager not in {"ZOTERO", "MENDELEY", "CSL"} or "{" not in instruction:
        return unresolved
    try:
        payload, _ = json.JSONDecoder().raw_decode(instruction[instruction.index("{"):])
    except (ValueError, RecursionError):
        return unresolved
    items = payload.get("citationItems") if isinstance(payload, dict) else None
    if not isinstance(items, list) or not 1 <= len(items) <= 100:
        return unresolved
    keys, dois = [], {}
    for item_index, item in enumerate(items):
        identifier = item.get("id") if isinstance(item, dict) else None
        if type(identifier) is int or isinstance(identifier, str) and re.fullmatch(r"[A-Za-z0-9._:+/\-]{1,128}", identifier):
            keys.append(str(identifier))
        embedded = item.get("itemData") if isinstance(item, dict) else None
        raw_doi = embedded.get("DOI") if isinstance(embedded, dict) else None
        if isinstance(raw_doi, str) and len(raw_doi) <= 256 and (match := _DOI_TOKEN.fullmatch(raw_doi.strip())):
            dois[item_index] = match[1].lower()
    return {"field_payload_status":"CANDIDATE_MANAGER_IDS" if keys else "PRESERVED_NOT_PARSED",
            "candidate_reference_ids":list(dict.fromkeys(keys)), "embedded_doi_candidates":dois}


def _endnote_candidates(instruction, unresolved):
    envelope = re.fullmatch(r"\s*ADDIN\s+EN\.CITE\s+(<EndNote(?:\s|>).*?</EndNote>)\s*",
                            instruction, re.I | re.S)
    if envelope is None:
        return unresolved
    try:
        root = etree.fromstring(envelope[1].encode(), parser())
    except etree.XMLSyntaxError:
        return unresolved
    citations = root.findall("Cite")
    if root.tag != "EndNote" or not 1 <= len(citations) <= 100:
        return unresolved
    keys, dois = [], {}
    for index, citation in enumerate(citations):
        identifier = citation.findtext("RecNum", "").strip()
        if re.fullmatch(r"[0-9]{1,18}", identifier):
            keys.append(identifier)
        records = citation.findall("record/electronic-resource-num")
        if len(records) == 1 and (match := _DOI_TOKEN.fullmatch("".join(records[0].itertext()).strip())):
            dois[index] = match[1].lower()
    return {"field_payload_status":"CANDIDATE_MANAGER_IDS" if keys else "PRESERVED_NOT_PARSED",
            "candidate_reference_ids":list(dict.fromkeys(keys)), "embedded_doi_candidates":dois}


def _link_managed_dois(fields, document, paragraphs, start, end):
    bibliography = defaultdict(list)
    if start is not None:
        for index in range(start + 1, end):
            for match in _DOI_TOKEN.finditer(document[index]):
                doi = match[1].rstrip(".,;").lower()
                # Drop a closing delimiter only when its opening delimiter was outside the DOI.
                if doi.endswith(")") and doi.count(")") > doi.count("("):
                    doi = doi[:-1]
                candidates = bibliography[doi]
                if not candidates or candidates[-1]["paragraph_index"] != index:
                    candidates.append(_locator("word/document.xml", index, paragraphs[index]))
    for field in fields:
        if "embedded_doi_candidates" not in field:
            continue
        links = []
        for item_index, doi in field.pop("embedded_doi_candidates").items():
            candidates = bibliography.get(doi, [])
            state = ("BIBLIOGRAPHY_NOT_LOCATED" if start is None else
                     "CANDIDATE_LINK" if len(candidates) == 1 else
                     "AMBIGUOUS" if candidates else "NOT_FOUND_IN_BIBLIOGRAPHY")
            links.append({"item_index":item_index, "doi":doi, "link_status":state, "candidate_locators":candidates})
        field["embedded_doi_links"] = links


def _link_word_sources(archive, fields):
    wanted = {key for field in fields if field["manager"] == "WORD_CITATION" for key in field["candidate_reference_ids"]}
    if not wanted:
        return
    locations = defaultdict(list)
    candidates = [entry for entry in archive.infolist() if re.fullmatch(r"customXml/item\d+\.xml", entry.filename)]
    inspected_all = len(candidates) <= 128
    for entry in candidates[:128]:
        if entry.file_size > 1024 * 1024:
            inspected_all = False
            continue
        try:
            root = etree.fromstring(archive.read(entry), parser())
        except etree.XMLSyntaxError:
            inspected_all = False
            continue
        root_name = etree.QName(root)
        if root_name.localname != "Sources" or root_name.namespace not in _WORD_BIBLIOGRAPHY_NAMESPACES:
            continue
        if root.getroottree().docinfo.doctype:
            inspected_all = False
            continue
        for source in root.findall(f"{{{root_name.namespace}}}Source"):
            tags = source.findall(f"{{{root_name.namespace}}}Tag")
            if len(tags) == 1 and tags[0].text in wanted:
                locations[tags[0].text].append({"part":entry.filename,"xml_path":source.getroottree().getpath(source)})
    for field in fields:
        if field["manager"] != "WORD_CITATION":
            continue
        field["embedded_source_links"] = []
        for key in field["candidate_reference_ids"]:
            candidates = locations[key]
            status = "AMBIGUOUS" if len(candidates) > 1 else "PARTIAL_SCAN" if not inspected_all else (
                "CANDIDATE_LINK" if candidates else "NOT_FOUND_IN_DOCUMENT"
            )
            field["embedded_source_links"].append({"source_tag":key,"link_status":status,"candidate_locators":candidates})


def audit_numbered_citations(archive, paragraphs, *, is_review_block):
    document = [_paragraph_text(paragraph) for paragraph in paragraphs]
    bibliography_start, bibliography_end = _reference_section(document, paragraphs)
    if bibliography_start is None:
        return {"status": "PARTIAL", "reason": "NUMBERED_BIBLIOGRAPHY_NOT_LOCATED_UNAMBIGUOUSLY"}
    references = defaultdict(list)
    for index in range(bibliography_start + 1, bibliography_end):
        if match := _REFERENCE_NUMBER.match(document[index]):
            references[int(match[1] or match[2])].append({
                **_locator("word/document.xml", index, paragraphs[index]), "reference_id": f"R-N-{index}"})
    if not references:
        return {"status": "PARTIAL", "reason": "NO_EXPLICIT_NUMBERED_REFERENCE_ENTRIES"}

    body = _relevant_parts(archive, [(index, paragraph) for index, paragraph in enumerate(paragraphs)
                                     if not bibliography_start <= index < bibliography_end])
    citations, unresolved, field_paragraphs = [], [], []
    for name, indexed_paragraphs in body:
        for index, paragraph in indexed_paragraphs:
            text = _paragraph_text(paragraph)
            if is_review_block(text):
                continue
            base = _locator(name, index, paragraph)
            field_ranges = _paragraph_field_ranges(paragraph)
            if field_ranges is None:
                field_paragraphs.append(base)
                continue
            protected = find_protected_ranges(text, protect_numbers=False, protect_latin_identifiers=False) + field_ranges
            for match in _BRACKETS.finditer(text):
                if is_span_protected(*match.span(), protected):
                    continue
                locator = {**base, "start": match.start(), "end": match.end(), "offset_unit": "codepoint"}
                numbers = _reference_numbers(match[1])
                if numbers is None:
                    unresolved.append(locator)
                    continue
                citations.append({"instance_id": f"C{len(citations) + 1}", "original_locator": locator,
                                  "review_output_locator": None,
                                  "reference_ids": [ref["reference_id"] for num in dict.fromkeys(numbers)
                                                    if len(references.get(num, ())) == 1 for ref in references[num]],
                                  "reference_numbers": numbers, "unmatched_numbers": [n for n in numbers if n not in references],
                                  "ambiguous_numbers": [n for n in numbers if len(references.get(n, ())) > 1]})

    usage = Counter(number for instance in citations for number in instance["reference_numbers"])
    duplicates = [number for number, locators in references.items() if len(locators) > 1]
    missing = sum(len(citation["unmatched_numbers"]) for citation in citations)
    # Number-shaped text is a candidate until the user inspects the scientific context.
    return {"status": "PARTIAL", "convention": "EXPLICIT_BRACKET_NUMBERS",
            "bibliography_heading_paragraph": bibliography_start, "reference_targets": dict(references),
            "citation_instances": citations, "unmatched_number_occurrences": missing,
            "duplicate_reference_numbers": duplicates,
            "not_cited_in_reviewed_numeric_scope": [number for number in references if not usage[number]],
            "unresolved_ranges": unresolved, "field_paragraphs_not_parsed": field_paragraphs,
            "auto_apply": False}


def audit_document_citations(archive, paragraphs, *, is_review_block):
    numeric = audit_numbered_citations(archive, paragraphs, is_review_block=is_review_block)
    document = [_paragraph_text(paragraph) for paragraph in paragraphs]
    start, end = _reference_section(document, paragraphs)
    targets = _author_date_targets(document, start, end)
    parts = _relevant_parts(archive, list(enumerate(paragraphs)))
    citations, managed_fields = [], []
    for part, indexed in parts:
        for index, paragraph in indexed:
            text = _paragraph_text(paragraph)
            if is_review_block(text):
                continue
            base = _locator(part, index, paragraph)
            fields = _word_fields(paragraph, base)
            managed_fields.extend(fields)
            if not targets or (part == "word/document.xml" and start <= index < end):
                continue
            field_ranges = _paragraph_field_ranges(paragraph)
            if field_ranges is None:
                continue
            protected = find_protected_ranges(text, protect_numbers=False, protect_latin_identifiers=False) + field_ranges
            for group in _PARENS.finditer(text):
                if is_span_protected(*group.span(), protected):
                    continue
                name_start = max(0, group.start() - 140)
                for item in re.split(r"[;؛]", group[1]):
                    if found := _AUTHOR_DATE.fullmatch(item):
                        key = _author_key(found["name"]), _year_key(found["year"])
                        form = "PARENTHETICAL"
                    elif (year := re.fullmatch(_YEAR, item.strip())) and (
                        name := _NARRATIVE.search(text[name_start:group.start()])
                    ):
                        if is_span_protected(name_start + name.start(), group.start(), protected):
                            continue
                        key = _author_key(name[1]), _year_key(year[1])
                        if key not in targets:
                            continue
                        form = "NARRATIVE"
                    else:
                        continue
                    linked = [target["reference_id"] for target in targets.get(key, [])]
                    citations.append({"instance_id": f"AD{len(citations) + 1}", "form": form,
                        "original_locator": {**base, "start": group.start(), "end": group.end(), "offset_unit": "codepoint"},
                        "review_output_locator": None, "author_year_key": list(key), "reference_ids": linked,
                        "link_status": "CANDIDATE_LINK" if len(linked) == 1 else "AMBIGUOUS" if linked else "UNMATCHED"})
    _link_word_sources(archive, managed_fields)
    _link_managed_dois(managed_fields, document, paragraphs, start, end)
    return {**numeric, "author_date": {"status": "PARTIAL" if targets else "NOT_RUN",
        "reference_targets": [target for entries in targets.values() for target in entries],
        "citation_instances": citations, "duplicates": [list(key) for key, entries in targets.items() if len(entries) > 1]},
        "managed_fields": managed_fields, "auto_apply": False}


def citation_review_notes(graph):
    """Turn unresolved links into comments without proposing textual substitutions."""
    notes = defaultdict(list)
    numeric = graph.get("citation_instances", [])
    author_date = graph.get("author_date", {}).get("citation_instances", [])
    for instance in numeric:
        messages = []
        if missing := instance["unmatched_numbers"]:
            messages.append("لم يظهر مرجع مطابق للأرقام " + ", ".join(map(str, missing)))
        if ambiguous := instance["ambiguous_numbers"]:
            messages.append("تكرّر الرقم في قائمة المراجع " + ", ".join(map(str, ambiguous)))
        if messages:
            notes[serialized_locator(instance["original_locator"])].append((instance, "، ".join(messages)))
    for instance in author_date:
        if instance["link_status"] in {"UNMATCHED", "AMBIGUOUS"}:
            key = " ".join(instance["author_year_key"])
            reason = ("لا تطابق فريدًا للاسم والسنة" if instance["link_status"] == "AMBIGUOUS"
                      else "لا تطابق للاسم والسنة في المراجع التي أمكن قراءتها")
            notes[serialized_locator(instance["original_locator"])].append((instance, f"{reason} ({key})"))
    return list(notes.values())


def serialized_locator(loc):
    return loc["part"], loc["paragraph_index"], loc["start"], loc["end"]


def _adjacent_pdf_segments(block):
    segments = []
    for index, line in enumerate(block.get("lines", [])):
        text = "".join(span["text"] for span in line["spans"])
        if not text.strip():
            continue
        x0, y0, x1, y1 = line["bbox"]
        horizontal = abs(line["dir"][1]) <= .01 and line["wmode"] == 0
        if segments and horizontal and segments[-1]["horizontal"]:
            previous = segments[-1]
            left, top, right, bottom = previous["bbox"]
            overlap = min(bottom, y1) - max(top, y0)
            line_height = min(bottom - top, y1 - y0)
            edge_distance = min(abs(x0 - right), abs(left - x1))
            if line_height > 0 and overlap >= .8 * line_height and edge_distance <= 2.5:
                previous["text"] += text
                previous["bbox"] = min(left, x0), min(top, y0), max(right, x1), max(bottom, y1)
                previous["indices"].append(index)
                continue
        segments.append({"text":text, "bbox":line["bbox"], "indices":[index], "horizontal":horizontal})
    return segments


def _native_pdf_citation_rows(doc, fitz):
    labels = bool(doc.get_page_labels())
    for page in doc:
        label = page.get_label() if labels else None
        page_line = 0
        layout = page.get_text("dict", flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES, sort=False)
        for block in layout["blocks"]:
            for line in _adjacent_pdf_segments(block):
                page_line += 1
                yield line["text"], {
                    "extracted_page_line":page_line, "pdf_page_index":page.number, "printed_page":None,
                    "pdf_label":label, "block_index":block["number"], "line_index_in_block":line["indices"][0],
                    "source_line_indices_in_block":line["indices"],
                    "bbox_in_pdf_points":list(line["bbox"]),
                }


def audit_text_document_citations(source, expected_sha256=None):
    """Read citations in a Markdown or native-text PDF copy without editing or guessing pages."""
    path = Path(source)
    with path.open("rb") as handle:
        raw = handle.read(64 * 1024 * 1024 + 1)
    if len(raw) > 64 * 1024 * 1024:
        raise ValueError("Citation audit input exceeds 64 MiB")
    sha = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and sha != expected_sha256.lower():
        raise ValueError("Source SHA-256 differs from the authorized review version")
    pdf = path.suffix.lower() == ".pdf"
    rows = []
    if pdf:
        try:
            import pymupdf as fitz
        except ImportError:
            return {"status":"NOT_RUN", "reason":"PDF_NATIVE_READER_MISSING", "source_sha256":sha}
        with fitz.open(stream=raw, filetype="pdf") as doc:
            if doc.needs_pass or len(doc) > 500:
                return {"status":"NOT_RUN", "reason":"PDF_ENCRYPTED_OR_OVER_PAGE_LIMIT", "source_sha256":sha}
            rows = list(_native_pdf_citation_rows(doc, fitz))
    else:
        markdown = raw.decode("utf-8-sig")
        blocked = [match.span() for match in re.finditer(r"(?ms)^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?(?:^ {0,3}\1[^\n]*$|\Z)", markdown)]
        for line in re.finditer(r"[^\r\n]+", markdown):
            if not is_span_protected(*line.span(), blocked):
                rows.append((line[0], {"offset_in_markdown":line.start(),"offset_unit":"codepoint"}))
    headings = [i for i, (line, _) in enumerate(rows) if _BIBLIOGRAPHY.fullmatch(line.strip().lstrip("#").strip())]
    header = {"source_sha256":sha,"status":"PARTIAL","format":"pdf-native-text" if pdf else "markdown",
              "ocr":"NOT_RUN","layout_readback":"NOT_RUN","auto_apply":False}
    ambiguous_layout = set()
    if pdf:
        ambiguous_layout = {
            index for index, (line, locator) in enumerate(rows)
            if len(locator["source_line_indices_in_block"]) > 1 and
            re.search(r"\[\d[\d\s]*[.]\]|^\s*\[\s*\d+\s+\]", line)
        }
        header["layout_review_candidate_count"] = len(ambiguous_layout)
        header["layout_review_candidates"] = [rows[index][1] for index in sorted(ambiguous_layout)[:100]]
    if len(headings) != 1:
        return {**header,"reason":"BIBLIOGRAPHY_NOT_LOCATED_UNAMBIGUOUSLY","citation_instances":[]}
    head = headings[0]
    end = next((i for i in range(head + 1, len(rows)) if not pdf and re.match(r"^\s*#{1,6}\s", rows[i][0])), len(rows))
    numeric, author_date = defaultdict(list), defaultdict(list)
    for i in range(head + 1, end):
        if i in ambiguous_layout:
            continue
        text, loc = rows[i]
        ref = {"reference_id":f"R-{i}", "original_locator":loc}
        if found := _REFERENCE_NUMBER.match(text):
            numeric[int(found[1] or found[2])].append(ref)
        if key := _author_date_key(text.strip()):
            author_date[key].append(ref)
    instances = []
    for i, (text, loc) in enumerate(rows):
        if head <= i < end or i in ambiguous_layout:
            continue
        protected = find_protected_ranges(text, protect_numbers=False, protect_latin_identifiers=False)
        groups = []
        if numeric:
            for hit in _BRACKETS.finditer(text):
                if not pdf and text[hit.end():].startswith("("):
                    continue
                numbers = _reference_numbers(hit[1]) or []
                if numbers:
                    groups.append((hit, "NUMERIC", numbers, [numeric.get(n, []) for n in numbers]))
        if author_date:
            for hit in _PARENS.finditer(text):
                for part in re.split(r"[;؛]", hit[1]):
                    if match := _AUTHOR_DATE.fullmatch(part):
                        key = _author_key(match["name"]), _year_key(match["year"])
                        groups.append((hit, "AUTHOR_DATE", list(key), [author_date.get(key, [])]))
        for match, style, key, targets in groups:
            if is_span_protected(*match.span(), protected):
                continue
            instances.append({"instance_id":f"C{len(instances) + 1}","form":style,"reference_key":key,
                 "original_locator":{**loc,"start_in_line":match.start(),"end_in_line":match.end()},
                 "reference_ids":[ref["reference_id"] for group in targets if len(group) == 1 for ref in group],
                 "unmatched":any(not group for group in targets),"ambiguous":any(len(group) > 1 for group in targets)})
    return {**header,"citation_instances":instances,"numeric_reference_entries":sum(map(len,numeric.values())),
            "author_date_reference_entries":sum(map(len,author_date.values())),"bibliography_heading":rows[head][1]}
