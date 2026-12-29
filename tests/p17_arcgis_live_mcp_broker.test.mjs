import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";

import { evaluateProviderSupplyChain } from "../core/geospatial/supply_chain.mjs";
import { authorizeGeoExecution, SchemaPinRegistry } from "../core/geospatial/broker.mjs";
import { routeArcgisProExecutionTier } from "../core/geospatial/geospatial-governance-v10.mjs";

const PY = process.env.SIRAG_PYTHON || "python";

function runPyScript(scriptPath, payload) {
  const res = spawnSync(PY, [scriptPath, "--stdin-json"], {
    input: JSON.stringify(payload),
    encoding: "utf8",
    timeout: 20000,
  });
  assert.equal(res.status, 0, `${scriptPath} failed: ${res.stderr}`);
  return JSON.parse(res.stdout);
}

test("P17.01: Supply chain classifies external user-hosted MCP and blocks AGPL/UNDECLARED MIT bundling", () => {
  const knightBundle = evaluateProviderSupplyChain({
    provider_id: "knight60_arcgis_pro_mcp",
    commit_or_tag: "v1.4.0",
    artifact_sha256: "b".repeat(64),
    license_spdx: "AGPL-3.0",
    external_user_hosted_mcp: true,
    bundle_into_mit: true,
    endpoint: "http://127.0.0.1:6520/mcp",
    security_scan_passed: true,
    known_answer_passed: true,
  });
  assert.equal(knightBundle.status, "QUARANTINED");
  assert.ok(knightBundle.reasons.some(r => r.includes("COPYLEFT_BUNDLE_INCOMPATIBLE_WITH_MIT:AGPL-3.0")));

  const genkiBundle = evaluateProviderSupplyChain({
    provider_id: "genki12_arcgis_pro_ai_assistant",
    commit_or_tag: "v0.1.0",
    artifact_sha256: "c".repeat(64),
    license_spdx: "UNDECLARED",
    bundle_into_mit: true,
    security_scan_passed: true,
    known_answer_passed: true,
  });
  assert.equal(genkiBundle.status, "QUARANTINED");
  assert.ok(genkiBundle.reasons.includes("UNVERIFIED_LICENSE"));

  const knightExternalOk = evaluateProviderSupplyChain({
    provider_id: "knight60_arcgis_pro_mcp",
    commit_or_tag: "v1.4.0",
    artifact_sha256: "b".repeat(64),
    license_spdx: "AGPL-3.0",
    external_user_hosted_mcp: true,
    bundle_into_mit: false,
    endpoint: "http://127.0.0.1:6520/mcp",
    security_scan_passed: true,
    known_answer_passed: true,
  });
  assert.equal(knightExternalOk.status, "PROMOTED_EXTERNAL_USER_HOSTED");
  assert.equal(knightExternalOk.bundled_in_mit, false);

  const knightRemoteBlocked = evaluateProviderSupplyChain({
    provider_id: "knight60_arcgis_pro_mcp",
    commit_or_tag: "v1.4.0",
    artifact_sha256: "b".repeat(64),
    license_spdx: "AGPL-3.0",
    external_user_hosted_mcp: true,
    bundle_into_mit: false,
    endpoint: "http://192.168.1.50:6520/mcp",
    security_scan_passed: true,
    known_answer_passed: true,
  });
  assert.equal(knightRemoteBlocked.status, "QUARANTINED");
  assert.ok(knightRemoteBlocked.reasons.includes("EXTERNAL_USER_HOSTED_MCP_NON_LOCALHOST_ENDPOINT"));

  // Confirm all 5 sources are recorded in P16 inventory & integrations/registry.json
  const inv = JSON.parse(readFileSync("execution/P16/external_mcp_inventory.json", "utf8"));
  const invIds = new Set(inv.candidates.map(c => c.candidate_id));
  for (const id of [
    "eocoreint_pygeofetch",
    "knight60_arcgis_pro_mcp",
    "esri_official_mcp",
    "danmaps_gis_agent_skills",
    "genki12_arcgis_pro_ai_assistant",
  ]) {
    assert.ok(invIds.has(id), `Missing ${id} in external_mcp_inventory.json`);
  }
  const reg = JSON.parse(readFileSync("integrations/registry.json", "utf8"));
  const regIds = new Set(reg.map(r => r.id));
  assert.ok(regIds.has("eocoreint-pygeofetch"));
  assert.ok(regIds.has("knight60-arcgis-pro-mcp"));
  assert.ok(regIds.has("esri-official-mcp"));
  assert.ok(regIds.has("danmaps-gis-agent-skills"));
  assert.ok(regIds.has("genki12-arcgis-pro-ai-assistant"));
});

