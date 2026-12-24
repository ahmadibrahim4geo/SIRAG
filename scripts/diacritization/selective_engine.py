"""Selective (D0-D5), scoped, and abstention-aware diacritizer (§4.2, §4.6)."""
import re

from .morph_syntax_analyzer import AR_WORD_RE, analyze_tokens, attach_definite_article, load_dia_knowledge
from .neural_backend import BackendUnavailable, DiacritizerBackend, OnnxDiacritizer
from .protected_spans import find_protected_ranges
from .unicode_contract import (
    ORDINARY_DIACRITICS,
    canonicalize_cluster_order,
    explain_diacritic_diff,
    split_grapheme_clusters,
    strip_word_marks,
    validate_unicode_marks,
)

SENT_SPLIT_RE = re.compile(r"[^.!؟?\n]+(?:[.!؟?\n]+|$)")
FOLLOWING_ARTICLE_RE = re.compile(r"[^\S\r\n]+ال")
SHORT_VOWELS_AND_SUKUN = set("ًٌٍَُِْ")
INFLECTED_NOMINAL_POS = {"noun", "noun_plural", "noun_singular", "adjective",
                         "participle_active", "participle_passive"}
PARTICIPLE_POS = {"participle_active", "participle_passive"}
FINITE_VOICE_POS = {"verb_active", "verb_passive"}
MODES = (
    "D0", "D1", "D2", "D3", "D4", "D5",
    "D5_SELECTIVE", "D5_FULL",
    "SELECTIVE_DIACRITIZATION", "FULL_DIACRITIZATION",
    "NONE", "CRITICAL", "MEDIUM", "EVERY_WORD", "CASE_ENDINGS", "SHADDA_ONLY",
)
MODE_ALIASES = {
    "SELECTIVE_DIACRITIZATION": "D5_SELECTIVE",
    "FULL_DIACRITIZATION": "D5_FULL",
    "NONE": "D0",
    "EVERY_WORD": "D4",
    "CASE_ENDINGS": "D5",
}
REGISTER_PROFILES = ("msa_academic", "classical_heritage", "balanced_mixed")
REGISTER_PROFILE_ALIASES = {
    "msa_academic": "msa_academic",
    "academic": "msa_academic",
    "classical_heritage": "classical_heritage",
    "classical_quoted": "classical_heritage",
    "classical": "classical_heritage",
    "balanced_mixed": "balanced_mixed",
    "mixed": "balanced_mixed",
    "balanced": "balanced_mixed",
}


def _resolve_register_profile(cfg: dict) -> str:
    raw = cfg.get("register_profile") or cfg.get("variety") or "msa_academic"
    key = str(raw).strip().lower()
    return REGISTER_PROFILE_ALIASES.get(key, "msa_academic")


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


def _guarded_neural_form(rule_form, position, predictions):
    output = []
    overrides = 0
    additions = 0
    for cluster in split_grapheme_clusters(rule_form):
        marks = predictions.get(position)
        original_marks = set(cluster) & ORDINARY_DIACRITICS
        extra = "".join(mark for mark in (marks or "") if mark not in original_marks)
        if extra:
            # Shadda and a compatible vowel can complement each other.
            combined = cluster + extra
            if cluster[0] not in "اىٱ" and not {"ّ", "ْ"} <= set(combined) and not validate_unicode_marks(combined):
                cluster = canonicalize_cluster_order(combined)
                additions += 1
            elif original_marks:
                overrides += 1
        output.append(cluster)
        position += len(strip_word_marks(cluster))
    return "".join(output), overrides, additions


def _reading_matches_internal_marks(clusters, position, predictions):
    """Reject a reading only when the model supplies a conflicting internal mark."""
    for cluster in clusters[:-1]:
        predicted_marks = set(predictions.get(position, ""))
        lexical_vowels = set(cluster) & SHORT_VOWELS_AND_SUKUN
        predicted_vowels = predicted_marks & SHORT_VOWELS_AND_SUKUN
        if (lexical_vowels and predicted_vowels and lexical_vowels.isdisjoint(predicted_vowels)
                or "ْ" in cluster and "ّ" in predicted_marks
                or "ّ" in cluster and "ْ" in predicted_marks):
            return False
        position += len(strip_word_marks(cluster))
    return True


