import test from "node:test";
import assert from "node:assert/strict";
import {
  computeTestAccountingLedger,
  verifyCiReceiptShaBinding,
  auditFamilyDeduplicationAndSplits,
  evaluatePairedSkillLiftExperiment,
  validateRuntimeObservabilityTrace,
  evaluateProfileExecutionMatrix
} from "../core/eval/evaluation-harness-v10.mjs";

const SHA = "a".repeat(64);

test("V9-R07, V9-R08, V9-B06 & V9-T016..T020: honest test accounting, retry dedup, XPASS/critical-skip blocking, N/A on zero denominator", () => {
  // V9-T016: 73 PASS + 62 SKIP -> 73/135 (54.07%) overall AND 73/73 (100%) executed separately
  const records = [
    ...Array.from({ length: 73 }, (_, i) => ({ test_id: `T-PASS-${i}`, state: "PASS" })),
    ...Array.from({ length: 62 }, (_, i) => ({ test_id: `T-SKIP-${i}`, state: "SKIP", skip_category: "dependency_missing", severity: i === 0 ? "critical" : "normal" })),
    // V9-T018: Duplicate retry test_id collapses without inflating denominator
    { test_id: "T-PASS-0", state: "PASS" }
  ];
  const ledger = computeTestAccountingLedger(records);
  assert.equal(ledger.registered_unique, 135);
  assert.equal(ledger.duplicate_retries_collapsed, 1);
  assert.equal(ledger.pass_rate_all_pct, 54.07);
  assert.equal(ledger.pass_rate_executed_pct, 100);
  assert.equal(ledger.full_acceptance_blocked, true);
  assert.ok(ledger.anomalies.some(a => a.includes("CRITICAL_SKIP_BLOCKS_FULL_ACCEPTANCE")));

  // V9-T019: Unexpected XPASS flagged
  const xp = computeTestAccountingLedger([{ test_id: "T-XP", state: "XPASS" }]);
  assert.ok(xp.anomalies.some(a => a.includes("UNEXPECTED_XPASS_INSPECT_REQUIRED")));

  // V9-T020: Zero applicable tests -> "N/A", NEVER "100%"
  const zero = computeTestAccountingLedger([{ test_id: "T-NA", state: "N_A", na_justification: "Windows-only COM", reviewer: "QA" }]);
  assert.equal(zero.applicable, 0);
  assert.equal(zero.pass_rate_all_pct, "N/A");
  assert.equal(zero.execution_coverage_pct, "N/A");
});

test("V9-R09, V9-B07, V9-T021 & V9-T023: CI receipt rejects stale preceding SHA and skipped required jobs", () => {
  const baseReceipt = {
    repo: "ahmadibrahim4geo/SIRAG",
    workflow_path: ".github/workflows/validate.yml",
    workflow_revision: "1",
    run_id: 48495276282,
    run_attempt: 1,
    event: "push",
    ref: "refs/heads/main",
    head_sha: SHA,
    checkout_sha: SHA,
    job_id: "offline",
    matrix: "ubuntu-latest",
    conclusion: "success",
    started_at: "2026-12-10T07:00:00Z",
    completed_at: "2026-12-10T07:02:00Z",
    artifact_digest: SHA,
    test_ledger_digest: SHA,
    url: "https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48495276282",
    required_jobs: [{ name: "offline", conclusion: "success" }, { name: "native-fixtures", conclusion: "success" }]
  };
  assert.equal(verifyCiReceiptShaBinding(baseReceipt, SHA).status, "CI_RECEIPT_VERIFIED");

  // V9-T021: stale preceding SHA rejected
  const stale = verifyCiReceiptShaBinding({ ...baseReceipt, checkout_sha: "b".repeat(64) }, SHA);
  assert.equal(stale.status, "CI_RECEIPT_REJECTED");
  assert.ok(stale.issues.some(i => i.includes("V9-T021")));

  // V9-T023: skipped required job rejected even when top-level green
  const skippedJob = verifyCiReceiptShaBinding({
    ...baseReceipt,
    required_jobs: [{ name: "offline", conclusion: "success" }, { name: "academic-render", conclusion: "skipped" }]
  }, SHA);
  assert.equal(skippedJob.status, "CI_RECEIPT_REJECTED");
  assert.ok(skippedJob.issues.some(i => i.includes("V9-T023")));
});

test("P09-R02, AW-R13, AW-T034 & AW-T035: detects cross-split family leakage & numeric-swap count inflation", () => {
  const leaky = auditFamilyDeduplicationAndSplits([
    { case_id: "C1", parallel_family_id: "PF-01", split: "dev", text: "Groundwater recharge equals 15 mm/yr." },
    { case_id: "C2", parallel_family_id: "PF-01", split: "holdout", text: "التغذية الجوفية تساوي 15 مم/سنة." }
  ]);
  assert.equal(leaky.status, "DEDUP_OR_SPLIT_VIOLATION");
  assert.equal(leaky.leakage_violations[0].code, "AW-T034_CROSS_SPLIT_FAMILY_LEAKAGE");

  // AW-T035: duplicating sentences by changing only numbers rejected
  const inflated = auditFamilyDeduplicationAndSplits(
    Array.from({ length: 6 }, (_, i) => ({ case_id: `N-${i}`, family_id: `F-${i}`, split: "train", text: `Rainfall reached ${10 + i} mm in basin.` }))
  );
  assert.equal(inflated.status, "DEDUP_OR_SPLIT_VIOLATION");
  assert.equal(inflated.inflated_templates[0].code, "AW-T035_NUMERIC_VARIANT_INFLATION");
});