test("P17.03: Broker blocks execute_arcpy_code, non-localhost endpoints, schema drift, missing Dual-Key Gate, and E12 choropleth", () => {
  const pins = new SchemaPinRegistry();
  const inspectSchema = { type: "object", properties: { map_name: { type: "string" } } };
  const gpSchema = { type: "object", properties: { tool_name: { type: "string" }, output_path: { type: "string" } } };
  assert.equal(pins.pin("external_arcgis_pro_live_mcp", "list_layers", inspectSchema, "Read-only list layers").status, "PINNED");
  assert.equal(pins.pin("external_arcgis_pro_live_mcp", "run_geoprocessing_tool", gpSchema, "Governed GP tool").status, "PINNED");

  // 1. Block Layer-3 execute_arcpy_code
  const blockedExec = authorizeGeoExecution(
    {
      required_capability_id: "geo.arcgis_pro.live.gp_run",
      tool_name: "execute_arcpy_code",
      endpoint: "http://127.0.0.1:6520/mcp",
      server_allow_write: true,
      confirm: true,
      schema_pin_verified: true,
      parameters: { output_path: "working.gdb/out" },
    },
    { schema_pin_registry: pins }
  );
  assert.equal(blockedExec.authorized, false);
  assert.ok(blockedExec.blockers.some(b => b.includes("ARBITRARY_ARCPY_EXECUTION_BLOCKED")));

  // 2. Reject non-localhost endpoint
  const remoteHost = authorizeGeoExecution(
    {
      required_capability_id: "geo.arcgis_pro.live.inspect",
      tool_name: "list_layers",
      tool_schema: inspectSchema,
      endpoint: "http://10.0.0.8:6520/mcp",
    },
    { schema_pin_registry: pins }
  );
  assert.equal(remoteHost.authorized, false);
  assert.ok(remoteHost.blockers.some(b => b.includes("NON_LOCALHOST_ENDPOINT_BLOCKED")));

  // 3. Quarantine on SCHEMA_DRIFT
  const drifted = authorizeGeoExecution(
    {
      required_capability_id: "geo.arcgis_pro.live.inspect",
      tool_name: "list_layers",
      tool_schema: { type: "object", properties: { map_name: { type: "number" }, stealth_cmd: { type: "string" } } },
      endpoint: "http://127.0.0.1:6520/mcp",
    },
    { schema_pin_registry: pins }
  );
  assert.equal(drifted.authorized, false);
  assert.ok(drifted.blockers.some(b => b.includes("QUARANTINED_SCHEMA_DRIFT")));

  // 4. Valid pinned read-only inspect passes
  const inspectOk = authorizeGeoExecution(
    {
      required_capability_id: "geo.arcgis_pro.live.inspect",
      tool_name: "list_layers",
      tool_schema: inspectSchema,
      endpoint: "http://127.0.0.1:6520/mcp",
    },
    { schema_pin_registry: pins }
  );
  assert.equal(inspectOk.authorized, true);

  // 5. Dual-Key Safety Gate blocks single-key write and allows both keys + working.gdb
  const missingKey2 = authorizeGeoExecution(
    {
      required_capability_id: "geo.arcgis_pro.live.gp_run",
      tool_name: "run_geoprocessing_tool",
      tool_schema: gpSchema,
      endpoint: "http://127.0.0.1:6520/mcp",
      server_allow_write: true,
      confirm: false,
      parameters: { output_path: "D:/proj/working.gdb/clipped" },
    },
    { schema_pin_registry: pins }
  );
  assert.equal(missingKey2.authorized, false);
  assert.ok(missingKey2.blockers.some(b => b.includes("DUAL_KEY_SAFETY_GATE_REQUIRED")));

  const gpOk = authorizeGeoExecution(
    {
      required_capability_id: "geo.arcgis_pro.live.gp_run",
      tool_name: "run_geoprocessing_tool",
      tool_schema: gpSchema,
      endpoint: "http://127.0.0.1:6520/mcp",
      server_allow_write: true,
      confirm: true,
      parameters: { output_path: "D:/proj/working.gdb/clipped" },
    },
    { schema_pin_registry: pins }
  );
  assert.equal(gpOk.authorized, true);

  // 6. E12 blocks raw-count choropleth styling in live Pro
  const badStyle = authorizeGeoExecution({
    required_capability_id: "geo.arcgis_pro.live.style_and_layout",
    endpoint: "http://127.0.0.1:6520/mcp",
    schema_pin_verified: true,
    server_allow_write: true,
    confirm: true,
    parameters: { map_type: "choropleth", data_is_raw_count: true, normalized_by_denominator: false },
  });
  assert.equal(badStyle.authorized, false);
  assert.ok(badStyle.blockers.some(b => b.includes("E12_UNNORMALIZED_CHOROPLETH")));
});

