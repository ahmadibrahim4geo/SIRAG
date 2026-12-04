import test from "node:test";
import assert from "node:assert/strict";
import { createResearchPipeline, advancePipelineGate, buildLiteratureSynthesis, enforceAnalysisClaimGate } from "../../scripts/research_plan_orchestrator.mjs";

test("Phase 18-19: Mode P enforces ordered 13-stage gates, N11/N19 analysis-claim-gate, and metadata-only literature separation", () => {
  let p = createResearchPipeline({ topic: "Urban Flood Risk Modeling in Qena", degree_level: "master", language: "ar" });
  assert.throws(() => advancePipelineGate(p, "writing"), /Cannot advance gate 'writing'/);
  p = advancePipelineGate(p, "intake", { decision: "confirmed" });
  assert.equal(p.gates[0].status, "COMPLETED");
  assert.equal(p.gates[1].status, "IN_PROGRESS");

  // N11 & T6.4 analysis-claim-gate rejects ungrounded empirical numbers
  const blocked = enforceAnalysisClaimGate(
    [{ text: "سجلت المحطة زيادة بنسبة 24% دون سند أو معرف نتيجة.", claim_ids: [], result_ids: [] }],
    { claims_ledger: [], results_ledger: [] }
  );
  assert.equal(blocked.status, "CLAIM_GATE_BLOCKED");
  assert.equal(blocked.unsupported_count, 1);
  assert.equal(blocked.paragraphs[0].status, "UNSUPPORTED_DRAFT");

  const statement = "سجلت المحطة 24 مم وفق مخرج التحليل الموثق.";
  const paragraph = { text: statement, claim_inventory_reviewed: true, result_ids: ["RES-1"] };
  const result = { result_id: "RES-1", exact_claim: statement, qa_status: "PASS", run_id: "RUN-1",
    result_locator: "table:stations/row:1", artifact_sha256: "a".repeat(64),
    review_checks: Object.fromEntries(["coverage", "resolution", "time", "comparability", "bias", "leakage", "uncertainty"]
      .map(key => [key, { status: "PASS", evidence_locator: `qa:${key}` }])) };
  const check = (rows, evidence = result) => enforceAnalysisClaimGate(rows, { results_ledger: [evidence] });
  const grounded = check([paragraph]);
  assert.equal(grounded.status, "CLAIM_GATE_PASSED");
  assert.equal(grounded.scientific_acceptance, "NOT_RUN");
  assert.equal(check([{ ...paragraph, text: statement.replace("24", "29") }]).status, "CLAIM_GATE_BLOCKED");
  assert.equal(check([{ ...paragraph, text: statement + " وانخفضت الأمطار 10 مم." }]).status, "CLAIM_GATE_BLOCKED");
  assert.equal(check([paragraph], { ...result, review_checks: {} }).status, "CLAIM_GATE_BLOCKED");
  assert.equal(check([paragraph], { ...result, review_checks: { ...result.review_checks, leakage: { status: "NOT_APPLICABLE" } } }).status, "CLAIM_GATE_BLOCKED");
  const paperClaim = { claim_id: "CLM-1", exact_claim: statement, evidence: {
    exact_claim: statement, access: "FULL_TEXT", reviewed: true, locator: "p.3", passage: statement,
    evidence_summary: "The same station, measurement and unit match.", support_status: "SUPPORTED"
  } };
  const cited = { text: statement, claim_inventory_reviewed: true, claim_ids: ["CLM-1"] };
  assert.equal(enforceAnalysisClaimGate([cited], { claims_ledger: [paperClaim] }).status, "CLAIM_GATE_PASSED");
  assert.equal(enforceAnalysisClaimGate([cited], { claims_ledger: [{ ...paperClaim, evidence: { ...paperClaim.evidence, access: "ABSTRACT_ONLY" } }] }).status, "CLAIM_GATE_BLOCKED");

  // Phase 19 Literature synthesis flags English-only narrow searches and abstract-only limits
  const lit = buildLiteratureSynthesis({
    search_queries: [{ query: "flash flood Qena", language: "en" }],
    studies: [
      { study_id: "L1", title: "Wadi Flash Floods", year: 2022, access: "ABSTRACT_ONLY", method: "HEC-HMS" },
      { study_id: "L2", title: "Nile Basin Runoff", year: 2023, access: "FULL_TEXT", method: "SWAT", crs_or_resolution: "EPSG:32636" }
    ],
    declared_gaps: [{ gap_id: "G1", gap_type: "spatial", statement: "Sparse local sub-catchment calibration." }]
  });
  assert.equal(lit.studies[0].method, "UNVERIFIED_ABSTRACT_ONLY");
  assert.equal(lit.studies[1].method, "SWAT");
  assert.equal(lit.gaps[0].may_reflect_narrow_search, true);
});
