/**
 * SIRAG V10 Phase P11 — Final Release Reconciliation & Gate Enforcer
 * Covers: P11-R01..R06, V10-R39, V10-R40, V10-G18, V9-B14, V9-B16,
 *         V9-T015, V9-T022, V9-T024, V9-T036, V9-T043..T045, V9-T047..T049,
 *         AW-T038..T040, V10-T115..T120, E23, E28.
 */

const VALID_CHANNELS = new Set([
  "development",
  "release_candidate",
  "limited_dev_prerelease",
  "stable"
]);

const SEMVER_RE = /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$/;

export function evaluateFinalReleaseReadiness(spec = {}) {
  const hardViolations = [];
  const publicationBlockers = [];
  const openLimitations = [];

  const productVersion = String(spec.product_version ?? "");
  const planVersion = String(spec.plan_version ?? "10.0");
  const channel = String(spec.release_channel ?? "release_candidate");
  const publishRequested = Boolean(spec.publish_or_tag_requested);
  const claimsFullAcceptance = Boolean(spec.claims_full_100_percent_acceptance);

  // V10-R40: Plan version V10.0 must never be conflated with product SemVer (4.1.0 unless separately approved)
  if (!SEMVER_RE.test(productVersion)) {
    hardViolations.push("V10-R40_INVALID_PRODUCT_SEMVER");
  }
  if (productVersion.startsWith("10.") && !spec.separate_owner_major_bump_approval) {
    hardViolations.push("V10-R40_PLAN_VERSION_CONFLATED_WITH_PRODUCT_VERSION");
  }
  if (!VALID_CHANNELS.has(channel)) {
    hardViolations.push(`V9-B14_INVALID_RELEASE_CHANNEL:${channel}`);
  }

  // Rights, privacy & archive integrity (AW-T038, V9-T044, V10-T116, V10-T118)
  if (spec.restricted_or_nc_corpus_included === true) {
    hardViolations.push("AW-T038_RESTRICTED_OR_NC_CORPUS_BLOCKED_FROM_RELEASE");
  }
  if (spec.archive_tampered === true || Number(spec.archive_sha_mismatch_count ?? 0) > 0) {
    hardViolations.push("V9-T044_V10-T116_ARCHIVE_SHA256_MISMATCH_OR_TAMPERED");
  }
  if (Number(spec.private_data_hits ?? 0) > 0 || Number(spec.secret_scan_hits ?? 0) > 0) {
    hardViolations.push("AW-T040_V10-T118_PRIVATE_DATA_OR_SECRETS_DETECTED");
  }
  if (spec.existing_tag_overwrite_requested === true) {
    hardViolations.push("V9-T043_TAG_OVERWRITE_OR_REUSE_FORBIDDEN");
  }
  if (spec.docs_mutated_after_last_test === true) {
    hardViolations.push("V9-T047_DOCS_MUTATED_AFTER_VERIFIED_TEST_RUN");
  }
  if (spec.self_referential_ci_receipt_tracked === true) {
    hardViolations.push("V9-T024_SELF_REFERENTIAL_CI_RECEIPT_FORBIDDEN");
  }
  if (spec.canonical_docs_in_sync === false) {
    hardViolations.push("V9-T015_V10-T117_CANONICAL_DOCS_DRIFT_DETECTED");
  }
  if (spec.sbom_present === false) {
    hardViolations.push("V9-T036_SBOM_MISSING");
  }
  if (spec.rollback_plan_present === false) {
    hardViolations.push("V9-B14_E23_ROLLBACK_PLAN_MISSING");
  }
  if (spec.unsupported_claim_in_release_notes === true) {
    hardViolations.push("V9-T049_V10-T120_UNSUPPORTED_CLAIM_IN_RELEASE_NOTES");
  }

  // CI binding checks (V9-T022, V10-T115)
  if (publishRequested || spec.require_ci_match === true) {
    if (!spec.candidate_commit_sha || !spec.ci_commit_sha || spec.candidate_commit_sha !== spec.ci_commit_sha) {
      hardViolations.push("V9-T022_V10-T115_CI_COMMIT_SHA_MISMATCH");
    }
    if (spec.ci_all_required_jobs_green !== true) {
      hardViolations.push("V9-T022_V10-T115_REQUIRED_CI_JOBS_NOT_GREEN");
    }
  }

  // Separate explicit owner publication approval required before any tag/release/package publish (V9-T045, V10-R39)
  if (publishRequested && spec.separate_owner_publication_approval !== true) {
    publicationBlockers.push("V9-T045_V10-R39_SEPARATE_OWNER_PUBLICATION_APPROVAL_REQUIRED");
  }

  // Open human/external-host/skip blockers (V9-B16, V9-T048, V10-T119, AW-T039)
  const humanBlockers = Number(spec.open_human_blockers_count ?? 0);
  const externalHostBlockers = Number(spec.open_external_host_blockers_count ?? 0);
  const criticalSkips = Number(spec.critical_skips_count ?? 0);
  const failedGates = Number(spec.failed_required_gates_count ?? 0);

  if (failedGates > 0) {
    hardViolations.push(`V10-G18_FAILED_REQUIRED_GATES:${failedGates}`);
  }
  if (humanBlockers > 0) {
    openLimitations.push(`DEFERRED_ROADMAP_HUMAN_OPTIONAL_ITEMS:${humanBlockers}`);
  }
  if (externalHostBlockers > 0) {
    openLimitations.push(`EXTERNAL_HOST_NOT_RUN_ITEMS:${externalHostBlockers}`);
  }
  if (criticalSkips > 0) {
    openLimitations.push(`CRITICAL_SKIPPED_ITEMS:${criticalSkips}`);
  }

  if ((channel === "stable" || claimsFullAcceptance) && (humanBlockers > 0 || externalHostBlockers > 0 || criticalSkips > 0)) {
    publicationBlockers.push("V9-B16_V9-T048_V10-T119_AW-T039_STABLE_OR_FULL_ACCEPTANCE_BLOCKED_BY_OPEN_GATES");
  }

  if (channel === "limited_dev_prerelease" && publishRequested && spec.limitations_explicitly_disclosed !== true) {
    publicationBlockers.push("V9-B14_LIMITED_PRERELEASE_REQUIRES_EXPLICIT_LIMITATIONS_DISCLOSURE");
  }

  let releaseClassification;
  if (hardViolations.length > 0 || publicationBlockers.length > 0) {
    releaseClassification = "RELEASE_BLOCKED";
  } else if (!publishRequested) {
    releaseClassification = "RELEASE_CANDIDATE_PREPARED_NOT_PUBLISHED";
  } else if (channel === "limited_dev_prerelease") {
    releaseClassification = "READY_FOR_LIMITED_DEV_PRERELEASE";
  } else if (channel === "stable") {
    releaseClassification = "READY_FOR_STABLE_PUBLICATION";
  } else {
    releaseClassification = "RELEASE_CANDIDATE_PREPARED_NOT_PUBLISHED";
  }

  return {
    schema_version: "1.0",
    plan_version: planVersion,
    product_version: productVersion,
    release_channel: channel,
    publish_or_tag_requested: publishRequested,
    release_classification: releaseClassification,
    stable_acceptance_allowed: hardViolations.length === 0 && publicationBlockers.length === 0 && humanBlockers === 0 && externalHostBlockers === 0 && criticalSkips === 0,
    hard_violations: hardViolations,
    publication_blockers: publicationBlockers,
    open_limitations: openLimitations
  };
}

