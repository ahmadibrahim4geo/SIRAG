import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";

import {
  approveResearchBlueprint,
  createResearchBlueprint,
  handOffBlueprintToResearch,
} from "../../core/role-router/research-blueprint.mjs";
import { auditActivationCompleteness } from "../../core/role-router/skill-control-plane.mjs";
import {
  REPO_ROOT,
  assertExecutableIntegration,
  buildExecutionAccountabilityReport,
  executeCompatibilityPreflight,
  executeLocalAdapterStage,
  executeRepositoryCatalogDiscovery,
  executeResearchLiteratureWithLra,
  inspectSkillAndIntegrationInventory,
  resolveModeStageExecutables,
} from "../../core/role-router/integration-bridge.mjs";
import { callMcpTool } from "../../scripts/sirag_mcp.mjs";

function makeApprovedHandoff({ network_approved = false, policy = "local_only", include_literature = true } = {}) {
  const bp = createResearchBlueprint({
    title: "Urban Heat & Vegetation Study in Nile Delta",
    kind: "paper",
    entry_state: "idea",
    aoi: "Nile Delta, Egypt",
    period: "2023-06 to 2023-08",
    objectives: [{ id: "OBJ-01", text: "Compare ERA5 air temperature and Sentinel-2 NDVI across Nile Delta cells" }],
    data_strategy: policy,
    network_approved,
  });
  const approved = approveResearchBlueprint(bp, { approver: "researcher", decision_note: "Approved for testing" });
  return handOffBlueprintToResearch(approved, { include_literature });
}

function makeStreamJsonResponse(obj, status = 200) {
  const bytes = Buffer.from(JSON.stringify(obj), "utf8");
  const stream = new ReadableStream({
    start(controller) {
      controller.enqueue(bytes);
      controller.close();
    },
  });
  return new Response(stream, {
    status,
    headers: { "content-type": "application/json", "content-length": String(bytes.length) },
  });
}

test("Inventory cleanly separates 61 instruction_file skills, 3 executable_tool integrations, and 13 reference_only integrations", () => {
  const inv = inspectSkillAndIntegrationInventory();
  assert.equal(inv.counts.internal_instruction_skills, 61);
  assert.equal(inv.counts.integration_directories_total, 16);
  assert.equal(inv.counts.executable_integrations, 3);
  assert.equal(inv.counts.reference_only_integrations, 13);
  assert.equal(inv.internal_skills.every(s => s.artifact_kind === "instruction_file"), true);

  const lra = inv.integrations.find(i => i.id === "literature-review-assistant");
  assert.equal(lra.artifact_kind, "executable_tool");
  assert.equal(lra.runtime_status, "AVAILABLE");

  // Reference-only integrations must NEVER be auto-executed
  assert.throws(() => assertExecutableIntegration("gis-development-skills"), /REFERENCE_ONLY_EXECUTION_FORBIDDEN/);
  assert.throws(() => assertExecutableIntegration("external-skills"), /REFERENCE_ONLY_EXECUTION_FORBIDDEN/);
  assert.throws(() => assertExecutableIntegration("atiaf"), /REFERENCE_ONLY_EXECUTION_FORBIDDEN/);
});

test("Scenario 1: Research literature stage runs LRA offline on local files with zero network calls", async () => {
  const handoff = makeApprovedHandoff({ policy: "local_only", network_approved: false });
  assert.equal(handoff.stage_integrations.literature_in_scope, true);
  assert.equal(handoff.stage_integrations.bound_executable_integrations.some(b => b.integration_id === "literature-review-assistant"), true);

  const tmpDir = mkdtempSync(path.join(os.tmpdir(), "sirag-local-lit-"));
  try {
    writeFileSync(path.join(tmpDir, "cairo_uhi_2024.txt"), "Cairo urban heat island study using ERA5 and station data.\n", "utf8");
    const res = await executeResearchLiteratureWithLra(handoff, {
      action: "local_inventory",
      folder: tmpDir,
      read_authorized: true,
    });
    assert.equal(res.status, "EXECUTED_PASS");
    assert.equal(res.receipt.status, "EXECUTED_PASS");
    assert.equal(res.receipt.stage_id, "data_and_evidence_gate");
    assert.equal(res.receipt.ledger_sha256, handoff.activation_ledger.ledger_sha256);
    assert.ok(res.receipt.artifact_sha256);
    assert.ok(res.lra_output);
  } finally {
    rmSync(tmpDir, { recursive: true, force: true });
  }
});

