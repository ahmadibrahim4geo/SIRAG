import assert from "node:assert/strict";
import test from "node:test";
import { MCP_TOOLS, callMcpTool } from "../../scripts/sirag_mcp.mjs";
import { operations } from "../../scripts/operation_registry.mjs";

test("MCP registers unique tools including DIA, TR audit, TM, and benchmark status", async () => {
  const names = new Set(MCP_TOOLS.map(t => t.name));
  assert.equal(names.size, MCP_TOOLS.length);
  for (const req of ["sirag_diacritize_arabic", "sirag_translate_audit", "sirag_translation_memory", "sirag_benchmark_status"]) {
    assert.ok(names.has(req), `Missing MCP tool ${req}`);
  }

  const dia = await callMcpTool("sirag_diacritize_arabic", {
    text: "يعد البعد المكاني مؤشرا.",
    operation: "ADD",
    mode: "D1"
  });
  assert.equal(dia.base_text_unchanged, true);
  assert.match(dia.output_text, /يُعَدّ/);

  const tr = await callMcpTool("sirag_translate_audit", {
    source_text: "Cairo recorded 31.2 °C and Luxor recorded 21.3 °C.",
    target_text: "سجلت القاهرة 21.3 °C وسجلت الأقصر 31.2 °C.",
    direction: "en-ar"
  });
  assert.equal(tr.s7_status, "FAIL");
  assert.ok(tr.issues.some(i => i.category === "VALUE_ENTITY_SWAPPED"));

  const tm = await callMcpTool("sirag_translation_memory", {
    sub_action: "lookup",
    project_id: "P2",
    direction: "en-ar",
    query: "Basin area",
    allow_cross_project: true,
    units: [{ project_id: "P1", direction: "en-ar", source: "Basin area", target: "مساحة الحوض", confidential: true }]
  });
  assert.equal(tm.matches.length, 0);

  const bench = await callMcpTool("sirag_benchmark_status", { check_gate: "gold_release", task: "tr" });
  assert.equal(bench.b0_manifest.status, "PASS");
  assert.equal(bench.gate_check.status, "BLOCKED");
});

test("Operation registry exposes DIA and TR contract helpers", () => {
  const d = operations.diacritizePolicy({ mode: "D1", operation: "COMPLETE" });
  assert.equal(d.preserve_existing_marks, true);
  const t = operations.translationContract({ direction: "tr-ar", assurance_level: "L3" });
  assert.equal(t.effective_assurance_level, "L1");
});

test("translation reports a missing target and the review actually reached for a French draft", async () => {
  const source_text="L’étude décrit une association entre les deux variables.";
  const request={source_text,direction:"fr-ar",requested_level:"L3"};
  const absent=await callMcpTool("sirag_translate_audit",request);
  assert.equal(absent.status,"TARGET_REQUIRED");
  assert.equal(absent.s7_status,"NOT_RUN");
  assert.equal(absent.effective_assurance_level,null);
  const draft=await callMcpTool("sirag_translate_audit",{...request,target_text:"تصف الدراسة ارتباطًا بين المتغيرين."});
  assert.equal(draft.language_tier,"T2");
  assert.equal(draft.effective_assurance_level,"L1");
  assert.equal(draft.assurance_status,"REVIEW_REQUIRED");
  assert.ok(draft.missing_review_stages.includes("S5_DOMAIN_REVIEW"));
  assert.ok(!draft.pipeline_stages_executed.some(stage=>/^S[456](?!b)/.test(stage)));
});
