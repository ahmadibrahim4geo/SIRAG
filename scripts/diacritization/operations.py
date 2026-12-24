"""Independent DIA operations dispatcher implementing all 9 §4.3 operations."""
from .morph_syntax_analyzer import analyze_tokens
from .protected_spans import find_protected_ranges, verify_protected_ranges
from .quran_verifier import (
    canonicalize_quran_quotations,
    find_quotations,
    find_unmarked_quran_spans,
    verify_quotations,
)
from .reviewer import review_diacritization
from .selective_engine import apply_mode_diacritization
from .unicode_contract import (
    ORDINARY_DIACRITICS,
    check_base_text_preservation,
    strip_ordinary_diacritics,
    strip_word_marks,
)

SUPPORTED_OPERATIONS = (
    "ADD",
    "COMPLETE",
    "REVIEW",
    "CORRECT",
    "REMOVE",
    "COMPARE",
    "EXPLAIN",
    "PRONUNCIATION_GUIDE",
    "CUSTOM_SCOPE",
)


def run_dia_operation(text: str, brief: dict | None = None) -> dict:
    """Execute one of the 9 independent DIA operations and return schema-aligned result & invariants."""
    cfg = dict(brief or {})
    op = str(cfg.get("operation", "ADD")).upper()
    if op not in SUPPORTED_OPERATIONS:
        raise ValueError(f"Unsupported DIA operation: {op}")

    prot_strings = cfg.get("protected_spans", []) or []
    protect_quotes = bool(cfg.get("protect_quotes", True))
    prot_ranges = find_protected_ranges(text, explicit_spans=prot_strings, protect_quotes=protect_quotes)

    if op == "REMOVE":
        policy = str(cfg.get("remove_policy", "all"))
        custom_set = set(cfg.get("custom_remove_set", []) or [])
        out_text = strip_ordinary_diacritics(text, policy=policy, protected_ranges=prot_ranges, custom_remove_set=custom_set)
        base_ok, errs = check_base_text_preservation(text, out_text, prot_strings)
        protected_ok = verify_protected_ranges(text, out_text, prot_ranges)
        if not base_ok or not protected_ok:
            out_text = text
        return {
            "operation": op,
            "mode": cfg.get("mode", "D0"),
            "remove_policy": policy,
            "output_text": out_text,
            "base_text_unchanged": base_ok,
            "protected_spans_preserved": protected_ok,
            "policy_guard": "PASS_TEXT_INVARIANTS" if base_ok and protected_ok else "BLOCKED_ORIGINAL_RETURNED",
            "invariant_errors": errs,
            "issues": [],
            "abstained_tokens": [],
            "partial_completion": False,
        }

    if op == "REVIEW":
        rev = review_diacritization(text, candidate_text=None, brief=cfg)
        return {
            "operation": op,
            "mode": cfg.get("mode", "D1"),
            "output_text": text,
            "base_text_unchanged": True,
            "protected_spans_preserved": True,
            "issues": rev["issues"],
            "review_status": rev["status"],
            "abstained_tokens": [],
            "partial_completion": False,
        }

    if op == "COMPARE":
        toks = analyze_tokens(text, protected_ranges=prot_ranges)
        readings = []
        for t in toks:
            if t.get("ambiguity"):
                readings.append({
                    "token": t["original"],
                    "span": [t["start"], t["end"]],
                    "candidates": t["ambiguity"].get("readings", []),
                    "recommended": (t["ambiguity"].get("reading") or {}).get("vocalized"),
                    "confidence": t["ambiguity"].get("confidence"),
                })
        return {
            "operation": op,
            "mode": cfg.get("mode", "D1"),
            "output_text": text,
            "readings": readings,
            "base_text_unchanged": True,
            "protected_spans_preserved": True,
            "issues": [],
            "abstained_tokens": [],
            "partial_completion": False,
        }

    if op == "EXPLAIN":
        toks = analyze_tokens(text, protected_ranges=prot_ranges)
        explanations = []
        for t in toks:
            basis = []
            if t.get("ambiguity") and t["ambiguity"].get("reading"):
                r = t["ambiguity"]["reading"]
                basis.append(f"Selected '{r['vocalized']}' ({r['pos']}): contextual triggers={r.get('context_triggers', [])[:3]}")
            if t.get("term"):
                basis.append(f"Verified term {t['term'].get('sense_id')}: {t['term'].get('english_gloss')}")
            if t.get("gazetteer"):
                basis.append(f"Gazetteer entry {t['gazetteer'].get('name_id')}: {t['gazetteer'].get('pronunciation_source')}")
            if basis:
                explanations.append({"token": t["original"], "explanation": "; ".join(basis)})
        return {
            "operation": op,
            "mode": cfg.get("mode", "D1"),
            "output_text": text,
            "explanations": explanations,
            "base_text_unchanged": True,
            "protected_spans_preserved": True,
            "issues": [],
            "abstained_tokens": [],
            "partial_completion": False,
        }

    if op == "PRONUNCIATION_GUIDE":
        applied = apply_mode_diacritization(text, {**cfg, "mode": "D4", "preserve_existing_marks": False})
        connected = applied["output_text"]
        # Pause form (الوقف بالسكون): strip final short inflectional vowel at clause ends conceptually in guide only
        words = connected.split()
        pause_words = []
        for idx, w in enumerate(words):
            if idx == len(words) - 1 or w.endswith((".", "،", "؟", "!")):
                stem = w.rstrip(".,،؟!")
                punct = w[len(stem):]
                if stem and stem[-1] in ("\u064e", "\u064f", "\u0650", "\u064b", "\u064c", "\u064d"):
                    stem = stem[:-1] + "\u0652"
                pause_words.append(stem + punct)
            else:
                pause_words.append(w)
        return {
            "operation": op,
            "mode": cfg.get("mode", "D4"),
            "output_text": text,  # Written text untouched per §4.3 & §6
            "pronunciation_guide": {
                "connected_reading": connected,
                "pause_reading_notes": " ".join(pause_words),
            },
            "base_text_unchanged": True,
            "protected_spans_preserved": True,
            "issues": applied["issues"],
            "abstained_tokens": applied["abstained_tokens"],
            "partial_completion": applied["partial_completion"],
        }

    # ADD / COMPLETE / CORRECT / CUSTOM_SCOPE
    # Always canonicalize unambiguous full Quranic verses verbatim with ﴿...﴾ across ALL modes (D0–D5)
    working_text = text
    quran_changes: list[dict] = []
    if protect_quotes and bool(cfg.get("auto_canonicalize_quran", True)):
        working_text, quran_changes = canonicalize_quran_quotations(text)
        if quran_changes:
            prot_ranges = find_protected_ranges(working_text, explicit_spans=prot_strings, protect_quotes=protect_quotes)

    if op == "COMPLETE":
        cfg["preserve_existing_marks"] = True
        cfg["allow_mark_correction"] = False
    elif op == "CORRECT":
        cfg["allow_mark_correction"] = True
        cfg["preserve_existing_marks"] = False
    elif op == "ADD":
        cfg.setdefault("preserve_existing_marks", True)
        cfg.setdefault("allow_mark_correction", False)

    res = apply_mode_diacritization(working_text, cfg)
    out_text = res["output_text"]
    base_ok, errs = check_base_text_preservation(working_text, out_text, prot_strings)
    protected_ok = verify_protected_ranges(working_text, out_text, prot_ranges)
    if not base_ok or not protected_ok:
        out_text = working_text
    rev = review_diacritization(working_text, candidate_text=out_text, brief=cfg)
    all_issues = list(res["issues"])
    seen_locs = {(i["issue_type"], i["span_start"], i["span_end"]) for i in all_issues}
    for ri in rev["issues"]:
        k = (ri["issue_type"], ri["span_start"], ri["span_end"])
        if k not in seen_locs:
            all_issues.append(ri)

    # Guard for COMPLETE: verify no existing vocalized token had marks stripped or altered
    existing_preserved = True
    if op in ("COMPLETE", "ADD") and cfg.get("preserve_existing_marks", True):
        orig_toks = [t["original"] for t in analyze_tokens(working_text, prot_ranges) if t["has_existing_marks"]]
        out_toks = [t["original"] for t in analyze_tokens(out_text, find_protected_ranges(out_text, prot_strings, protect_quotes))]
        for ot in orig_toks:
            if ot not in out_toks:
                existing_preserved = False
                break

    result = {
        "operation": op,
        "mode": res["mode"],
        "preset_resolved": res.get("preset_resolved", res["mode"]),
        "register_profile": res.get("register_profile", "msa_academic"),
        "output_text": out_text,
        "base_text_unchanged": base_ok,
        "protected_spans_preserved": protected_ok,
        "policy_guard": "PASS_TEXT_INVARIANTS" if base_ok and protected_ok else "BLOCKED_ORIGINAL_RETURNED",
        "existing_marks_preserved": existing_preserved,
        "invariant_errors": errs,
        "abstained_tokens": res["abstained_tokens"],
        "partial_completion": res["partial_completion"],
        "changed_token_count": res.get("changed_token_count", 0),
        "diacritic_diffs": res.get("diacritic_diffs", []),
        "issues": all_issues,
        "review_status": rev["status"],
    }
    quotations = find_quotations(out_text)
    if protect_quotes:
        explicit_ranges = [(q.start, q.end) for q in quotations]
        for uq in find_unmarked_quran_spans(out_text):
            if not any(s <= uq.start < e or s < uq.end <= e for s, e in explicit_ranges):
                quotations.append(uq)
        quotations.sort(key=lambda q: q.start)
    if quotations:
        result["quran_verification"] = verify_quotations(quotations)
    if quran_changes:
        result["quran_canonicalizations"] = quran_changes
    if "backend_receipt" in res:
        result["backend_receipt"] = res["backend_receipt"]
    if "alkp_rule_refs" in res:
        result["alkp_rule_refs"] = res["alkp_rule_refs"]
    return result
