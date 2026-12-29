/**
 * SIRAG Phase 16 (P16.37) — Geospatial Provider Supply-Chain Governance & Drift Quarantine.
 * Enforces pinned versions/commits/SHA-256, SPDX license checks, staged promotion,
 * and automatic quarantine on unreviewed schema/grid/license/ABI drift.
 */
import { createHash } from "node:crypto";

const PROMOTION_STAGES = Object.freeze([
  "CANDIDATE",
  "ISOLATED_SANDBOX",
  "SCHEMA_DIFF",
  "SEMANTIC_AND_SECURITY",
  "CANARY",
  "PROMOTED",
]);

const UNSAFE_LICENSES = new Set(["UNKNOWN", "UNDECLARED", "PROPRIETARY_UNLICENSED", "MISSING_ROOT_LICENSE"]);
const COPYLEFT_MIT_INCOMPATIBLE_BUNDLE = new Set([
  "GPL-2.0",
  "GPL-3.0",
  "AGPL-3.0",
  "AGPL-3.0-only",
  "AGPL-3.0-or-later",
  "GPL-2.0-or-later",
  "GPL-3.0-or-later",
]);
const LOCALHOST_ENDPOINT_RE = /^https?:\/\/(?:127\.0\.0\.1|localhost)(?::\d{1,5})?(?:\/.*)?$/i;

export function evaluateProviderSupplyChain(provider = {}) {
  const reasons = [];
  if (!provider.provider_id || typeof provider.provider_id !== "string") {
    reasons.push("MISSING_PROVIDER_ID");
  }
  const ref = String(provider.commit_or_tag || provider.version || "");
  if (!ref || /main\.zip|latest|HEAD|floating/i.test(ref)) {
    reasons.push("UNPINNED_VERSION_OR_FLOATING_URL");
  }
  if (!provider.artifact_sha256 || !/^[a-f0-9]{64}$/i.test(provider.artifact_sha256)) {
    reasons.push("MISSING_OR_INVALID_SHA256_PIN");
  }
  const lic = String(provider.license_spdx || "UNKNOWN");
  if (UNSAFE_LICENSES.has(lic)) {
    reasons.push("UNVERIFIED_LICENSE");
  }
  const externalUserHosted = provider.external_user_hosted_mcp === true;
  if (provider.bundle_into_mit === true && COPYLEFT_MIT_INCOMPATIBLE_BUNDLE.has(lic)) {
    reasons.push(`COPYLEFT_BUNDLE_INCOMPATIBLE_WITH_MIT:${lic}`);
  }
  if (provider.bundle_into_mit === true && externalUserHosted) {
    reasons.push("EXTERNAL_USER_HOSTED_MCP_CANNOT_BUNDLE_INTO_MIT");
  }
  if (externalUserHosted && provider.endpoint && !LOCALHOST_ENDPOINT_RE.test(String(provider.endpoint))) {
    reasons.push("EXTERNAL_USER_HOSTED_MCP_NON_LOCALHOST_ENDPOINT");
  }
  if (provider.security_scan_passed !== true) {
    reasons.push("SECURITY_STATIC_AND_SANDBOX_SCAN_REQUIRED");
  }
  if (provider.known_answer_passed !== true) {
    reasons.push("KNOWN_ANSWER_PARITY_REQUIRED");
  }

  const eligible = reasons.length === 0;
  return {
    provider_id: provider.provider_id || null,
    eligible_for_promotion: eligible,
    status: eligible ? (externalUserHosted ? "PROMOTED_EXTERNAL_USER_HOSTED" : "PROMOTED") : "QUARANTINED",
    stage: eligible ? "PROMOTED" : "ISOLATED_SANDBOX",
    deployment_mode: externalUserHosted ? "EXTERNAL_USER_HOSTED_MCP" : "BUNDLED_OR_ADAPTER",
    external_user_hosted_mcp: externalUserHosted,
    bundled_in_mit: provider.bundle_into_mit === true,
    auto_promote: false,
    reasons,
    stages_supported: PROMOTION_STAGES,
  };
}

export function detectProviderDrift(pinned = {}, current = {}) {
  const drifts = [];
  const compare = (field, code) => {
    if (pinned[field] !== current[field]) {
      drifts.push({ field, code, expected: pinned[field] ?? null, observed: current[field] ?? null });
    }
  };
  compare("schema_sha256", "SCHEMA_DRIFT");
  compare("proj_grid_sha256", "PROJ_GRID_DRIFT");
  compare("license_spdx", "LICENSE_DRIFT");
  compare("interpreter_abi", "ABI_DRIFT");

  const quarantined = drifts.length > 0;
  return {
    provider_id: pinned.provider_id || current.provider_id || null,
    drift_detected: quarantined,
    action: quarantined ? "QUARANTINED_PENDING_REQUALIFICATION" : "NO_DRIFT",
    auto_promote: false,
    drifts,
    receipt_sha256: createHash("sha256").update(JSON.stringify({ pinned, current, drifts })).digest("hex"),
  };
}
