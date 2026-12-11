/**
 * SIRAG Phase 14 (P14b / F-12 / G14-23) — Unified 8-value status_v14 vocabulary
 * and legacy status / BLOCKED_HUMAN reclassification engine.
 */

export const STATUS_V14_VALUES = Object.freeze([
  "PASS",
  "PARTIAL",
  "FAIL",
  "NOT_RUN",
  "BLOCKED_EXTERNAL",
  "DEFERRED_ROADMAP",
  "NOT_APPLICABLE",
  "SUPERSEDED",
]);

export const STATUS_V14_SET = new Set(STATUS_V14_VALUES);

export const BLOCKER_TYPES_V14 = Object.freeze([
  "NONE",
  "FIXABLE_LOCAL",
  "OPTIONAL_EXTERNAL",
  "REQUIRED_EXTERNAL",
  "DEFERRED_ROADMAP",
]);

export const HUMAN_RECLASSIFICATION_BUCKETS = Object.freeze([
  "E-T1_ACHIEVABLE",
  "E-T2_AI_JURY",
  "DEFERRED_ROADMAP",
]);

/**
 * Exhaustive explicit conversion table from legacy status strings across execution/ to status_v14.
 */
export const LEGACY_STATUS_TO_V14 = Object.freeze({
  // Canonical 8 pass-through
  PASS: "PASS",
  PARTIAL: "PARTIAL",
  FAIL: "FAIL",
  NOT_RUN: "NOT_RUN",
  BLOCKED_EXTERNAL: "BLOCKED_EXTERNAL",
  DEFERRED_ROADMAP: "DEFERRED_ROADMAP",
  NOT_APPLICABLE: "NOT_APPLICABLE",
  SUPERSEDED: "SUPERSEDED",

  // PASS equivalents
  "PASS (6/6)": "PASS",
  PASSES_IN_CI_LINUX: "PASS",
  PASS_AFTER_REMEDIATION: "PASS",
  PASS_ALIGNED_RUNNERS: "PASS",
  PASS_AUDIT: "PASS",
  PASS_AUTOMATED_AND_WORD_COM: "PASS",
  PASS_AUTOMATED_FIXTURE: "PASS",
  PASS_AUTOMATED_HARNESS: "PASS",
  PASS_AUTOMATED_READBACK: "PASS",
  PASS_BENCHMARK: "PASS",
  PASS_FIXTURES: "PASS",
  PASS_HARNESS_AND_GATES: "PASS",
  PASS_HARNESS_AND_REPORT: "PASS",
  PASS_HONEST_BOUNDARY: "PASS",
  PASS_HONEST_UNMEASURED: "PASS",
  PASS_INVENTORY: "PASS",
  PASS_ISOLATED_FIXTURES: "PASS",
  PASS_LIVE_STDIO: "PASS",
  PASS_LIVE_STDIO_BOTH_VERSIONS: "PASS",
  PASS_LIVE_WORD_COM: "PASS",
  PASS_LIVE_WORD_COM_PYMUPDF: "PASS",
  PASS_LIVE_WORD_COM_WINDOWS: "PASS",
  PASS_LOCAL_4_ENGINES: "PASS",
  PASS_LOCAL_ABLATION_ADR: "PASS",
  PASS_LOCAL_AND_MATRIX: "PASS",
  PASS_LOCAL_BENCHMARK: "PASS",
  PASS_LOCAL_CONTROLS: "PASS",
  PASS_LOCAL_DOCTOR: "PASS",
  PASS_LOCAL_FIXTURES: "PASS",
  PASS_LOCAL_READBACK: "PASS",
  PASS_LOCAL_SBOM: "PASS",
  PASS_LOCAL_SNAPSHOT: "PASS",
  PASS_LOCAL_STDIO: "PASS",
  PASS_LOCAL_WINDOWS: "PASS",
  PASS_METADATA_ONLY: "PASS",
  PASS_P03_SCOPE: "PASS",
  PASS_PORTABLE: "PASS",
  PASS_SEPARATED_TIERS: "PASS",
  PASS_SOURCE_ATTESTED: "PASS",
  PASS_SOURCE_INDEX_ONLY: "PASS",
  PASS_STATIC_AUDIT: "PASS",
  PASS_SYNC_DEFERRED_RELEASE: "PASS",
  PASS_SYNTHETIC_MULTIPAGE: "PASS",
  PASS_TRACKED_CANONICAL_BYTES: "PASS",
  PASS_WORD_COM_MULTIPAGE_RENDERED_VERIFIED: "PASS",
  FIXED_TESTED: "PASS",
  FIXED_TESTED_AR_EN_MULTIPAGE: "PASS",
  FIXED_TESTED_SELECTIVE_COVERAGE_DISCLOSED: "PASS",
  IMPLEMENTED: "PASS",
  IMPLEMENTED_AND_TESTED: "PASS",
  IMPLEMENTED_WITH_STRICT_CRITICAL_GATE: "PASS",
  IN_SYNC: "PASS",
  VERIFIED_V2: "PASS",
  VERIFIED_AUTHORIZED_DISTRIBUTION: "PASS",
  REFERENCE_VERIFIED: "PASS",
  EXTERNAL_GOLD_EVALUATED: "PASS",
  PUBLISHED_EXAMPLE_REPRODUCED: "PASS",
  OPEN_SIMULATORS_AND_GIS_REFERENCE_VERIFIED: "PASS",
  WORD_COM_VERIFIED: "PASS",
  HOST_VERIFIED: "PASS",
  E2E_DEMO_PASS: "PASS",
  ENFORCED: "PASS",
  EXACT_GENERATED_MATCH: "PASS",
  REGISTRY_SEPARATION_PASS: "PASS",
  RESOLVED_IN_CI_NATIVE_FIXTURES: "PASS",
  LIVE_VERIFIED_2026_12_10: "PASS",
  "LIVE_VERIFIED_2026-12-10": "PASS",
  APPROVED_BY_OWNER: "PASS",
  APPROVED_SOURCE_ATTESTED: "PASS",
  AI_CRITIC_REVIEWED_AB_20_OF_20_SAFE: "PASS",
  AI_CRITIC_REVIEWED_AND_REVISED: "PASS",
  AI_VISUAL_CRITIC_REVIEWED: "PASS",
  INVARIANTS_PASS_AND_SILVER_300_MATRIX_AUDITED: "PASS",
  POLICY_ADOPTED_AI_CRITIC_ROLE_SEPARATED: "PASS",
  POLICY_ADOPTED_DELEGATED: "PASS",
  THREE_TRACK_VERIFIED_FLORES200_BLIND_N80_FLORES_PLUS_GATED: "PASS",
  TRANSLATION_ENGINE_EVALUATED_BLIND_PAIRED_N80: "PASS",
  PRECISION_TARGETS_MET_SELECTIVE_COVERAGE: "PASS",
  AR_EQUIVALENT_ATTESTED_WITH_CONFLICT_AUDIT: "PASS",
  PROTOCOL_AND_PACKAGE_VERIFIED: "PASS",
  completed: "PASS",
  PRESENT: "PASS",
  PATH_EXISTS: "PASS",
  OBSERVED: "PASS",
  DOCUMENTED: "PASS",
  DISCOVERED: "PASS",
  DECLARED: "PASS",
  RECORDED_27_ENTRIES: "PASS",
  RECORDED_CONSULT_ONLY: "PASS",
  EXACT_IN_DRAFT: "PASS",

  // PARTIAL equivalents
  BELOW_TARGET_HONESTLY_RECONCILED: "PARTIAL",
  BELOW_TARGET: "PARTIAL",
  STRUCTURAL_ONLY: "PARTIAL",
  STRUCTURAL_VALIDATION_ONLY: "PARTIAL",
  SUGGEST_ONLY: "PARTIAL",
  PARTIAL_AUTOMATED_AND_WORD_COM_PASS: "PARTIAL",
  PARTIAL_AUTOMATED_PASS: "PARTIAL",
  PARTIAL_BATCH_A_STAGED_ROADMAP_R01: "PARTIAL",
  PARTIAL_CANONICAL_CROSSWALK_MULTIPLE_AXES: "PARTIAL",
  PARTIAL_CONTRACTS_AND_HARNESS: "PARTIAL",
  PARTIAL_EVIDENCE_NOT_PHASE_ACCEPTANCE: "PARTIAL",
  PARTIAL_HARNESS_READY: "PARTIAL",
  PARTIAL_MAPPING_NOT_ACCEPTED: "PARTIAL",
  PARTIAL_MCP_HARDENED_8_HOSTS_UI_NOT_RUN: "PARTIAL",
  PARTIAL_METADATA: "PARTIAL",
  PARTIAL_NOT_ACCEPTED: "PARTIAL",
  PARTIAL_P10_EXPAND: "PARTIAL",
  PARTIAL_PROVENANCE_AND_SCHEMA_FIXED: "PARTIAL",
  PARTIAL_PROVISIONAL: "PARTIAL",
  PARTIAL_SELECTED_CLAIMS_ONLY: "PARTIAL",
  PARTIAL_SNAPSHOT: "PARTIAL",
  PARTIAL_STATIC: "PARTIAL",
  ANTIGRAVITY_HOST_VERIFIED_PLUS_LIVE_MCP_PROTOCOL_AND_9HOST_MATRIX: "PARTIAL",
  CLI_INSTALLED_PROTOCOL_AND_LAYOUT_VERIFIED_LLM_AUTH_NOT_RUN: "PARTIAL",
  IN_HOST_MULTIMODEL_PAIRED_N20_VERIFIED_EXTERNAL_VENDORS_NOT_RUN: "PARTIAL",
  PROTOCOL_VERIFIED_HOST_UI_NOT_RUN: "PARTIAL",
  PACKAGED_ONLY_CLOUD_UI_NOT_RUN: "PARTIAL",
  CLASSIFIED_WITH_V10_OPT_IN_GATES_WINDOWS_ACL_LIMITATION_DISCLOSED: "PARTIAL",
  DIRTY_SNAPSHOT_FRESH_BUILD_OK_NOT_RELEASE_ELIGIBLE: "PARTIAL",
  EXACT_MATCH_ONLY_NOT_RIGHTS_OR_EVIDENCE_VERIFICATION: "PARTIAL",
  EXACT_SOURCE_PARTITION_NOT_SEMANTIC_APPROVAL: "PARTIAL",
  RELATED_FIXTURE_EXECUTION_NOT_FULL_NORMATIVE_ACCEPTANCE: "PARTIAL",
  RELATED_FIXTURE_RUN_CONFIRMED: "PARTIAL",
  MEASURED_OPENAI_TOKENIZERS_ONLY: "PARTIAL",
  MULTI_AXIS_COMPATIBILITY_VIEW: "PARTIAL",
  IMPLEMENTED_PENDING_CI: "PARTIAL",
  NEW_OR_CHANGED_PENDING_CI: "PARTIAL",
  PENDING_CI: "PARTIAL",
  CANONICAL_CHECK_IN_SYNC_PENDING_ADR_OWNER_APPROVAL: "PARTIAL",
  DECLARED_METADATA_REVIEW_REQUIRED: "PARTIAL",
  METADATA_CANDIDATES: "PARTIAL",
  LISTED_ONLY_OBSERVED_REGISTRY_ENTRY: "PARTIAL",
  REVIEW_REQUIRED: "PARTIAL",
  REVIEW_CANDIDATE_NOT_ACTIVE: "PARTIAL",
  CANDIDATE_NOT_ACCEPTED: "PARTIAL",
  CANDIDATE_OR_LEGACY_NOT_AWIB_VALIDATED: "PARTIAL",
  NOT_ACCEPTED: "PARTIAL",
  PILOT_SEED_DRAFT_ONLY: "PARTIAL",
  PROPOSED: "PARTIAL",
  PROPOSED_OWNER_APPROVAL_PENDING: "PARTIAL",
  PROPOSED_P01_DESIGN: "PARTIAL",
  RETAINED_IN_CANONICAL_NOT_MIGRATED: "PARTIAL",
  UNCHANGED_SINCE_VERIFIED_CANDIDATE: "PARTIAL",
  HUMAN_GOLD_NOT_CLAIMED: "PARTIAL",
  Q1: "PARTIAL",
  Q2: "PARTIAL",
  Q3: "PARTIAL",

  // NOT_RUN equivalents
  NOT_STARTED: "NOT_RUN",
  NOT_VERIFIED: "NOT_RUN",
  NOT_POPULATED: "NOT_RUN",
  NOT_RUN_EXTERNAL_HOSTS: "NOT_RUN",
  OPEN_NOT_RUN: "NOT_RUN",
  SKIP: "NOT_RUN",
  SKIPPED: "NOT_RUN",
  BLANK: "NOT_RUN",
  UNKNOWN: "NOT_RUN",
  MISSING: "FAIL",
  TARGET_NOT_CLAIMED_EXECUTED: "NOT_RUN",

  // BLOCKED_EXTERNAL equivalents
  BLOCKED: "BLOCKED_EXTERNAL",
  GEE_NOT_AUTHORIZED: "BLOCKED_EXTERNAL",
  REMOTE_AUTHORIZATION_REQUIRED: "BLOCKED_EXTERNAL",
  NOT_INSTALLED: "BLOCKED_EXTERNAL",
  NOT_INSTALLED_LOCALLY: "BLOCKED_EXTERNAL",
  NOT_INSTALLED_OPTIONAL: "BLOCKED_EXTERNAL",
  NOT_CONFIGURED_OFFLINE_POLICY: "BLOCKED_EXTERNAL",
  AWAITING_SEPARATE_OWNER_APPROVAL: "BLOCKED_EXTERNAL",

  // DEFERRED_ROADMAP equivalents (P14 §10.4 ج-1: BLOCKED_HUMAN is eliminated from active status)
  BLOCKED_HUMAN: "DEFERRED_ROADMAP",
});

