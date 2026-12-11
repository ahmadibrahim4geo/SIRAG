/* P09 Unified Evaluation Harness, V9 Test Accounting & CI SHA Verification,
 * Family Deduplication/Holdout Leakage Audit, Paired Skill-Lift & Multi-Axis Grading,
 * Runtime Observability Trace Validator, and Profile x Execution Mode Composition Matrix.
 * Covers P09-R01..R08, V5-R12/R13, ML-R07/R09, AW-R13/R14, V9-R07/R08/R09/R11/R15/R25,
 * V10-R33..R36, V9-T016..T021, V9-T023, V9-T027, V9-T034, AW-T034..T037, E25, E26, E28, V10-T097..T108.
 */
import { createHash } from "node:crypto";

const nonblank = v => typeof v === "string" && v.trim().length > 0;
const SHA256_RE = /^[a-f0-9]{64}$/;
const VALID_STATES = new Set(["PASS", "FAIL", "SKIP", "BLOCKED", "NOT_RUN", "XFAIL", "XPASS", "N_A"]);
const SKIP_TAXONOMY = new Set([
  "dependency_missing", "platform_mismatch", "optional_live_permission", "host_unavailable",
  "missing_fixture", "known_bug", "obsolete_duplicate", "policy_block", "other"
]);
const REQUIRED_CI_FIELDS = Object.freeze([
  "repo", "workflow_path", "workflow_revision", "run_id", "run_attempt", "event", "ref",
  "head_sha", "checkout_sha", "job_id", "matrix", "conclusion", "started_at", "completed_at",
  "artifact_digest", "test_ledger_digest", "url"
]);

/**
 * V9-R07 / V9-R08 / V9-B06 / V9-T016..T020 / V10-T105:
 * Compute truthful test accounting across 8 mutually exclusive states with retry deduplication,
 * separate executed vs applicable denominators, N/A on zero denominator, and critical-skip blocking.
 */
export function computeTestAccountingLedger(records = []) {
  // Deduplicate duplicate retry test_ids (V9-T018): keep final attempt, never multiply denominator
  const uniqueMap = new Map();
  let duplicateRetriesCollapsed = 0;
  for (const r of records) {
    if (!r || !nonblank(r.test_id)) continue;
    const state = String(r.state || "NOT_RUN").toUpperCase();
    if (!VALID_STATES.has(state)) throw Error(`Invalid test state '${state}' for ${r.test_id}`);
    if (uniqueMap.has(r.test_id)) duplicateRetriesCollapsed += 1;
    uniqueMap.set(r.test_id, { ...r, state });
  }

  const counts = { PASS: 0, FAIL: 0, SKIP: 0, BLOCKED: 0, NOT_RUN: 0, XFAIL: 0, XPASS: 0, N_A: 0 };
  const skipBacklog = [];
  const anomalies = [];
  let unjustifiedNa = 0;

  for (const r of uniqueMap.values()) {
    counts[r.state] += 1;
    if (r.state === "N_A" && (!nonblank(r.na_justification) || !nonblank(r.reviewer))) {
      unjustifiedNa += 1;
      anomalies.push(`UNJUSTIFIED_N_A:${r.test_id}`);
    }
    if (r.state === "XPASS") {
      // V9-T019: Unexpected XPASS must be inspected, never silently treated as PASS
      anomalies.push(`UNEXPECTED_XPASS_INSPECT_REQUIRED:${r.test_id}`);
    }
    if (r.state === "SKIP") {
      const cat = SKIP_TAXONOMY.has(r.skip_category) ? r.skip_category : "other";
      skipBacklog.push({
        test_id: r.test_id,
        skip_category: cat,
        severity: r.severity || "normal",
        reason: r.reason || "UNSPECIFIED",
        fix_owner: r.fix_owner || "UNASSIGNED",
        target_phase: r.target_phase || "P09"
      });
      if (r.severity === "critical") {
        // V9-T017: Missing critical dependency skip blocks full acceptance
        anomalies.push(`CRITICAL_SKIP_BLOCKS_FULL_ACCEPTANCE:${r.test_id}`);
      }
    }
  }

  const registeredUnique = uniqueMap.size;
  const justifiedNa = counts.N_A - unjustifiedNa;
  const applicable = registeredUnique - justifiedNa;
  const executed = counts.PASS + counts.FAIL + counts.XFAIL + counts.XPASS;

  // V9-T020: If denominator == 0 -> "N/A", NEVER "100%"
  const pct = (num, den) => (den <= 0 ? "N/A" : Number(((num / den) * 100).toFixed(2)));
  const fullAcceptanceBlocked = counts.FAIL > 0 || counts.XPASS > 0 || unjustifiedNa > 0 ||
    skipBacklog.some(s => s.severity === "critical") || counts.BLOCKED > 0 || counts.NOT_RUN > 0;

  return {
    schema_version: "1.0",
    registered_unique: registeredUnique,
    duplicate_retries_collapsed: duplicateRetriesCollapsed,
    applicable,
    executed,
    counts,
    pass_rate_all_pct: pct(counts.PASS, applicable),
    execution_coverage_pct: pct(executed, applicable),
    pass_rate_executed_pct: pct(counts.PASS, executed),
    skip_backlog: skipBacklog,
    anomalies,
    full_acceptance_blocked: fullAcceptanceBlocked
  };
}

