"""All 14 §11.1 DIA evaluation metrics + B0/B1/B4 benchmark case evaluator."""
import re

from .unicode_contract import ORDINARY_DIACRITICS, split_grapheme_clusters, strip_ordinary_diacritics, strip_word_marks

AR_WORD_RE = re.compile(r"[\u0621-\u064a\u064b-\u0655\u0670]+")


def compute_der_wer(reference: str, hypothesis: str, exclude_case_endings: bool = False) -> dict:
    """Compute DIA DER, WER, optional no-case variants, and character alignment status."""
    ref_words = AR_WORD_RE.findall(reference)
    hyp_words = AR_WORD_RE.findall(hypothesis)
    if len(ref_words) != len(hyp_words) or strip_word_marks("".join(ref_words)) != strip_word_marks("".join(hyp_words)):
        return {
            "eligible_chars": 0,
            "eligible_words": 0,
            "der": None,
            "wer": None,
            "content_alignment_violation": True,
        }

    char_total = char_err = word_err = 0
    for rw, hw in zip(ref_words, hyp_words):
        r_cl = split_grapheme_clusters(rw)
        h_cl = split_grapheme_clusters(hw)
        if exclude_case_endings and len(r_cl) > 1:
            r_cl = r_cl[:-1]
            h_cl = h_cl[:-1]
        w_bad = False
        for rc, hc in zip(r_cl, h_cl):
            char_total += 1
            if rc != hc:
                char_err += 1
                w_bad = True
        if w_bad:
            word_err += 1

    return {
        "eligible_chars": char_total,
        "eligible_words": len(ref_words),
        "der": round(char_err / char_total, 6) if char_total else 0.0,
        "wer": round(word_err / len(ref_words), 6) if ref_words else 0.0,
        "content_alignment_violation": False,
    }


def compute_suite_metrics(records: list[dict]) -> dict:
    """Aggregate all 14 §11.1 metrics cleanly with explicit denominators (N/A when absent)."""
    eligible_chars = err_chars = eligible_words = err_words = 0
    nocase_chars = nocase_err_c = nocase_words = nocase_err_w = 0
    case_ok = case_tot = 0
    multi_ref_ok = multi_ref_tot = 0
    sel_tp = sel_pred = amb_tot = 0
    abstained = total_tokens = vocalized_tokens = 0
    name_ok = name_tot = 0
    base_ok = exist_ok = exist_tot = semantic_crit = 0

    for rec in records:
        if rec.get("base_text_unchanged"):
            base_ok += 1
        if rec.get("existing_tested"):
            exist_tot += 1
            if rec.get("existing_marks_preserved"):
                exist_ok += 1
        if rec.get("critical_semantic_error"):
            semantic_crit += 1
        total_tokens += rec.get("token_count", 0)
        vocalized_tokens += rec.get("vocalized_token_count", 0)
        abstained += rec.get("abstained_count", 0)

        if rec.get("multi_ref_tested"):
            multi_ref_tot += 1
            if rec.get("multi_ref_matched"):
                multi_ref_ok += 1
        if rec.get("case_ending_tested"):
            case_tot += 1
            if rec.get("case_ending_matched"):
                case_ok += 1
        if rec.get("name_tested"):
            name_tot += 1
            if rec.get("name_matched"):
                name_ok += 1

        sel_tp += rec.get("selective_tp", 0)
        sel_pred += rec.get("selective_pred", 0)
        amb_tot += rec.get("ambiguity_target", 0)

        if rec.get("ref_text") and rec.get("hyp_text"):
            d1 = compute_der_wer(rec["ref_text"], rec["hyp_text"], False)
            d2 = compute_der_wer(rec["ref_text"], rec["hyp_text"], True)
            if not d1["content_alignment_violation"]:
                eligible_chars += d1["eligible_chars"]
                err_chars += round((d1["der"] or 0.0) * d1["eligible_chars"])
                eligible_words += d1["eligible_words"]
                err_words += round((d1["wer"] or 0.0) * d1["eligible_words"])
                nocase_chars += d2["eligible_chars"]
                nocase_err_c += round((d2["der"] or 0.0) * d2["eligible_chars"])
                nocase_words += d2["eligible_words"]
                nocase_err_w += round((d2["wer"] or 0.0) * d2["eligible_words"])

    sel_p = (sel_tp / sel_pred) if sel_pred else None
    sel_r = (sel_tp / amb_tot) if amb_tot else None
    sel_f1 = (2 * sel_p * sel_r / (sel_p + sel_r)) if (sel_p and sel_r and (sel_p + sel_r) > 0) else None
    n = len(records)

    return {
        "DER": round(err_chars / eligible_chars, 4) if eligible_chars else "N/A",
        "WER": round(err_words / eligible_words, 4) if eligible_words else "N/A",
        "DER_without_case_endings": round(nocase_err_c / nocase_chars, 4) if nocase_chars else "N/A",
        "WER_without_case_endings": round(nocase_err_w / nocase_words, 4) if nocase_words else "N/A",
        "case_ending_accuracy": round(case_ok / case_tot, 4) if case_tot else "N/A",
        "multi_reference_accuracy": round(multi_ref_ok / multi_ref_tot, 4) if multi_ref_tot else "N/A",
        "selective_precision": round(sel_p, 4) if sel_p is not None else "N/A",
        "ambiguity_recall": round(sel_r, 4) if sel_r is not None else "N/A",
        "selective_f1": round(sel_f1, 4) if sel_f1 is not None else "N/A",
        "coverage_density": {
            "vocalized_token_ratio": round(vocalized_tokens / total_tokens, 4) if total_tokens else "N/A",
            "abstained_ratio": round(abstained / total_tokens, 4) if total_tokens else "N/A",
        },
        "risk_coverage": {
            "decided_cases": n - sum(1 for r in records if r.get("abstained_count", 0) > 0),
            "abstained_cases": sum(1 for r in records if r.get("abstained_count", 0) > 0),
        },
        "proper_name_accuracy": round(name_ok / name_tot, 4) if name_tot else "N/A",
        "content_preservation": round(base_ok / n, 4) if n else "N/A",
        "existing_mark_preservation": round(exist_ok / exist_tot, 4) if exist_tot else "N/A",
        "critical_semantic_error_count": semantic_crit,
        "denominators": {"cases": n, "chars": eligible_chars, "words": eligible_words},
    }


