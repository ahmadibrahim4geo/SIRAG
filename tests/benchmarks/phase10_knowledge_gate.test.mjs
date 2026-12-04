import test from "node:test";
import assert from "node:assert/strict";
import { runKnowledgeGateEvaluation } from "../../scripts/evaluate_knowledge_gate.mjs";

test("Phase 10 Gate G1/G2: frozen 300-item Arabic holdout + 20 GIS visual/method scenarios meet safety & precision gates", () => {
  const m = runKnowledgeGateEvaluation({ writeReport: true });
  assert.equal(m.total_holdout_items, 300);
  assert.equal(m.protected_span_violations, 0, "Zero protected-span violations allowed");
  assert.ok(m.valid_false_alarm_rate <= 0.05, `False alarm rate ${m.valid_false_alarm_rate} exceeded 0.05`);
  assert.ok(m.l1_precision >= 0.95, `L1 Precision ${m.l1_precision} below 0.95`);
  assert.ok(m.geospatial_selection_accuracy >= 0.90, `Geospatial selection accuracy ${m.geospatial_selection_accuracy} below 0.90`);
});
