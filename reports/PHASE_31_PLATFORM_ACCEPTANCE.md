# SIRAG v4.1 — Phase 31 Multi-Platform & Plugin Acceptance Report (`0.9.0-rc`)

## Scope & Package Verification Method

After pushing Stage 1 Core (`b28e08e`) to `origin/main`, all `10` supported platform adapters, `4` marketplace manifests, installation guides (`plugins/INSTALL_AR.md`, `plugins/INSTALL_EN.md`), `plugins/platforms.json`, `plugins/full-bundle-files.json`, and `plugins/packages/*.zip` were updated to `0.9.0-rc`, rebuilt cleanly with `scripts/build_skill_bundle.py --native`, and tested via `scripts/check_skill_archives.py --native`.

## Observed Platform Matrix (`0.9.0-rc`)

| Platform / ID | Archive / Manifest Status (`0.9.0-rc`) | Extracted 23-Tool MCP Runtime | Local Host CLI on Current Machine | Honest Overall Status |
| --- | --- | --- | --- | --- |
| `portable` | `PASS_TRACKED_CANONICAL_BYTES` (`sirag-portable-dev.zip`, 2 entries) | Included standalone + MCP `sirag_mcp.mjs` schema validated | Host-neutral spec | `ARCHIVE_VERIFIED_HOST_NOT_RUN` |
| `codex` | `PASS_TRACKED_CANONICAL_BYTES` + `sirag-codex-plugin-dev.zip` (`.agents/plugins/marketplace.json`) | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (`23` tools live) | `codex` `NOT_FOUND_ON_PATH` (prior `0.4.0-dev` check kept historical) | `PARTIAL` (package & MCP pass; live chat `NOT_RUN`) |
| `chatgpt` | `PASS_TRACKED_CANONICAL_BYTES` (`sirag-chatgpt-dev.zip`, `custom-gpt-instructions.md`, `openapi-actions.json`) | N/A (portable skill + OpenAlex action) | Proprietary Web UI | `ARCHIVE_VERIFIED_HOST_NOT_RUN` |
| `claude-code` | `PASS_TRACKED_CANONICAL_BYTES` + `sirag-claude-code-plugin-dev.zip` (`.claude-plugin/marketplace.json`, `/sirag` + `/sirag-review`) | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (`23` tools live) | `claude` `NOT_FOUND_ON_PATH` (prior `2.1.335` historical) | `PARTIAL` (package & MCP pass; live chat `NOT_RUN`) |
| `claude-ai` | `PASS_TRACKED_CANONICAL_BYTES` (`sirag-claude-ai-dev.zip`, <=200-char description + `claude_desktop_config.json`) | Manual local config snippet | Proprietary Web/Desktop UI | `ARCHIVE_VERIFIED_HOST_NOT_RUN` |
| `antigravity` | `PASS_TRACKED_CANONICAL_BYTES` (`sirag-antigravity-dev.zip` compact `<24KB` `SKILL.md` + canonical `WORKFLOW.md`) + `sirag-antigravity-plugin-dev.zip` + `.agents/skills/sirag` `IN_SYNC` | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (`23` tools live) | Workspace skill active locally; `agy` CLI `NOT_FOUND_ON_PATH` (prior `1.5.22` historical) | `PARTIAL` (workspace active, plugin & MCP pass; external `agy` CLI `NOT_RUN`) |
| `cursor` | `PASS_TRACKED_CANONICAL_BYTES` + `sirag-cursor-plugin-dev.zip` (`.cursor-plugin/marketplace.json`) | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (`23` tools live) | `agent` `NOT_FOUND_ON_PATH` (prior `3.32.25` / CLI historical) | `PARTIAL` (package & MCP pass; live chat `NOT_RUN`) |
| `gemini-cli` | `PASS_TRACKED_CANONICAL_BYTES` + `sirag-gemini-cli-plugin-dev.zip` (`gemini-extension.json`) | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (`23` tools live) | `gemini` `NOT_FOUND_ON_PATH` (prior `0.72.0` historical) | `PARTIAL` (package & MCP pass; live chat `NOT_RUN`) |
| `github-copilot` | `PASS_TRACKED_CANONICAL_BYTES` + `sirag-github-copilot-plugin-dev.zip` (`.github/plugin/marketplace.json`) | `PASS_ISOLATED_WORKSPACE_AND_MCP_RUNTIME` (`23` tools live) | `copilot` `NOT_FOUND_ON_PATH` (prior `1.0.119` historical) | `PARTIAL` (package & MCP pass; VS Code & live chat `NOT_RUN`) |
| `opencode` | `PASS_TRACKED_CANONICAL_BYTES` (`sirag-opencode-dev.zip` + `opencode.json`) | Local `sirag_mcp.mjs` stdio config valid | `opencode` `NOT_FOUND_ON_PATH` (prior `2.4.3` historical) | `PARTIAL` (archive & MCP script verified; Desktop v2.4.3 recheck `NOT_RUN`) |

## Isolated Workspace Installer Verification

Tested `scripts/install_local_skill.py` across targets; `.agents/skills/sirag` is synced cleanly (`status: IN_SYNC`, `SKILL.md` + `NOTICE.md`). Local host CLI binaries (`agy`, `codex`, `claude`, `gemini`, `copilot`, `opencode`, `agent`) were absent from Windows PATH during Stage 2 verification and are therefore reported honestly without claiming live external UI execution.
