# -*- coding: utf-8 -*-
"""
Chunked Long-Document & Cross-Chapter Consistency Processor (SIRAG V4.1 Phase 25 / T8.1-T8.3).
Processes large ~200-page manuscripts in bounded batches with explicit state handoffs,
NEVER summarizes unread chunks, and audits cross-chapter alignment, orphaned objectives,
abstract-vs-chapter number drift, citation-to-bibliography parity, and unit/period contradictions.
"""
import json
import re
from pathlib import Path
from research_io import digest

PROFILES_PATH = Path(__file__).resolve().parents[1] / "templates" / "document-profiles" / "profiles.json"

def load_genre_profile(profile_id: str) -> dict:
    data = json.loads(PROFILES_PATH.read_text(encoding="utf-8"))
    for p in data["profiles"]:
        if p["profile_id"] == profile_id:
            return p
    raise ValueError(f"Unknown document profile: {profile_id}")

def process_long_document(chapters: list, *, max_batches_to_read: int = None, profile_id: str = "thesis_master_phd", scope_complete: bool = True) -> dict:
    """
    `chapters`: list of dicts { "chapter_id": str, "role": str, "title": str, "text": str, "pages_estimate": int }
    Explicitly tracks read vs unread coverage; NEVER claims coverage over skipped batches.
    """
    if not isinstance(chapters, list) or not chapters:
        raise ValueError("Non-empty chapters list required")

    profile = load_genre_profile(profile_id)
    limit = len(chapters) if max_batches_to_read is None else min(len(chapters), max(1, int(max_batches_to_read)))
    read_chapters = chapters[:limit]
    unread_chapters = chapters[limit:]
    complete = not unread_chapters and scope_complete
    if any(not isinstance(chapter.get("text"), str) or not chapter["text"].strip() for chapter in read_chapters):
        raise ValueError("Every inspected chapter must contain actual non-empty text")

    state_summary = {
        "profile_id": profile_id,
        "chapters_total": len(chapters),
        "chapters_read_count": len(read_chapters),
        "unread_chapters": [c.get("chapter_id") for c in unread_chapters],
        "coverage_status": "100_PERCENT_READ" if complete else "PARTIAL_BATCH_COVERAGE",
        "declared_objectives": [],
        "abstract_sample_sizes": set(),
        "chapter_sample_sizes": {},  # ch_id -> set(ints)
        "chapter_periods": {},       # ch_id -> set(years ranges)
        "in_text_citations": {},     # cite_key -> list(ch_id)
        "bibliography_entries": set(),
        "crs_mentions": {},          # ch_id -> set(EPSG/CRS)
        "findings": []
    }

    for ch in read_chapters:
        cid = ch.get("chapter_id", "ch")
        role = ch.get("role", "body")
        txt = ch.get("text", "")

        # Extract declared numbered objectives
        for m in re.finditer(r"(?:Objective|الهدف)\s*(\d+)\s*[:：]\s*([^\n.]+)", txt, re.I):
            state_summary["declared_objectives"].append({"obj_num": m.group(1), "chapter": cid, "text": m.group(2).strip()})

        # Extract sample sizes n = ... / عينة = ...
        ns = {int(m.group(1)) for m in re.finditer(r"(?:\bn\s*=\s*|عينة\s*(?:مكونة\s+من|قدرها)?\s*)(\d+)", txt, re.I)}
        if role == "abstract":
            state_summary["abstract_sample_sizes"].update(ns)
        elif ns:
            state_summary["chapter_sample_sizes"].setdefault(cid, set()).update(ns)

        # Bibliographies contain publication dates and page ranges, not study periods.
        if role != "references":
            pers = {f"{m.group(1)}-{m.group(2)}" for m in re.finditer(
                r"\b(19\d{2}|20\d{2})\s*[–-]\s*(19\d{2}|20\d{2})\b", txt)}
            if pers:
                state_summary["chapter_periods"].setdefault(cid, set()).update(pers)

        # Extract CRS codes
        crs_hits = {m.group(0).upper() for m in re.finditer(r"EPSG:\d+", txt, re.I)}
        if crs_hits:
            state_summary["crs_mentions"].setdefault(cid, set()).update(crs_hits)

        # Extract in-text citation keys e.g. [REF-01] or (Author, 2020) vs bibliography section
        if role == "references":
            for m in re.finditer(r"\[([A-Z]+-\d+)\]", txt):
                state_summary["bibliography_entries"].add(m.group(1))
        else:
            for m in re.finditer(r"\[([A-Z]+-\d+)\]", txt):
                state_summary["in_text_citations"].setdefault(m.group(1), []).append(cid)

    # Cross-chapter defect checks across ONLY inspected batches
    def add_defect(did, kind, locator, detail, *, requires_context=False):
        state_summary["findings"].append({"defect_id": did, "kind": kind, "locator": locator, "detail": detail,
                                          "basis": "REVIEW_REQUIRED" if requires_context else "STRUCTURAL_CHECK"})

    # 1. Abstract vs Chapter Sample-Size mismatches
    all_body_ns = set().union(*state_summary["chapter_sample_sizes"].values()) if state_summary["chapter_sample_sizes"] else set()
    for n_abs in sorted(state_summary["abstract_sample_sizes"]):
        if complete and all_body_ns and n_abs not in all_body_ns:
            add_defect(f"LD-SAMPLE-{n_abs}", "ABSTRACT_SAMPLE_MISMATCH", "abstract",
                       f"Abstract n={n_abs} absent from inspected body sample sizes {sorted(all_body_ns)}.", requires_context=True)

    # 2. Cross-chapter temporal period contradictions
    unique_periods = set().union(*state_summary["chapter_periods"].values()) if state_summary["chapter_periods"] else set()
    if len(unique_periods) > 1:
        add_defect("LD-PERIOD-DRIFT", "CROSS_CHAPTER_PERIOD_CONFLICT", ",".join(state_summary["chapter_periods"].keys()),
                   f"Multiple period references: {sorted(unique_periods)}. Check whether they refer to the same analysis.", requires_context=True)

    # 3. Cross-chapter CRS contradictions
    unique_crs = set().union(*state_summary["crs_mentions"].values()) if state_summary["crs_mentions"] else set()
    if len(unique_crs) > 1:
        add_defect("LD-CRS-DRIFT", "CROSS_CHAPTER_CRS_CONFLICT", ",".join(state_summary["crs_mentions"].keys()),
                   f"Multiple EPSG codes: {sorted(unique_crs)}. Check the role of each CRS in the workflow.", requires_context=True)

    # 4. Dropped objectives (declared in intro, never answered in results/conclusion; inapplicable to research_proposal)
    if complete and profile_id != "research_proposal" and any(c.get("role") in ("results", "conclusion", "discussion") for c in read_chapters):
        results_text = "\n".join(c.get("text", "") for c in read_chapters if c.get("role") in ("results", "conclusion", "discussion"))
        mentioned_objectives = set(re.findall(r"(?:Objective|الهدف)\s*(\d+)\b", results_text, re.I))
        for obj in state_summary["declared_objectives"]:
            if obj["obj_num"] not in mentioned_objectives:
                add_defect(f"LD-OBJ-{obj['obj_num']}", "ORPHAN_OBJECTIVE", obj["chapter"],
                           f"Declared Objective {obj['obj_num']} ('{obj['text']}') lacks explicit numbering in inspected results/conclusion.",
                           requires_context=True)

    # 5. Dangling citations (only check against bibliography if references chapter was actually read!)
    refs_read = any(c.get("role") == "references" for c in read_chapters)
    if refs_read and complete:
        for cite_key, locs in sorted(state_summary["in_text_citations"].items()):
            if cite_key not in state_summary["bibliography_entries"]:
                add_defect(f"LD-MISS-BIB-{cite_key}", "MISSING_BIBLIOGRAPHY_ENTRY", locs[0], f"Citation [{cite_key}] used in {locs} missing from reference list.")
        for bib_key in sorted(state_summary["bibliography_entries"]):
            if bib_key not in state_summary["in_text_citations"]:
                add_defect(f"LD-ORPHAN-BIB-{bib_key}", "UNCITED_BIBLIOGRAPHY_ENTRY", "references", f"Reference [{bib_key}] listed in bibliography was never cited in inspected text.")

    # 6. Check profile genre structural completeness ONLY if 100% read
    if complete and profile_id != "research_proposal":
        present_roles = {c.get("role") for c in read_chapters}
        if "results" in present_roles and "methodology" not in present_roles:
            add_defect("LD-NO-METHOD", "GENRE_STRUCTURE_GAP", "global", "Results present without methodology chapter.")

    return {
        "status": "LONG_DOCUMENT_AUDIT_COMPLETE",
        "coverage_status": state_summary["coverage_status"],
        "chapters_total": state_summary["chapters_total"],
        "chapters_read": state_summary["chapters_read_count"],
        "unread_chapters": state_summary["unread_chapters"],
        "total_pages_inspected": None,
        "estimated_pages_represented": sum(int(c.get("pages_estimate", 1)) for c in read_chapters),
        "profile_applied": profile["profile_id"],
        "not_penalized_for": profile["not_penalized_for"],
        "defects_found": len(state_summary["findings"]),
        "findings": state_summary["findings"],
    }


