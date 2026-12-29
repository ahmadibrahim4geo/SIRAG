import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { MCP_TOOLS, pythonBridgeWorker } from "../scripts/sirag_mcp.mjs";
import { runCli, SIRAG_HOME } from "../scripts/sirag_cli.mjs";
import { DIRECT_SKILL_SHORTCUTS_REGISTRY } from "../core/role-router/skill-control-plane.mjs";

const CLI_PATH = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "scripts", "sirag_cli.mjs");

test("Unified CLI exposes exact 1-to-1 parity with all 45 canonical MCP tools", async () => {
  const listRes = await runCli(["--list"]);
  assert.equal(listRes.ok, true);
  assert.equal(listRes.runtime_mode, "UNIFIED_CLI_PARITY");
  assert.equal(listRes.tools_count, MCP_TOOLS.length);
  assert.equal(listRes.tools.length, MCP_TOOLS.length);
  assert.deepEqual(
    listRes.tools.map(t => t.name),
    MCP_TOOLS.map(t => t.name)
  );

  const descRes = await runCli(["--describe", "sirag_advisory_session"]);
  assert.equal(descRes.ok, true);
  assert.equal(descRes.tool.name, "sirag_advisory_session");
  assert.ok(descRes.tool.inputSchema?.properties?.action);

  await assert.rejects(() => runCli(["--describe", "sirag_nonexistent_tool"]), /Unknown SIRAG tool/);
});

test("Unified CLI --doctor reports FULL_45_TOOL_PARITY and respects external --workspace", async () => {
  const extDir = mkdtempSync(path.join(os.tmpdir(), "sirag-ext-research-"));
  try {
    const doc = await runCli(["--doctor", "--workspace", extDir]);
    assert.equal(doc.ok, true);
    assert.equal(doc.parity_status, `FULL_${MCP_TOOLS.length}_TOOL_PARITY`);
    assert.equal(doc.tools_count, MCP_TOOLS.length);
    assert.equal(path.resolve(doc.sirag_home), path.resolve(SIRAG_HOME));
    assert.equal(doc.workspace_root.toLowerCase(), path.resolve(extDir).toLowerCase());
  } finally {
    rmSync(extDir, { recursive: true, force: true });
  }
});

test("Unified CLI executes core tools identically to MCP and enforces workspace containment", async () => {
  const extDir = mkdtempSync(path.join(os.tmpdir(), "sirag-cli-workspace-"));
  try {
    const launcher = await runCli([
      "sirag_advisory_session",
      "--workspace",
      extDir,
      "--json",
      JSON.stringify({ action: "mode_launcher", prompt: "سراج" })
    ]);
    assert.equal(launcher.ok, true);
    assert.equal(launcher.result.recommended_mode, "research");
    assert.equal(launcher.result.recommended_persona, "researcher");
    assert.equal(launcher.result.modes.length, 5);
    assert.equal(launcher.result.skill_shortcuts.length, Object.keys(DIRECT_SKILL_SHORTCUTS_REGISTRY).length);

    const contract = await runCli([
      "sirag_extract_task_contract",
      "--workspace",
      extDir,
      "--json",
      JSON.stringify({ prompt: "سراج بحث: دراسة عن الموارد المائية في مصر" })
    ]);
    assert.equal(contract.ok, true);
    assert.equal(contract.result.mode, "research-creation");
    assert.equal(contract.result.activation_ledger.mode_id, "research");

    // Path containment must reject escaping the external research folder
    await assert.rejects(
      () => runCli([
        "sirag_reduce_content",
        "--workspace",
        extDir,
        "--json",
        JSON.stringify({ source_path: "../../etc/passwd", action: "analyze" })
      ]),
      /Path traversal|escapes/i
    );
  } finally {
    pythonBridgeWorker.shutdown();
    rmSync(extDir, { recursive: true, force: true });
  }
});

test("Unified CLI subprocess supports stdin JSON and --json-base64 cleanly on all shells", () => {
  const payload = JSON.stringify({ action: "mode_launcher", payload: { hasAttachment: true, locale: "en" } });
  const stdinRun = spawnSync(process.execPath, [CLI_PATH, "sirag_advisory_session", "--raw"], {
    input: payload,
    encoding: "utf8",
    timeout: 15000
  });
  assert.equal(stdinRun.status, 0, stdinRun.stderr);
  const parsedStdin = JSON.parse(stdinRun.stdout);
  assert.equal(parsedStdin.recommended_mode, "mix");

  const b64 = Buffer.from(payload, "utf8").toString("base64");
  const b64Run = spawnSync(process.execPath, [CLI_PATH, "sirag_advisory_session", "--json-base64", b64, "--raw"], {
    encoding: "utf8",
    timeout: 15000
  });
  assert.equal(b64Run.status, 0, b64Run.stderr);
  const parsedB64 = JSON.parse(b64Run.stdout);
  assert.equal(parsedB64.recommended_mode, "mix");

  const tmpFile = path.join(os.tmpdir(), `sirag-cli-in-${Date.now()}.json`);
  try {
    writeFileSync(tmpFile, payload, "utf8");
    const fileRun = spawnSync(process.execPath, [CLI_PATH, "sirag_advisory_session", "--input", tmpFile, "--raw"], {
      encoding: "utf8",
      timeout: 15000
    });
    assert.equal(fileRun.status, 0, fileRun.stderr);
    assert.equal(JSON.parse(fileRun.stdout).recommended_mode, "mix");
  } finally {
    rmSync(tmpFile, { force: true });
  }
});
