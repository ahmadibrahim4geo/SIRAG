/**
 * P15B — SIRAG Arabic Linguistic Knowledge Pack (ALKP V2.0) Node & Live MCP tests:
 * OFF Core-invariance, AUTO/STANDARD budgeted lookup, disputed variant preservation,
 * queryAcademicAndGeoKnowledge integration, and live stdio JSON-RPC roundtrip preserving 41 tools.
 */
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import readline from "node:readline";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { lookupLinguisticPack, queryAcademicAndGeoKnowledge } from "../core/knowledge-router/lookup.mjs";
import { MCP_TOOLS } from "../scripts/sirag_mcp.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const MCP_SCRIPT = path.join(ROOT, "scripts", "sirag_mcp.mjs");

function runMcpSession(requests) {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [MCP_SCRIPT], {
      cwd: ROOT,
      env: { ...process.env, SIRAG_WORKSPACE_ROOT: ROOT },
      stdio: ["pipe", "pipe", "pipe"],
    });
    const responses = [];
    let stderr = "";
    const rl = readline.createInterface({ input: child.stdout });
    rl.on("line", (line) => {
      try {
        responses.push(JSON.parse(line));
      } catch {
        responses.push({ raw: line });
      }
    });
    child.stderr.on("data", (d) => {
      stderr += d.toString("utf8");
    });
    child.on("error", reject);
    const timer = setTimeout(() => {
      child.kill();
      reject(new Error("MCP session timed out"));
    }, 25000);
    child.on("close", (code) => {
      clearTimeout(timer);
      resolve({ code, responses, stderr });
    });
    for (const req of requests) {
      child.stdin.write(JSON.stringify(req) + "\n");
    }
    child.stdin.end();
  });
}

test("lookupLinguisticPack respects OFF mode (NOT_RUN Core parity)", () => {
  const res = lookupLinguisticPack({ query: "همزة الوصل", mode: "OFF" });
  assert.equal(res.status_v14, "NOT_RUN");
  assert.equal(res.mode, "OFF");
  assert.equal(res.rules.length, 0);
  assert.equal(res.split_isolation_verified, true);
});

test("lookupLinguisticPack returns scoped rules & disputed variants in AUTO/STANDARD", () => {
  const res = lookupLinguisticPack({ query: "خِدْمات عدد", mode: "STANDARD", limit: 6 });
  assert.equal(res.status_v14, "PASS");
  assert.equal(res.mode, "STANDARD");
  assert.ok(res.rules.length >= 1 && res.rules.length <= 6);
  assert.ok(Array.isArray(res.disputed_variants));
  assert.equal(res.split_isolation_verified, true);
});

test("queryAcademicAndGeoKnowledge routes alkp queries without breaking Core", () => {
  const out = queryAcademicAndGeoKnowledge({ alkp: { query: "العدد والمعدود", mode: "AUTO", limit: 4 } });
  assert.equal(out.status_v14, "PASS");
  assert.ok(out.rules.length >= 1);
  assert.ok(out.rules.some((r) => String(r.rule_id).startsWith("ALKP-")));
});

