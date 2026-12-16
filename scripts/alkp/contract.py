"""Writing & Linguistic Settings Contract (§8.3.1) with strict Scope Lock precedence."""
from __future__ import annotations

from typing import Any

from scripts.alkp.schema_validator import load_schema, validate_against_schema

DEFAULT_WRITING_CONTRACT: dict[str, Any] = {
    "writing_style": "auto_by_section",
    "document_genre": "journal_article",
    "section_role": "whole_document",
    "register": "specialized_academic_msa",
    "intervention_level": "conservative_improvements",
    "explanation_depth": "detailed",
    "institution_profile_id": "sirag-geo-academic-default",
    "term_policy": "geolex",
    "alkp_mode": "AUTO",
    "review_output": "report_only",
    "diacritization_mode": "D1",
    "preserve_author_voice": True,
    "protected_claims": [],
    "allowed_operations": ["comprehensive_linguistic_review"],
    "connectivity_mode": "LOCAL_ONLY",
    "color_by_category": True,
    "delivery_bundle": "categorized_pack",
    "dia_diff_mode": "atomic_breakdown",
}


def build_writing_contract(
    saved_profile: dict[str, Any] | None = None,
    turn_request: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Merge default -> saved_profile -> turn_request, enforcing Core precedence & Scope Lock."""
    contract = dict(DEFAULT_WRITING_CONTRACT)
    if saved_profile:
        for k, v in saved_profile.items():
            if k in contract and v is not None:
                contract[k] = v
    if turn_request:
        for k, v in turn_request.items():
            if k in contract and v is not None:
                contract[k] = v

    ops = set(contract.get("allowed_operations") or [])
    # §8.3 Mandatory Scope Lock: spelling_only / diacritization_only / report_only disable rephrasing
    if "report_only" in ops:
        contract["review_output"] = "report_only"
        contract["intervention_level"] = "correct_only"
    elif ops <= {"spelling_only"}:
        contract["intervention_level"] = "correct_only"
    elif ops <= {"diacritization_only"}:
        contract["intervention_level"] = "correct_only"

    schema = load_schema("writing_contract")
    errs = validate_against_schema(contract, schema)
    if errs:
        raise ValueError(f"Invalid ALKP WritingContract: {errs}")
    return contract