def process_pdf_document(source_path, chapter_ranges, expected_sha256, *, max_batches_to_read=None,
                         profile_id="thesis_master_phd"):
    """Check an authorized PDF's text layer using explicit one-based physical page ranges."""
    import pymupdf

    source = Path(source_path)
    if source.is_symlink() or not source.is_file() or source.suffix.lower() != ".pdf":
        raise ValueError("Expected a regular PDF source")
    if source.stat().st_size > 150 * 1024 * 1024 or digest(source) != expected_sha256:
        raise ValueError("PDF exceeds size limit or differs from the authorized version")
    if not isinstance(chapter_ranges, list) or not chapter_ranges:
        raise ValueError("Explicit ordered chapter ranges required")
    if max_batches_to_read is not None and (type(max_batches_to_read) is not int or max_batches_to_read < 1):
        raise ValueError("Positive batch limit required")

    chapters, read_pages, empty_pages, batch_coverage = [], [], [], []
    identifiers = set()
    previous_end = 0
    with pymupdf.open(source) as pdf:
        if pdf.needs_pass or not 1 <= pdf.page_count <= 3000:
            raise ValueError("PDF must be unlocked and contain 1–3000 pages")
        for index, part in enumerate(chapter_ranges):
            first, last = part["first_page"], part["last_page"]
            identifier = part["chapter_id"]
            if (type(first) is not int or type(last) is not int or
                    not previous_end < first <= last <= pdf.page_count or
                    not isinstance(identifier, str) or not identifier or identifier in identifiers):
                raise ValueError("Chapter ranges must be unique, ordered, in bounds and non-overlapping")
            identifiers.add(identifier)
            previous_end = last
            attempted = max_batches_to_read is None or index < max_batches_to_read
            reader_state = {"chapter_id": identifier, "first_page": first, "last_page": last,
                            "state": "NOT_READ", "empty_text_layer_pages": []}
            if attempted:
                text_parts = []
                for number in range(first, last + 1):
                    text = pdf[number - 1].get_text(sort=True).strip()
                    if text:
                        text_parts.append(text)
                        read_pages.append(number)
                    else:
                        empty_pages.append(number)
                        reader_state["empty_text_layer_pages"].append(number)
                if not text_parts:
                    reader_state["state"] = "NO_EXTRACTABLE_TEXT"
                else:
                    reader_state["state"] = "TEXT_LAYER_GAPS" if reader_state["empty_text_layer_pages"] else "TEXT_EXTRACTED"
                if text_parts:
                    chapters.append({"chapter_id": identifier, "role": part.get("role", "body"),
                                     "text": "\n".join(text_parts), "pages_estimate": last - first + 1})
            batch_coverage.append(reader_state)
        page_count = pdf.page_count

    if digest(source) != expected_sha256:
        raise ValueError("PDF changed during extraction")
    all_text = len(read_pages) == page_count
    result = process_long_document(chapters, profile_id=profile_id, scope_complete=all_text) if chapters else {
        "status": "NO_READABLE_TEXT", "coverage_status": "PARTIAL_BATCH_COVERAGE", "findings": [], "defects_found": 0}
    result.update({"source_sha256": expected_sha256, "physical_pages": page_count,
                   "physical_pages_attempted": len(read_pages) + len(empty_pages),
                   "total_pages_inspected": len(read_pages), "pages_without_extractable_text": empty_pages,
                   "physical_pages_not_attempted": sorted(set(range(1, page_count + 1)) - set(read_pages) - set(empty_pages)),
                   "coverage_batches": batch_coverage, "chapters_total": len(chapter_ranges), "chapters_read": len(chapters),
                   "unread_chapters": [part["chapter_id"] for part in batch_coverage if part["state"] == "NOT_READ"],
                   "chapters_with_text_layer_gaps": [part["chapter_id"] for part in batch_coverage
                                                     if part["empty_text_layer_pages"]],
                   "scientific_review": "NOT_RUN", "coverage_basis": "PDF_TEXT_LAYER"})
    return result


if __name__ == "__main__":
    import sys

    request = json.load(sys.stdin)
    if isinstance(request, dict) and "contract" in request:
        contract = request.pop("contract")
        if isinstance(contract, dict) and ("scope_v10" in contract or "permissions_v10" in contract):
            from v10_local_policy import require_v10_cli_contract
            require_v10_cli_contract(contract, actions=("read", "run"), read_paths=(request.get("source_path"),))
    output = process_pdf_document(**request)
    print(json.dumps(output, ensure_ascii=False))