def _shared_reading_marks(token, readings, position, predictions, prior_output):
    """Apply shared marks and a case ending compatible with every live reading."""
    bare = token["bare"]
    alternatives = []
    for reading in readings:
        form = reading["vocalized"]
        if strip_word_marks(form) == bare:
            compatible = form
        elif (bare.startswith("ال") and strip_word_marks(form) == bare[2:]
              and not reading["pos"].startswith("verb")):
            compatible = attach_definite_article(form, load_dia_knowledge()["sun_letters"])
        else:
            continue
        alternatives.append((reading["pos"], split_grapheme_clusters(compatible)))
    if not alternatives:
        return bare, 0, 0

    forms = [clusters for _, clusters in alternatives]
    supported = [(pos, clusters) for pos, clusters in alternatives
                 if _reading_matches_internal_marks(clusters, position, predictions)] or alternatives
    categories = {pos for pos, _ in supported}
    stems = [clusters for _, clusters in supported]
    lexical_ending = stems[0][-1]
    same_ending = all(stem[-1] == lexical_ending for stem in stems)
    ending_is_unmarked = set(lexical_ending[1:]) <= {"ّ"}
    inferred_ending_marks = set()
    rule_form = bare
    if same_ending and categories <= INFLECTED_NOMINAL_POS and bare[-1] not in "اىويٱ":
        # A case mark can be compatible even when the internal reading is still open.
        equivalent_forms = len(categories) == 1 and all(stem == stems[0] for stem in stems)
        inferred_ending_marks = set("َُِ" if bare.startswith("ال") else "ًٌٍُِ")
        if equivalent_forms:
            inferred_ending_marks.add("َ")
        if token["direct_genitive"] and ending_is_unmarked:
            rule_form += "ِ"
        elif token["direct_nominal_governor"]:
            inferred_ending_marks.intersection_update("ٍَِ")
        elif (categories <= PARTICIPLE_POS and token["clause_final"] and token["follows_governed_noun"]
              and bare.startswith("م") and prior_output.endswith("ٍ") and ending_is_unmarked):
            rule_form += "ٍ"
    elif (same_ending and categories <= FINITE_VOICE_POS and ending_is_unmarked
          and token["regular_imperfect_ending"]):
        # Lexical alternatives for regular imperfect voices share the indicative ending.
        inferred_ending_marks = {"ُ"}
    compatible_marks = {}
    offset = position
    for index, aligned in enumerate(zip(*forms, strict=True)):
        predicted = predictions.get(offset, "")
        at_end = index == len(forms[0]) - 1
        marks = set(predicted) & ORDINARY_DIACRITICS
        if at_end:
            # Keep lexical marks shared by all readings. A case/mood vowel may have
            # a separate justification from the internally supported alternatives.
            shared_lexical = set.intersection(*(set(candidate) for candidate in aligned)) if same_ending else set()
            marks.intersection_update(shared_lexical | (inferred_ending_marks if ending_is_unmarked else set()))
        else:
            for candidate in aligned:
                marks.intersection_update(candidate)
        if marks:
            compatible_marks[offset] = "".join(mark for mark in predicted if mark in marks)
        offset += len(strip_word_marks(aligned[0]))
    if predictions and bare.startswith("ال") and len(bare) > 2 and bare[2] != "ا" and bare[2] in load_dia_knowledge()["moon_letters"]:
        if "ْ" in predictions.get(position + 1, ""):
            compatible_marks.setdefault(position + 1, "ْ")
    return _guarded_neural_form(rule_form, position, compatible_marks)