/**
 * V9-R09 / V9-B07 / V9-T021 / V9-T023: Verify CI receipt matches exact candidate SHA and no required job skipped.
 */
export function verifyCiReceiptShaBinding(receipt = {}, candidateSha) {
  const issues = [];
  for (const f of REQUIRED_CI_FIELDS) {
    if (!Object.hasOwn(receipt, f)) issues.push(`MISSING_CI_FIELD:${f}`);
  }
  if (!nonblank(candidateSha) || receipt.checkout_sha !== candidateSha) {
    issues.push(`V9-T021_STALE_OR_MISMATCHED_CI_SHA:expected=${candidateSha},got=${receipt.checkout_sha}`);
  }
  if (receipt.conclusion !== "success") {
    issues.push(`CI_CONCLUSION_NOT_SUCCESS:${receipt.conclusion}`);
  }
  if (Array.isArray(receipt.required_jobs)) {
    for (const j of receipt.required_jobs) {
      if (j.conclusion !== "success") {
        // V9-T023: Skipped/failed required job blocks full acceptance even if top-level workflow green
        issues.push(`V9-T023_REQUIRED_JOB_NOT_SUCCESS:${j.name}=${j.conclusion}`);
      }
    }
  }
  return {
    status: issues.length ? "CI_RECEIPT_REJECTED" : "CI_RECEIPT_VERIFIED",
    candidate_sha: candidateSha ?? null,
    issues
  };
}

/**
 * P09-R02 / AW-R13 / AW-T034 / AW-T035: Detect cross-split family leakage & numeric-swap count inflation.
 */
export function auditFamilyDeduplicationAndSplits(cases = []) {
  const familySplits = new Map();
  const templateCounts = new Map();
  const contentHashes = new Set();
  const leakageViolations = [];
  let exactDuplicates = 0;

  for (const c of cases) {
    if (!c || !nonblank(c.case_id)) continue;
    const text = String(c.text || c.input || "");
    const h = createHash("sha256").update(text.normalize("NFC").trim()).digest("hex");
    if (contentHashes.has(h)) exactDuplicates += 1;
    contentHashes.add(h);

    const fam = c.parallel_family_id || c.family_id;
    const split = c.split || "train";
    if (fam) {
      if (!familySplits.has(fam)) familySplits.set(fam, new Set());
      familySplits.get(fam).add(split);
    }

    // AW-T035: Detect synthetic inflation where only numbers change across identical sentence templates
    const skeleton = text.normalize("NFC").replace(/\d+(?:[.,]\d+)?/g, "#").replace(/\s+/g, " ").trim().toLowerCase();
    templateCounts.set(skeleton, (templateCounts.get(skeleton) || 0) + 1);
  }

  for (const [fam, splits] of familySplits.entries()) {
    if (splits.size > 1) {
      leakageViolations.push({ family_id: fam, splits: [...splits].sort(), code: "AW-T034_CROSS_SPLIT_FAMILY_LEAKAGE" });
    }
  }
  const inflatedTemplates = [...templateCounts.entries()]
    .filter(([, cnt]) => cnt >= 5)
    .map(([tpl, count]) => ({ template_skeleton: tpl.slice(0, 80), count, code: "AW-T035_NUMERIC_VARIANT_INFLATION" }));

  return {
    status: (leakageViolations.length || inflatedTemplates.length || exactDuplicates > 0) ? "DEDUP_OR_SPLIT_VIOLATION" : "DEDUP_AND_SPLIT_PASS",
    total_cases: cases.length,
    unique_content_hashes: contentHashes.size,
    exact_duplicates: exactDuplicates,
    leakage_violations: leakageViolations,
    inflated_templates: inflatedTemplates
  };
}

