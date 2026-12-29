import test from "node:test";
import assert from "node:assert/strict";
import { MCP_TOOLS, callMcpTool } from "../../scripts/sirag_mcp.mjs";
import { operations } from "../../scripts/operation_registry.mjs";

test("S0-S6 preserves canonical 45 MCP tools and rejects unknown actions explicitly without silent fallback", async () => {
  assert.ok(MCP_TOOLS.length >= 45);
  assert.equal(new Set(MCP_TOOLS.map(t => t.name)).size, MCP_TOOLS.length);
  await assert.rejects(
    () => callMcpTool("sirag_audit_academic_evidence", { spec: { action: "nonexistent_action_xyz" } }),
    /UNSUPPORTED_ACTION/
  );
  await assert.rejects(
    () => callMcpTool("sirag_review_flow", { spec: { action: "nonexistent_flow_action" } }),
    /UNSUPPORTED_ACTION/
  );
  await assert.rejects(
    () => callMcpTool("sirag_verify_reference", { spec: { action: "nonexistent_ref_action" } }),
    /UNSUPPORTED_ACTION/
  );
  await assert.rejects(
    () => callMcpTool("sirag_discover_geodata", { action: "nonexistent_geo_action" }),
    /UNSUPPORTED_ACTION/
  );
});

test("S1-S6 end-to-end MCP tool dispatch matches operation_registry across citation, paper-card, PRISMA, ECMWF, EO, stats, and goalpost guard", async () => {
  // S1 deep_search_plan
  const plan = await callMcpTool("sirag_audit_academic_evidence", {
    spec: { action: "deep_search_plan", topic: "Urban heat", aoi: "Cairo", method_terms: ["ERA5"], languages: ["ar", "en"] },
  });
  assert.ok(plan.query_plan_sha256);
  assert.equal(plan.query_plan_sha256, operations.deepSearchPlan({ topic: "Urban heat", aoi: "Cairo", method_terms: ["ERA5"], languages: ["ar", "en"] }).query_plan_sha256);

  // S2 citation_expansion + paper_card_verify
  const map = await callMcpTool("sirag_audit_academic_evidence", {
    spec: {
      action: "citation_expansion",
      seeds: ["A"],
      works: [{ id: "A", title: "Seed", references: ["B"] }, { id: "B", title: "Ref", references: [] }],
    },
  });
  assert.equal(map.reading_map.A1_compared_and_backward[0].id, "B");

  const cardRes = await callMcpTool("sirag_audit_academic_evidence", {
    spec: {
      action: "paper_card_verify",
      source_markdown: "<!-- page: 1 -->\nAir temperature rose from 26.1 to 27.4 degC.",
      card: {
        paper: "p.md",
        claims: [{ id: "c1", claim: "Rose from 26.1 to 27.4 degC (delta 1.3).", evidence: [{ page: 1, quote: "rose from 26.1 to 27.4 degC", numbers: ["26.1", "27.4"] }], derived_numbers: [{ value: "1.3", from: "27.4 - 26.1" }] }],
      },
    },
  });
  assert.equal(cardRes.results[0].status, "verified");

  // S3 bib_lint + knowledge_graph
  const lint = await callMcpTool("sirag_verify_reference", {
    spec: { action: "bib_lint", bib_text: "@article{k1, title={T}, author={A}, journal={J}, year={2024}}" },
  });
  assert.equal(lint.clean, true);

  const kg = await callMcpTool("sirag_audit_academic_evidence", {
    spec: { action: "knowledge_graph", records: [{ id: "p1", title: "P1", cites: [] }, { id: "p2", title: "P2", cites: ["p1"] }] },
  });
  assert.equal(kg.analysis.in_degree["paper:p1"], 1);

  // S4 PRISMA flow render
  const prisma = await callMcpTool("sirag_review_flow", {
    spec: {
      action: "prisma_flow_render",
      prisma_spec: {
        identification: { databases: 6, registers: 0 },
        removed_before_screening: { duplicates: 1 },
        screening: { records_screened: 5, records_excluded: 2, reports_sought: 3, reports_not_retrieved: 1, reports_assessed: 2, reports_excluded_reasons: {} },
        included: { reports_included: 2, studies_included: 1 },
        search_log: [{ source: "OpenAlex", platform: "API", query: "Cairo UHI", date_run: "2026-12-19", hits: 6 }],
      },
    },
  });
  assert.equal(prisma.status, "VALID_PRISMA_2020");

  // S5 ECMWF study_request + CRS guard + EO GSD gate
  const receipt = await callMcpTool("sirag_discover_geodata", {
    action: "study_request",
    request: { schema_version: "1.0", kind: "study_request", study_id: "DELTA-01", revision: 1, mode: "plan_only" },
  });
  assert.equal(receipt.status, "NOT_RUN");

  const crs = await callMcpTool("sirag_geo_execute", {
    action: "crs_measurement_guard",
    request: { action: "utm_epsg", lon: 31.2357, lat: 30.0444 },
  });
  assert.equal(crs.epsg, "EPSG:32636");

  const gsd = await callMcpTool("sirag_geo_execute", {
    action: "eo_calibration_detection",
    request: { action: "gsd_gate", object_type: "tree_crown", image_gsd_m: 10.0 },
  });
  assert.equal(gsd.status, "UNSUITABLE_RESOLUTION_TOO_COARSE");

  // S6 stats assumptions + units AST + goalpost guard + AI failure modes
  const st = await callMcpTool("sirag_numeric_consistency", {
    action: "stat_assumptions",
    payload: { groups: [[1, 1, 1, 1, 1, 2, 100], [2, 2, 2, 2, 2, 3, 250]] },
  });
  assert.equal(st.recommended_test, "mann_whitney_u");

  const un = await callMcpTool("sirag_numeric_consistency", {
    action: "audit_units",
    payload: { python_source: "x = temp_k - temp_c\n" },
  });
  assert.equal(un.clean, false);

  const gp = await callMcpTool("sirag_audit_academic_evidence", {
    spec: {
      action: "re_review_goalpost_guard",
      frozen_rubric_ids: ["R1"],
      commitments: [{ id: "C1", priority: "must_fix", status: "resolved", edit_locator: "Sec 2", recheck_evidence: "OK" }],
    },
  });
  assert.equal(gp.status, "RE_REVIEW_VERIFIED");
});
