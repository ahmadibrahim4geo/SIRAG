import test from "node:test";
import assert from "node:assert/strict";
import { validateP13EvidenceRecord, evaluateP13ReleaseReadiness, STABLE_PROFILE_V4_2 } from "../core/quality-gates/quality-max.mjs";
import { summarizePointOfUseDecisions } from "../scripts/export_point_of_use_metrics.mjs";

test("G1: quality-max.mjs re-exports P13 evidence tier ladder and blocks AI human-tier claims", () => {
  const bad = validateP13EvidenceRecord({
    tier: "INDEPENDENT_HUMAN_REVIEWED",
    actor: { kind: "ai" },
    evidence_locator: "receipt.json",
    tool_version: "4.1.0",
    input_sha256: "abc",
  });
  assert.equal(bad.ok, false);
  const ok = validateP13EvidenceRecord({
    tier: "EXTERNAL_GOLD_EVALUATED",
    actor: { kind: "ai" },
    evidence_locator: "receipt_WP-14.json",
    tool_version: "4.1.0",
    input_sha256: "abc",
  });
  assert.equal(ok.ok, true);
  assert.ok(STABLE_PROFILE_V4_2["S3-WP14-retraction"]);
  const r = evaluateP13ReleaseReadiness({}, { g: "SOURCE_ATTESTED" });
  assert.equal(r.ready, false);
});

test("G5: point-of-use decision exporter aggregates acceptance rates and suppresses small cells (<5)", () => {
  const rows = [
    { capability: "acr", decision: "ACCEPT" },
    { capability: "acr", decision: "ACCEPT" },
    { capability: "acr", decision: "ACCEPT" },
    { capability: "acr", decision: "REJECT" },
    { capability: "acr", decision: "DEFER" },
    { capability: "dia", decision: "ACCEPT" },
    { capability: "dia", decision: "REJECT" },
  ];
  const res = summarizePointOfUseDecisions(rows, { minCellSize: 5 });
  assert.equal(res.tier, "POINT_OF_USE_ACCEPTED");
  assert.equal(res.capabilities.acr.status, "AGGREGATED");
  assert.equal(res.capabilities.acr.acceptance_rate, 0.75);
  assert.equal(res.capabilities.dia.status, "SUPPRESSED_SMALL_CELL");
});
