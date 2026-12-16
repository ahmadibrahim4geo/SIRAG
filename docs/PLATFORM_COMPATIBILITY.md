# Platform compatibility

## Unified Release `v4.2.0` (`P14 + LRA + P15 + P15B ALKP + P16 SGME V2.0 + P17 GQG`)

- **Separate Per-Platform Release ZIPs:** Published under [GitHub Release `v4.2.0`](https://github.com/ahmadibrahim4geo/SIRAG/releases/tag/v4.2.0) with `SHA256SUMS.txt` and `RELEASE_MANIFEST.json` — shipping separate `.zip` assets for all `6` native MCP plugins (`antigravity`, `claude-code`, `codex`, `cursor`, `gemini-cli`, `github-copilot`, each verified over isolated stdio listing `44/44` unique tools and executing `11` tool calls), `3` config-enriched platform bundles (`opencode`, `claude-ai`, `chatgpt`), `3` general/portable installation bundles (`framework`, `portable`, `standalone`), and `2` optional companions (`sirag-alkp`, `sirag-lra-standalone`).
- **Unified Suites & CI (`6/6` jobs):** `495/495` Node tests, `430` Python offline tests, `193` LRA tests (Windows + Ubuntu Linux `lra-linux-offline`), `0` SQLite FTS5 drift (`geolex`, `acr_fts5`, `alkp_fts5`), `0` critical overclaim violations, `gqg docs verify PASS` (`0` errors, `0` semantic drifts, `0` a11y warnings), and `gqg audit` GitHub Actions `PASS`.
- **Honest Host Boundaries:** `Antigravity` (`HOST_VERIFIED` Windows) and `OpenCode v2.4.5` (`CLI_LIVE_MCP_CONNECTED`) are live-verified locally; external cloud or uninstalled host UIs remain explicitly `NOT_RUN` (packages and isolated `44`-tool MCP stdio runtimes verified).

## Earlier Cross-Platform CI & Live Host Update (`v4.2.0-rc.1`, `4.1.0` manifests)

[Run 48645086352 (`#330`)](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48645086352) completed with all **5/5** jobs green across Linux and Windows (`offline`, `windows-offline`, `tracked-package-sync`, `native-fixtures`, and `academic-render`) alongside [GitHub Pages Run 48645083906](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48645083906):
- **Node & Python suites:** `464/464` Node tests (`0` fail, `0` skip, verified under Windows 8.3 `TEMP`), `353` Python tests (including CI/CD regression suite `tests/test_ci_cd_regressions.py` and workflow YAML gate `scripts/check_workflows.py`), `0` SQLite FTS5 index drift, `0` critical overclaim violations.
- **Live desktop engines (Windows workstation):** **ArcGIS Pro 3.6.0** (`Python 3.13.7`, `ArcInfo`, `arcpy.mp`, live `arcpy.analysis.Buffer`), **ArcMap 10.9.1** (`Python 2.7.18`, `ArcInfo`), **QGIS 4.2.3** (`.qgz` + 300-DPI PrintLayout), **Microsoft Word 16.0 COM** (`2/2` live), and **Tesseract 5.4.0** (`ara`/`eng`/`fra`).
- **Live local agent hosts:** `Antigravity` (`HOST_VERIFIED`, `.agents/skills/sirag` `IN_SYNC`), `OpenCode v2.4.5` CLI (`CLI_LIVE_MCP_CONNECTED`: `opencode mcp list` -> `✓ sirag connected` with `plugins/opencode/opencode.json`), plus all `6` native MCP plugin archives verified over isolated stdio (`41/41` unique tools). External cloud/uninstalled host UIs remain honestly `PROTOCOL_VERIFIED_HOST_UI_NOT_RUN` / `PACKAGED_ONLY_CLOUD_UI_NOT_RUN`.

## Earlier `v4.2.0-rc.1` checkpoint (commit `3afaac4`)

[Run 48576419700](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48576419700) completed with all four jobs green (`offline`, `tracked-package-sync`, `native-fixtures`, and `academic-render`) alongside [GitHub Pages Run 48576414240](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48576414240):
- **Node & Python suites:** `464/464` Node tests (including live parallel-session MCP hardening in `tests/aud10_mcp_hardening.test.mjs`), `346` Python tests (`324` passed offline + `2/2` live Word COM + full `native-fixtures` library CI), `0` SQLite FTS5 index drift, `0` critical overclaim violations.
- **Archives:** All `18/18` freshly built development archives (`2` core + `10` platform + `6` native MCP plugins) and all `10/10` tracked `plugins/packages/*.zip` + `SHA256SUMS` verified byte-for-byte (`0` stale entries).
- **Local host observations (`execution/P13/wp10_host_verification_matrix.json`):** `Antigravity` live `HOST_VERIFIED` (Windows), `opencode v2.4.5` CLI & isolated layout verified, and all `6` native MCP plugin archives verified over isolated stdio (`41/41` unique tools, UTF-8 Arabic, traversal/prompt-injection denial, clean `exit_code=0`). Uninstalled third-party/cloud host UIs remain honestly `PROTOCOL_VERIFIED_HOST_UI_NOT_RUN` / `PACKAGED_ONLY_CLOUD_UI_NOT_RUN` with community feedback template at `.github/ISSUE_TEMPLATE/host-verification.yml`.

## Earlier CI checkpoint for 4.1.0 (commit `0085e451`)

[Run 48316414328](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/48316414328) completed successfully: offline tests, native library fixtures and synthetic academic rendering. The MCP server test reported 41 tools. CI package verification checks freshly built development archives in isolated workspaces; this is not target-host installation, interactive invocation, or certification of tracked release ZIPs. Five desktop fixtures were deferred in the native library suite; their host acceptance remains separate.

## Historical package checks for 4.0.1

| Distribution | Scope verified | Remaining check |
| --- | --- | --- |
| Ten portable platform archives | Canonical skill bytes, staging paths, and SHA-256 downloads | Installing and invoking each archive in its target host |
| Six native plugin archives | Isolated extraction and MCP stdio for Codex, Claude Code, Copilot CLI, Cursor, Antigravity, and Gemini CLI. Each listed 37 unique tools and ran 11 calls. | Interactive conversations and full workflows inside the hosts |

The stdio fixtures cover catalog lookup, authorized file inventory, a denied out-of-scope path, reviewed knowledge lookup, Arabic diacritization, translation, the blocked Gold gate, GeoLex, entity resolution, equation evaluation, and domain QA. The earlier client tests below are retained with their original scope. [Install guides](../plugins/INSTALL_EN.md) · [Development archive downloads](../plugins/packages/)

## Historical host checks on 0.4.0-dev

1. **documented** — official host docs checked and mapped to install and invocation steps ([INSTALL_EN.md](../plugins/INSTALL_EN.md), [INSTALL_AR.md](../plugins/INSTALL_AR.md)).
2. **manifest_validated** — JSON/Markdown manifests and ZIP staging paths verified locally.
3. **installed** — staged in project directories where configured (`.agents/skills/sirag`) or scripted via `scripts/install_local_skill.py`.
4. **invoked** — live chat slash/mention invocation inside external client UI (`NOT_RUN` locally).
5. **end_to_end_tested** — full round-trip workflow inside external client UI (`NOT_RUN` locally; local core/MCP/DOCX pipelines are verified by test suites).

| Platform | Package / Staging Path | Native Adapter, Marketplace & MCP Files | Chat Invocation | Official Docs | `documented` | `manifest_validated` | `installed` | `invoked` | `end_to_end_tested` |
|---|---|---|---|---|---|---|---|---|---|
| **portable** | `sirag` (`sirag-portable-dev.zip`) | `plugins/portable/gemini-extension.json`, `plugins/portable/README.md`, `scripts/sirag_mcp.mjs` | `@sirag/SKILL.md` / prompt | [agentskills.io/specification](https://agentskills.io/specification) | PASS | PASS | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` |
| **codex (OpenAI)** | `.agents/skills/sirag` (`sirag-codex-dev.zip`) | `.agents/plugins/marketplace.json`, `sirag-codex-plugin-dev.zip` | `$sirag` (workspace), `sirag:sirag` (plugin skill) | [Codex packaging](https://developers.openai.com/plugins/build/plugins) | PASS | PASS | PASS (isolated CLI installation) | `NOT_RUN` | PARTIAL (local MCP call) |
| **chatgpt (OpenAI)** | `sirag` (`sirag-chatgpt-dev.zip`) | `plugins/chatgpt/custom-gpt-instructions.md`, `plugins/chatgpt/openapi-actions.json` | `SIRAG` / Custom GPT | [learn.chatgpt.com/docs/build-skills](https://learn.chatgpt.com/docs/build-skills) | PASS | PASS | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` |
| **claude-code (Anthropic)** | `.claude/skills/sirag` (`sirag-claude-code-dev.zip`) | `.claude-plugin/marketplace.json`, `sirag-claude-code-plugin-dev.zip` | `/sirag` in the workspace. `/sirag:sirag` and `/sirag:sirag-review` in the plugin. | [Claude Code plugin reference](https://code.claude.com/docs/en/plugins/manifest-reference) | PASS | PASS | PASS (isolated CLI 2.1.335 marketplace) | `NOT_RUN` | `NOT_RUN` |
| **claude-ai / Desktop** | `sirag` (`sirag-claude-ai-dev.zip`) | `plugins/claude-ai/claude_desktop_config.json`, `scripts/sirag_mcp.mjs` | Skill upload + MCP | [support.claude.com/en/articles/12512198](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills) | PASS | PASS | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` |
| **antigravity (Google)** | Compact `.agents/skills/sirag` (`sirag-antigravity-dev.zip`) | `plugin.json`, `mcp_config.json`, `sirag-antigravity-plugin-dev.zip` | `/sirag` | [antigravity.google/docs/skills](https://antigravity.google/docs/skills) | PASS | PASS (CLI strict) | PASS (isolated plugin installation on Windows v1.5.22) | `NOT_RUN` | `NOT_RUN` |
| **cursor** | `.cursor/skills/sirag` (`sirag-cursor-dev.zip`) | `.cursor-plugin/marketplace.json`, `sirag-cursor-plugin-dev.zip`, `plugins/cursor/mcp.json` | `/sirag` or attach `SKILL.md` in desktop chat | [Local plugins](https://docs.grok.com/build/agents-window/plugins#test-plugins-locally) | PASS | PASS | PASS (Windows desktop 3.32.25 local loader) | `NOT_RUN` | PARTIAL (CLI project MCP connection and tool discovery, desktop connection blocked in offline guest) |
| **gemini-cli (Google)** | `.gemini/skills/sirag` (`sirag-gemini-cli-dev.zip`) | `gemini-extension.json`, `sirag-gemini-cli-plugin-dev.zip` | `@sirag` / MCP + `activate_skill` | [geminicli.com/docs](https://geminicli.com/docs/) | PASS | PASS | PASS (isolated extension installation on Windows v0.72.0) | `NOT_RUN` | `NOT_RUN` |
| **github-copilot (VS Code/CLI)** | `.github/skills/sirag` (`sirag-github-copilot-dev.zip`) | `.github/plugin/marketplace.json`, `sirag-github-copilot-plugin-dev.zip` | `/sirag` or `#file:standalone/SKILL.md` | [GitHub plugin reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference) | PASS | PASS | PASS (isolated CLI 1.0.119 marketplace), VS Code `NOT_RUN` | PARTIAL (scripted local response) | PARTIAL (one catalog tool) |
| **opencode** | `.opencode/skills/sirag` (`sirag-opencode-dev.zip`) | `plugins/opencode/opencode.json`, `plugins/opencode/README.md`, `scripts/sirag_mcp.mjs` | `@sirag` or `skill` with ID `sirag` on v2 | [OpenCode skills](https://opencode.ai/docs/skills/) | PASS | PASS | PASS (isolated workspace on Windows v2.4.3) | `NOT_RUN` | `NOT_RUN` |

OpenCode Desktop's bundled v2.4.3 server registered the project skill, returned the current skill body through its local API and reported the SIRAG MCP server as connected. The check powered only an isolated loopback server, separate from the user's app instance and configured models. Chat-model invocation and full workflow acceptance remain `NOT_RUN`. [OpenCode adapter](../plugins/opencode/README.md) · [Local API routes](https://opencode.ai/docs/api)

Codex CLI `0.171.0-alpha.13.2` installed the native package from an isolated local catalog on Windows and cached byte-identical skill content. The app server listed `sirag:sirag` in the installed plugin, discovered all 17 MCP tools and returned the local elevation catalog through `sirag_discover_data_sources`. The fixture used an ephemeral thread with no model turn.

Gemini CLI `0.72.0` installed and enabled the native extension in an isolated `GEMINI_CLI_HOME` on Windows. The installed skill matched the canonical file by SHA-256. `gemini skills list` discovered it, and `gemini mcp list` reported the extension's bundled `sirag` stdio server connected from the installed path. The test required no account sign-in or model turn. [Extension commands](https://geminicli.com/docs/extensions/reference/)

Antigravity CLI `1.5.22` rejected the former skill in strict mode because it loads only the first 24,000 bytes of the body. The compact entry links to the full, byte-identical `WORKFLOW.md`. Strict validation passed, and the isolated native install registered one skill and one declared MCP server. `agy mcp list` did not report a live plugin MCP connection outside a chat. [Antigravity adapter](../plugins/antigravity/README.md) · [Official plugin builder guide](https://antigravity.google/docs/build-plugins)

GitHub Copilot CLI `1.0.119` on Windows accepted the generated Agent Plugins 1.0 package through the repository's local marketplace. In a run with a scripted loopback provider, Copilot started the bundled MCP server and offered 17 tools. The same run loaded the packaged skill and passed an offline catalog plan back through the MCP tool call. Free-form model behavior and VS Code remain untested. [Copilot setup](../plugins/github-copilot/README.md)

Claude Code `2.1.335` installed the native plugin from the local marketplace in an isolated profile. `claude mcp list` connected to `plugin:sirag:sirag`. The native package gives `/sirag:sirag` to the skill and keeps `/sirag:sirag-review` as the distinct review command. [Claude Code setup](../plugins/claude-code/README.md)

Cursor desktop `3.32.25` found the local package in an isolated Windows Sandbox without a project MCP configuration or account. The loader reported one plugin and zero failures. The packaged skill matched the published SHA-256, and the workbench registered the plugin's MCP server. Desktop MCP connection failed when the guest could not reach the Cursor service, and chat displayed the sign-in screen. Cursor CLI `2026.12.02-8b70b6c` approved the shipped project MCP configuration and listed 17 tools. Chat invocation and tool execution inside a Cursor chat remain `NOT_RUN`. [Cursor setup](../plugins/cursor/README.md#windows-verification)

The portable skill description fits Claude's 200-character custom-skill limit. The ZIP retains the required `sirag` top-level directory. Upload and chat invocation remain untested. [Claude custom skill requirements](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills)

## Governance & Security Boundaries
- Do not auto-install globally or publish to external registries/marketplaces without explicit owner authorization.
- External `network_policy` stays denied by default; `sirag_discover_literature` requires explicit `network_policy: "ALLOW"` and approved public queries with zero private manuscript data.
- `sirag_review_manuscript` writing modes and `sirag_build_formatted_docx` fail closed unless explicit `edits_approved` / `write_approved` boolean flags are passed, and refuse to overwrite source files.
