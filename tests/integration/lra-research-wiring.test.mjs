import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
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
import { literatureThemeFixture } from "../../integrations/literature-review-assistant/tests/fixtures.mjs";
import { digest } from "../../integrations/literature-review-assistant/scripts/contracts.mjs";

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

test("Research and direct literature routes produce the same appraised and cited theme", async () => {
  const spec = literatureThemeFixture();
  const handoff = makeApprovedHandoff();
  const run = await callMcpTool("sirag_audit_academic_evidence", {
    spec: { action: "research_lra_stage", handoff, request: { action: "theme", spec } },
  });
  assert.equal(run.status, "EXECUTED_PASS");
  assert.equal(run.receipt.stage_id, "data_and_evidence_gate");
  assert.equal(run.lra_output.blueprint_sha256, handoff.approved_blueprint_sha256);
  assert.equal(run.lra_output.decision.objective_id, "OBJ-01");

  const direct = await callMcpTool("sirag_audit_academic_evidence", { spec: { action: "literature_theme", theme: spec } });
  const cli = spawnSync(process.execPath, [path.join(REPO_ROOT, "integrations/literature-review-assistant/scripts/lra.mjs"), "theme", "-"], {
    input: JSON.stringify({ spec }), encoding: "utf8",
  });
  assert.equal(cli.status, 0, cli.stderr);
  const { blueprint_sha256, ...sharedOutput } = run.lra_output;
  assert.deepEqual(sharedOutput, direct);
  assert.deepEqual(JSON.parse(cli.stdout), direct);
  assert.match(direct.markdown, /https:\/\/doi\.org\/10\.0000\/sirag-synthetic-a/u);
  assert.match(direct.markdown, /https:\/\/example\.org\/sirag-synthetic-b/u);
  assert.doesNotMatch(direct.markdown, /synthetic-c/u);
  assert.equal(direct.claims[0].evidence[1].stance, "contradicts");
  assert.equal(direct.claims[0].evidence[0].locator, "ص 4، النتائج");
  assert.equal(direct.study_rows[2].status, "NO_REVIEWED_CLAIM_LINK");

  for (const draft_text of [direct.paragraph.text + " وتنجح الطريقة في كل الأقاليم.", direct.paragraph.text.replace("بانخفاض", "بارتفاع")]) {
    const blocked = await executeResearchLiteratureWithLra(handoff, { action: "theme", spec: { ...spec, draft_text } });
    assert.equal(blocked.status, "PARTIAL");
    assert.equal(blocked.receipt, null);
    assert.equal(blocked.lra_output.markdown, null);
    assert.ok(blocked.lra_output.issues.some(issue => issue.code === "THEME_DRAFT_DOES_NOT_MATCH_REVIEWED_TEXT"));
  }
  await assert.rejects(executeResearchLiteratureWithLra(handoff, { action: "theme", spec: { ...spec, objective_id: "OUT-OF-SCOPE" } }), /approved Research objective/u);
});