/**
 * P09-R03..R05 / V10-R33 / V10-R35 / E25 / E26 / AW-T036 / AW-T037 / V9-T027 / V10-T097..T099 / V10-T103..T105:
 * Evaluate paired Skill-Lift trials (arms A..E), enforce identical baseline/treatment conditions,
 * reject averages hiding critical regressions, and strictly separate LLM/feedback from Human Gold.
 */
export function evaluatePairedSkillLiftExperiment(experiment = {}) {
  const issues = [];
  const arms = experiment.arms || {};
  if (experiment.unannounced_model_or_tool_change === true) {
    issues.push("V10-T098_CAUSAL_CLAIM_BLOCKED_CONFOUNDED_CONDITIONS");
  }
  if (experiment.baseline_deprived_of_tools === true) {
    issues.push("P09-R03_UNFAIR_BASELINE_TOOL_DEPRIVATION");
  }
  if (experiment.simulated_run === true && experiment.claimed_live_host_e2e === true) {
    issues.push("P09-R06_SIMULATED_RUN_CANNOT_CLAIM_LIVE_E2E");
  }

  // Reviewer & Gold honesty (AW-T036, V9-T027, E26, P14 §10.4 ج-1)
  const reviewerKind = String(experiment.reviewer_kind || "AUTOMATED").toUpperCase();
  let goldStatus = "NOT_CLAIMED";
  if (experiment.claimed_human_gold === true) {
    if (reviewerKind !== "INDEPENDENT_QUALIFIED_HUMAN") {
      goldStatus = "DEFERRED_ROADMAP";
      issues.push(reviewerKind === "USER_FEEDBACK"
        ? "E26_ANONYMOUS_USER_FEEDBACK_IS_NOT_HUMAN_GOLD"
        : "AW-T036_V9-T027_NON_HUMAN_OR_LLM_JUDGE_CANNOT_CERTIFY_HUMAN_GOLD");
    } else {
      goldStatus = "HUMAN_GOLD_VERIFIED";
    }
  }

  // Paired trials math + critical regression rejection (V10-T104)
  const pairs = Array.isArray(experiment.paired_trials) ? experiment.paired_trials : [];
  const deltas = pairs.map(p => Number(p.with_sirag_score) - Number(p.baseline_score));
  const criticalRegressions = pairs.filter(p => p.critical_regression === true);
  if (criticalRegressions.length > 0) {
    issues.push(`V10-T104_AVERAGE_MASKS_CRITICAL_REGRESSION:count=${criticalRegressions.length}`);
  }
  const n = deltas.length;
  const meanDelta = n ? deltas.reduce((a, b) => a + b, 0) / n : null;
  const sd = n > 1 ? Math.sqrt(deltas.reduce((acc, d) => acc + Math.pow(d - meanDelta, 2), 0) / (n - 1)) : 0;
  const halfWidth95 = n > 1 ? 1.96 * (sd / Math.sqrt(n)) : 0;

  return {
    status: issues.length ? "EXPERIMENT_REJECTED" : "EXPERIMENT_VALID_AUTOMATED",
    arms_declared: Object.keys(arms),
    n_pairs: n,
    mean_paired_delta: meanDelta === null ? null : Number(meanDelta.toFixed(4)),
    ci95_low: meanDelta === null ? null : Number((meanDelta - halfWidth95).toFixed(4)),
    ci95_high: meanDelta === null ? null : Number((meanDelta + halfWidth95).toFixed(4)),
    critical_regressions: criticalRegressions.length,
    reviewer_kind: reviewerKind,
    gold_status: goldStatus,
    breakdown_by_locale_domain_host: experiment.breakdown || null,
    issues
  };
}

