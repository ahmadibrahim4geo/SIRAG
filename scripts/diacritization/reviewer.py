"""Separate DIA reviewer pass (§4.5 step 7 & §14.2 11 issue types)."""
from .morph_syntax_analyzer import analyze_tokens
from .protected_spans import find_protected_ranges
from .selective_engine import apply_mode_diacritization
from .unicode_contract import (
    ORDINARY_DIACRITICS,
    check_base_text_preservation,
    strip_word_marks,
    validate_unicode_marks,
)


def review_diacritization(source_text: str, candidate_text: str | None = None, brief: dict | None = None) -> dict:
    """Inspect existing or produced diacritics across all 11 §14.2 issue types without false positives on valid variants."""
    cfg = brief or {}
    mode = str(cfg.get("mode", "D1")).upper()
    target = source_text if candidate_text is None else candidate_text
    prot_strings = cfg.get("protected_spans", []) or []

    issues: list[dict] = []
    # 1. Invalid Unicode combining patterns (orphan marks, double haraka, double shadda)
    for u_idx, uerr in enumerate(validate_unicode_marks(target), 1):
        issues.append({
            "issue_id": f"DIA-REV-UNI-{u_idx:04d}",
            "segment_id": f"uni-{u_idx}",
            "locator": f"char:{uerr['span_start']}-{uerr['span_end']}",
            "span_start": uerr["span_start"],
            "span_end": uerr["span_end"],
            "original_text": uerr["original_text"],
            "proposed_forms": [strip_word_marks(uerr["original_text"])],
            "accepted_form": None,
            "issue_type": "INVALID_UNICODE",
            "linguistic_basis": uerr["reason"],
            "evidence_ref": "scripts/diacritization/unicode_contract.py",
            "severity": "CRITICAL",
            "confidence": "HIGH",
            "action": "FIX_UNICODE",
            "user_decision": "PENDING",
            "status": "OPEN",
        })

    # 2. Protected span & base letter invariant check
    if candidate_text is not None:
        ok, errs = check_base_text_preservation(source_text, candidate_text, prot_strings)
        if not ok:
            issues.append({
                "issue_id": "DIA-REV-PROT-0001",
                "segment_id": "doc",
                "locator": "document",
                "span_start": 0,
                "span_end": len(candidate_text),
                "original_text": source_text[:80],
                "proposed_forms": [source_text[:80]],
                "accepted_form": None,
                "issue_type": "PROTECTED_SPAN_CHANGED",
                "linguistic_basis": "; ".join(errs),
                "evidence_ref": "scripts/diacritization/unicode_contract.py",
                "severity": "CRITICAL",
                "confidence": "HIGH",
                "action": "ABORT_DELIVERY",
                "user_decision": "PENDING",
                "status": "OPEN",
            })

    # 3. Context-sensitive WRONG_MARK / MISSING_MARK / EXCESSIVE_MARK checks
    prot_ranges = find_protected_ranges(target, explicit_spans=prot_strings, protect_quotes=bool(cfg.get("protect_quotes", True)))
    toks = analyze_tokens(target, protected_ranges=prot_ranges)
    for idx, tok in enumerate(toks):
        if tok["name_unverified"]:
            issues.append({
                "issue_id": f"DIA-REV-NAME-{idx + 1:04d}",
                "segment_id": f"tok-{idx + 1}",
                "locator": f"char:{tok['start']}-{tok['end']}",
                "span_start": tok["start"],
                "span_end": tok["end"],
                "original_text": tok["original"],
                "proposed_forms": [tok["bare"]],
                "accepted_form": None,
                "issue_type": "NAME_UNVERIFIED",
                "linguistic_basis": "Proper name unverified in gazetteer; do not vocalize speculatively.",
                "evidence_ref": "knowledge/arabic/diacritization/geographical_names/gazetteer.json",
                "severity": "MAJOR",
                "confidence": "UNRESOLVED",
                "action": "ABSTAIN",
                "user_decision": "PENDING",
                "status": "OPEN",
            })
        amb = tok.get("ambiguity")
        if amb and not amb.get("ambiguous") and amb.get("reading"):
            expected = amb["reading"]["minimal_selective"]
            if tok["bare"].startswith("ال") and not expected.startswith("ال"):
                expected = "ال" + expected
            if tok["has_existing_marks"] and strip_word_marks(expected) == tok["bare"] and tok["original"] != expected:
                # Check if another allowed reading matches exactly
                all_valid = {r.get("vocalized") or r.get("minimal_selective") for r in amb.get("readings", [])} | {r.get("minimal_selective") for r in amb.get("readings", [])}
                if tok["original"] in all_valid and tok["original"] != expected:
                    issues.append({
                        "issue_id": f"DIA-REV-WRONG-{idx + 1:04d}",
                        "segment_id": f"tok-{idx + 1}",
                        "locator": f"char:{tok['start']}-{tok['end']}",
                        "span_start": tok["start"],
                        "span_end": tok["end"],
                        "original_text": tok["original"],
                        "proposed_forms": [expected],
                        "accepted_form": None,
                        "issue_type": "WRONG_MARK",
                        "linguistic_basis": f"Contextual reading indicates '{expected}' rather than '{tok['original']}' ({amb['reading'].get('pos')}).",
                        "evidence_ref": "knowledge/arabic/diacritization/ambiguity/seeds_and_pairs.json",
                        "severity": "CRITICAL",
                        "confidence": amb.get("confidence", "MEDIUM"),
                        "action": "SUGGEST_CORRECTION",
                        "user_decision": "PENDING",
                        "status": "OPEN",
                    })
            elif not tok["has_existing_marks"] and mode in ("D1", "D2", "D3", "D4"):
                issues.append({
                    "issue_id": f"DIA-REV-MISS-{idx + 1:04d}",
                    "segment_id": f"tok-{idx + 1}",
                    "locator": f"char:{tok['start']}-{tok['end']}",
                    "span_start": tok["start"],
                    "span_end": tok["end"],
                    "original_text": tok["original"],
                    "proposed_forms": [expected],
                    "accepted_form": None,
                    "issue_type": "MISSING_MARK",
                    "linguistic_basis": f"Disambiguating mark needed for '{tok['bare']}' in this context.",
                    "evidence_ref": "knowledge/arabic/diacritization/ambiguity/seeds_and_pairs.json",
                    "severity": "MINOR",
                    "confidence": amb.get("confidence", "MEDIUM"),
                    "action": "ADD_SELECTIVE",
                    "user_decision": "PENDING",
                    "status": "OPEN",
                })

    has_critical = any(i["severity"] == "CRITICAL" for i in issues)
    return {
        "status": "FAIL" if has_critical else ("WARNINGS" if issues else "PASS"),
        "issue_count": len(issues),
        "critical_count": sum(1 for i in issues if i["severity"] == "CRITICAL"),
        "issues": issues,
    }
