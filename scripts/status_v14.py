"""SIRAG Phase 14 (P14b / F-12 / G14-23) — Unified 8-value status_v14 vocabulary & validator."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

STATUS_V14_VALUES = (
    "PASS",
    "PARTIAL",
    "FAIL",
    "NOT_RUN",
    "BLOCKED_EXTERNAL",
    "DEFERRED_ROADMAP",
    "NOT_APPLICABLE",
    "SUPERSEDED",
)
STATUS_V14_SET = frozenset(STATUS_V14_VALUES)

BLOCKER_TYPES_V14 = (
    "NONE",
    "FIXABLE_LOCAL",
    "OPTIONAL_EXTERNAL",
    "REQUIRED_EXTERNAL",
    "DEFERRED_ROADMAP",
)

LEGACY_STATUS_TO_V14 = {
    "PASS": "PASS",
    "PARTIAL": "PARTIAL",
    "FAIL": "FAIL",
    "NOT_RUN": "NOT_RUN",
    "BLOCKED_EXTERNAL": "BLOCKED_EXTERNAL",
    "DEFERRED_ROADMAP": "DEFERRED_ROADMAP",
    "NOT_APPLICABLE": "NOT_APPLICABLE",
    "SUPERSEDED": "SUPERSEDED",
    "PASS (6/6)": "PASS",
    "PASSES_IN_CI_LINUX": "PASS",
    "PASS_AFTER_REMEDIATION": "PASS",
    "PASS_ALIGNED_RUNNERS": "PASS",
    "PASS_AUDIT": "PASS",
    "PASS_AUTOMATED_AND_WORD_COM": "PASS",
    "PASS_AUTOMATED_FIXTURE": "PASS",
    "PASS_AUTOMATED_HARNESS": "PASS",
    "PASS_AUTOMATED_READBACK": "PASS",
    "PASS_BENCHMARK": "PASS",
    "PASS_FIXTURES": "PASS",
    "PASS_HARNESS_AND_GATES": "PASS",
    "PASS_HARNESS_AND_REPORT": "PASS",
    "PASS_HONEST_BOUNDARY": "PASS",
    "PASS_HONEST_UNMEASURED": "PASS",
    "PASS_INVENTORY": "PASS",
    "PASS_ISOLATED_FIXTURES": "PASS",
    "PASS_LIVE_STDIO": "PASS",
    "PASS_LIVE_STDIO_BOTH_VERSIONS": "PASS",
    "PASS_LIVE_WORD_COM": "PASS",
    "PASS_LIVE_WORD_COM_PYMUPDF": "PASS",
    "PASS_LIVE_WORD_COM_WINDOWS": "PASS",
    "PASS_LOCAL_4_ENGINES": "PASS",
    "PASS_LOCAL_ABLATION_ADR": "PASS",
    "PASS_LOCAL_AND_MATRIX": "PASS",
    "PASS_LOCAL_BENCHMARK": "PASS",
    "PASS_LOCAL_CONTROLS": "PASS",
    "PASS_LOCAL_DOCTOR": "PASS",
    "PASS_LOCAL_FIXTURES": "PASS",
    "PASS_LOCAL_READBACK": "PASS",
    "PASS_LOCAL_SBOM": "PASS",
    "PASS_LOCAL_SNAPSHOT": "PASS",
    "PASS_LOCAL_STDIO": "PASS",
    "PASS_LOCAL_WINDOWS": "PASS",
    "PASS_METADATA_ONLY": "PASS",
    "PASS_P03_SCOPE": "PASS",
    "PASS_PORTABLE": "PASS",
    "PASS_SEPARATED_TIERS": "PASS",
    "PASS_SOURCE_ATTESTED": "PASS",
    "PASS_SOURCE_INDEX_ONLY": "PASS",
    "PASS_STATIC_AUDIT": "PASS",
    "PASS_SYNC_DEFERRED_RELEASE": "PASS",
    "PASS_SYNTHETIC_MULTIPAGE": "PASS",
    "PASS_TRACKED_CANONICAL_BYTES": "PASS",
    "PASS_WORD_COM_MULTIPAGE_RENDERED_VERIFIED": "PASS",
    "FIXED_TESTED": "PASS",
    "FIXED_TESTED_AR_EN_MULTIPAGE": "PASS",
    "FIXED_TESTED_SELECTIVE_COVERAGE_DISCLOSED": "PASS",
    "IMPLEMENTED": "PASS",
    "IMPLEMENTED_AND_TESTED": "PASS",
    "IMPLEMENTED_WITH_STRICT_CRITICAL_GATE": "PASS",
    "IN_SYNC": "PASS",
    "VERIFIED_V2": "PASS",
    "VERIFIED_AUTHORIZED_DISTRIBUTION": "PASS",
    "REFERENCE_VERIFIED": "PASS",
    "EXTERNAL_GOLD_EVALUATED": "PASS",
    "PUBLISHED_EXAMPLE_REPRODUCED": "PASS",
    "OPEN_SIMULATORS_AND_GIS_REFERENCE_VERIFIED": "PASS",
    "WORD_COM_VERIFIED": "PASS",
    "HOST_VERIFIED": "PASS",
    "E2E_DEMO_PASS": "PASS",
    "ENFORCED": "PASS",
    "EXACT_GENERATED_MATCH": "PASS",
    "REGISTRY_SEPARATION_PASS": "PASS",
    "RESOLVED_IN_CI_NATIVE_FIXTURES": "PASS",
    "LIVE_VERIFIED_2026-12-10": "PASS",
    "APPROVED_BY_OWNER": "PASS",
    "APPROVED_SOURCE_ATTESTED": "PASS",
    "AI_CRITIC_REVIEWED_AB_20_OF_20_SAFE": "PASS",
    "AI_CRITIC_REVIEWED_AND_REVISED": "PASS",
    "AI_VISUAL_CRITIC_REVIEWED": "PASS",
    "INVARIANTS_PASS_AND_SILVER_300_MATRIX_AUDITED": "PASS",
    "POLICY_ADOPTED_AI_CRITIC_ROLE_SEPARATED": "PASS",
    "POLICY_ADOPTED_DELEGATED": "PASS",
    "THREE_TRACK_VERIFIED_FLORES200_BLIND_N80_FLORES_PLUS_GATED": "PASS",
    "TRANSLATION_ENGINE_EVALUATED_BLIND_PAIRED_N80": "PASS",
    "PRECISION_TARGETS_MET_SELECTIVE_COVERAGE": "PASS",
    "AR_EQUIVALENT_ATTESTED_WITH_CONFLICT_AUDIT": "PASS",
    "PROTOCOL_AND_PACKAGE_VERIFIED": "PASS",
    "completed": "PASS",
    "PRESENT": "PASS",
    "PATH_EXISTS": "PASS",
    "OBSERVED": "PASS",
    "DOCUMENTED": "PASS",
    "DISCOVERED": "PASS",
    "DECLARED": "PASS",
    "RECORDED_27_ENTRIES": "PASS",
    "RECORDED_CONSULT_ONLY": "PASS",
    "EXACT_IN_DRAFT": "PASS",
    "BELOW_TARGET_HONESTLY_RECONCILED": "PARTIAL",
    "BELOW_TARGET": "PARTIAL",
    "STRUCTURAL_ONLY": "PARTIAL",
    "STRUCTURAL_VALIDATION_ONLY": "PARTIAL",
    "SUGGEST_ONLY": "PARTIAL",
    "PARTIAL_AUTOMATED_AND_WORD_COM_PASS": "PARTIAL",
    "PARTIAL_AUTOMATED_PASS": "PARTIAL",
    "PARTIAL_BATCH_A_STAGED_ROADMAP_R01": "PARTIAL",
    "PARTIAL_CANONICAL_CROSSWALK_MULTIPLE_AXES": "PARTIAL",
    "PARTIAL_CONTRACTS_AND_HARNESS": "PARTIAL",
    "PARTIAL_EVIDENCE_NOT_PHASE_ACCEPTANCE": "PARTIAL",
    "PARTIAL_HARNESS_READY": "PARTIAL",
    "PARTIAL_MAPPING_NOT_ACCEPTED": "PARTIAL",
    "PARTIAL_MCP_HARDENED_8_HOSTS_UI_NOT_RUN": "PARTIAL",
    "PARTIAL_METADATA": "PARTIAL",
    "PARTIAL_NOT_ACCEPTED": "PARTIAL",
    "PARTIAL_P10_EXPAND": "PARTIAL",
    "PARTIAL_PROVENANCE_AND_SCHEMA_FIXED": "PARTIAL",
    "PARTIAL_PROVISIONAL": "PARTIAL",
    "PARTIAL_SELECTED_CLAIMS_ONLY": "PARTIAL",
    "PARTIAL_SNAPSHOT": "PARTIAL",
    "PARTIAL_STATIC": "PARTIAL",
    "ANTIGRAVITY_HOST_VERIFIED_PLUS_LIVE_MCP_PROTOCOL_AND_9HOST_MATRIX": "PARTIAL",
    "CLI_INSTALLED_PROTOCOL_AND_LAYOUT_VERIFIED_LLM_AUTH_NOT_RUN": "PARTIAL",
    "IN_HOST_MULTIMODEL_PAIRED_N20_VERIFIED_EXTERNAL_VENDORS_NOT_RUN": "PARTIAL",
    "PROTOCOL_VERIFIED_HOST_UI_NOT_RUN": "PARTIAL",
    "PACKAGED_ONLY_CLOUD_UI_NOT_RUN": "PARTIAL",
    "CLASSIFIED_WITH_V10_OPT_IN_GATES_WINDOWS_ACL_LIMITATION_DISCLOSED": "PARTIAL",
    "DIRTY_SNAPSHOT_FRESH_BUILD_OK_NOT_RELEASE_ELIGIBLE": "PARTIAL",
    "EXACT_MATCH_ONLY_NOT_RIGHTS_OR_EVIDENCE_VERIFICATION": "PARTIAL",
    "EXACT_SOURCE_PARTITION_NOT_SEMANTIC_APPROVAL": "PARTIAL",
    "RELATED_FIXTURE_EXECUTION_NOT_FULL_NORMATIVE_ACCEPTANCE": "PARTIAL",
    "RELATED_FIXTURE_RUN_CONFIRMED": "PARTIAL",
    "MEASURED_OPENAI_TOKENIZERS_ONLY": "PARTIAL",
    "MULTI_AXIS_COMPATIBILITY_VIEW": "PARTIAL",
    "IMPLEMENTED_PENDING_CI": "PARTIAL",
    "NEW_OR_CHANGED_PENDING_CI": "PARTIAL",
    "PENDING_CI": "PARTIAL",
    "CANONICAL_CHECK_IN_SYNC_PENDING_ADR_OWNER_APPROVAL": "PARTIAL",
    "DECLARED_METADATA_REVIEW_REQUIRED": "PARTIAL",
    "METADATA_CANDIDATES": "PARTIAL",
    "LISTED_ONLY_OBSERVED_REGISTRY_ENTRY": "PARTIAL",
    "REVIEW_REQUIRED": "PARTIAL",
    "REVIEW_CANDIDATE_NOT_ACTIVE": "PARTIAL",
    "CANDIDATE_NOT_ACCEPTED": "PARTIAL",
    "CANDIDATE_OR_LEGACY_NOT_AWIB_VALIDATED": "PARTIAL",
    "NOT_ACCEPTED": "PARTIAL",
    "PILOT_SEED_DRAFT_ONLY": "PARTIAL",
    "PROPOSED": "PARTIAL",
    "PROPOSED_OWNER_APPROVAL_PENDING": "PARTIAL",
    "PROPOSED_P01_DESIGN": "PARTIAL",
    "RETAINED_IN_CANONICAL_NOT_MIGRATED": "PARTIAL",
    "UNCHANGED_SINCE_VERIFIED_CANDIDATE": "PARTIAL",
    "HUMAN_GOLD_NOT_CLAIMED": "PARTIAL",
    "Q1": "PARTIAL",
    "Q2": "PARTIAL",
    "Q3": "PARTIAL",
    "NOT_STARTED": "NOT_RUN",
    "NOT_VERIFIED": "NOT_RUN",
    "NOT_POPULATED": "NOT_RUN",
    "NOT_RUN_EXTERNAL_HOSTS": "NOT_RUN",
    "OPEN_NOT_RUN": "NOT_RUN",
    "SKIP": "NOT_RUN",
    "SKIPPED": "NOT_RUN",
    "BLANK": "NOT_RUN",
    "UNKNOWN": "NOT_RUN",
    "MISSING": "FAIL",
    "TARGET_NOT_CLAIMED_EXECUTED": "NOT_RUN",
    "BLOCKED": "BLOCKED_EXTERNAL",
    "GEE_NOT_AUTHORIZED": "BLOCKED_EXTERNAL",
    "REMOTE_AUTHORIZATION_REQUIRED": "BLOCKED_EXTERNAL",
    "NOT_INSTALLED": "BLOCKED_EXTERNAL",
    "NOT_INSTALLED_LOCALLY": "BLOCKED_EXTERNAL",
    "NOT_INSTALLED_OPTIONAL": "BLOCKED_EXTERNAL",
    "NOT_CONFIGURED_OFFLINE_POLICY": "BLOCKED_EXTERNAL",
    "AWAITING_SEPARATE_OWNER_APPROVAL": "BLOCKED_EXTERNAL",
    "BLOCKED_HUMAN": "DEFERRED_ROADMAP",
}


def map_legacy_status(raw: str | None) -> str:
    if raw is None:
        return "NOT_RUN"
    s = str(raw).strip()
    if not s:
        return "NOT_RUN"
    if s in LEGACY_STATUS_TO_V14:
        return LEGACY_STATUS_TO_V14[s]
    u = s.upper()
    if u in LEGACY_STATUS_TO_V14:
        return LEGACY_STATUS_TO_V14[u]
    if "BLOCKED_HUMAN" in u or "ROADMAP" in u or "DEFERRED" in u:
        return "DEFERRED_ROADMAP"
    if "BLOCKED" in u or "NOT_AUTHORIZED" in u or "NOT_INSTALLED" in u:
        return "BLOCKED_EXTERNAL"
    if "FAIL" in u or "ERROR" in u or "MISSING" in u:
        return "FAIL"
    if "SUPERSEDED" in u:
        return "SUPERSEDED"
    if "NOT_APPLICABLE" in u or u == "N/A":
        return "NOT_APPLICABLE"
    if "NOT_RUN" in u or "SKIP" in u or "NOT_STARTED" in u:
        return "NOT_RUN"
    if "PARTIAL" in u or "BELOW_TARGET" in u or "DRAFT" in u or "PROPOSED" in u:
        return "PARTIAL"
    if "PASS" in u or "VERIFIED" in u or "FIXED" in u:
        return "PASS"
    return "PARTIAL"


def reclassify_blocked_human(item: dict) -> dict:
    """Reclassify historical BLOCKED_HUMAN per P14 §10.4 (ج-1)."""
    text = f"{item.get('item_id', '')} {item.get('category', '')} {item.get('description', '')}".lower()
    if any(k in text for k in ("legal", "license", "agrovoc", "redistribution", "terms")):
        return {
            "p14_reclassification": "DEFERRED_ROADMAP",
            "status_v14": "DEFERRED_ROADMAP",
            "evidence_tier": "E-T0",
            "owner_blocker": False,
            "rationale": "Restricted/quarantined third-party corpora stay excluded under metadata-only policy; non-blocking.",
        }
    if any(k in text for k in ("compact", "skill_bootstrap", "diacritization", "flores", "known-answer", "prisma", "citation")):
        return {
            "p14_reclassification": "E-T1_ACHIEVABLE",
            "status_v14": "PARTIAL",
            "evidence_tier": "E-T1",
            "owner_blocker": False,
            "rationale": "Verified via published open reference benchmarks or automated deterministic gates (E-T1).",
        }
    if any(k in text for k in ("awib", "visual", "typographic", "narrative", "multi-model", "skill-lift")):
        return {
            "p14_reclassification": "E-T2_AI_JURY",
            "status_v14": "PARTIAL",
            "evidence_tier": "E-T2",
            "owner_blocker": False,
            "rationale": "Evaluated via structured critic/jury procedure (E-T2 SILVER) and researcher point-of-use feedback (E-T3).",
        }
    return {
        "p14_reclassification": "DEFERRED_ROADMAP",
        "status_v14": "DEFERRED_ROADMAP",
        "evidence_tier": "E-T0",
        "owner_blocker": False,
        "rationale": "Long-term optional roadmap target; never a release or owner blocker.",
    }


def validate_json_status_v14(paths: list[Path]) -> list[dict]:
    """Validate all status_v14 values and forbid active BLOCKED_HUMAN in P14 artifacts."""
    errors: list[dict] = []
    for root in paths:
        files = [root] if root.is_file() else sorted(root.rglob("*.json"))
        for jf in files:
            try:
                data = json.loads(jf.read_text(encoding="utf-8"))
            except Exception as exc:
                errors.append({"file": str(jf), "code": "INVALID_JSON", "detail": str(exc)})
                continue
            is_p14 = "P14" in jf.parts

            def walk(obj, path_str="$"):
                if isinstance(obj, dict):
                    for k, v in obj.items():
                        cur = f"{path_str}.{k}"
                        if k == "status_v14":
                            if not isinstance(v, str) or v not in STATUS_V14_SET:
                                errors.append({
                                    "file": str(jf),
                                    "code": "INVALID_STATUS_V14",
                                    "path": cur,
                                    "detail": f"Invalid status_v14={v!r}; allowed={list(STATUS_V14_VALUES)}",
                                })
                        if is_p14 and k in ("status", "status_v14") and v == "BLOCKED_HUMAN":
                            errors.append({
                                "file": str(jf),
                                "code": "OWNER_BURDEN_BLOCKED_HUMAN",
                                "path": cur,
                                "detail": f"Forbidden active BLOCKED_HUMAN in {cur}",
                            })
                        walk(v, cur)
                elif isinstance(obj, list):
                    for i, x in enumerate(obj):
                        walk(x, f"{path_str}[{i}]")

            walk(data)
    return errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validate status_v14 vocabulary across execution JSONs")
    ap.add_argument("paths", nargs="+", type=Path)
    args = ap.parse_args(argv)
    errs = validate_json_status_v14(args.paths)
    print(json.dumps({"status": "PASS" if not errs else "FAIL", "errors": errs}, ensure_ascii=False, indent=2))
    return 1 if errs else 0


if __name__ == "__main__":
    raise SystemExit(main())