export function buildRollbackPlan(spec = {}) {
  const strategy = String(spec.strategy ?? "git_revert_and_corrective_patch");
  const forbidden = [];
  if (spec.delete_published_tag === true) forbidden.push("V9-T043_DELETE_PUBLISHED_TAG_FORBIDDEN");
  if (spec.force_push_main === true) forbidden.push("V9-B14_FORCE_PUSH_MAIN_FORBIDDEN");
  if (spec.rewrite_published_history === true) forbidden.push("V9-B14_REWRITE_HISTORY_FORBIDDEN");

  return {
    schema_version: "1.0",
    target_commit: String(spec.target_commit ?? "HEAD"),
    product_version: String(spec.product_version ?? "4.1.0"),
    strategy,
    valid: forbidden.length === 0 && ["git_revert_and_corrective_patch", "new_corrective_release"].includes(strategy),
    forbidden_actions_detected: forbidden,
    steps: [
      "Identify faulty commit SHA and record incident receipt without altering prior evidence.",
      "Revert faulty commit via non-destructive `git revert <sha>` on `main` (never `git reset --hard` or `git push --force`).",
      "Re-run full Node, Python, canonical registry, and isolated archive checks + CI verification.",
      "If already published, issue a new corrective SemVer patch release rather than deleting or reusing an existing tag."
    ]
  };
}

export function auditPhaseClosureMatrix(phases = []) {
  const counts = { PASS: 0, PARTIAL: 0, BLOCKED: 0, NOT_RUN: 0, FAIL: 0, OTHER: 0 };
  const silentUpgrades = [];

  for (const row of phases) {
    const status = String(row.status ?? "OTHER").toUpperCase();
    if (Object.prototype.hasOwnProperty.call(counts, status)) counts[status] += 1;
    else counts.OTHER += 1;

    const openCount = Number(row.open_blockers_count ?? 0);
    if (status === "PASS" && openCount > 0) {
      silentUpgrades.push(`E28_V9-B16_SILENT_UPGRADE_ON_${row.phase}`);
    }
  }

  return {
    schema_version: "1.0",
    total_phases: phases.length,
    counts,
    silent_upgrades: silentUpgrades,
    honest_reconciliation_valid: silentUpgrades.length === 0 && counts.FAIL === 0,
    overall_status:
      silentUpgrades.length > 0 || counts.FAIL > 0
        ? "RECONCILIATION_FAILED"
        : counts.PARTIAL > 0 || counts.BLOCKED > 0 || counts.NOT_RUN > 0
          ? "PARTIAL_WITH_EXPLICIT_BLOCKERS"
          : "ALL_PHASES_PASS"
  };
}
