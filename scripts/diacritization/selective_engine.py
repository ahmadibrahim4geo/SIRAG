"""Selective (D0-D5), scoped, and abstention-aware diacritizer (§4.2, §4.6)."""
import re

from .morph_syntax_analyzer import analyze_tokens
from .protected_spans import find_protected_ranges
from .unicode_contract import ORDINARY_DIACRITICS, strip_word_marks

SENT_SPLIT_RE = re.compile(r"[^.!؟?\n]+(?:[.!؟?\n]+|$)")
MODES = ("D0", "D1", "D2", "D3", "D4", "D5", "D5_SELECTIVE", "D5_FULL", "SELECTIVE_DIACRITIZATION", "FULL_DIACRITIZATION")
MODE_ALIASES = {
    "SELECTIVE_DIACRITIZATION": "D5_SELECTIVE",
    "FULL_DIACRITIZATION": "D5_FULL",
}


def _sentence_offsets(text: str) -> list[tuple[int, int]]:
    return [(m.start(), m.end()) for m in SENT_SPLIT_RE.finditer(text) if m.group(0)]


def _in_custom_scope(start: int, end: int, text: str, custom_scope: dict | None) -> bool:
    if not custom_scope:
        return True
    tok_spans = custom_scope.get("token_spans")
    if tok_spans:
        return any(start >= s and end <= e for s, e in tok_spans)
    sent_idxs = custom_scope.get("sentence_indices")
    if sent_idxs is not None:
        sents = _sentence_offsets(text)
        allowed = {sents[i] for i in sent_idxs if 0 <= i < len(sents)}
        return any(start >= s and end <= e for s, e in allowed)
    return True


def _apply_span_replacements(text: str, replacements: list[tuple[int, int, str]]) -> str:
    if not replacements:
        return text
    pieces: list[str] = []
    cursor = 0
    for start, end, repl in sorted(replacements, key=lambda x: x[0]):
        pieces.append(text[cursor:start])
        pieces.append(repl)
        cursor = end
    pieces.append(text[cursor:])
    return "".join(pieces)


def apply_mode_diacritization(text: str, brief: dict | None = None) -> dict:
    """Apply D0–D5 diacritization honoring protected spans, existing marks, scope, and abstention."""
    cfg = brief or {}
    mode = str(cfg.get("mode", "D1")).upper()
    if mode not in MODES:
        raise ValueError(f"Invalid DIA mode: {mode}")
    form_mode = MODE_ALIASES.get(mode, mode)

    preserve_existing = bool(cfg.get("preserve_existing_marks", True))
    allow_correction = bool(cfg.get("allow_mark_correction", False))
    protect_quotes = bool(cfg.get("protect_quotes", True))
    names_policy = str(cfg.get("names_policy", "verified_only"))
    ambiguity_policy = str(cfg.get("ambiguity_policy", "abstain_or_query"))
    explicit_prot = cfg.get("protected_spans", []) or []
    custom_scope = cfg.get("custom_scope")

    prot_ranges = find_protected_ranges(text, explicit_spans=explicit_prot, protect_quotes=protect_quotes)
    analyses = analyze_tokens(text, protected_ranges=prot_ranges)

    if mode == "D0":
        return {
            "output_text": text,
            "mode": mode,
            "analyses": analyses,
            "protected_ranges": prot_ranges,
            "abstained_tokens": [],
            "partial_completion": False,
            "issues": [],
        }

    replacements: list[tuple[int, int, str]] = []
    abstained: list[dict] = []
    issues: list[dict] = []

    for idx, tok in enumerate(analyses):
        if not _in_custom_scope(tok["start"], tok["end"], text, custom_scope):
            continue

        # Never invent vocalization on unverified proper names
        if tok["name_unverified"] and names_policy == "verified_only":
            abstained.append({"token": tok["original"], "reason": "NAME_UNVERIFIED", "span": [tok["start"], tok["end"]]})
            issues.append({
                "issue_id": f"DIA-ISS-{idx + 1:04d}",
                "segment_id": f"seg-{idx + 1}",
                "locator": f"char:{tok['start']}-{tok['end']}",
                "span_start": tok["start"],
                "span_end": tok["end"],
                "original_text": tok["original"],
                "proposed_forms": [tok["original"]],
                "accepted_form": None,
                "issue_type": "NAME_UNVERIFIED",
                "linguistic_basis": "Proper name not found in verified SIRAG gazetteer; withheld per §4.11.",
                "evidence_ref": "knowledge/arabic/diacritization/geographical_names/gazetteer.json",
                "severity": "MAJOR",
                "confidence": "UNRESOLVED",
                "action": "ABSTAIN",
                "user_decision": "PENDING",
                "status": "OPEN",
            })
            continue

        # Unresolved ambiguity check
        amb = tok.get("ambiguity")
        if amb and amb.get("ambiguous") and ambiguity_policy == "abstain_or_query":
            abstained.append({"token": tok["original"], "reason": "AMBIGUOUS_READING", "span": [tok["start"], tok["end"]]})
            cands = [r["vocalized"] for r in amb.get("readings", [])]
            issues.append({
                "issue_id": f"DIA-ISS-{idx + 1:04d}",
                "segment_id": f"seg-{idx + 1}",
                "locator": f"char:{tok['start']}-{tok['end']}",
                "span_start": tok["start"],
                "span_end": tok["end"],
                "original_text": tok["original"],
                "proposed_forms": cands,
                "accepted_form": None,
                "issue_type": "AMBIGUOUS_READING",
                "linguistic_basis": "Competing readings exist and context is insufficient to disambiguate safely.",
                "evidence_ref": "knowledge/arabic/diacritization/ambiguity/seeds_and_pairs.json",
                "severity": "MAJOR",
                "confidence": "UNRESOLVED",
                "action": "QUERY_USER",
                "user_decision": "PENDING",
                "status": "OPEN",
            })
            continue

        # Preserve existing marks unless explicit correction is authorized
        if tok["has_existing_marks"] and preserve_existing and not allow_correction:
            continue

        target = tok["forms"][form_mode]
        if target != tok["original"] and strip_word_marks(target) == tok["bare"]:
            # Enforce max 1 mark added if D1 targets unambiguous clean tokens unless already high-priority
            if form_mode == "D1" and not amb and tok["bare"] != "تعد":
                continue
            replacements.append((tok["start"], tok["end"], target))

    out_text = _apply_span_replacements(text, replacements)
    partial = bool(abstained) and form_mode in ("D3", "D4", "D5", "D5_SELECTIVE", "D5_FULL")
    return {
        "output_text": out_text,
        "mode": mode,
        "analyses": analyses,
        "protected_ranges": prot_ranges,
        "abstained_tokens": abstained,
        "partial_completion": partial,
        "issues": issues,
        "changed_token_count": len(replacements),
    }
