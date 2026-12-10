import test from "node:test";
import assert from "node:assert/strict";
import {
  planInstallation,
  planScopeUpgradeOrRollback,
  planAndVerifyAtomicUpdate,
  verifySkillActivationReceipt,
  buildHostCapabilitySnapshot,
  evaluateOptionalModelRouting,
  auditHostMatrixEntry
} from "../core/install/installer-and-compatibility-v10.mjs";

const SHA_A = "a".repeat(64);
const SHA_B = "b".repeat(64);

test("V10-R27, V10-R29, P08-R02, P08-R04 & V10-T079..T081: FULL freedom without silent pruning, dry-run default, 4 orthogonal axes", () => {
  const full = planInstallation({
    profile: "FULL",
    host: "claude-code",
    target_dir: "D:\\مشروع سراج\\test",
    host_unsupported_runtimes: ["arcmap_py27"]
  });
  assert.equal(full.profile, "FULL");
  assert.equal(full.silently_pruned_to_scoped, false);
  assert.equal(full.expected_skill_count, 61);
  assert.equal(full.dry_run, true);
  assert.equal(full.side_effects_permitted, false);
  assert.equal(full.requires_admin, false);
  assert.equal(full.modifies_global_path, false);
  assert.equal(full.auto_installs_gis_or_ide, false);
  assert.equal(full.final_release_package_built, false);
  // V10-T080: Unsupported runtime retains FULL content and logs limitation
  assert.equal(full.missing_with_reason[0].content_retained, true);
  assert.equal(full.missing_with_reason[0].status, "RUNTIME_UNAVAILABLE_CONTENT_RETAINED");

  // RESEARCH_SCOPED computes dependency closure + resumable expansion plan
  const scoped = planInstallation({ profile: "RESEARCH_SCOPED", selected_branches: ["groundwater"], dry_run: true });
  assert.ok(scoped.installed_modules.includes("groundwater-hydrogeology"));
  assert.ok(scoped.installed_modules.includes("core-governance"));
  assert.equal(scoped.expansion_plan.resumable, true);
  assert.equal(scoped.expansion_plan.preserves_project_scope_and_memory, true);
});

test("V10-R28 & V10-T082..T084: SCOPED->FULL upgrade preserves project scope/config; disk-full/conflict rolls back cleanly", () => {
  const up = planScopeUpgradeOrRollback({
    current_profile: "RESEARCH_SCOPED",
    target_profile: "FULL",
    project_scope_hash: SHA_A,
    user_config_hash: SHA_B
  });
  assert.equal(up.status, "UPGRADE_READY_PRESERVING_STATE");
  assert.equal(up.project_scope_unchanged, true);
  assert.equal(up.memory_and_decisions_preserved, true);

  // V10-T083: disk full or dependency conflict rolls back cleanly without silent download
  const diskFail = planScopeUpgradeOrRollback({
    current_profile: "RESEARCH_SCOPED",
    target_profile: "FULL",
    project_scope_hash: SHA_A,
    user_config_hash: SHA_B,
    disk_available_bytes: 1024,
    required_bytes: 30_000_000
  });
  assert.equal(diskFail.status, "ROLLED_BACK_CLEAN");
  assert.equal(diskFail.corruption_detected, false);
  assert.equal(diskFail.silent_download_attempted, false);
  assert.equal(diskFail.project_scope_hash_after, SHA_A);

  const depConflict = planScopeUpgradeOrRollback({
    current_profile: "RESEARCH_SCOPED",
    target_profile: "FULL",
    project_scope_hash: SHA_A,
    user_config_hash: SHA_B,
    dependency_conflict: true
  });
  assert.equal(depConflict.status, "ROLLED_BACK_CLEAN");
  assert.equal(depConflict.reason, "DEPENDENCY_CONFLICT_NO_SILENT_DOWNLOAD");
});

test("P08-R06, E23 & AW-R12: atomic update rejects tampered archive, Quranic text edit, missing backup, and telemetry", () => {
  const ok = planAndVerifyAtomicUpdate({
    archive_sha256: SHA_A,
    expected_sha256: SHA_A,
    user_config_backup_sha256: SHA_B
  });
  assert.equal(ok.status, "ATOMIC_STAGED_UPDATE_VERIFIED");
  assert.equal(ok.telemetry_sent, false);
  assert.equal(ok.data_uploaded, false);

  const bad = planAndVerifyAtomicUpdate({
    archive_sha256: SHA_A,
    expected_sha256: SHA_B,
    user_config_backup_sha256: "",
    touches_quran_text: true,
    telemetry_opt_in: true
  });
  assert.equal(bad.status, "UPDATE_REJECTED_ROLLBACK_SAFE");
  assert.ok(bad.errors.includes("TAMPERED_ARCHIVE_SHA256_MISMATCH_REJECTED"));
  assert.ok(bad.errors.includes("FIXED_QURANIC_TEXT_MODIFICATION_FORBIDDEN"));
  assert.ok(bad.errors.includes("UPDATE_TELEMETRY_OR_UPLOAD_FORBIDDEN"));
});