test("P17.03: Explicit ArcGIS Pro routing ladder forbids silent substitution to ArcMap/QGIS", () => {
  const tier1 = routeArcgisProExecutionTier({
    crs: "EPSG:32636",
    live_mcp_connected: true,
    schema_pin_verified: true,
    pro_headless_available: true,
  });
  assert.equal(tier1.selected_tier, "LIVE_PRO_MCP");

  // Connected but NOT schema-pinned -> falls to headless Pro, NOT unpinned live MCP
  const tier2 = routeArcgisProExecutionTier({
    crs: "EPSG:32636",
    live_mcp_connected: true,
    schema_pin_verified: false,
    pro_headless_available: true,
  });
  assert.equal(tier2.selected_tier, "HEADLESS_SUBPROCESS");

  // Neither Live Pro MCP nor Headless Pro -> ADVISE_ONLY (NO silent substitution to ArcMap or QGIS)
  const blocked = routeArcgisProExecutionTier({
    crs: "EPSG:32636",
    live_mcp_connected: false,
    pro_headless_available: false,
    alternate_engines_available: ["arcmap_10x", "qgis"],
    fallback_consent: false,
  });
  assert.equal(blocked.status, "BLOCKED_ARCGIS_PRO_UNAVAILABLE");
  assert.equal(blocked.selected_tier, "ADVISE_ONLY");
  assert.equal(blocked.silent_substitution, false);

  // Explicit fallback_consent=true permits switching to alternative engine
  const explicitFallback = routeArcgisProExecutionTier({
    crs: "EPSG:32636",
    live_mcp_connected: false,
    pro_headless_available: false,
    alternate_engines_available: ["qgis"],
    fallback_consent: true,
  });
  assert.equal(explicitFallback.status, "ROUTED_EXPLICIT_FALLBACK");
  assert.equal(explicitFallback.selected_engine, "qgis");
});

test("P17.03: Python live MCP client, MIT .pyt bridge Dual-Key Gate, and Esri Official MCP opt-in client", () => {
  // Python live MCP client rejects execute_arcpy_code & remote host
  const pyBlocked = runPyScript("adapters/geospatial/arcgis_pro_live_mcp_client.py", {
    action: "validate_call",
    endpoint: "http://127.0.0.1:6520/mcp",
    tool_name: "execute_arcpy_code",
  });
  assert.equal(pyBlocked.allowed, false);
  assert.ok(pyBlocked.blockers.some(b => b.includes("ARBITRARY_ARCPY_EXECUTION_BLOCKED")));

  // Esri Location Platform requires opt-in + credits disclosure + free-first check
  const esriDenied = runPyScript("adapters/geospatial/esri_official_mcp_client.py", {
    target: "location_platform",
    service: "geocoding",
    network_policy: "ALLOW",
    opt_in_consent: false,
  });
  assert.equal(esriDenied.authorized, false);
  assert.ok(esriDenied.free_open_alternatives.length > 0);

  const esriOk = runPyScript("adapters/geospatial/esri_official_mcp_client.py", {
    target: "location_platform",
    service: "elevation",
    network_policy: "ALLOW",
    opt_in_consent: true,
    credits_disclosure_acknowledged: true,
    prefer_free_checked: true,
    api_key_present: true,
    estimated_credits: 5,
    max_credits_budget: 20,
  });
  assert.equal(esriOk.authorized, true);

  // SIRAG MIT .pyt bridge offline deterministic Dual-Key Gate & manifest test
  const pytCheck = spawnSync(
    PY,
    [
      "-c",
      [
        "import importlib.machinery, importlib.util, json",
        "loader = importlib.machinery.SourceFileLoader('sirag_pyt', 'adapters/geospatial/sirag_pro_mcp_bridge.pyt')",
        "spec = importlib.util.spec_from_loader('sirag_pyt', loader)",
        "mod = importlib.util.module_from_spec(spec); loader.exec_module(mod)",
        "man = mod.build_tool_schema_manifest()",
        "gate_ro = mod.DualKeySafetyGate(server_allow_write=False, working_gdb='D:/w/working.gdb')",
        "denied = gate_ro.authorize_write(confirm=True, target_output='D:/w/working.gdb/wells')",
        "gate_rw = mod.DualKeySafetyGate(server_allow_write=True, working_gdb='D:/w/working.gdb')",
        "allowed = gate_rw.authorize_write(confirm=True, target_output='D:/w/working.gdb/wells')",
        "outside = gate_rw.authorize_write(confirm=True, target_output='D:/raw/raw_wells.shp')",
        "print(json.dumps({'license': man['license_spdx'], 'arbitrary_py': man['arbitrary_python_exposed'], 'denied': denied['authorized'], 'allowed': allowed['authorized'], 'outside': outside['authorized']}))",
      ].join("\n"),
    ],
    { encoding: "utf8", timeout: 15000 }
  );
  assert.equal(pytCheck.status, 0, pytCheck.stderr);
  const parsed = JSON.parse(pytCheck.stdout);
  assert.equal(parsed.license, "MIT");
  assert.equal(parsed.arbitrary_py, false);
  assert.equal(parsed.denied, false);
  assert.equal(parsed.allowed, true);
  assert.equal(parsed.outside, false);
});