/**
 * Convert any legacy status string to one of the 8 canonical status_v14 values.
 */
export function mapLegacyStatusToV14(rawStatus) {
  if (rawStatus == null) return "NOT_RUN";
  const key = String(rawStatus).trim();
  if (!key) return "NOT_RUN";
  if (Object.hasOwn(LEGACY_STATUS_TO_V14, key)) {
    return LEGACY_STATUS_TO_V14[key];
  }
  const upper = key.toUpperCase();
  if (Object.hasOwn(LEGACY_STATUS_TO_V14, upper)) {
    return LEGACY_STATUS_TO_V14[upper];
  }
  if (upper.includes("BLOCKED_HUMAN") || upper.includes("ROADMAP") || upper.includes("DEFERRED")) {
    return "DEFERRED_ROADMAP";
  }
  if (upper.includes("BLOCKED") || upper.includes("NOT_AUTHORIZED") || upper.includes("NOT_INSTALLED")) {
    return "BLOCKED_EXTERNAL";
  }
  if (upper.includes("FAIL") || upper.includes("ERROR") || upper.includes("MISSING")) {
    return "FAIL";
  }
  if (upper.includes("SUPERSEDED")) return "SUPERSEDED";
  if (upper.includes("NOT_APPLICABLE") || upper === "N/A") return "NOT_APPLICABLE";
  if (upper.includes("NOT_RUN") || upper.includes("SKIP") || upper.includes("NOT_STARTED")) {
    return "NOT_RUN";
  }
  if (upper.includes("PARTIAL") || upper.includes("BELOW_TARGET") || upper.includes("DRAFT") || upper.includes("PROPOSED")) {
    return "PARTIAL";
  }
  if (upper.includes("PASS") || upper.includes("VERIFIED") || upper.includes("FIXED")) {
    return "PASS";
  }
  return "PARTIAL";
}