test("P08-R05, E24, V10-T085..T087 & V10-T094..T095: activation receipt rejects self-report & file-copy E2E, enforces selective activation", () => {
  // V10-T085: FULL install activates only 1 needed role for a simple task
  const ok = verifySkillActivationReceipt({
    loaded_file_sha256: SHA_A,
    observed_scoped_output: true,
    installed_roles: ["director", "orthography", "gis_analyst", "cartographer"],
    requested_roles: ["orthography"],
    activated_roles: ["orthography"]
  });
  assert.equal(ok.status, "ACTIVATION_VERIFIED");
  assert.equal(ok.minimal_roles_activated, 1);
  assert.equal(ok.installed_roles_preserved, 4);

  // V10-T086: Requesting uninstalled role reports missing + expansion option
  const missingRole = verifySkillActivationReceipt({
    loaded_file_sha256: SHA_A,
    observed_scoped_output: true,
    installed_roles: ["director", "orthography"],
    requested_roles: ["groundwater_hydrogeologist"]
  });
  assert.equal(missingRole.status, "MISSING_ROLE_EXPANSION_REQUIRED");
  assert.equal(missingRole.expansion_option_offered, true);

  // P08-R05 + V10-T095 + V10-T087 failures
  const fake = verifySkillActivationReceipt({
    loaded_file_sha256: "",
    observed_tool_call: false,
    observed_scoped_output: false,
    file_copy_only: true,
    claimed_e2e: true,
    progressive_deleted_installed_files: true
  });
  assert.equal(fake.status, "ACTIVATION_VERIFICATION_FAILED");
  assert.ok(fake.issues.includes("P08-R05_SELF_REPORTED_ACTIVATION_TEXT_NOT_PROOF"));
  assert.ok(fake.issues.includes("V10-T095_FILE_COPY_IS_NOT_E2E"));
  assert.ok(fake.issues.includes("V10-T087_PROGRESSIVE_DISCLOSURE_MUST_NOT_DELETE_INSTALLED_FILES"));
});

test("V10-R30, V10-R31 & V10-T088..T093: honest capability snapshot & consent-gated optional model routing", () => {
  const snapA = buildHostCapabilitySnapshot({ host: "antigravity", os: "Windows", capabilities: { mcp: "VERIFIED", subagents: "OBSERVED" } });
  const snapB = buildHostCapabilitySnapshot({ host: "chatgpt", os: "Browser", capabilities: { mcp: "UNAVAILABLE", subagents: "UNAVAILABLE" } });
  assert.equal(snapA.model_id_observed, "UNKNOWN");
  assert.equal(snapA.tokens, "UNMEASURED");
  assert.notEqual(snapA.capabilities.mcp, snapB.capabilities.mcp);

  // V10-T091: local model routed with explicit consent receipt
  const routed = evaluateOptionalModelRouting({
    target_model: "local-qwen-14b",
    host_supports_model_switch: true,
    researcher_consent: true,
    confidentiality: "high"
  });
  assert.equal(routed.status, "ROUTED_WITH_CONSENT_RECEIPT");
  assert.ok(routed.consent_receipt_sha256.length === 64);

  // V10-T092 & V10-T093: high confidentiality external switch / unsupported switch / paid API blocked
  assert.equal(evaluateOptionalModelRouting({ target_model: "cloud-model", host_supports_model_switch: true, researcher_consent: true, confidentiality: "high" }).status, "BLOCKED");
  assert.equal(evaluateOptionalModelRouting({ target_model: "local-llm", host_supports_model_switch: false, researcher_consent: true }).status, "STAY_ON_CURRENT_MODEL");
  assert.equal(evaluateOptionalModelRouting({ requires_paid_api: true }).status, "BLOCKED");
});

test("V9-T029..T031, V9-T040, V9-T042 & V10-T096: host matrix honesty & platform boundary enforcement", () => {
  assert.equal(auditHostMatrixEntry({ host: "github-copilot", steps: { BUILD: "PASS", INSTALL: "NOT_RUN", E2E: "PASS" } }).status, "HOST_MATRIX_AUDIT_FAILED");
  assert.equal(auditHostMatrixEntry({ host: "cursor", steps: { LOAD_DISCOVER: "PASS", INVOKE_WORKFLOW: "FAIL", E2E: "PASS" } }).status, "HOST_MATRIX_AUDIT_FAILED");
  assert.equal(auditHostMatrixEntry({ host: "claude-code", host_installed_locally: false, forced_ide_install: true }).status, "HOST_MATRIX_AUDIT_FAILED");
  assert.equal(auditHostMatrixEntry({ host: "linux-ci", os: "Linux", word_com_claimed: true }).status, "HOST_MATRIX_AUDIT_FAILED");
  assert.equal(auditHostMatrixEntry({ host: "web_workbench", claims_local_file_processing: true }).status, "HOST_MATRIX_AUDIT_FAILED");
  assert.equal(auditHostMatrixEntry({ host: "codex", phase: "P08", final_release_package_published: true }).status, "HOST_MATRIX_AUDIT_FAILED");
  assert.equal(auditHostMatrixEntry({ host: "codex", phase: "P08", final_release_package_published: false, steps: { BUILD: "PASS", INSTALL: "NOT_RUN", E2E: "NOT_RUN" } }).status, "HOST_MATRIX_HONEST");
});