def evaluate_dia_case(case: dict, result: dict) -> dict:
    """Evaluate a DIA diagnostic or synthetic benchmark case against expected properties."""
    issues: list[str] = []
    out_text = result.get("output_text", "")
    exp = case.get("expected") or {}

    if not result.get("base_text_unchanged", False):
        issues.append("Base text letters/punctuation altered")
    if not result.get("protected_spans_preserved", False):
        issues.append("Protected span altered")

    for req_tok in exp.get("required_tokens", []):
        if req_tok not in out_text:
            issues.append(f"Missing expected token: {req_tok}")
    if "exact_output" in exp and out_text != exp["exact_output"]:
        issues.append(f"Exact output mismatch: expected {exp['exact_output']!r}, got {out_text!r}")
    if exp.get("existing_marks_preserved") and not result.get("existing_marks_preserved", True):
        issues.append("Existing marks altered during COMPLETE/ADD")
    for name_tok in exp.get("must_abstain_tokens", []):
        if not any(a.get("token") == name_tok for a in result.get("abstained_tokens", [])):
            issues.append(f"Failed to abstain on unverified name: {name_tok}")
    for etype in exp.get("expected_issue_types", []):
        if not any(i.get("issue_type") == etype for i in result.get("issues", [])):
            issues.append(f"Expected issue type not emitted: {etype}")
    if exp.get("readings_returned") and not result.get("readings"):
        issues.append("COMPARE failed to return readings")
    if exp.get("explanation_returned") and not result.get("explanations"):
        issues.append("EXPLAIN failed to return explanations")
    if exp.get("guide_returned") and not result.get("pronunciation_guide"):
        issues.append("PRONUNCIATION_GUIDE failed to return guide")
    if exp.get("scoped_only"):
        # Second sentence in DIA-B0-0043 ("يعد الباحث البيانات.") must remain untouched
        if "يَعُدّ الباحث البيانات" in out_text:
            issues.append("CUSTOM_SCOPE modified outside requested sentence scope")
    if "max_added_marks" in exp:
        in_marks = sum(1 for c in str(case.get("input", "")) if c in ORDINARY_DIACRITICS)
        out_marks = sum(1 for c in out_text if c in ORDINARY_DIACRITICS)
        if out_marks - in_marks > exp["max_added_marks"]:
            issues.append(f"D1 added too many marks on clean text: {out_marks - in_marks}")

    return {
        "passed": len(issues) == 0,
        "engine_mode": "sirag_dia_engine_v1",
        "issues": issues,
    }