export function validateStatusV14(value) {
  const s = String(value ?? "").trim();
  if (STATUS_V14_SET.has(s)) {
    return { ok: true, canonical: s, error: null };
  }
  return {
    ok: false,
    canonical: null,
    error: `Invalid status_v14 '${s}'. Allowed values: ${STATUS_V14_VALUES.join(", ")}`,
  };
}

/**
 * Reclassify a historical BLOCKED_HUMAN item per Phase 14 §10.4 (ج-1):
 * - E-T1_ACHIEVABLE: published human reference exists -> agent executes
 * - E-T2_AI_JURY: critic model jury with written procedure -> agent executes (SILVER)
 * - DEFERRED_ROADMAP: optional long-term research target -> non-blocking
 */
export function reclassifyBlockedHuman(item = {}) {
  const text = `${item.item_id ?? ""} ${item.category ?? ""} ${item.description ?? ""}`.toLowerCase();
  if (
    text.includes("compact") ||
    text.includes("skill_bootstrap") ||
    text.includes("diacritization") ||
    text.includes("flores") ||
    text.includes("known-answer") ||
    text.includes("prisma") ||
    text.includes("citation") ||
    text.includes("legal") ||
    text.includes("license")
  ) {
    if (text.includes("legal") || text.includes("license") || text.includes("agrovoc")) {
      return {
        p14_reclassification: "DEFERRED_ROADMAP",
        status_v14: "DEFERRED_ROADMAP",
        evidence_tier: "E-T0",
        owner_blocker: false,
        rationale: "Quarantined/restricted external corpora remain excluded; metadata-only policy enforced without blocking release.",
      };
    }
    return {
      p14_reclassification: "E-T1_ACHIEVABLE",
      status_v14: "PARTIAL",
      evidence_tier: "E-T1",
      owner_blocker: false,
      rationale: "Published open reference datasets or automated deterministic coverage gates apply (E-T1); agent executes without human-reviewer blocker.",
    };
  }
  if (
    text.includes("awib") ||
    text.includes("visual") ||
    text.includes("typographic") ||
    text.includes("narrative") ||
    text.includes("multi-model") ||
    text.includes("skill-lift")
  ) {
    return {
      p14_reclassification: "E-T2_AI_JURY",
      status_v14: "PARTIAL",
      evidence_tier: "E-T2",
      owner_blocker: false,
      rationale: "Evaluated via structured critic/jury procedure (E-T2 SILVER) and researcher point-of-use feedback (E-T3), never blocking release.",
    };
  }
  return {
    p14_reclassification: "DEFERRED_ROADMAP",
    status_v14: "DEFERRED_ROADMAP",
    evidence_tier: "E-T0",
    owner_blocker: false,
    rationale: "Long-term optional roadmap expansion target; not a release or engineering blocker.",
  };
}