test("Scenario 2: External search without network approval is BLOCKED and makes ZERO network calls", async () => {
  const handoff = makeApprovedHandoff({ policy: "local_only", network_approved: false });
  let networkCalls = 0;
  const res = await executeResearchLiteratureWithLra(
    handoff,
    {
      action: "external_search",
      query: "urban heat island cairo",
      provider_id: "crossref",
      network_approved: false,
      query_contains_private_data: false,
    },
    {
      fetcher: async () => {
        networkCalls++;
        throw new Error("Network must never be called without explicit approval");
      },
    }
  );
  assert.equal(res.status, "BLOCKED_EXTERNAL");
  assert.equal(res.receipt.status, "BLOCKED_EXTERNAL");
  assert.equal(networkCalls, 0);
  assert.equal(res.network_calls_made, 0);
});

test("Scenario 3: External search with explicit permission runs real LRA discovery against controlled mock provider", async () => {
  const handoff = makeApprovedHandoff({ policy: "online_free_authorized", network_approved: true });
  let networkCalls = 0;
  const mockFetcher = async (url) => {
    networkCalls++;
    assert.equal(new URL(url).hostname, "api.crossref.org");
    return makeStreamJsonResponse({
      message: {
        "total-results": 1,
        items: [
          {
            DOI: "10.1000/cairo-uhi-2024",
            title: ["Cairo Urban Heat Island Comparison with ERA5"],
            author: [{ family: "Hassan", given: "Ali" }],
            published: { "date-parts": [[2024]] },
            "container-title": ["Geo Climate Journal"],
            type: "journal-article",
          },
        ],
      },
    });
  };

  const res = await executeResearchLiteratureWithLra(
    handoff,
    {
      action: "external_search",
      query: "urban heat island cairo",
      language: "en",
      provider_id: "crossref",
      limit: 5,
      max_pages: 1,
      network_approved: true,
      query_contains_private_data: false,
    },
    { fetcher: mockFetcher }
  );
  assert.equal(networkCalls, 1);
  assert.equal(res.status, "EXECUTED_PASS");
  assert.equal(res.receipt.status, "EXECUTED_PASS");
  assert.equal(res.lra_output.records.length, 1);
  assert.equal(res.lra_output.records[0].doi, "10.1000/cairo-uhi-2024");

  // Feeds directly into existing Activation Completeness Gate & Accountability Report
  const report = buildExecutionAccountabilityReport(handoff.activation_ledger, [
    ...handoff.initial_receipts,
    res.receipt,
  ]);
  const litRow = report.rows.find(r => r.stage_id === "data_and_evidence_gate");
  assert.equal(litRow.loaded, "literature-review-assistant");
  assert.notEqual(litRow.actually_executed, "NO");
});

test("Scenario 4: Unavailable LRA assistant reports honest BLOCKED_EXTERNAL and never fabricates EXECUTED_PASS", async () => {
  const handoff = makeApprovedHandoff({ policy: "local_only", network_approved: false });
  const missingRoot = path.join(os.tmpdir(), "nonexistent-lra-runtime-dir-xyz");
  const res = await executeResearchLiteratureWithLra(
    handoff,
    { action: "local_inventory", folder: os.tmpdir(), read_authorized: true },
    { lra_root: missingRoot }
  );
  assert.equal(res.status, "BLOCKED_EXTERNAL");
  assert.equal(res.receipt.status, "BLOCKED_EXTERNAL");
  assert.deepEqual(res.executed, []);
  assert.match(res.receipt.reason, /unavailable/i);
  assert.ok(res.receipt.remedy);

  // Verify auditActivationCompleteness records the blocker honestly without claiming execution
  const audit = auditActivationCompleteness(handoff.activation_ledger, [
    ...handoff.initial_receipts,
    res.receipt,
  ]);
  const stageEntry = audit.stages.find(s => s.stage_id === "data_and_evidence_gate");
  assert.equal(stageEntry.status, "BLOCKED_EXTERNAL");
});

test("Scenario 5 & 6: Standalone LRA CLI stays working, and compatibility-checks + repository-discovery run through MCP control plane", async () => {
  // Standalone LRA CLI check
  const lraPath = path.join(REPO_ROOT, "integrations", "literature-review-assistant", "scripts", "lra.mjs");
  const proc = spawnSync(process.execPath, [lraPath, "providers"], { encoding: "utf8", timeout: 15_000, windowsHide: true });
  assert.equal(proc.status, 0);
  const providers = JSON.parse(proc.stdout);
  assert.ok(providers.crossref && providers.europe_pmc);

  // compatibility-checks executable integration
  const pre = await executeCompatibilityPreflight(
    { id: "candidate-1", license: "MIT", license_verified: false, integration_mode: "REFERENCE_ONLY" },
    { security_review: "NOT_RUN" }
  );
  assert.equal(pre.status, "EXECUTED_PASS");
  assert.equal(pre.integration_id, "compatibility-checks");

  // repository-discovery executable integration
  const disc = await executeRepositoryCatalogDiscovery("geospatial");
  assert.equal(disc.status, "EXECUTED_PASS");
  assert.ok(disc.result.total_registry_entries > 0);
  assert.equal(disc.result.matches.every(m => m.auto_execute === false), true);

  // Exposed cleanly through existing 44-tool MCP surface
  const mcpInv = await callMcpTool("sirag_audit_academic_evidence", { spec: { action: "skill_integration_inventory" } });
  assert.equal(mcpInv.counts.internal_instruction_skills, 61);
  assert.equal(mcpInv.counts.executable_integrations, 3);
  assert.equal(mcpInv.counts.reference_only_integrations, 13);
  assert.equal(mcpInv.counts.local_executable_modules, 8);
  assert.equal(mcpInv.local_executable_modules.every(m => m.runtime_status === "AVAILABLE"), true);
});

