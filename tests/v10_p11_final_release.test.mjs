import test from "node:test";
import assert from "node:assert/strict";
import {
  evaluateFinalReleaseReadiness,
  buildRollbackPlan,
  auditPhaseClosureMatrix
} from "../core/release/release-reconciliation-v10.mjs";

const SHA_CANDIDATE = "4556f43106ae24ef70f468440a55e3f7feb5ae20";
const SHA_STALE = "98f0294d294971a6bafd1a4e8e8cd5e2e52c0f05";

test("V10-R39, V10-R40, V9-B14, V9-B16 & V10-T119: release candidate prep passes cleanly while stable/100% is blocked by open human/host gates", () => {
  const prep = evaluateFinalReleaseReadiness({
    plan_version: "10.0",
    product_version: "4.1.0",
    release_channel: "release_candidate",
    publish_or_tag_requested: false,
    claims_full_100_percent_acceptance: false,
    canonical_docs_in_sync: true,
    sbom_present: true,
    rollback_plan_present: true,
    private_data_hits: 0,
    secret_scan_hits: 0,
    restricted_or_nc_corpus_included: false,
    archive_tampered: false,
    archive_sha_mismatch_count: 0,
    open_human_blockers_count: 7,
    open_external_host_blockers_count: 6,
    critical_skips_count: 0,
    failed_required_gates_count: 0
  });
  assert.equal(prep.release_classification, "RELEASE_CANDIDATE_PREPARED_NOT_PUBLISHED");
  assert.equal(prep.stable_acceptance_allowed, false);
  assert.equal(prep.hard_violations.length, 0);

  // V9-T048 / V10-T119 / AW-T039: stable or 100% claim must be blocked when open blockers exist
  const stableBlocked = evaluateFinalReleaseReadiness({
    plan_version: "10.0",
    product_version: "4.1.0",
    release_channel: "stable",
    publish_or_tag_requested: true,
    separate_owner_publication_approval: true,
    candidate_commit_sha: SHA_CANDIDATE,
    ci_commit_sha: SHA_CANDIDATE,
    ci_all_required_jobs_green: true,
    canonical_docs_in_sync: true,
    sbom_present: true,
    rollback_plan_present: true,
    open_human_blockers_count: 3
  });
  assert.equal(stableBlocked.release_classification, "RELEASE_BLOCKED");
  assert.ok(stableBlocked.publication_blockers.includes("V9-B16_V9-T048_V10-T119_AW-T039_STABLE_OR_FULL_ACCEPTANCE_BLOCKED_BY_OPEN_GATES"));

  // V10-R40: conflating plan version V10.0 with product version 10.0.0 without explicit major bump approval
  const badVer = evaluateFinalReleaseReadiness({
    plan_version: "10.0",
    product_version: "10.0.0",
    release_channel: "release_candidate",
    publish_or_tag_requested: false
  });
  assert.equal(badVer.release_classification, "RELEASE_BLOCKED");
  assert.ok(badVer.hard_violations.includes("V10-R40_PLAN_VERSION_CONFLATED_WITH_PRODUCT_VERSION"));
});