test("Both literature routes create versioned project packages with the same geographic contract", async () => {
  const root = mkdtempSync(path.join(os.tmpdir(),"sirag-literature-package-"));
  try {
    const spec = literatureThemeFixture();
    const first = spec.ledger.claims[0].evidence[0];
    const naturalEarth = JSON.parse(readFileSync(new URL("../fixtures/natural-earth-countries.geojson",import.meta.url),"utf8"));
    const egypt = naturalEarth.features.find(row => row.properties.ADM0_A3 === "EGY");
    const delivery = {project_root:root, contract:{project_root:root,source_policy:"PROVIDED_ONLY",network_policy:"DENY",
      mode:"EXECUTE_LOCAL",permissions:{write:true}}, study_locations:[
      {...first,basis:"study-area",scope:"international",countries:["EG","IN","US","CN","ZA","SA"],reviewed:true},
      {...first,basis:"study-area",scope:"site",countries:["EG"],reviewed:true,geometry_reviewed:true,
        geometry_source:"synthetic known-answer coordinates",crs:"EPSG:4326",geometry:{type:"Point",coordinates:[31,30]}},
      {...first,basis:"author-affiliation",scope:"country",countries:["FR"],reviewed:true},
      {...first,basis:"study-area",scope:"area",countries:["EG"],reviewed:true,geometry_reviewed:true,
        geometry_source:"synthetic invalid CRS fixture",crs:"UNKNOWN",geometry:egypt.geometry},
    ],basemap:{source:"Natural Earth v5.1.2 repository test excerpt",license:"Public domain",scale:"1:110,000,000",
      crs:"EPSG:4326",approved_for_local_package:true,initial_view:"world",
      features:[{country:"EG",geometry:egypt.geometry},{country:null,geometry:egypt.geometry}],
      rivers:[{geometry:{type:"LineString",coordinates:[[31,24],[31,31]]}}],
      lakes:[{geometry:{type:"Polygon",coordinates:[[[30,24],[32,24],[32,25],[30,25],[30,24]]]}}]}};
    const direct = await callMcpTool("sirag_audit_academic_evidence",{allow_temp:true,
      spec:{action:"literature_theme",theme:spec,package:delivery}});
    const researcher = await callMcpTool("sirag_audit_academic_evidence",{allow_temp:true,
      spec:{action:"research_lra_stage",handoff:makeApprovedHandoff(),request:{action:"theme",spec,package:delivery}}});
    assert.equal(researcher.status,"EXECUTED_PASS");
    assert.notEqual(direct.package.folder,researcher.lra_output.package.folder);
    const load = (out,name) => readFileSync(path.join(root,out.package.folder,name));
    const packet = JSON.parse(load(direct,"review-record.json"));
    assert.deepEqual(packet.geography.countries.map(country=>country.code),["CN","EG","IN","SA","US","ZA"]);
    assert.equal(packet.geography.study_areas[0].coverage[0].geometry,null);
    assert.equal(packet.geography.study_areas[2].status,"UNVERIFIED");
    assert.equal(packet.geography.issues[0].code,"UNVERIFIED_STUDY_AREA");
    assert.equal(packet.geography.issues[1].code,"GEOMETRY_NOT_MAPPED");
    assert.deepEqual(JSON.parse(load(direct,"study-coverage.geojson")).features.map(row=>row.geometry),[{type:"Point",coordinates:[31,30]}]);
    assert.equal(packet.geography.basemap.features[0].country,"EG");
    assert.equal(packet.geography.basemap.features[1].country,null);
    assert.equal(packet.geography.basemap.initial_view,"world");
    assert.equal(packet.geography.basemap.rivers[0].geometry.type,"MultiLineString");
    assert.equal(packet.geography.basemap.lakes[0].geometry.type,"Polygon");
    assert.deepEqual(JSON.parse(load(researcher.lra_output,"review-record.json")),packet);
    for (const [name, sha] of Object.entries(JSON.parse(load(direct,"manifest.json")).files)) assert.equal(digest(load(direct,name)),sha);
    assert.match(load(direct,"index.html").toString(),/Study cards/u);
    const failed = await callMcpTool("sirag_audit_academic_evidence",{allow_temp:true,
      spec:{action:"literature_theme",theme:{...spec,draft_text:"Unsupported prose."},package:delivery}});
    assert.equal(failed.status,"PARTIAL");
    assert.equal(readdirSync(path.join(root,"Literature_Review")).length,2);
  } finally { rmSync(root,{recursive:true,force:true}); }
});

test("Source-copy rights and exact consent are checked before any retrieval", async () => {
  const root = mkdtempSync(path.join(os.tmpdir(),"sirag-literature-consent-"));
  try {
    const spec = literatureThemeFixture();
    const handoff = makeApprovedHandoff({network_approved:true,policy:"hybrid"});
    const bytes = Buffer.from("%PDF-1.7\nsynthetic retrieval fixture\n%%EOF\n");
    const source_copies = [{source_id:"source-a",url:"https://example.org/synthetic.pdf",expected_sha256:digest(bytes),
      rights:{license:"CC BY 4.0",version:"published",evidence_url:"https://example.org/license",locator:"Test rights locator",
        rights_checked_by:"test",public_access:true,save_allowed:true}}];
    const contract = {project_root:root,source_policy:"HYBRID",network_policy:"ALLOW",mode:"HYBRID",
      query_contains_private_data:false,permissions:{write:true,download:true,save_retrieved:true}};
    let fetches = 0;
    const deliver = (policy, sources = source_copies, approved = handoff) => executeResearchLiteratureWithLra(approved,{action:"theme",spec,
      package:{project_root:root,contract:policy,source_copies:sources}},{fetchPdf:async () => { fetches++; return bytes; }});
    const pending = (await deliver(contract)).lra_output.package.source_copies[0];
    assert.equal(pending.status,"AWAITING_EXACT_DOWNLOAD_APPROVAL");
    const approved = {...contract,approved_downloads:[pending.approval_sha256]};
    const noNetwork = (await deliver(approved,source_copies,makeApprovedHandoff())).lra_output.package.source_copies[0];
    assert.equal(noNetwork.status,"AWAITING_DOWNLOAD_PERMISSION");
    const altered = (await deliver(approved,[{...source_copies[0],url:"https://example.org/other.pdf"}])).lra_output.package.source_copies[0];
    assert.equal(altered.status,"AWAITING_EXACT_DOWNLOAD_APPROVAL");
    const withheld = (await deliver(approved,[{...source_copies[0],rights:{...source_copies[0].rights,save_allowed:false}}])).lra_output.package.source_copies[0];
    assert.equal(withheld.status,"RIGHTS_OR_URL_UNVERIFIED");
    assert.equal(fetches,0);
    const delivered = (await deliver(approved)).lra_output.package;
    assert.equal(fetches,1);
    const receipt = delivered.source_copies[0];
    assert.equal(receipt.status,"SAVED");
    assert.deepEqual(readFileSync(path.join(root,delivered.folder,receipt.file)),bytes);
  } finally { rmSync(root,{recursive:true,force:true}); }
});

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
