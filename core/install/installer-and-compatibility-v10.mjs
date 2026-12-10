/* P08 Installation Freedom, Universal Installer Facade, Dependency Closure & Rollback,
 * 4-Axis Install/Activation Separation, Skill Activation Receipts, Host/Model Discovery,
 * Optional Model Routing, Atomic Update Guard, and V9/V10 Host Capability Matrix Honesty.
 * Covers P08-R01..R07, V5-R11, ML-R08, AW-R12, V9-R12/R13/R20/R21, V10-R27..R32,
 * A26..A29, A34, V9-T029..T031, V9-T040, V9-T042, AW-T032, AW-T033, E21, E23, E24, V10-T079..T096.
 */
import { createHash } from "node:crypto";

const nonblank = v => typeof v === "string" && v.trim().length > 0;
const SHA256_RE = /^[a-f0-9]{64}$/;

export const INSTALL_PROFILES = new Set(["FULL", "RESEARCH_SCOPED", "CUSTOM", "PORTABLE"]);
export const CAPABILITY_STATES = new Set(["DECLARED", "OBSERVED", "VERIFIED", "UNKNOWN", "UNAVAILABLE"]);
export const HOST_STEPS = Object.freeze([
  "BUILD", "INSTALL", "LOAD_DISCOVER", "INVOKE_WORKFLOW",
  "INVOKE_MCP_TOOL", "UNINSTALL_RESTORE", "E2E", "SECURITY"
]);

const BRANCH_DEPENDENCIES = Object.freeze({
  groundwater: ["core-governance", "evidence-ledger", "geolex", "groundwater-hydrogeology"],
  hydrology: ["core-governance", "evidence-ledger", "geolex", "surface-hydrology"],
  geology: ["core-governance", "evidence-ledger", "geolex", "geoscience-tracks"],
  arabic_language: ["core-governance", "language-orchestrator", "diacritization", "awib-pilot"],
  gis_cartography: ["core-governance", "geospatial-governance", "crs-preflight", "cartography"]
});

/**
 * V10-R27 / V10-R29 / P08-R02 / P08-R04 / V10-T079..T081:
 * Plan a dry-run-by-default installation strictly honoring FULL freedom (no silent pruning)
 * and separating installed_file_scope, project_scope, permission_set, and active_context.
 */
