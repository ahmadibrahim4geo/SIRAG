#!/usr/bin/env node
/**
 * SIRAG Unified Full-Parity CLI (`scripts/sirag_cli.mjs`).
 *
 * Exposes the exact same canonical local tools from `scripts/sirag_mcp.mjs` over the
 * command line so that SIRAG runs at 100% identical capability whether mounted
 * as a native MCP Plugin, a Global Skill, or a Project-Level Skill.
 */
import { existsSync, readFileSync, realpathSync, statSync } from "node:fs";
import { spawnSync } from "node:child_process";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { MCP_TOOLS, callMcpTool, pythonBridgeWorker } from "./sirag_mcp.mjs";

const MAX_INPUT_BYTES = 20 * 1024 * 1024;
export const SIRAG_HOME = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const TOOL_MAP = new Map(MCP_TOOLS.map(t => [t.name, t]));

function isDriveOrFsRoot(dirPath) {
  try {
    const resolved = realpathSync(dirPath);
    return resolved === path.parse(resolved).root;
  } catch {
    return true;
  }
}

function resolveWorkspaceDir(explicitWorkspace) {
  if (explicitWorkspace) {
    const resolved = path.resolve(explicitWorkspace);
    if (!existsSync(resolved) || !statSync(resolved).isDirectory() || isDriveOrFsRoot(resolved)) {
      throw Object.assign(new Error(`Invalid --workspace directory: ${explicitWorkspace}`), { code: "INVALID_WORKSPACE" });
    }
    return realpathSync(resolved);
  }
  if (process.env.SIRAG_WORKSPACE_ROOT) {
    return realpathSync(process.env.SIRAG_WORKSPACE_ROOT);
  }
  const cwd = process.cwd();
  if (existsSync(cwd) && statSync(cwd).isDirectory() && !isDriveOrFsRoot(cwd)) {
    return realpathSync(cwd);
  }
  return realpathSync(SIRAG_HOME);
}

function detectPythonStatus() {
  const candidates = process.env.SIRAG_PYTHON
    ? [[process.env.SIRAG_PYTHON]]
    : process.platform === "win32"
      ? [["python"], ["py", "-3"], ["python3"]]
      : [["python3"], ["python"]];
  for (const [bin, ...launcherArgs] of candidates) {
    const res = spawnSync(bin, [...launcherArgs, "--version"], { encoding: "utf8", shell: false, timeout: 8000 });
    if (!res.error && res.status === 0) {
      return {
        available: true,
        command: [bin, ...launcherArgs].join(" "),
        version: (res.stdout || res.stderr || "").trim()
      };
    }
  }
  return { available: false, command: null, version: null };
}

function detectOcrVenvPath() {
  if (process.platform === "win32") {
    const localAppData = process.env.LOCALAPPDATA || path.join(os.homedir(), "AppData", "Local");
    const candidate = path.join(localAppData, "SIRAG", "tools", "venv312", "Scripts", "python.exe");
    return existsSync(candidate) ? candidate : null;
  }
  const candidate = path.join(os.homedir(), ".local", "share", "sirag", "tools", "venv312", "bin", "python");
  return existsSync(candidate) ? candidate : null;
}

function parseArgv(argv) {
  const opts = {
    list: false,
    doctor: false,
    help: false,
    raw: false,
    describe: null,
    tool: null,
    workspace: null,
    json: null,
    jsonBase64: null,
    input: null
  };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--list" || arg === "-l") {
      opts.list = true;
    } else if (arg === "--doctor") {
      opts.doctor = true;
    } else if (arg === "--help" || arg === "-h") {
      opts.help = true;
    } else if (arg === "--raw") {
      opts.raw = true;
    } else if (arg === "--describe") {
      opts.describe = argv[++i] || null;
    } else if (arg === "--workspace" || arg === "-w") {
      opts.workspace = argv[++i] || null;
    } else if (arg === "--json" || arg === "-j") {
      opts.json = argv[++i] ?? null;
    } else if (arg === "--json-base64") {
      opts.jsonBase64 = argv[++i] ?? null;
    } else if (arg === "--input" || arg === "-i") {
      opts.input = argv[++i] || null;
    } else if (!arg.startsWith("-") && !opts.tool) {
      opts.tool = arg;
    } else {
      throw Object.assign(new Error(`Unknown or unexpected argument: ${arg}`), { code: "INVALID_ARGUMENT" });
    }
  }
  return opts;
}

function readToolArgs(opts, stdinText = "") {
  const provided = [opts.json !== null, opts.jsonBase64 !== null, opts.input !== null].filter(Boolean).length;
  if (provided > 1) {
    throw Object.assign(new Error("Specify at most one of --json, --json-base64, or --input"), { code: "INVALID_ARGUMENT" });
  }
  if (opts.json !== null) {
    const parsed = JSON.parse(opts.json);
    if (parsed === null || typeof parsed !== "object" || Array.isArray(parsed)) {
      throw Object.assign(new Error("--json payload must be a JSON object"), { code: "INVALID_PAYLOAD" });
    }
    return parsed;
  }
  if (opts.jsonBase64 !== null) {
    const decoded = Buffer.from(opts.jsonBase64, "base64").toString("utf8");
    const parsed = JSON.parse(decoded);
    if (parsed === null || typeof parsed !== "object" || Array.isArray(parsed)) {
      throw Object.assign(new Error("--json-base64 payload must be a JSON object"), { code: "INVALID_PAYLOAD" });
    }
    return parsed;
  }
  if (opts.input !== null) {
    const absInput = path.resolve(opts.input);
    const st = statSync(absInput);
    if (!st.isFile() || st.size > MAX_INPUT_BYTES) {
      throw Object.assign(new Error("Expected regular JSON input file <= 20 MiB"), { code: "INVALID_INPUT_FILE" });
    }
    const parsed = JSON.parse(readFileSync(absInput, "utf8"));
    if (parsed === null || typeof parsed !== "object" || Array.isArray(parsed)) {
      throw Object.assign(new Error("--input JSON file must contain an object"), { code: "INVALID_PAYLOAD" });
    }
    return parsed;
  }
  if (stdinText && stdinText.trim()) {
    const parsed = JSON.parse(stdinText);
    if (parsed === null || typeof parsed !== "object" || Array.isArray(parsed)) {
      throw Object.assign(new Error("stdin JSON payload must be an object"), { code: "INVALID_PAYLOAD" });
    }
    return parsed;
  }
  return {};
}

