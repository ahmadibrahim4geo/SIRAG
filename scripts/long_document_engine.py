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

PROFILES_PATH = Path(__file__).resolve().parents[1] / "templates" / "document-profiles" / "profiles.json"

def load_genre_profile(profile_id: str) -> dict:
    data = json.loads(PROFILES_PATH.read_text(encoding="utf-8"))
    for p in data["profiles"]:
        if p["profile_id"] == profile_id:
            return p
    raise ValueError(f"Unknown document profile: {profile_id}")

def process_long_document(chapters: list, *, max_batches_to_read: int = None, profile_id: str = "thesis_master_phd") -> dict:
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
    if any(not isinstance(chapter.get("text"), str) or not chapter["text"].strip() for chapter in read_chapters):
        raise ValueError("Every inspected chapter must contain actual non-empty text")

    state_summary = {
        "profile_id": profile_id,
        "chapters_total": len(chapters),
        "chapters_read_count": len(read_chapters),
        "unread_chapters": [c.get("chapter_id") for c in unread_chapters],
        "coverage_status": "100_PERCENT_READ" if not unread_chapters else "PARTIAL_BATCH_COVERAGE",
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

        # Extract temporal ranges (e.g., 2000-2020 or 2000–2020)
        pers = {f"{m.group(1)}-{m.group(2)}" for m in re.finditer(r"\b(19\d{2}|20\d{2})\s*[–-]\s*(19\d{2}|20\d{2})\b", txt)}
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
        if not unread_chapters and all_body_ns and n_abs not in all_body_ns:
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
    if not unread_chapters and profile_id != "research_proposal" and any(c.get("role") in ("results", "conclusion", "discussion") for c in read_chapters):
        results_text = "\n".join(c.get("text", "") for c in read_chapters if c.get("role") in ("results", "conclusion", "discussion"))
        mentioned_objectives = set(re.findall(r"(?:Objective|الهدف)\s*(\d+)\b", results_text, re.I))
        for obj in state_summary["declared_objectives"]:
            if obj["obj_num"] not in mentioned_objectives:
                add_defect(f"LD-OBJ-{obj['obj_num']}", "ORPHAN_OBJECTIVE", obj["chapter"],
                           f"Declared Objective {obj['obj_num']} ('{obj['text']}') lacks explicit numbering in inspected results/conclusion.",
                           requires_context=True)

    # 5. Dangling citations (only check against bibliography if references chapter was actually read!)
    refs_read = any(c.get("role") == "references" for c in read_chapters)
    if refs_read and not unread_chapters:
        for cite_key, locs in sorted(state_summary["in_text_citations"].items()):
            if cite_key not in state_summary["bibliography_entries"]:
                add_defect(f"LD-MISS-BIB-{cite_key}", "MISSING_BIBLIOGRAPHY_ENTRY", locs[0], f"Citation [{cite_key}] used in {locs} missing from reference list.")
        for bib_key in sorted(state_summary["bibliography_entries"]):
            if bib_key not in state_summary["in_text_citations"]:
                add_defect(f"LD-ORPHAN-BIB-{bib_key}", "UNCITED_BIBLIOGRAPHY_ENTRY", "references", f"Reference [{bib_key}] listed in bibliography was never cited in inspected text.")

    # 6. Check profile genre structural completeness ONLY if 100% read
    if not unread_chapters and profile_id != "research_proposal":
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