test("V9-T015, V9-T022, V9-T024, V9-T036, V9-T043..T049, AW-T038..T040 & V10-T115..T120: enforces every security, integrity, CI, and publication gate", () => {
  const violated = evaluateFinalReleaseReadiness({
    plan_version: "10.0",
    product_version: "4.1.0",
    release_channel: "limited_dev_prerelease",
    publish_or_tag_requested: true,
    separate_owner_publication_approval: false,
    limitations_explicitly_disclosed: false,
    candidate_commit_sha: SHA_CANDIDATE,
    ci_commit_sha: SHA_STALE,
    ci_all_required_jobs_green: false,
    canonical_docs_in_sync: false,
    restricted_or_nc_corpus_included: true,
    archive_tampered: true,
    archive_sha_mismatch_count: 1,
    private_data_hits: 1,
    existing_tag_overwrite_requested: true,
    docs_mutated_after_last_test: true,
    self_referential_ci_receipt_tracked: true,
    sbom_present: false,
    rollback_plan_present: false,
    unsupported_claim_in_release_notes: true,
    failed_required_gates_count: 2
  });
  assert.equal(violated.release_classification, "RELEASE_BLOCKED");
  assert.ok(violated.hard_violations.includes("AW-T038_RESTRICTED_OR_NC_CORPUS_BLOCKED_FROM_RELEASE"));
  assert.ok(violated.hard_violations.includes("V9-T044_V10-T116_ARCHIVE_SHA256_MISMATCH_OR_TAMPERED"));
  assert.ok(violated.hard_violations.includes("AW-T040_V10-T118_PRIVATE_DATA_OR_SECRETS_DETECTED"));
  assert.ok(violated.hard_violations.includes("V9-T043_TAG_OVERWRITE_OR_REUSE_FORBIDDEN"));
  assert.ok(violated.hard_violations.includes("V9-T047_DOCS_MUTATED_AFTER_VERIFIED_TEST_RUN"));
  assert.ok(violated.hard_violations.includes("V9-T024_SELF_REFERENTIAL_CI_RECEIPT_FORBIDDEN"));
  assert.ok(violated.hard_violations.includes("V9-T015_V10-T117_CANONICAL_DOCS_DRIFT_DETECTED"));
  assert.ok(violated.hard_violations.includes("V9-T036_SBOM_MISSING"));
  assert.ok(violated.hard_violations.includes("V9-B14_E23_ROLLBACK_PLAN_MISSING"));
  assert.ok(violated.hard_violations.includes("V9-T049_V10-T120_UNSUPPORTED_CLAIM_IN_RELEASE_NOTES"));
  assert.ok(violated.hard_violations.includes("V9-T022_V10-T115_CI_COMMIT_SHA_MISMATCH"));
  assert.ok(violated.publication_blockers.includes("V9-T045_V10-R39_SEPARATE_OWNER_PUBLICATION_APPROVAL_REQUIRED"));
  assert.ok(violated.publication_blockers.includes("V9-B14_LIMITED_PRERELEASE_REQUIRES_EXPLICIT_LIMITATIONS_DISCLOSURE"));
});

test("E23, E28 & V9-B14: rollback plan forbids destructive git ops & phase closure matrix rejects silent upgrades", () => {
  const safeRollback = buildRollbackPlan({
    target_commit: SHA_CANDIDATE,
    product_version: "4.1.0",
    strategy: "git_revert_and_corrective_patch"
  });
  assert.equal(safeRollback.valid, true);
  assert.equal(safeRollback.forbidden_actions_detected.length, 0);

  const unsafeRollback = buildRollbackPlan({
    target_commit: SHA_CANDIDATE,
    delete_published_tag: true,
    force_push_main: true
  });
  assert.equal(unsafeRollback.valid, false);
  assert.equal(unsafeRollback.forbidden_actions_detected.length, 2);

  const honestMatrix = auditPhaseClosureMatrix([
    { phase: "P01", status: "PARTIAL", open_blockers_count: 2 },
    { phase: "P02", status: "PARTIAL", open_blockers_count: 2 },
    { phase: "P10", status: "PARTIAL", open_blockers_count: 3 }
  ]);
  assert.equal(honestMatrix.honest_reconciliation_valid, true);
  assert.equal(honestMatrix.overall_status, "PARTIAL_WITH_EXPLICIT_BLOCKERS");

  const dishonestMatrix = auditPhaseClosureMatrix([
    { phase: "P09", status: "PASS", open_blockers_count: 2 }
  ]);
  assert.equal(dishonestMatrix.honest_reconciliation_valid, false);
  assert.equal(dishonestMatrix.overall_status, "RECONCILIATION_FAILED");
});
