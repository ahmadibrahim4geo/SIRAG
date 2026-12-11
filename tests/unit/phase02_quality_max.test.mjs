import test from "node:test";
import assert from "node:assert/strict";
import {
  assessEvidenceTier,
  evaluateAxisGate,
  loadBranchCoverageCards,
  loadEvidenceTiers,
  loadQualityMaxAxes
} from "../../core/quality-gates/quality-max.mjs";

test("Phase 02 §2.1: Quality Max defines 20 axes with Q15=4,000 and total >=42,000 + 30 branch cards", () => {
  const axes = loadQualityMaxAxes();
  assert.equal(axes.axes.length, 20);
  const sum = axes.axes.reduce((s, a) => s + a.min_cases, 0);
  assert.equal(sum, 42000);
  const q15 = axes.axes.find(a => a.axis_id === "Q15");
  assert.equal(q15.min_cases, 4000);
  assert.equal(q15.sub_targets.analytical_technical, 2000);
  assert.equal(q15.sub_targets.independent_research, 2000);
  assert.equal(axes.independent_gold_status, "DEFERRED_ROADMAP");

  const cards = loadBranchCoverageCards();
  assert.equal(cards.branches.length, 30);
  for (const b of cards.branches) {
    assert.equal(b.diagnostic_batch_size, 200);
    assert.equal(b.target_max_cases, 2000);
  }
});

test("Phase 02 §2.2-2.3: Axis gates block skips, leaks, duplicates and self-certified E5", () => {
  const tiers = loadEvidenceTiers();
  assert.deepEqual(Object.keys(tiers.tiers), ["E-T0", "E-T1", "E-T2", "E-T3", "E-T4", "E-T5"]);

  const selfCert = assessEvidenceTier({ evidence_tier: "E5", human_expert_reviewed: false, native_tested: true });
  assert.equal(selfCert.valid, false);
  assert.equal(selfCert.blocker, "E5_REQUIRES_INDEPENDENT_HUMAN_EXPERT");
  assert.equal(selfCert.effective_tier, "E3");

  const validPass = evaluateAxisGate({
    axis_id: "Q01",
    unique_cases: 2000,
    duplicate_count: 0,
    leakage_count: 0,
    unexplained_failures: 0,
    critical_integrity_violations: 0,
    skipped_count: 0,
    buckets: {
      typical_valid: 700,
      boundary_missing: 400,
      intentional_failure: 400,
      realistic_synthetic: 300,
      adversarial_regression: 200
    }
  });
  assert.equal(validPass.automated_gate_status, "PASS");
  assert.equal(validPass.human_expert_e5_status, "DEFERRED_ROADMAP");

  const skippedGate = evaluateAxisGate({
    axis_id: "Q01",
    unique_cases: 2000,
    skipped_count: 1,
    buckets: { typical_valid: 700, boundary_missing: 400, intentional_failure: 400, realistic_synthetic: 300, adversarial_regression: 200 }
  });
  assert.equal(skippedGate.automated_gate_status, "PARTIAL");

  const leakGate = evaluateAxisGate({
    axis_id: "Q01",
    unique_cases: 2000,
    leakage_count: 1,
    buckets: { typical_valid: 700, boundary_missing: 400, intentional_failure: 400, realistic_synthetic: 300, adversarial_regression: 200 }
  });
  assert.equal(leakGate.automated_gate_status, "FAIL");
});