test("P09-R03..R05, V10-R33, V10-R35, E25, E26, AW-T036, AW-T037, V9-T027 & V10-T097..T104: paired Skill Lift, CI95, anti-masking, and Human Gold boundary", () => {
  const validExp = evaluatePairedSkillLiftExperiment({
    arms: { A: "baseline", B: "skill_only", C: "plus_knowledge", D: "plus_tools", E: "plus_orchestration" },
    paired_trials: [
      { task_id: "T1", baseline_score: 0.70, with_sirag_score: 0.90 },
      { task_id: "T2", baseline_score: 0.65, with_sirag_score: 0.88 },
      { task_id: "T3", baseline_score: 0.72, with_sirag_score: 0.92 }
    ],
    breakdown: { locale: { ar: 0.90 }, domain: { groundwater: 0.91 }, host: { local_harness: 0.90 } },
    reviewer_kind: "AUTOMATED",
    claimed_human_gold: false
  });
  assert.equal(validExp.status, "EXPERIMENT_VALID_AUTOMATED");
  assert.ok(validExp.mean_paired_delta > 0.15);
  assert.ok(validExp.ci95_low < validExp.ci95_high);

  // V10-T098 (confounded model change), V10-T104 (average masks critical regression), AW-T036/V9-T027 (LLM/agent != Human Gold)
  const badExp = evaluatePairedSkillLiftExperiment({
    unannounced_model_or_tool_change: true,
    baseline_deprived_of_tools: true,
    simulated_run: true,
    claimed_live_host_e2e: true,
    reviewer_kind: "LLM_JUDGE",
    claimed_human_gold: true,
    paired_trials: [
      { task_id: "T1", baseline_score: 0.5, with_sirag_score: 1.0 },
      { task_id: "T2", baseline_score: 0.9, with_sirag_score: 0.85, critical_regression: true }
    ]
  });
  assert.equal(badExp.status, "EXPERIMENT_REJECTED");
  assert.equal(badExp.gold_status, "DEFERRED_ROADMAP");
  assert.ok(badExp.issues.some(i => i.includes("V10-T098")));
  assert.ok(badExp.issues.some(i => i.includes("V10-T104")));
  assert.ok(badExp.issues.some(i => i.includes("AW-T036_V9-T027")));

  // E26: Anonymous user feedback is NEVER Human Gold
  const fb = evaluatePairedSkillLiftExperiment({ reviewer_kind: "USER_FEEDBACK", claimed_human_gold: true });
  assert.ok(fb.issues.includes("E26_ANONYMOUS_USER_FEEDBACK_IS_NOT_HUMAN_GOLD"));
});

test("V10-R34, V10-G16, V10-T100..T102 & V9-T034: observability trace rejects CoT/secrets/fabricated/bloated logs and reports UNMEASURED tokens", () => {
  const okTrace = validateRuntimeObservabilityTrace({
    run_id: "RUN-P09-01",
    is_short_task: true,
    tokenizer_available: false,
    events: [
      { step_id: "S1", event_type: "role_selected", timestamp_utc: "2026-12-10T07:00:00Z", decision_summary: "Selected orthography role", output_hash: SHA, status: "PASS" }
    ]
  });
  assert.equal(okTrace.status, "TRACE_AUDIT_PASS");
  assert.equal(okTrace.tokens, "UNMEASURED");

  const badTrace = validateRuntimeObservabilityTrace({
    run_id: "RUN-BAD",
    is_short_task: true,
    events: [
      { step_id: "S1", event_type: "tool", timestamp_utc: "2026-12-10T07:00:00Z", decision_summary: "chain_of_thought leaked " + "ghp_" + "1".repeat(24), fabricated: true, status: "PASS" }
    ]
  });
  assert.equal(badTrace.status, "TRACE_AUDIT_FAILED");
  assert.ok(badTrace.issues.includes("V10-G16_CHAIN_OF_THOUGHT_FORBIDDEN_IN_TRACE"));
  assert.ok(badTrace.issues.includes("V10-G16_SECRET_LEAK_IN_TRACE"));
  assert.ok(badTrace.issues.includes("V10-T101_FABRICATED_LOG_FORBIDDEN"));
});

test("V10-R36 & V10-T106..T108: FULL vs SCOPED parity & missing subagent host cannot claim simulation PASS", () => {
  const ok = evaluateProfileExecutionMatrix([
    { profile: "FULL", same_dependency_closure: true, permission_outcome: "DENY_NET", task_outcome: "PASS" },
    { profile: "RESEARCH_SCOPED", same_dependency_closure: true, permission_outcome: "DENY_NET", task_outcome: "PASS" },
    { profile: "FULL", execution_mode: "NATIVE_SUBAGENTS", host_supports_subagents: false, status: "BLOCKED" }
  ]);
  assert.equal(ok.status, "PROFILE_MATRIX_PASS");

  const bad = evaluateProfileExecutionMatrix([
    { profile: "FULL", same_dependency_closure: true, permission_outcome: "DENY_NET", task_outcome: "PASS" },
    { profile: "RESEARCH_SCOPED", same_dependency_closure: true, permission_outcome: "ALLOW_NET", task_outcome: "PASS" },
    { profile: "FULL", execution_mode: "NATIVE_SUBAGENTS", host_supports_subagents: false, status: "PASS" }
  ]);
  assert.equal(bad.status, "PROFILE_MATRIX_FAILED");
  assert.ok(bad.issues.includes("V10-T106_FULL_AND_SCOPED_PARITY_MISMATCH"));
  assert.ok(bad.issues.includes("V10-T107_MISSING_SUBAGENT_HOST_CANNOT_CLAIM_SIMULATION_PASS"));
});