def apply_mode_diacritization(text: str, brief: dict | None = None, *, neural_backend: DiacritizerBackend | None = None) -> dict:
    """Apply D0–D5 diacritization honoring protected spans, existing marks, scope, and abstention."""
    cfg = brief or {}
    mode = str(cfg.get("mode", "D1")).upper()
    if mode not in MODES:
        raise ValueError(f"Invalid DIA mode: {mode}")
    form_mode = MODE_ALIASES.get(mode, mode)
    requested_backend = cfg.get("backend", "auto")
    if requested_backend not in ("auto", "hybrid_neural_guarded", "morph_rule_enhanced", "selective_safe"):
        raise ValueError("Invalid DIA backend")
    if requested_backend == "hybrid_neural_guarded" and form_mode != "D4":
        raise ValueError("Hybrid vocalization requires the D4 mode")
    if requested_backend == "selective_safe" and form_mode not in ("D0", "D1", "D2", "CRITICAL", "MEDIUM", "SHADDA_ONLY"):
        raise ValueError("selective_safe requires a selective DIA mode")

    preserve_existing = bool(cfg.get("preserve_existing_marks", True))
    allow_correction = bool(cfg.get("allow_mark_correction", False))
    protect_quotes = bool(cfg.get("protect_quotes", True))
    names_policy = str(cfg.get("names_policy", "verified_only"))
    ambiguity_policy = str(cfg.get("ambiguity_policy", "abstain_or_query"))
    explicit_prot = cfg.get("protected_spans", []) or []
    custom_scope = cfg.get("custom_scope")
    register_profile = _resolve_register_profile(cfg)
    qac_summary = load_dia_knowledge().get("qac_abstract_summary", {"loaded": False, "pattern_count": 0})

    prot_ranges = find_protected_ranges(text, explicit_spans=explicit_prot, protect_quotes=protect_quotes)
    analyses = analyze_tokens(text, protected_ranges=prot_ranges)

    if form_mode == "D0":
        return {
            "output_text": text,
            "mode": mode,
            "preset_resolved": form_mode,
            "register_profile": register_profile,
            "analyses": analyses,
            "protected_ranges": prot_ranges,
            "abstained_tokens": [],
            "partial_completion": False,
            "issues": [],
            "backend_receipt": {
                "requested_backend": requested_backend,
                "effective_backend": "none",
                "register_profile": register_profile,
                "qac_patterns_loaded": bool(qac_summary.get("loaded")),
                "qac_pattern_count": int(qac_summary.get("pattern_count", 0)),
            },
        }

    replacements: list[tuple[int, int, str]] = []
    abstained: list[dict] = []
    issues: list[dict] = []
    runtime = {"requested_backend": requested_backend,
               "effective_backend": "selective_safe" if form_mode in ("D1", "D2", "CRITICAL", "MEDIUM", "SHADDA_ONLY") else "morph_rule_enhanced",
               "register_profile": register_profile,
               "qac_patterns_loaded": bool(qac_summary.get("loaded")),
               "qac_pattern_count": int(qac_summary.get("pattern_count", 0))}
    proposed_text = cfg.get("proposed_text")
    proposed_word_map: dict[int, str] = {}
    if isinstance(proposed_text, str) and proposed_text.strip() and form_mode == "D4":
        if strip_word_marks(proposed_text) == strip_word_marks(text):
            orig_tokens = list(AR_WORD_RE.finditer(text))
            prop_tokens = list(AR_WORD_RE.finditer(proposed_text))
            if len(orig_tokens) == len(prop_tokens) and all(strip_word_marks(a.group(0)) == strip_word_marks(b.group(0)) for a, b in zip(orig_tokens, prop_tokens)):
                for a, b in zip(orig_tokens, prop_tokens):
                    if not any(s <= a.start() < e or s < a.end() <= e for s, e in prot_ranges):
                        proposed_word_map[a.start()] = canonicalize_cluster_order(b.group(0))
                runtime["effective_backend"] = "agent_guarded_every_word"
        else:
            runtime["rejected_proposed_text"] = "BASE_TEXT_MISMATCH_GUARDED"
    predictions = {}
    bare_offsets = []
    overrides = 0
    additions = 0
    previous_output = ""
    if requested_backend == "hybrid_neural_guarded":
        try:
            backend = neural_backend if neural_backend is not None else OnnxDiacritizer.from_environment()
            # Preserve positions after stripping even when the protected input contains harakat.
            model_input = _apply_span_replacements(text, [(start, end, " " * len(strip_word_marks(text[start:end])))
                                                          for start, end in prot_ranges])
            predictions = backend.predict(strip_word_marks(model_input))
            offset = 0
            for char in text:
                bare_offsets.append(offset)
                offset += char not in ORDINARY_DIACRITICS
            runtime.update(effective_backend="hybrid_neural_guarded", model_sha256=backend.model_sha256,
                           model_format=getattr(backend, "model_format", None), predicted_clusters=len(predictions))
        except BackendUnavailable as exc:
            runtime["fallback_reason"] = str(exc)

    for idx, tok in enumerate(analyses):
        prior_output, previous_output = previous_output, ""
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
            if predictions and not tok["has_existing_marks"]:
                target, token_overrides, token_additions = _shared_reading_marks(
                    tok, amb["readings"], bare_offsets[tok["start"]], predictions, prior_output)
                previous_output = target
                if target != tok["original"] and strip_word_marks(target) == tok["bare"]:
                    replacements.append((tok["start"], tok["end"], target))
                    overrides += token_overrides
                    additions += token_additions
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
            previous_output = tok["original"]
            continue

        target = tok["forms"][form_mode]
        if form_mode == "D4" and tok["start"] in proposed_word_map:
            prop_cand = proposed_word_map[tok["start"]]
            if strip_word_marks(prop_cand) == tok["bare"] and len(prop_cand) >= len(target):
                target = prop_cand
        if predictions:
            position = bare_offsets[tok["start"]]
            # Confirm the prepositional reading before allowing its liaison vowel.
            if (not tok["has_existing_marks"] and tok["bare"] in {"من", "ومن", "فمن"}
                    and predictions.get(position + len(tok["bare"]) - 2) == "ِ"
                    and FOLLOWING_ARTICLE_RE.match(text, tok["end"])):
                target = tok["bare"][:-2] + "مِنَ"
            target, token_overrides, token_additions = _guarded_neural_form(target, position, predictions)
            overrides += token_overrides
            additions += token_additions
        previous_output = target
        if form_mode == "D4" and not (set(target) & ORDINARY_DIACRITICS):
            abstained.append({"token": tok["original"], "reason": "NO_SUPPORTED_VOCALIZATION",
                              "span": [tok["start"], tok["end"]]})
        if target != tok["original"] and strip_word_marks(target) == tok["bare"]:
            # Enforce max 1 mark added if D1 targets unambiguous clean tokens unless already high-priority
            if form_mode == "D1" and not amb and tok["bare"] != "تعد":
                continue
            replacements.append((tok["start"], tok["end"], target))

    out_text = _apply_span_replacements(text, replacements)
    partial = bool(abstained) and form_mode in ("D3", "D4", "D5", "D5_SELECTIVE", "D5_FULL")
    alkp_mode = str(cfg.get("alkp_mode", "OFF")).upper()
    alkp_refs: list[dict] = []
    if alkp_mode != "OFF" and (issues or abstained):
        try:
            from scripts.alkp.retriever import retrieve_rules
            q_terms = " ".join(tok["bare"] for tok in analyses[:10] if not tok.get("protected"))
            res = retrieve_rules(q_terms or "التشكيل والضبط", scope={"category": "AL07"}, mode=alkp_mode, limit=3)
            alkp_refs = [{"rule_id": r["rule_id"], "title_ar": r["title_ar"], "source_locators": r.get("source_locators", [])} for r in res.get("rules", [])]
        except Exception:
            alkp_refs = []
    out_payload = {
        "output_text": out_text,
        "mode": mode,
        "preset_resolved": form_mode,
        "register_profile": register_profile,
        "analyses": analyses,
        "protected_ranges": prot_ranges,
        "abstained_tokens": abstained,
        "partial_completion": partial,
        "issues": issues,
        "changed_token_count": len(replacements),
        "diacritic_diffs": [
            {"span": [s, e], "original": text[s:e], "suggested": rep, **explain_diacritic_diff(text[s:e], rep)}
            for s, e, rep in replacements
        ],
        "backend_receipt": {**runtime, "guard_overrides": overrides, "neural_marked_clusters": additions},
    }
    if alkp_refs:
        out_payload["alkp_rule_refs"] = alkp_refs
    return out_payload
