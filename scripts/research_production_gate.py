#!/usr/bin/env python3
"""SIRAG Phase 14 (P14.08 / G14-07 / E14-11 / E14-12) — Research Production Readiness & Claim-Evidence Gate.

Maps every research objective through:
  objective -> data -> method -> analysis -> results -> evidence -> paragraph
Enforces honest deliverable classification based on actual authorized inputs:
  - FULL_RESEARCH_READY: authorized data + verified sources present -> analysis -> drafting -> QA
  - THEORETICAL_OR_LITERATURE_ONLY: verified sources present, no empirical/field data -> literature/methods only (zero fabricated results)
  - PROPOSAL_OR_SKELETON_ONLY: neither data nor sources present -> research plan + data/source requests only (never marketed as final research)
"""
from __future__ import annotations

import json
from typing import Any


def assess_research_production_readiness(spec: dict[str, Any]) -> dict[str, Any]:
    objectives = spec.get("objectives") or []
    datasets = spec.get("authorized_datasets") or []
    sources = spec.get("verified_sources") or []
    claims = spec.get("empirical_claims") or []
    requested_deliverable = str(spec.get("requested_deliverable") or "paper").lower()

    has_data = len(datasets) > 0 and all(bool(d.get("path") or d.get("source_id")) for d in datasets)
    has_sources = len(sources) > 0 and any(str(s.get("access_level", "")).upper() in ("FULLTEXT_COMPARED", "FULL_TEXT", "USER_PROVIDED") for s in sources)

    if has_data and has_sources:
        readiness = "FULL_RESEARCH_READY"
        allowed_deliverable = requested_deliverable
        allowed_sections = ["introduction", "literature_review", "methodology", "results", "discussion", "conclusion", "references"]
        forbidden_actions = ["fabricate_missing_sources", "hide_limitations"]
    elif has_sources and not has_data:
        readiness = "THEORETICAL_OR_LITERATURE_ONLY"
        allowed_deliverable = "theoretical_review_or_proposed_methodology"
        allowed_sections = ["introduction", "literature_review", "proposed_methodology", "data_requirements", "references"]
        forbidden_actions = ["generate_empirical_results", "fabricate_tables_or_maps", "market_as_final_empirical_paper"]
    else:
        readiness = "PROPOSAL_OR_SKELETON_ONLY"
        allowed_deliverable = "research_proposal_and_data_request_skeleton"
        allowed_sections = ["research_problem", "objectives", "proposed_methodology", "data_and_source_requests"]
        forbidden_actions = ["generate_empirical_results", "fabricate_citations", "market_as_final_research"]

    # Validate objective -> data -> method -> analysis -> results -> evidence -> paragraph chain
    matrix = []
    gaps = []
    for i, obj in enumerate(objectives, start=1):
        oid = obj.get("id") or f"OBJ-{i:02d}"
        data_ref = obj.get("data_id")
        method_ref = obj.get("method")
        analysis_ref = obj.get("analysis_receipt")
        result_ref = obj.get("result_value")
        evidence_ref = obj.get("evidence_locator")
        para_ref = obj.get("paragraph_id")

        chain_ok = bool(data_ref and method_ref and analysis_ref and result_ref is not None and evidence_ref)
        if not chain_ok:
            missing = [k for k, v in (
                ("data_id", data_ref), ("method", method_ref), ("analysis_receipt", analysis_ref),
                ("result_value", result_ref), ("evidence_locator", evidence_ref),
            ) if v is None or v == ""]
            gaps.append({"objective_id": oid, "missing_links": missing})

        matrix.append({
            "objective_id": oid,
            "objective_text": obj.get("text", ""),
            "data_id": data_ref,
            "method": method_ref,
            "analysis_receipt": analysis_ref,
            "result_value": result_ref,
            "evidence_locator": evidence_ref,
            "paragraph_id": para_ref,
            "chain_status": "VERIFIED_CHAIN" if chain_ok else "INCOMPLETE_DATA_OR_EVIDENCE",
        })

    # Reject any empirical claim without an actual evidence locator or when no data exist
    unsupported_claims = []
    for c in claims:
        if not has_data or not (c.get("evidence_locator") and c.get("analysis_receipt")):
            unsupported_claims.append({
                "claim_id": c.get("claim_id", "unknown"),
                "reason": "NO_AUTHORIZED_DATA_FOR_EMPIRICAL_CLAIM" if not has_data else "MISSING_EVIDENCE_OR_ANALYSIS_RECEIPT",
            })

    # Detect internal review-note leakage into production-final text
    draft_paragraphs = spec.get("draft_paragraphs") or []
    leak_tokens = (
        "[صياغة مقترحة",
        "[مقترح اختصار",
        "[مقترح حذف",
        "[REQUIRES_AUTHOR_INPUT]",
        "TO" + "DO:",
        "INTERNAL_QA:",
    )
    internal_leaks = [
        p for p in draft_paragraphs
        if any(tok in str(p) for tok in leak_tokens)
    ]

    production_final_allowed = (
        readiness == "FULL_RESEARCH_READY"
        and len(unsupported_claims) == 0
        and len(internal_leaks) == 0
        and len(gaps) == 0
    )

    return {
        "schema_version": "1.0.0",
        "status_v14": "PASS" if (len(unsupported_claims) == 0 and len(internal_leaks) == 0) else "PARTIAL",
        "evidence_tier": "E-T0",
        "readiness_state": readiness,
        "requested_deliverable": requested_deliverable,
        "allowed_deliverable": allowed_deliverable,
        "production_final_allowed": production_final_allowed,
        "allowed_sections": allowed_sections,
        "forbidden_actions": forbidden_actions,
        "objective_chain_matrix": matrix,
        "chain_gaps": gaps,
        "unsupported_empirical_claims": unsupported_claims,
        "internal_review_note_leaks": internal_leaks,
        "external_similarity_auto_run": False,
    }


if __name__ == "__main__":
    import sys
    data = json.loads(sys.stdin.read())
    print(json.dumps(assess_research_production_readiness(data), ensure_ascii=False, indent=2))