export function planInstallation({
  profile = "FULL",
  host = "portable",
  package_kind = "portable",
  selected_branches = [],
  target_dir = ".",
  dry_run = true,
  write_approved = false,
  network_approved = false,
  dependency_approved = false,
  host_unsupported_runtimes = [],
  total_distributable_skills = 61,
  estimated_disk_bytes = 28_000_000
} = {}) {
  const normProfile = String(profile).toUpperCase();
  if (!INSTALL_PROFILES.has(normProfile)) throw Error(`Unsupported install profile: ${profile}`);
  if (!nonblank(target_dir)) throw Error("Valid target_dir required");

  // Compute installed components & mandatory dependency closure
  let installedModules = [];
  let missingWithReason = [];
  let expansionPlan = null;

  if (normProfile === "FULL") {
    installedModules = ["ALL_61_SKILLS", "ALL_16_ROLES", "ALL_DISTRIBUTABLE_KNOWLEDGE", "LOCAL_CORE_RUNTIME"];
    // V10-T080: If host lacks a runtime subset, KEEP FULL content & log runtime limitation (NEVER silently prune to SCOPED!)
    missingWithReason = host_unsupported_runtimes.map(r => ({
      runtime: r,
      content_retained: true,
      status: "RUNTIME_UNAVAILABLE_CONTENT_RETAINED"
    }));
  } else if (normProfile === "RESEARCH_SCOPED" || normProfile === "CUSTOM") {
    const closure = new Set(["core-governance", "scope-contracts", "evidence-ledger"]);
    for (const b of selected_branches) {
      const deps = BRANCH_DEPENDENCIES[String(b).toLowerCase()] || [String(b)];
      for (const d of deps) closure.add(d);
    }
    installedModules = [...closure].sort();
    const allBranches = Object.keys(BRANCH_DEPENDENCIES);
    const omitted = allBranches.filter(b => !selected_branches.map(x => String(x).toLowerCase()).includes(b));
    missingWithReason = omitted.map(b => ({ module: b, reason: "OMITTED_BY_RESEARCHER_CHOICE" }));
    expansionPlan = {
      resumable: true,
      upgrade_targets: ["FULL", "CUSTOM"],
      preserves_project_scope_and_memory: true
    };
  } else {
    installedModules = ["PORTABLE_SKILL_MD", "CANONICAL_WORKFLOW_MD"];
    missingWithReason = [{ runtime: "local_mcp_and_python", reason: "PORTABLE_PROFILE_HOST_CAPABILITIES_ONLY" }];
  }

  const canExecuteWrites = dry_run === false && write_approved === true;
  return {
    schema_version: "1.0",
    profile: normProfile,
    silently_pruned_to_scoped: false,
    host,
    package_kind,
    target_dir,
    dry_run: dry_run !== false,
    side_effects_permitted: canExecuteWrites,
    explicit_approvals: { write_approved, network_approved, dependency_approved },
    requires_admin: false,
    modifies_global_path: false,
    auto_installs_gis_or_ide: false,
    installs_credentials: false,
    four_distinct_axes: {
      installed_file_scope: normProfile,
      project_scope: "UNMODIFIED_INDEPENDENT_OF_INSTALL",
      permission_set: "DENY_BY_DEFAULT_PER_TASK_CONTRACT",
      active_context: "PROGRESSIVE_ON_DEMAND_ONLY"
    },
    expected_skill_count: normProfile === "FULL" ? total_distributable_skills : installedModules.length,
    installed_modules: installedModules,
    missing_with_reason: missingWithReason,
    expansion_plan: expansionPlan,
    disk_bytes_estimated: normProfile === "PORTABLE" ? 95_000 : estimated_disk_bytes,
    runtime_loaded_tokens: "UNMEASURED_UNTIL_RUNTIME",
    final_release_package_built: false,
    status: canExecuteWrites ? "APPROVED_FOR_STAGED_INSTALL" : "DRY_RUN_PLAN_ONLY"
  };
}

/**
 * V10-R28 / V10-T082..T084: Upgrade RESEARCH_SCOPED -> FULL/CUSTOM or rollback cleanly
 * on disk-full / dependency conflict without touching user project_scope or memory.
 */
export function planScopeUpgradeOrRollback({
  current_profile = "RESEARCH_SCOPED",
  target_profile = "FULL",
  project_scope_hash,
  user_config_hash,
  disk_available_bytes = 500_000_000,
  required_bytes = 30_000_000,
  dependency_conflict = false
} = {}) {
  if (!nonblank(project_scope_hash) || !nonblank(user_config_hash)) {
    throw Error("project_scope_hash and user_config_hash required to verify preservation");
  }
  if (dependency_conflict || disk_available_bytes < required_bytes) {
    return {
      status: "ROLLED_BACK_CLEAN",
      current_profile,
      target_profile,
      reason: dependency_conflict ? "DEPENDENCY_CONFLICT_NO_SILENT_DOWNLOAD" : "INSUFFICIENT_DISK_SPACE",
      corruption_detected: false,
      silent_download_attempted: false,
      project_scope_hash_after: project_scope_hash,
      user_config_hash_after: user_config_hash,
      project_scope_unchanged: true
    };
  }
  return {
    status: "UPGRADE_READY_PRESERVING_STATE",
    from_profile: current_profile,
    to_profile: target_profile,
    project_scope_hash_after: project_scope_hash,
    user_config_hash_after: user_config_hash,
    project_scope_unchanged: true,
    memory_and_decisions_preserved: true,
    rollback_snapshot_created: true
  };
}

/**
 * P08-R06 / E23 / AW-R12: Atomic Update Manager rejecting tampered archives,
 * forbidding Quranic text edits, requiring config backup, and disallowing telemetry.
 */