test("Scenario 7: All 7 SIRAG modes resolve wired local adapters cleanly with zero reference_only auto-execution", async () => {
  const modes = ["research", "plan", "mix", "quick", "guided", "expert", "delegated"];
  for (const modeId of modes) {
    const resolved = resolveModeStageExecutables(modeId);
    assert.equal(resolved.mode_id, modeId);
    assert.equal(resolved.reference_auto_execution_forbidden, true);
    assert.equal(resolved.excluded_reference_only_ids.length, 13);
    const totalMods = resolved.stage_bindings.reduce((acc, s) => acc + s.local_executable_modules.length, 0);
    assert.ok(totalMods > 0, `Mode ${modeId} should bind at least one local executable module`);
  }

  // Verify via MCP surface as well
  const mcpRes = await callMcpTool("sirag_audit_academic_evidence", {
    spec: { action: "resolve_mode_executables", mode_id: "mix" },
  });
  assert.equal(mcpRes.mode_id, "mix");
  assert.equal(mcpRes.excluded_reference_only_ids.length, 13);

  // Execute live offline local-ocr-router probe & ecmwf-climate-eo-suite list_products
  const handoff = makeApprovedHandoff({ policy: "local_only", network_approved: false });
  const ocrRes = executeLocalAdapterStage(handoff.activation_ledger, {
    stage_id: "data_and_evidence_gate",
    module_id: "local-ocr-router",
    action: "probe",
  });
  assert.equal(ocrRes.status, "EXECUTED_PASS");
  assert.equal(ocrRes.receipt.status, "EXECUTED_PASS");
  assert.ok(Array.isArray(ocrRes.output.engines_ready));

  const ecmwfRes = executeLocalAdapterStage(handoff.activation_ledger, {
    stage_id: "data_and_evidence_gate",
    module_id: "ecmwf-climate-eo-suite",
    action: "list_products",
  });
  assert.equal(ecmwfRes.status, "EXECUTED_PASS");
  assert.ok(ecmwfRes.output.count >= 6);

  // Opt-in owner validator must block without explicit owner_opt_in=true
  const ownerBlocked = executeLocalAdapterStage(handoff.activation_ledger, {
    stage_id: "evidence_bound_drafting",
    module_id: "owner-project-file-validators",
    action: "climate_qc",
    payload: { records: [{ tmin_c: 10, tmax_c: 25, precip_mm: 2 }] },
  });
  assert.equal(ownerBlocked.status, "BLOCKED_EXTERNAL");
  assert.match(ownerBlocked.receipt.reason, /owner_opt_in/i);

  const ownerAllowed = executeLocalAdapterStage(handoff.activation_ledger, {
    stage_id: "evidence_bound_drafting",
    module_id: "owner-project-file-validators",
    action: "climate_qc",
    owner_opt_in: true,
    payload: { records: [{ tmin_c: 10, tmax_c: 25, precip_mm: 2 }] },
  });
  assert.equal(ownerAllowed.status, "EXECUTED_PASS");
  assert.equal(ownerAllowed.output.valid_count, 1);

  // Missing entrypoint emits honest BLOCKED_EXTERNAL (no phantom success)
  const missingEntry = executeLocalAdapterStage(
    handoff.activation_ledger,
    { stage_id: "data_and_evidence_gate", module_id: "local-ocr-router", action: "probe" },
    { repo_root: path.join(os.tmpdir(), "nonexistent-sirag-root-xyz") }
  );
  assert.equal(missingEntry.status, "BLOCKED_EXTERNAL");

  // Reference-only ID throws REFERENCE_ONLY_EXECUTION_FORBIDDEN
  assert.throws(
    () => executeLocalAdapterStage(handoff.activation_ledger, { stage_id: "data_and_evidence_gate", module_id: "mirsad", action: "probe" }),
    /REFERENCE_ONLY_EXECUTION_FORBIDDEN/
  );
});
