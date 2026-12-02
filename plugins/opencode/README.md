# SIRAG — OpenCode Adapter

- [OpenCode skill discovery and invocation](https://opencode.ai/docs/skills/)
- **Skill Discovery Paths:** OpenCode scans `.opencode/skills/sirag/SKILL.md` (stage with `python scripts/install_local_skill.py --target opencode`), `~/.config/opencode/skills/sirag/SKILL.md` (`--target opencode-global`), and compatible `.claude/skills/sirag/SKILL.md`.
- **MCP Integration:** Merge the `"mcp"` block in [opencode.json](./opencode.json) into your `opencode.jsonc` / `opencode.json` to connect `scripts/sirag_mcp.mjs`.
- **Invocation** Mention `@sirag` in OpenCode v2. Use the `plan` agent for Guided research planning and read-only manuscript audits. Use the `build` agent for authorized DOCX or GIS actions.

## Windows verification

OpenCode Desktop v2.4.3, using its bundled server in an isolated project, recognized the skill extracted from `sirag-opencode-dev.zip`. The local `GET /api/skill` list contained `sirag`, and the experimental skill-file route returned the current instructions. The configured local MCP server reached `connected`. During startup the list initially showed only built-in entries. The check used bounded polling of the same server and confirmed `sirag` when it appeared. Chat-model invocation remains `NOT_RUN`. [OpenCode API](https://opencode.ai/docs/api)