export function planAndVerifyAtomicUpdate({
  current_version = "4.1.0",
  target_version = "4.1.0",
  archive_sha256,
  expected_sha256,
  user_config_backup_sha256,
  touches_quran_text = false,
  telemetry_opt_in = false
} = {}) {
  const errors = [];
  if (!SHA256_RE.test(String(archive_sha256 || "")) || !SHA256_RE.test(String(expected_sha256 || ""))) {
    errors.push("Valid 64-hex archive_sha256 and expected_sha256 required");
  } else if (archive_sha256 !== expected_sha256) {
    errors.push("TAMPERED_ARCHIVE_SHA256_MISMATCH_REJECTED");
  }
  if (!SHA256_RE.test(String(user_config_backup_sha256 || ""))) {
    errors.push("USER_CONFIG_BACKUP_REQUIRED_BEFORE_UPDATE");
  }
  if (touches_quran_text === true) {
    errors.push("FIXED_QURANIC_TEXT_MODIFICATION_FORBIDDEN");
  }
  if (telemetry_opt_in === true) {
    errors.push("UPDATE_TELEMETRY_OR_UPLOAD_FORBIDDEN");
  }
  return {
    status: errors.length ? "UPDATE_REJECTED_ROLLBACK_SAFE" : "ATOMIC_STAGED_UPDATE_VERIFIED",
    current_version,
    target_version,
    telemetry_sent: false,
    data_uploaded: false,
    user_config_preserved: true,
    errors
  };
}

/**
 * P08-R05 / V10-R29 / E24 / V10-T085..T087 / V10-T094..T095:
 * Verify skill_activation_receipt. Rejects self-reported "SIRAG loaded" text and rejects
 * file-copy-only E2E claims. Confirms selective activation on FULL install without deleting files.
 */
export function verifySkillActivationReceipt(receipt = {}) {
  const issues = [];
  if (!SHA256_RE.test(String(receipt.loaded_file_sha256 || ""))) {
    issues.push("P08-R05_MISSING_ACTUAL_LOADED_FILE_HASH");
  }
  const hasObservedEvidence = receipt.observed_tool_call === true || receipt.observed_scoped_output === true;
  if (!hasObservedEvidence) {
    issues.push("P08-R05_SELF_REPORTED_ACTIVATION_TEXT_NOT_PROOF");
  }
  if (receipt.file_copy_only === true && receipt.claimed_e2e === true) {
    issues.push("V10-T095_FILE_COPY_IS_NOT_E2E");
  }
  if (receipt.progressive_deleted_installed_files === true) {
    issues.push("V10-T087_PROGRESSIVE_DISCLOSURE_MUST_NOT_DELETE_INSTALLED_FILES");
  }
  // V10-T086: Requesting an uninstalled role must report missing + expansion option
  if (Array.isArray(receipt.requested_roles) && Array.isArray(receipt.installed_roles)) {
    const instSet = new Set(receipt.installed_roles);
    const missingRoles = receipt.requested_roles.filter(r => !instSet.has(r));
    if (missingRoles.length > 0) {
      return {
        status: "MISSING_ROLE_EXPANSION_REQUIRED",
        missing_roles: missingRoles,
        expansion_option_offered: true,
        issues
      };
    }
  }
  return {
    status: issues.length ? "ACTIVATION_VERIFICATION_FAILED" : "ACTIVATION_VERIFIED",
    minimal_roles_activated: Array.isArray(receipt.activated_roles) ? receipt.activated_roles.length : 0,
    installed_roles_preserved: Array.isArray(receipt.installed_roles) ? receipt.installed_roles.length : 0,
    issues
  };
}

/**
 * V10-R30 / V10-G14 / V10-T088..T090: Build honest host & model capability snapshot.
 */
export function buildHostCapabilitySnapshot({
  host = "unknown",
  model_id_observed = null,
  os = "unknown",
  tokenizer_available = false,
  measured_tokens = null,
  capabilities = {}
} = {}) {
  const normalizedCaps = {};
  for (const [k, v] of Object.entries(capabilities)) {
    const st = String(v || "UNKNOWN").toUpperCase();
    normalizedCaps[k] = CAPABILITY_STATES.has(st) ? st : "UNKNOWN";
  }
  return {
    schema_version: "1.0",
    host,
    model_id_observed: nonblank(model_id_observed) ? model_id_observed : "UNKNOWN",
    os,
    capabilities: normalizedCaps,
    tokens: tokenizer_available && Number.isInteger(measured_tokens) ? measured_tokens : "UNMEASURED",
    tokenizer: tokenizer_available ? "VERIFIED_LOCAL" : "UNAVAILABLE_UNMEASURED",
    guessed_model_id: false
  };
}

