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
from academic_docx import R_ORDER, setprop, props
from arabic_proofread import CATS, PROTECT, detect as ortho_detect, protect_ranges
from cross_run_review import apply_spans
from word_revisions import track as track_revisions, eligible as track_eligible
import advisory_paragraphs as ap

ROOT = Path(__file__).resolve().parents[1]
RHETORIC_RULES_PATH = ROOT / "knowledge" / "terminology" / "arabic-rhetoric-syntax-rules.json"
W_REL_COMMENTS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments"
R_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"

CLASSIFICATIONS = ("CONFIRMED_ERROR", "LIKELY_ERROR", "STYLE_SUGGESTION", "SCIENTIFIC_REVIEW")
CLASS_RANK = {"CONFIRMED_ERROR": 3, "LIKELY_ERROR": 2, "SCIENTIFIC_REVIEW": 2, "STYLE_SUGGESTION": 1}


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


def analyze_paragraph_text(text, p_index=0, categories=None, protected_terms=None, extra_findings=None):
    if not isinstance(text, str):
        raise ValueError("String text required")
    cats = list(categories or ("spelling", "grammar", "punctuation", "style"))
    supported_local = [c for c in cats if c in CATS]
    protected = protect_ranges(text, [], protected_terms or [])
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

    for ext in (extra_findings or []):
        loc = ext.get("location") or {}
        category = ext.get("category", "style")
        if loc.get("paragraph_index") != p_index or category not in cats:
            continue
        s, e = loc.get("start"), loc.get("end")
        unit = loc.get("offset_unit", ext.get("offset_unit", "codepoint"))
        if type(s) is not int or type(e) is not int or not 0 <= s < e:
            raise ValueError(f"Invalid external finding offset for paragraph {p_index}")
        if unit == "utf16":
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
        if any(s < b and e > a for a, b in protected):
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

    active, deferred = _merge_nonoverlapping(raw)
    findings = []
    for k, item in enumerate(active, start=1):
        findings.append({
            "schema_version": "1.0",
            "finding_id": f"P{p_index:03d}-F{k:03d}",
            "location": {
                "part": "document",
                "paragraph_index": p_index,
                "paragraph_id": f"P{p_index:03d}",
                "start": item["start"],
                "end": item["end"],
                "offset_unit": "codepoint",
            },
            "original": item["original"],
            "suggestion": item["suggestion"],
            "category": item["category"],
            "classification": item["classification"],
            "confidence": item["confidence"],
            "rationale": item["rationale"],
            "detector": item["detector"],
            "rule_id": item["rule_id"],
            **({"rule_reference": item["rule_reference"]} if "rule_reference" in item else {}),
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
        if any(len(r.findall(tag("t"))) != 1 or any(ch.tag not in (tag("rPr"), tag("t")) for ch in r) for r in runs) or any(ch.tag not in (tag("pPr"), tag("r")) for ch in p):
            excluded.append({"paragraph_index": i, "reason": "complex_run_or_child"})
            continue
        eligible[i] = p
    return paragraphs, eligible, excluded


def audit_docx(source, categories=None, protected_terms=None, skip_paragraph_indices=None, extra_findings=None,
               paragraph_indices=None, expected_sha256=None):
    s = Path(source).resolve(strict=True)
    if s.suffix.lower() != ".docx":
        raise ValueError("DOCX input required")
    before = digest(s)
    if expected_sha256 is not None and before != expected_sha256.lower():
        raise ValueError("Source SHA-256 differs from the authorized review version")
    skip = set(skip_paragraph_indices or [])
    findings = []
    deferred_overlaps = []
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
            f_list, d_list = analyze_paragraph_text(
                text,
                p_index=p_idx,
                categories=categories,
                protected_terms=protected_terms,
                extra_findings=extra_findings,
            )
            findings.extend(f_list)
            for d in d_list:
                deferred_overlaps.append({"paragraph_index": p_idx, **d})
        unreviewed_parts = [n for n in z.namelist() if re.fullmatch(r"word/(?:header\d+|footer\d+|footnotes|endnotes|comments)\.xml", n)]

    if digest(s) != before:
        raise RuntimeError("Source file unexpectedly mutated during audit")

    counts = {c: sum(1 for f in findings if f["classification"] == c) for c in CLASSIFICATIONS}
    return {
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


def _clone_run_slice(run, value, mark_red=False):
    r = copy.deepcopy(run)
    t = r.find(tag("t"))
    t.text = value
    if value != value.strip():
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    else:
        t.attrib.pop("{http://www.w3.org/XML/1998/namespace}space", None)
    if mark_red:
        rp = props(r, "rPr")
        c = setprop(rp, "color", {"val": "C00000"}, R_ORDER)
        for k in list(c.attrib):
            if k != tag("val"):
                del c.attrib[k]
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


def _mark_paragraph_red_spans(p, spans, comments_el=None, next_cid=0):
    orig_text = "".join((r.find(tag("t")).text or "") for r in p.findall(tag("r")))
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

        fragments = []
        first_target_idx = None
        last_target_idx = None
        for rr, v, lo, hi in overlapping:
            seg_start = max(lo, s) - lo
            seg_end = min(hi, e) - lo
            if seg_start > 0:
                fragments.append(_clone_run_slice(rr, v[:seg_start], mark_red=False))
            first_target_idx = len(fragments) if first_target_idx is None else first_target_idx
            fragments.append(_clone_run_slice(rr, v[seg_start:seg_end], mark_red=True))
            last_target_idx = len(fragments) - 1
            if seg_end < len(v):
                fragments.append(_clone_run_slice(rr, v[seg_end:], mark_red=False))

        nodes_to_insert = []
        cid_used = None
        if comments_el is not None:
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
            c_el = etree.SubElement(comments_el, tag("comment"), {**k_attr, tag("author"): "Reviewer"})
            cp = etree.SubElement(c_el, tag("p"))
            cr = etree.SubElement(cp, tag("r"))
            ct = etree.SubElement(cr, tag("t"))
            sug = f" | البديل المقترح: {f['suggestion']}" if f.get("suggestion") else ""
            ct.text = f"[{f['classification']} | {f['category']}] {f['rationale']}{sug}"
        else:
            nodes_to_insert = fragments

        for offset, node in enumerate(nodes_to_insert):
            p.insert(insert_at + offset, node)
        applied_ids.append(f["finding_id"])

    after_text = "".join((r.find(tag("t")).text or "") for r in p.findall(tag("r")) if r.find(tag("t")) is not None)
    if after_text != orig_text:
        raise RuntimeError("mark-red / red-comments unexpectedly modified original wording")
    return list(reversed(applied_ids)), next_cid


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
):
    if mode not in ("audit", "mark-red", "red-comments", "track", "corrected-copy", "corrected-paragraphs"):
        raise ValueError(f"Unsupported review mode: {mode}")
    if mode != "audit" and paragraph_indices is not None and expected_sha256 is None:
        raise ValueError("A scoped output requires the SHA-256 of the reviewed source")
    audit = audit_docx(
        source,
        categories=categories,
        protected_terms=protected_terms,
        skip_paragraph_indices=skip_paragraph_indices,
        extra_findings=extra_findings,
        paragraph_indices=paragraph_indices,
        expected_sha256=expected_sha256,
    )
    if mode == "audit":
        return {"mode": "audit", **audit}

    if target is None:
        raise ValueError("Target output path required for non-audit output mode")
    s = Path(source).resolve(strict=True)
    if digest(s) != audit["source_sha256"]:
        raise RuntimeError("Source changed after review audit")
    t = Path(target)
    if t.exists() or t.is_symlink() or t.resolve() == s:
        raise ValueError("New non-existing output path required; never overwrite original")

    selected_set = set(finding_ids) if finding_ids is not None else None
    eligible_findings = []
    for f in audit["findings"]:
        if selected_set is not None:
            if f["finding_id"] in selected_set:
                eligible_findings.append(f)
        else:
            if f["classification"] in ("CONFIRMED_ERROR", "LIKELY_ERROR") or (include_style and f["classification"] == "STYLE_SUGGESTION"):
                eligible_findings.append(f)

    if mode in ("mark-red", "red-comments"):
        if t.suffix.lower() != ".docx":
            raise ValueError("DOCX output path required")
        with zipfile.ZipFile(s) as z:
            safe_members(z)
            root = load_main(z)
            paragraphs = root.xpath(".//w:body//w:p", namespaces=NS)
            comments_el, next_cid, extra_parts = _prepare_comments_part(z, z.namelist()) if mode == "red-comments" else (None, 0, {})
            by_para = {}
            for f in eligible_findings:
                by_para.setdefault(f["location"]["paragraph_index"], []).append(f)
            marked_ids = []
            for p_idx in sorted(by_para):
                ids_done, next_cid = _mark_paragraph_red_spans(paragraphs[p_idx], by_para[p_idx], comments_el, next_cid)
                marked_ids.extend(ids_done)
            doc_bytes = etree.tostring(root, encoding="UTF-8", xml_declaration=True, standalone=True)
            changed = {"word/document.xml": doc_bytes, **extra_parts}
            if comments_el is not None:
                changed["word/comments.xml"] = etree.tostring(comments_el, encoding="UTF-8", xml_declaration=True, standalone=True)
            with zipfile.ZipFile(t, "x", compression=zipfile.ZIP_DEFLATED) as out:
                for item in z.infolist():
                    if item.filename not in changed:
                        out.writestr(item, z.read(item.filename))
                for fname, payload in changed.items():
                    out.writestr(fname, payload)
        with zipfile.ZipFile(t) as check_z:
            if check_z.testzip() is not None:
                raise RuntimeError("Invalid output DOCX package")
        return {
            "status": "PARTIAL",
            "mode": mode,
            "source_sha256": audit["source_sha256"],
            "output_path": str(t),
            "output_sha256": digest(t),
            "original_text_preserved": True,
            "marked_count": len(marked_ids),
            "marked_finding_ids": marked_ids,
            "unreviewed_parts": audit["unreviewed_parts"],
            "paragraphs_excluded": audit["paragraphs_excluded"],
            "native_rendering": "NOT_RUN",
            "limitations": "Original text unchanged; #C00000 marking applied cleanly on copy. Visual rendering in Microsoft Word/LibreOffice requires separate inspection.",
        }

    if mode == "corrected-copy":
        if approved is not True or t.suffix.lower() != ".docx":
            raise ValueError("Explicit approved=True and new DOCX target required for corrected-copy")
        replaceable = [f for f in eligible_findings if isinstance(f.get("suggestion"), str) and f["suggestion"] != f["original"]]
        if not replaceable:
            raise ValueError("No eligible replacement edits found within requested selection")
        first_cat = replaceable[0]["category"]
        if any(f["category"] != first_cat for f in replaceable):
            raise ValueError("corrected-copy applies one category per pass for audit isolation")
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
        return {"mode": "corrected-copy", "applied_count": len(edits_payload), **res}

    if mode == "track":
        if approved is not True or t.suffix.lower() != ".docx":
            raise ValueError("Explicit approved=True and new DOCX target required for track mode")
        replaceable = [f for f in eligible_findings if isinstance(f.get("suggestion"), str) and f["suggestion"] != f["original"]]
        if not replaceable:
            raise ValueError("No single-category replacement findings for Track Changes")
        first_cat = replaceable[0]["category"]
        same_cat = [f for f in replaceable if f["category"] == first_cat]
        with zipfile.ZipFile(s) as z:
            safe_members(z)
            root = load_main(z)
            runs = track_eligible(root)
            body_ps = root.xpath(".//w:body//w:p", namespaces=NS)
            run_id_lookup = {id(r): idx for idx, r in enumerate(runs)}
        edits = []
        skipped_cross_run = []
        used_run_indices = set()
        for f in same_cat:
            p = body_ps[f["location"]["paragraph_index"]]
            p_runs = p.findall(tag("r"))
            s_off, e_off = f["location"]["start"], f["location"]["end"]
            pos = 0
            hit = None
            for rr in p_runs:
                v = rr.find(tag("t")).text or ""
                end = pos + len(v)
                if pos <= s_off and e_off <= end:
                    hit = (rr, v, pos)
                    break
                pos = end
            if hit is None or id(hit[0]) not in run_id_lookup:
                skipped_cross_run.append(f["finding_id"])
                continue
            r_idx = run_id_lookup[id(hit[0])]
            if r_idx in used_run_indices:
                skipped_cross_run.append(f["finding_id"])
                continue
            used_run_indices.add(r_idx)
            rr, full_v, lo = hit
            new_full = full_v[:s_off - lo] + f["suggestion"] + full_v[e_off - lo:]
            edits.append({"index": r_idx, "original": full_v, "replacement": new_full, "category": first_cat})
        if not edits:
            raise ValueError("No eligible single-run edits available for Track Changes")
        res = track_revisions(str(s), str(t), edits, first_cat)
        return {"mode": "track", "skipped_cross_run_or_multi": skipped_cross_run, **res}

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
        rows.append({"id": f"P{p_idx:03d}", "order": order_i, "category": "paragraph", "direction": direction, "original": orig, "replacement": rep})
    prepared = ap.prepare(rows)
    if t.suffix.lower() == ".docx":
        ap.as_docx(prepared, t)
    elif t.suffix.lower() == ".html":
        with t.open("x", encoding="utf-8") as f_out:
            f_out.write(ap.as_html(prepared))
    else:
        with t.open("x", encoding="utf-8") as f_out:
            f_out.write(json.dumps(prepared, ensure_ascii=False, indent=2))
    return {"status": "PARTIAL", "mode": "corrected-paragraphs", "source_sha256": audit["source_sha256"], "output_path": str(t), "paragraphs_written": len(prepared)}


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
    p.add_argument("--mode", default="audit", choices=("audit", "mark-red", "red-comments", "track", "corrected-copy", "corrected-paragraphs"))
    p.add_argument("--target")
    p.add_argument("--categories", nargs="+")
    p.add_argument("--include-style", action="store_true")
    p.add_argument("--approved", action="store_true")
    p.add_argument("--findings")
    p.add_argument("--paragraph-indices", type=int, nargs="+")
    p.add_argument("--expected-sha256")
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
                source.stat().st_size > 10 * 1024 * 1024 or a.target or a.findings
                or a.paragraph_indices is not None or a.expected_sha256 is not None or a.mode != "audit"):
            p.error("Select one benchmark with a bounded local input and read-only mode")
        corpus = source.read_text(encoding="utf-8-sig")
        result = evaluate_m2_corpus(corpus) if a.m2_benchmark else evaluate_review_spans(json.loads(corpus))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if a.source == "-":
        if a.mode != "audit" or a.target or a.findings or a.paragraph_indices is not None or a.expected_sha256 is not None:
            p.error("Stdin supports read-only text audit")
        import sys
        text = sys.stdin.read(1_000_001)
        if len(text) > 1_000_000:
            p.error("Text audit limit is 1,000,000 characters")
        findings, deferred = analyze_paragraph_text(text, categories=a.categories)
        print(json.dumps({"findings": findings, "deferred": deferred}, ensure_ascii=False))
        return
    extra = json.loads(Path(a.findings).read_text(encoding="utf-8")) if a.findings else None
    out = run_unified_review(
        a.source,
        mode=a.mode,
        target=a.target,
        categories=a.categories,
        include_style=a.include_style,
        approved=a.approved,
        extra_findings=extra,
        paragraph_indices=a.paragraph_indices,
        expected_sha256=a.expected_sha256,
    )
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
