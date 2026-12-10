# SIRAG — OpenCode Adapter

- [OpenCode skill discovery and invocation](https://opencode.ai/docs/skills/)
- **Skill Discovery Paths:** OpenCode scans `.opencode/skills/sirag/SKILL.md` (stage with `python scripts/install_local_skill.py --target opencode`), `~/.config/opencode/skills/sirag/SKILL.md` (`--target opencode-global`), and compatible `.claude/skills/sirag/SKILL.md`.
- **MCP Integration:** Merge the `"mcp"` block in [opencode.json](./opencode.json) into your `opencode.jsonc` / `opencode.json` to connect `scripts/sirag_mcp.mjs`.
- **Invocation** Mention `@sirag` in OpenCode v2. Use the `plan` agent for Guided research planning and read-only manuscript audits. Use the `build` agent for authorized DOCX or GIS actions.

## Windows verification

OpenCode CLI `v2.4.5` connected live to SIRAG's local MCP server (`opencode mcp list` -> `✓ sirag connected`) in an isolated project with `sirag-opencode-dev.zip` extracted to `.opencode/skills/sirag/SKILL.md` (`69,236` bytes) and `opencode.json` (`mcp.servers.sirag`). Earlier OpenCode Desktop `v2.4.3` also confirmed skill discovery (`GET /api/skill`). Interactive chat-model invocation remains `NOT_RUN` without external LLM provider auth. [OpenCode API](https://opencode.ai/docs/api)
