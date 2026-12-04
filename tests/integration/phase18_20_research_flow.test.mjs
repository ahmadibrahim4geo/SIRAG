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

  const grounded = enforceAnalysisClaimGate(
    [{ text: "سجلت المحطة 24 مم وفق مخرج التحليل الموثق.", claim_ids: ["CLM-1"], result_ids: ["RES-1"] }],
    { claims_ledger: [{ claim_id: "CLM-1", verified: true }], results_ledger: [{ result_id: "RES-1", qa_status: "PASS" }] }
  );
  assert.equal(grounded.status, "CLAIM_GATE_PASSED");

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
