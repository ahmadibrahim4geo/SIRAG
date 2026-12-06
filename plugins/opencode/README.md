# SIRAG — OpenCode Adapter

- [OpenCode skill discovery and invocation](https://opencode.ai/docs/skills/)
- **Skill Discovery Paths:** OpenCode scans `.opencode/skills/sirag/SKILL.md` (stage with `python scripts/install_local_skill.py --target opencode`), `~/.config/opencode/skills/sirag/SKILL.md` (`--target opencode-global`), and compatible `.claude/skills/sirag/SKILL.md`.
- **MCP Integration:** Merge the `"mcp"` block in [opencode.json](./opencode.json) into your `opencode.jsonc` / `opencode.json` to connect `scripts/sirag_mcp.mjs`.
- **Invocation** Mention `@sirag` in OpenCode v2. Use the `plan` agent for Guided research planning and read-only manuscript audits. Use the `build` agent for authorized DOCX or GIS actions.

## Windows verification

OpenCode Desktop v2.4.3, using its bundled server in an isolated project, recognized the prior baseline skill extracted from `sirag-opencode-dev.zip` (`GET /api/skill` + local MCP `connected`). The rebuilt `4.1.0` portable archive & `39`-tool `opencode.json` adapter bytes are verified locally; interactive chat-model invocation remains `NOT_RUN`. [OpenCode API](https://opencode.ai/docs/api)
