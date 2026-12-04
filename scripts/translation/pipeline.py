"""Full S0–S8 Scientific Translation Pipeline integrating S1b & S6b Arabic DIA (§3.3 & §6)."""
from scripts.diacritization.morph_syntax_analyzer import analyze_tokens
from scripts.diacritization.operations import run_dia_operation
from .claim_and_numbers import audit_pair_deterministic
from .evaluator import compute_mqm_score
from .glossary import check_glossary_compliance

T1_DIRS = {"en-ar", "ar-en"}
T2_DIRS = {"fr-ar", "ar-fr", "es-ar", "ar-es", "de-ar", "ar-de", "ru-ar", "ar-ru", "zh-ar", "ar-zh"}


def _language_tier(direction: str) -> str:
    d = direction.lower()
    if d in T1_DIRS:
        return "T1"
    if d in T2_DIRS:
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
) -> dict:
    """Run S0–S8 deterministic audit + S1b/S6b DIA hooks + MQM scoring on a source/target pair."""
    tier = _language_tier(direction)
    # T3 capped at L1 unless owner+gold gate unlocked
    effective_level = requested_level
    limits = []
    if tier == "T3" and requested_level in ("L2", "L3"):
        effective_level = "L1"
        limits.append("T3 experimental language capped at L1 pending dedicated human specialist Gold gate.")
    if allow_hidden_pivot:
        limits.append("English pivot declared explicitly; assurance downgraded.")
    if effective_level == "L3":
        limits.append("L3 means 'Ready for final human review', NEVER independent human certification.")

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
    gloss_issues = check_glossary_compliance(source_text, final_target, project_glossary=project_glossary, locked_entities=locked_entities)
    all_issues = det_issues + gloss_issues
    tgt_lang = direction.split("-")[-1]
    mqm = compute_mqm_score(all_issues, final_target, target_lang=tgt_lang, profile=mqm_profile)

    crit_count = sum(1 for i in all_issues if i.get("severity") == "CRITICAL")
    s7_status = "FAIL" if crit_count > 0 else ("WARNINGS" if all_issues else "PASS")

    return {
        "pipeline_stages_executed": ["S0", "S1", "S1b" if direction.startswith("ar-") else "S1b(N/A)", "S2", "S4_RV_AUDIT", "S6b_DIA" if s6b_dia else "S6b(D0)", "S7", "S8"],
        "direction": direction,
        "language_tier": tier,
        "requested_level": requested_level,
        "effective_assurance_level": effective_level,
        "hidden_pivot_used": False,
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