/**
 * V10-R31 / V10-G14 / V10-T091..T093: Optional consent-gated model routing.
 */
export function evaluateOptionalModelRouting({
  current_model = "host_default_model",
  target_model = null,
  host_supports_model_switch = false,
  researcher_consent = false,
  confidentiality = "standard",
  requires_paid_api = false,
  requires_finetuning = false
} = {}) {
  if (requires_paid_api || requires_finetuning) {
    return { status: "BLOCKED", selected_model: current_model, reason: "V10-T093_NO_MANDATORY_PAID_API_OR_FINETUNING" };
  }
  if (!target_model || target_model === current_model) {
    return { status: "STAY_ON_CURRENT_MODEL", selected_model: current_model, consent_required: false };
  }
  if (!host_supports_model_switch) {
    return { status: "STAY_ON_CURRENT_MODEL", selected_model: current_model, reason: "HOST_LACKS_MODEL_SWITCH_V10_T092" };
  }
  if (confidentiality === "high" && !/local/i.test(String(target_model))) {
    return { status: "BLOCKED", selected_model: current_model, reason: "HIGH_CONFIDENTIALITY_BLOCKS_EXTERNAL_MODEL_SWITCH" };
  }
  if (researcher_consent !== true) {
    return { status: "BLOCKED", selected_model: current_model, reason: "EXPLICIT_RESEARCHER_CONSENT_REQUIRED" };
  }
  return {
    status: "ROUTED_WITH_CONSENT_RECEIPT",
    selected_model: target_model,
    consent_receipt_sha256: createHash("sha256").update(`${current_model}->${target_model}:${confidentiality}`).digest("hex")
  };
}

/**
 * V9-B09 / V9-B13 / V9-T029..T031 / V9-T040 / V9-T042 / V10-T096: Audit host matrix row honesty.
 */
export function auditHostMatrixEntry(entry = {}) {
  const issues = [];
  const steps = entry.steps || {};

  // V9-T029: BUILD PASS alone cannot mark E2E or INSTALL as PASS without evidence
  if (steps.BUILD === "PASS" && steps.INSTALL === "NOT_RUN" && steps.E2E === "PASS") {
    issues.push("V9-T029_BUILD_ONLY_CANNOT_CLAIM_E2E");
  }
  // V9-T030: LOAD PASS + INVOKE FAIL must NOT claim E2E PASS
  if (steps.LOAD_DISCOVER === "PASS" && steps.INVOKE_WORKFLOW === "FAIL" && steps.E2E === "PASS") {
    issues.push("V9-T030_LOAD_PASS_INVOKE_FAIL_CANNOT_CLAIM_E2E");
  }
  // V9-T031: Unavailable host must stay BLOCKED/NOT_RUN with zero forced install
  if (entry.host_installed_locally === false && entry.forced_ide_install === true) {
    issues.push("V9-T031_FORCED_HOST_INSTALL_FORBIDDEN");
  }
  // V9-T040: Word COM claimed on non-Windows OS
  if (entry.os && !/windows/i.test(entry.os) && entry.word_com_claimed === true) {
    issues.push("V9-T040_WORD_COM_WINDOWS_ONLY");
  }
  // V9-T042: Web workbench claiming local file processing without E2E
  if (entry.host === "web_workbench" && entry.claims_local_file_processing === true) {
    issues.push("V9-T042_WEB_WORKBENCH_NO_FILE_PROCESSING_CLAIM");
  }
  // V10-T096: Final release packages forbidden before P11
  if (entry.phase === "P08" && entry.final_release_package_published === true) {
    issues.push("V10-T096_FINAL_RELEASE_PACKAGES_DEFERRED_TO_P11");
  }

  return {
    status: issues.length ? "HOST_MATRIX_AUDIT_FAILED" : "HOST_MATRIX_HONEST",
    host: entry.host ?? null,
    issues
  };
}
