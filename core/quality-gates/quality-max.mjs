/**
 * Quality Max gates, Evidence Tiers (E0-E5), deduplication, and zero-skip honesty checks (§2).
 */
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");

export function loadQualityMaxAxes() {
  return JSON.parse(readFileSync(path.join(ROOT, "knowledge/quality/axes_registry.json"), "utf8"));
}

export function loadEvidenceTiers() {
  return JSON.parse(readFileSync(path.join(ROOT, "core/evidence-contracts/evidence-tiers.json"), "utf8"));
}

export function loadBranchCoverageCards() {
  return JSON.parse(readFileSync(path.join(ROOT, "knowledge/quality/branch_coverage_cards.json"), "utf8"));
}

/**
 * Evaluate whether an axis summary meets SIRAG Quality Max rules without conflating
 * skips, historical runs, or synthetic checks with human acceptance.
 */
export function evaluateAxisGate(summary) {
  const axes = loadQualityMaxAxes();
  const minDist = axes.bucket_distribution_min;
  const blockers = [];

  if (!summary || typeof summary.axis_id !== "string") {
    throw Error("Valid axis summary required");
  }
  const spec = axes.axes.find(a => a.axis_id === summary.axis_id);
  if (!spec) throw Error(`Unknown quality axis: ${summary.axis_id}`);

  if ((summary.unique_cases || 0) < spec.min_cases) {
    blockers.push(`BELOW_MIN_CASES:${summary.unique_cases || 0}<${spec.min_cases}`);
  }
  if ((summary.duplicate_count || 0) > 0) {
    blockers.push(`DUPLICATE_CASES:${summary.duplicate_count}`);
  }
  if ((summary.leakage_count || 0) > 0) {
    blockers.push(`CROSS_SPLIT_LEAKAGE:${summary.leakage_count}`);
  }
  if ((summary.unexplained_failures || 0) > 0) {
    blockers.push(`UNEXPLAINED_FAILURES:${summary.unexplained_failures}`);
  }
  if ((summary.critical_integrity_violations || 0) > 0) {
    blockers.push(`CRITICAL_INTEGRITY_VIOLATIONS:${summary.critical_integrity_violations}`);
  }

  const total = Math.max(1, summary.unique_cases || 0);
  const buckets = summary.buckets || {};
  for (const [bName, minFrac] of Object.entries(minDist)) {
    const frac = (buckets[bName] || 0) / total;
    if (frac + 1e-9 < minFrac) {
      blockers.push(`BUCKET_BELOW_MIN:${bName}:${frac.toFixed(3)}<${minFrac}`);
    }
  }

  const hasSkipped = (summary.skipped_count || 0) > 0 || (summary.blocked_count || 0) > 0;
  return {
    axis_id: summary.axis_id,
    automated_gate_status: blockers.length ? "FAIL" : hasSkipped ? "PARTIAL" : "PASS",
    human_expert_e5_status: summary.human_e5_signed === true ? "PASS" : "BLOCKED_HUMAN",
    blockers,
    honest_rule: "Automated PASS never implies human E5 acceptance; skipped or blocked cases prevent full PASS."
  };
}

/**
 * Enforce E0-E5 promotion constraints: E5 cannot be self-certified without independent human review.
 */
export function assessEvidenceTier(methodRecord) {
  const tiers = loadEvidenceTiers();
  const tier = methodRecord?.evidence_tier || "E0";
  if (!Object.hasOwn(tiers.tiers, tier)) throw Error(`Unknown evidence tier: ${tier}`);
  if (tier === "E5" && methodRecord.human_expert_reviewed !== true) {
    return {
      valid: false,
      effective_tier: methodRecord.native_tested ? "E3" : "E2",
      blocker: "E5_REQUIRES_INDEPENDENT_HUMAN_EXPERT",
      status: "BLOCKED"
    };
  }
  return { valid: true, effective_tier: tier, blocker: null, status: "VERIFIED_LEVEL" };
}

// P13 G1: Re-export unified Evidence Tier Ladder (E-T0..E-T5) alongside legacy E0-E5 helper.
export {
  TIERS as P13_EVIDENCE_TIERS,
  LEGACY_ALIASES as P13_LEGACY_TIER_ALIASES,
  normalizeTier as normalizeP13EvidenceTier,
  validateRecord as validateP13EvidenceRecord,
  highestActualTier as highestP13ActualTier,
  evaluateReleaseReadiness as evaluateP13ReleaseReadiness,
  STABLE_PROFILE_V4_2,
} from "./evidence-tiers.mjs";