/**
 * V10-R34 / V10-G16 / V10-T100..T102 / V9-T034: Validate runtime observability trace integrity.
 */
export function validateRuntimeObservabilityTrace(trace = {}) {
  const issues = [];
  const events = Array.isArray(trace.events) ? trace.events : [];
  if (!nonblank(trace.run_id) || events.length === 0) {
    issues.push("V10-T101_INCOMPLETE_OR_EMPTY_TRACE");
  }
  const serialized = JSON.stringify(events);
  if (/chain_of_thought|thought_process|<thinking>/i.test(serialized)) {
    issues.push("V10-G16_CHAIN_OF_THOUGHT_FORBIDDEN_IN_TRACE");
  }
  if (/ghp_[A-Za-z0-9]{15,}|AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{20,}/i.test(serialized)) {
    issues.push("V10-G16_SECRET_LEAK_IN_TRACE");
  }
  for (const ev of events) {
    for (const k of ["step_id", "event_type", "timestamp_utc", "decision_summary", "status"]) {
      if (!nonblank(String(ev?.[k] ?? ""))) issues.push(`V10-T101_MISSING_EVENT_FIELD:${k}`);
    }
    if (ev.fabricated === true) issues.push("V10-T101_FABRICATED_LOG_FORBIDDEN");
    if (ev.output_hash && !SHA256_RE.test(ev.output_hash)) issues.push("INVALID_OUTPUT_HASH");
  }
  // V10-T102: Short tasks must not produce bloated log files (> 100 KB for <= 5 steps)
  if (trace.is_short_task === true && Buffer.byteLength(serialized, "utf8") > 100_000) {
    issues.push("V10-T102_BLOATED_TRACE_ON_SHORT_TASK");
  }
  const tokensField = trace.tokenizer_available === true ? trace.tokens : "UNMEASURED";
  return {
    status: issues.length ? "TRACE_AUDIT_FAILED" : "TRACE_AUDIT_PASS",
    run_id: trace.run_id ?? null,
    event_count: events.length,
    bytes: Buffer.byteLength(serialized, "utf8"),
    tokens: tokensField,
    issues
  };
}

/**
 * V10-R36 / V10-T106..T108: Verify install profile x execution mode matrix parity & subagent honesty.
 */
export function evaluateProfileExecutionMatrix(entries = []) {
  const issues = [];
  const fullEntry = entries.find(e => e.profile === "FULL" && e.same_dependency_closure === true);
  const scopedEntry = entries.find(e => e.profile === "RESEARCH_SCOPED" && e.same_dependency_closure === true);
  if (fullEntry && scopedEntry) {
    if (fullEntry.permission_outcome !== scopedEntry.permission_outcome || fullEntry.task_outcome !== scopedEntry.task_outcome) {
      issues.push("V10-T106_FULL_AND_SCOPED_PARITY_MISMATCH");
    }
  }
  for (const e of entries) {
    if (e.execution_mode === "NATIVE_SUBAGENTS" && e.host_supports_subagents === false && e.status === "PASS") {
      issues.push("V10-T107_MISSING_SUBAGENT_HOST_CANNOT_CLAIM_SIMULATION_PASS");
    }
  }
  return {
    status: issues.length ? "PROFILE_MATRIX_FAILED" : "PROFILE_MATRIX_PASS",
    entries_checked: entries.length,
    issues
  };
}