export async function runCli(argv, { stdinText = "" } = {}) {
  const opts = parseArgv(argv);
  if (opts.help || (!opts.list && !opts.doctor && !opts.describe && !opts.tool)) {
    return {
      ok: true,
      runtime_mode: "UNIFIED_CLI_PARITY",
      tools_count: MCP_TOOLS.length,
      usage: [
        "node scripts/sirag_cli.mjs --list",
        "node scripts/sirag_cli.mjs --describe <tool_name>",
        "node scripts/sirag_cli.mjs --doctor [--workspace <dir>]",
        "node scripts/sirag_cli.mjs <tool_name> [--workspace <dir>] [--json '{...}' | --input args.json] [--raw]"
      ]
    };
  }

  const workspace = resolveWorkspaceDir(opts.workspace);

  if (opts.list) {
    return {
      ok: true,
      runtime_mode: "UNIFIED_CLI_PARITY",
      sirag_home: SIRAG_HOME,
      workspace_root: workspace,
      tools_count: MCP_TOOLS.length,
      tools: MCP_TOOLS.map(t => ({ name: t.name, description: t.description }))
    };
  }

  if (opts.describe) {
    const tool = TOOL_MAP.get(opts.describe);
    if (!tool) {
      throw Object.assign(new Error(`Unknown SIRAG tool: ${opts.describe}`), { code: "UNKNOWN_TOOL" });
    }
    return {
      ok: true,
      runtime_mode: "UNIFIED_CLI_PARITY",
      tool
    };
  }

  if (opts.doctor) {
    const py = detectPythonStatus();
    const ocrVenv = detectOcrVenvPath();
    return {
      ok: true,
      runtime_mode: "UNIFIED_CLI_PARITY",
      parity_status: `FULL_${MCP_TOOLS.length}_TOOL_PARITY`,
      sirag_home: SIRAG_HOME,
      workspace_root: workspace,
      tools_count: MCP_TOOLS.length,
      node_version: process.version,
      python: py,
      ocr_venv_detected: Boolean(ocrVenv),
      ocr_venv_python: ocrVenv
    };
  }

  if (!TOOL_MAP.has(opts.tool)) {
    throw Object.assign(new Error(`Unknown SIRAG tool: ${opts.tool}. Run --list to view all ${MCP_TOOLS.length} tools.`), {
      code: "UNKNOWN_TOOL"
    });
  }

  const toolArgs = readToolArgs(opts, stdinText);
  const prevWorkspace = process.env.SIRAG_WORKSPACE_ROOT;
  process.env.SIRAG_WORKSPACE_ROOT = workspace;
  try {
    const result = await callMcpTool(opts.tool, toolArgs);
    if (opts.raw) return result;
    return {
      ok: true,
      tool: opts.tool,
      runtime_mode: "UNIFIED_CLI_PARITY",
      sirag_home: SIRAG_HOME,
      workspace_root: workspace,
      result
    };
  } finally {
    if (prevWorkspace === undefined) {
      delete process.env.SIRAG_WORKSPACE_ROOT;
    } else {
      process.env.SIRAG_WORKSPACE_ROOT = prevWorkspace;
    }
  }
}

async function readPipedStdin() {
  if (process.stdin.isTTY) return "";
  const chunks = [];
  let total = 0;
  for await (const chunk of process.stdin) {
    total += chunk.length;
    if (total > MAX_INPUT_BYTES) {
      throw Object.assign(new Error("stdin payload exceeds 20 MiB limit"), { code: "INPUT_TOO_LARGE" });
    }
    chunks.push(chunk);
  }
  return Buffer.concat(chunks).toString("utf8");
}

if (process.argv[1] && path.resolve(process.argv[1]) === path.resolve(fileURLToPath(import.meta.url))) {
  (async () => {
    try {
      const hasExplicitInput = process.argv.includes("--json") || process.argv.includes("-j") ||
        process.argv.includes("--json-base64") ||
        process.argv.includes("--input") || process.argv.includes("-i") ||
        process.argv.includes("--list") || process.argv.includes("-l") ||
        process.argv.includes("--doctor") || process.argv.includes("--describe") ||
        process.argv.includes("--help") || process.argv.includes("-h");
      const stdinText = hasExplicitInput ? "" : await readPipedStdin();
      const output = await runCli(process.argv.slice(2), { stdinText });
      process.stdout.write(JSON.stringify(output, null, 2) + "\n");
    } catch (err) {
      process.stderr.write(JSON.stringify({ ok: false, code: err.code || "CLI_ERROR", error: err.message }) + "\n");
      process.exitCode = 1;
    } finally {
      pythonBridgeWorker.shutdown();
    }
  })();
}