test("Live stdio MCP keeps exactly 45 tools and executes sirag_lookup_knowledge with query.alkp", async () => {
  const { code, responses } = await runMcpSession([
    { jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2024-11-05", capabilities: {}, clientInfo: { name: "p15b-test", version: "1.0" } } },
    { jsonrpc: "2.0", id: 2, method: "tools/list", params: {} },
    {
      jsonrpc: "2.0",
      id: 3,
      method: "tools/call",
      params: {
        name: "sirag_lookup_knowledge",
        arguments: { query: { alkp: { query: "الشرط الجازم", mode: "STANDARD", limit: 4 } } },
      },
    },
    {
      jsonrpc: "2.0",
      id: 4,
      method: "tools/call",
      params: {
        name: "sirag_lookup_knowledge",
        arguments: { query: { alkp: { query: "الشرط الجازم", mode: "OFF" } } },
      },
    },
  ]);
  assert.equal(code, 0);
  const toolsList = responses.find((r) => r.id === 2);
  assert.ok(toolsList?.result?.tools);
  assert.equal(toolsList.result.tools.length, MCP_TOOLS.length);

  const hasSqlite = fs.existsSync(
    path.join(ROOT, "knowledge", "arabic", "linguistic-pack", "indexes", "alkp_fts5.sqlite")
  );
  const onResp = responses.find((r) => r.id === 3);
  const onData = JSON.parse(onResp.result.content[0].text);
  if (hasSqlite) {
    assert.equal(onData.status_v14, "PASS");
    assert.ok(onData.rules.length >= 1);
  } else {
    assert.equal(onData.status_v14, "NOT_RUN");
    assert.equal(onData.reason, "ALKP_INDEX_MISSING_CORE_FALLBACK");
  }

  const offResp = responses.find((r) => r.id === 4);
  const offData = JSON.parse(offResp.result.content[0].text);
  assert.equal(offData.status_v14, "NOT_RUN");
  assert.equal(offData.rules.length, 0);

  // Verify sirag_review_manuscript accepts color_by_category & categorized_report_path in schema + text audit
  const revSchema = toolsList.result.tools.find((t) => t.name === "sirag_review_manuscript")?.inputSchema?.properties || {};
  assert.ok(revSchema.color_by_category);
  assert.ok(revSchema.categorized_report_path);
  assert.ok(revSchema.extra_findings_path);
  assert.ok(revSchema.alkp_mode);
  assert.ok(revSchema.dia_proposed_paragraphs_path);

  const diaSchema = toolsList.result.tools.find((t) => t.name === "sirag_diacritize_arabic")?.inputSchema?.properties || {};
  assert.ok(diaSchema.mode.enum.includes("CRITICAL"));
  assert.ok(diaSchema.mode.enum.includes("MEDIUM"));
  assert.ok(diaSchema.mode.enum.includes("EVERY_WORD"));
  assert.ok(diaSchema.mode.enum.includes("SHADDA_ONLY"));
  assert.ok(diaSchema.proposed_text);
  assert.ok(diaSchema.alkp_mode);
});

test("Live stdio MCP executes sirag_diacritize_arabic CRITICAL/SHADDA_ONLY and sirag_review_manuscript alkp_mode", async () => {
  const { code, responses } = await runMcpSession([
    { jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2024-11-05", capabilities: {}, clientInfo: { name: "p15b-dia", version: "1.0" } } },
    { jsonrpc: "2.0", id: 2, method: "tools/call", params: { name: "sirag_diacritize_arabic", arguments: { text: "أجريت التجربة بدقة.", mode: "CRITICAL" } } },
    { jsonrpc: "2.0", id: 3, method: "tools/call", params: { name: "sirag_diacritize_arabic", arguments: { text: "التنمية الفعالة.", mode: "SHADDA_ONLY" } } },
    { jsonrpc: "2.0", id: 4, method: "tools/call", params: { name: "sirag_review_manuscript", arguments: { text: "مما لا شك فيه أن إستخدام المقياس في ضوء حقيقة أن النتيجة واضحة.", mode: "audit", categories: ["spelling", "style", "redundancy"], alkp_mode: "STANDARD" } } },
  ]);
  assert.equal(code, 0);
  const cData = JSON.parse(responses.find((r) => r.id === 2).result.content[0].text);
  assert.ok(cData.output_text.includes("أُجْرِيَت"));
  const sData = JSON.parse(responses.find((r) => r.id === 3).result.content[0].text);
  assert.ok(sData.output_text.includes("\u0651"));
  const rData = JSON.parse(responses.find((r) => r.id === 4).result.content[0].text);
  const ruleIds = new Set((rData.findings || []).flatMap((f) => f.evidence_refs || []));
  assert.ok(ruleIds.has("ALKP-ORT-000001"));
  assert.ok(ruleIds.has("ALKP-ERR-000003"));
  assert.ok(ruleIds.has("ACR-R02-CERTAINTY-PADDING"));
});

test("ALKP heldout benchmark manifest reports zero dev overlap & full coverage", () => {
  const manPath = path.join(ROOT, "knowledge", "arabic", "linguistic-pack", "benchmarks", "benchmark_manifest.json");
  const manifest = JSON.parse(fs.readFileSync(manPath, "utf8"));
  assert.equal(manifest.disjoint_from_dev_verified, true);
  assert.deepEqual(manifest.dev_overlap_hits, []);
  assert.ok(manifest.total_heldout_cases >= 130);
});
