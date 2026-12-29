import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { MCP_TOOLS, callMcpTool, handleRpcMessage } from "../../scripts/sirag_mcp.mjs";

test("Phase 15 §8.5: MCP protocol negotiation, 44 tools, provenance & A2A agent card", async () => {
  assert.ok(MCP_TOOLS.length >= 45);
  assert.equal(new Set(MCP_TOOLS.map(t => t.name)).size, MCP_TOOLS.length);
  const initNew = await handleRpcMessage({ jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2025-03-26" } });
  assert.equal(initNew.result.protocolVersion, "2025-03-26");
  assert.equal(initNew.result.serverInfo.version, "4.8.0");

  const initFallback = await handleRpcMessage({ jsonrpc: "2.0", id: 2, method: "initialize", params: { protocolVersion: "9999-01-01" } });
  assert.equal(initFallback.result.protocolVersion, "2024-11-05");

  const tc = await callMcpTool("sirag_extract_task_contract", { prompt: "اكتب مقترح دكتوراه في المياه الجوفية بدون GIS" });
  assert.equal(tc.task_profile, "groundwater_research");

  const prov = await callMcpTool("sirag_export_provenance", { run_spec: { run_id: "r1", inputs: ["x.csv"], outputs: ["y.json"], method: "manning" } });
  assert.equal(prov.ro_crate.license, "MIT");
  assert.ok(prov.w3c_prov.activity["sirag:activity/r1"]);

  const card = JSON.parse(readFileSync(new URL("../../integrations/a2a/agent-card.json", import.meta.url), "utf8"));
  assert.equal(card.security_posture.auto_install, false);
  assert.equal(card.security_posture.read_only_field_telemetry, true);
});
