# SIRAG — Anthropic Claude Code Adapter

- **Project-local Skill:** `.claude/skills/sirag/SKILL.md` — stage safely with `python scripts/install_local_skill.py --target claude-code` (or unzip `plugins/packages/sirag-claude-code-dev.zip`).
- **Claude Code Plugin Layout:** [.claude-plugin/plugin.json](./.claude-plugin/plugin.json) + [.mcp.json](./.mcp.json) wiring `node scripts/sirag_mcp.mjs` from repository root (adjust `args` to absolute path if loaded outside repo root).
- **Chat Invocation:** Type `/sirag` in Claude Code (or `/sirag:sirag` when loaded as a namespaced plugin), or trigger via natural research prompts matching `SKILL.md`.
- **Official Reference:** https://code.claude.com/docs/en/skills
- **Verification Status:** `sirag_mcp.mjs` stdio protocol tested locally; live Anthropic Claude Code CLI host loading remains `NOT_RUN`.
