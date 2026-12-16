"""Full S0–S8 Scientific Translation Pipeline integrating S1b & S6b Arabic DIA (§3.3 & §6)."""
from scripts.diacritization.morph_syntax_analyzer import analyze_tokens
from scripts.diacritization.operations import run_dia_operation
from .claim_and_numbers import audit_pair_deterministic
from .evaluator import compute_mqm_score
from .glossary import check_glossary_compliance, glossary_term_key, load_shared_glossary, select_reviewed_geolex_terms
from .multilingual_router import assess_translation_pair, check_script_invariants

T1_DIRS = {"en-ar", "ar-en"}
T2_DIRS = {"fr-ar", "ar-fr", "es-ar", "ar-es", "de-ar", "ar-de", "ru-ar", "ar-ru", "zh-ar", "ar-zh"}
T2_DIRECT_PAIRS = {"fr-es", "es-fr", "fr-de", "de-fr", "es-de", "de-es", "ru-uk", "uk-ru"}


def _language_tier(direction: str) -> str:
    d = direction.lower()
    if d in T1_DIRS:
        return "T1"
    if d in T2_DIRS or d in T2_DIRECT_PAIRS:
        return "T2"
    return "T3"


def audit_translation_pair(
    source_text: str,
    target_text: str,
    direction: str = "en-ar",
    protected_spans: list[str] | None = None,
    project_glossary: list[dict] | None = None,
    locked_entities: list[dict] | None = None,
    requested_level: str = "L2",
    target_diacritization_mode: str = "D0",
    mqm_profile: str = "SIRAG-MQM-derived-1-5-10",
    allow_hidden_pivot: bool = False,
    geolex_concept_ids: list[str] | None = None,
) -> dict:
    """Audit a supplied source/target pair and report only the assurance reached."""
    if requested_level not in {"L0", "L1", "L2", "L3"}:
        raise ValueError("Unknown translation assurance level")
    if not isinstance(source_text, str) or not source_text.strip():
        raise ValueError("Non-empty translation source required")
    direction = direction.strip().lower()
    tier = _language_tier(direction)
    if not isinstance(target_text, str) or not target_text.strip():
        return {
            "status": "TARGET_REQUIRED",
            "next_stage": "HOST_TRANSLATION",
            "direction": direction,
            "language_tier": tier,
            "requested_level": requested_level,
            "effective_assurance_level": None,
            "pipeline_stages_executed": ["S0"],
            "s7_status": "NOT_RUN",
        }

    effective_level = "L0" if requested_level == "L0" else "L1"
    limits = []
    missing_review_stages = []
    if requested_level in {"L2", "L3"}:
        missing_review_stages.extend(["S4_BILINGUAL_REVIEW", "S6_BLIND_PROOFREAD", "DIRECTION_GATE"])
        if requested_level == "L3":
            missing_review_stages.append("S5_DOMAIN_REVIEW")
        limits.append("This adapter provides deterministic draft checks. Higher assurance requires completed review and direction evidence.")
    if tier == "T3" and requested_level in ("L2", "L3"):
        limits.append("T3 experimental language capped at L1 pending dedicated human specialist Gold gate.")
    if allow_hidden_pivot:
        limits.append("English pivot declared explicitly; assurance downgraded.")
        effective_level = "L0"

    # S1b: Internal Arabic source ambiguity analysis when source is Arabic (source remains immutable!)
    s1b_ambiguities = []
    if direction.startswith("ar-"):
        toks = analyze_tokens(source_text)
        for t in toks:
            if t.get("ambiguity"):
                s1b_ambiguities.append({
                    "token": t["original"],
                    "recommended": (t["ambiguity"].get("reading") or {}).get("vocalized"),
                    "confidence": t["ambiguity"].get("confidence"),
                })

    # S6b: Optional Arabic target diacritization post-proofreading + S7 re-verification
    final_target = target_text
    s6b_dia = None
    if direction.endswith("-ar") and target_diacritization_mode != "D0":
        s6b_dia = run_dia_operation(target_text, {
            "operation": "ADD",
            "mode": target_diacritization_mode,
            "protected_spans": protected_spans or [],
            "preserve_existing_marks": True,
            "external_services_allowed": False,
        })
        final_target = s6b_dia["output_text"]

    # S7: Deterministic verification (numbers, units, entities, claims, negations, glossary, BiDi, protected)
    det_issues = audit_pair_deterministic(source_text, final_target, direction=direction, protected_spans=protected_spans)
    alignment = None
    if geolex_concept_ids is not None:
        geolex_terms, unresolved = select_reviewed_geolex_terms(geolex_concept_ids, direction)
        inherited = project_glossary or [row for row in load_shared_glossary().get("entries", []) if row.get("status") == "LOCKED"]
        source_language, target_language = direction.split("-", 1)
        protected_lemmas = {glossary_term_key(row.get("lemma") or "") for row in inherited
                            if row.get("source_language", source_language) == source_language and
                            row.get("target_language", target_language) == target_language}
        left_to_project, alternatives = [], {}
        for row in geolex_terms:
            lemma = glossary_term_key(row["lemma"])
            if lemma in protected_lemmas:
                left_to_project.append(row["term_id"])
            else:
                alternatives.setdefault(lemma, []).append(row)
        additions = []
        for candidates in alternatives.values():
            forms = {glossary_term_key(row["approved_forms"][0]) for row in candidates}
            if len(forms) == 1:
                additions.extend(candidates)
            else:
                unresolved.extend({"concept_id":row["term_id"], "reason":"CONFLICTING_REVIEWED_TRANSLATIONS"}
                                  for row in candidates)
        project_glossary = [*inherited, *additions]
        alignment = {"applied":additions, "unresolved":unresolved,
                     "left_to_project_terms":left_to_project}
    gloss_issues = check_glossary_compliance(source_text, final_target, project_glossary=project_glossary,
                                           locked_entities=locked_entities, direction=direction)
    src_lang, _, tgt_lang = direction.partition("-")
    tgt_lang = tgt_lang or direction
    pair_caps = assess_translation_pair(src_lang, tgt_lang, allow_pivot=allow_hidden_pivot) if "-" in direction else None
    script_check_src = check_script_invariants(src_lang, source_text) if "-" in direction else {"issues": []}
    script_check_tgt = check_script_invariants(tgt_lang, final_target) if "-" in direction else {"issues": []}
    script_issues = [
        {"code": code, "severity": "MAJOR", "message": f"Script invariant failure ({code})"}
        for code in (script_check_src.get("issues", []) + script_check_tgt.get("issues", []))
    ]
    all_issues = det_issues + gloss_issues + script_issues
    mqm = compute_mqm_score(all_issues, final_target, target_lang=tgt_lang, profile=mqm_profile)

    crit_count = sum(1 for i in all_issues if i.get("severity") == "CRITICAL")
    s7_status = "FAIL" if crit_count > 0 else ("WARNINGS" if all_issues else "PASS")

    return {
        "status": "DRAFT_AUDIT_COMPLETE",
        **({"geolex_alignment":alignment} if alignment is not None else {}),
        "pipeline_stages_executed": [
            "S0", *(["S1b"] if direction.startswith("ar-") else []),
            "S2", *(["S6b_DIA"] if s6b_dia else []), "S7",
        ],
        "direction": direction,
        "language_tier": tier,
        "requested_level": requested_level,
        "effective_assurance_level": effective_level,
        "assurance_status": "FAILED_CHECKS" if s7_status == "FAIL" else (
            "REVIEW_REQUIRED" if missing_review_stages else "DRAFT_CHECKED"
        ),
        "missing_review_stages": missing_review_stages,
        "hidden_pivot_used": bool(allow_hidden_pivot),
        "pair_capability": pair_caps,
        "source_immutable": True,
        "source_ambiguity_s1b": s1b_ambiguities,
        "target_text": final_target,
        "s6b_dia": s6b_dia,
        "s7_status": s7_status,
        "issues": all_issues,
        "mqm": mqm,
        "limits": limits,
    }


def run_translation_pipeline(source_text: str, target_text: str, brief: dict | None = None) -> dict:
    """Brief-driven entrypoint aligning with core/contracts/translation-brief.schema.json."""
    cfg = brief or {}
    return audit_translation_pair(
        source_text=source_text,
        target_text=target_text,
        direction=str(cfg.get("direction", "en-ar")),
        protected_spans=cfg.get("protected_spans"),
        project_glossary=cfg.get("glossary"),
        locked_entities=cfg.get("locked_entities"),
        requested_level=str(cfg.get("assurance_level", "L2")),
        target_diacritization_mode=str(cfg.get("target_diacritization_mode", "D0")),
        mqm_profile=str(cfg.get("mqm_profile", "SIRAG-MQM-derived-1-5-10")),
    )
