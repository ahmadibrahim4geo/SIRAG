import test from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { readFileSync } from "node:fs";

test("sirag_mcp stdio server handles initialize, tools/list, and tool calls safely", async () => {
  const child = spawn(process.execPath, ["scripts/sirag_mcp.mjs"], { stdio: ["pipe", "pipe", "pipe"] });
  const responses = [];
  let buf = "";

  child.stdout.on("data", chunk => {
    buf += chunk.toString("utf8");
    const lines = buf.split("\n");
    buf = lines.pop() ?? "";
    for (const ln of lines) {
      if (ln.trim()) responses.push(JSON.parse(ln));
    }
  });

  const send = obj => child.stdin.write(JSON.stringify(obj) + "\n");
  const fixture = JSON.parse(readFileSync(new URL("../../examples/phase3-institute-paper-fixture.json", import.meta.url), "utf8"));

  send({ jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2024-11-05" } });
  send({ jsonrpc: "2.0", method: "notifications/initialized" });
  send({ jsonrpc: "2.0", id: 2, method: "tools/list" });
  send({ jsonrpc: "2.0", id: 3, method: "tools/call", params: { name: "sirag_discover_geodata", arguments: { query: "مناخ", access_tier: "FREE_OPEN", limit: 5 } } });
  send({ jsonrpc: "2.0", id: 4, method: "tools/call", params: { name: "sirag_plan_page_budget", arguments: { genre: "research-paper", max_pages: 6, language: "ar", visual_count: 1 } } });
  send({ jsonrpc: "2.0", id: 5, method: "tools/call", params: { name: "sirag_audit_academic_text", arguments: { doc: fixture } } });
  send({ jsonrpc: "2.0", id: 6, method: "tools/call", params: { name: "sirag_discover_literature", arguments: { query: "Nile delta", approve_network: false } } });
  send({ jsonrpc: "2.0", id: 7, method: "tools/call", params: { name: "sirag_search_methods", arguments: { query: "Kriging", limit: 3 } } });
  child.stdin.end();

  await new Promise((resolve, reject) => {
    child.on("close", code => (code === 0 ? resolve() : reject(new Error("MCP exited with " + code))));
    child.on("error", reject);
  });

  const byId = Object.fromEntries(responses.map(r => [r.id, r]));
  assert.equal(byId[1].result.serverInfo.name, "sirag-mcp");
  assert.equal(byId[2].result.tools.length, 7);

  const geoOut = JSON.parse(byId[3].result.content[0].text);
  assert.ok(geoOut.records.length >= 1);
  assert.ok(geoOut.records.every(m => m.access_tier === "FREE_OPEN"));

  const budgetOut = JSON.parse(byId[4].result.content[0].text);
  assert.equal(budgetOut.status, "BUDGET_ALLOCATED");

  const auditOut = JSON.parse(byId[5].result.content[0].text);
  assert.equal(auditOut.status, "PASS_STRUCTURAL_RIGOR");

  const litBlocked = JSON.parse(byId[6].result.content[0].text);
  assert.equal(litBlocked.status, "BLOCKED");

  const methodOut = JSON.parse(byId[7].result.content[0].text);
  assert.ok(methodOut.matches.length >= 1);
});
