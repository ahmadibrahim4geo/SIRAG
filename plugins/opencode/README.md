# SIRAG — OpenCode Adapter

- **Official Documentation Reviewed (2026-12-02):** https://opencode.ai/docs
- **Skill Discovery Paths:** OpenCode scans `.opencode/skills/sirag/SKILL.md` (stage with `python scripts/install_local_skill.py --target opencode`), `~/.config/opencode/skills/sirag/SKILL.md` (`--target opencode-global`), and compatible `.claude/skills/sirag/SKILL.md`.
- **MCP Integration:** Merge the `"mcp"` block in [opencode.json](./opencode.json) into your `opencode.jsonc` / `opencode.json` to connect `scripts/sirag_mcp.mjs`.
- **Agents & Invocation:** Use OpenCode's `plan` agent for Guided research planning / read-only manuscript audits and `build` agent for authorized DOCX/GIS execution; trigger progressively by naming `sirag` or referencing `@standalone/SKILL.md`.
- **Verification Status:** `sirag_mcp.mjs` tested locally; live OpenCode runtime execution remains `NOT_RUN`.
