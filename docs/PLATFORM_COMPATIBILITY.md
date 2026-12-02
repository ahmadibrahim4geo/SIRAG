# Platform compatibility

Official Agent Skills specification and platform documentation reviewed: https://agentskills.io/specification . Use lowercase folder name `sirag`. Native third-party host installation, UI loading, and live plugin execution remain `NOT_RUN`, while the stdio MCP server (`scripts/sirag_mcp.mjs`) passes local JSON-RPC 2.0 integration tests (`tests/integration/sirag-mcp.test.mjs`).

| Platform | Distribution / Staging | Native Adapter & MCP Files | Chat Invocation | Actual Host Test |
|---|---|---|---|---|
| portable / Gemini CLI | `sirag` (`sirag-portable-dev.zip`) | `plugins/portable/gemini-extension.json`, `scripts/sirag_mcp.mjs` | `SKILL.md` / MCP | `NOT_RUN` |
| codex (OpenAI) | `.agents/skills/sirag` (`sirag-codex-dev.zip`) | `plugins/codex/plugin.json`, `plugins/codex/.mcp.json` | `$sirag` (`/plugins`) | `NOT_RUN` |
| chatgpt (OpenAI) | `sirag-chatgpt-dev.zip` | `plugins/chatgpt/custom-gpt-instructions.md`, `plugins/chatgpt/openapi-actions.json` | `@sirag` / Custom GPT | `NOT_RUN` |
| claude-code (Anthropic) | `.claude/skills/sirag` (`sirag-claude-code-dev.zip`) | `plugins/claude-code/.claude-plugin/plugin.json`, `plugins/claude-code/.mcp.json` | `/sirag` / `/sirag:sirag` | `NOT_RUN` |
| claude-ai / Desktop (Anthropic) | `sirag-claude-ai-dev.zip` | `plugins/claude-ai/claude_desktop_config.json`, `scripts/sirag_mcp.mjs` | Custom Skill + MCP | `NOT_RUN` |
| antigravity (Google) | `.agents/skills/sirag` (`sirag-antigravity-dev.zip`) | `plugins/antigravity/plugin.json`, `plugins/antigravity/mcp_config.json` | `/sirag` or `@standalone/SKILL.md` | `NOT_RUN` |
| cursor | `.cursor/skills/sirag` (`sirag-cursor-dev.zip`) | `plugins/cursor/mcp.json`, `scripts/sirag_mcp.mjs` | `/sirag` or `@sirag` | `NOT_RUN` |

Do not auto-install or publish to third-party marketplaces without owner authorization; review scope and `network_policy` gates before authorizing `sirag_discover_literature`.
