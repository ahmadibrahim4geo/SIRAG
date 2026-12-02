# SIRAG — OpenAI Codex Adapter

- **Project-local Agent Skill:** `.agents/skills/sirag/SKILL.md` (already staged in repo root; refresh or install globally via `python scripts/install_local_skill.py --target codex` or `--target codex-global`).
- **Codex Plugin Manifest & MCP:** [plugin.json](./plugin.json) + [.mcp.json](./.mcp.json) wiring `scripts/sirag_mcp.mjs` stdio tools.
- **Chat Invocation in Codex:** Mention `$sirag` directly in your Codex prompt (for example: `$sirag أعدّ ورقة بحثية عن... بحد أقصى 6 صفحات`), or use `/plugins` to manage installed plugins; Codex also auto-matches skills from `.agents/skills/sirag/SKILL.md`.
- **Official Reference:** https://developers.openai.com/plugins/concepts/skills
- **Verification Status:** `.agents/skills/sirag` sync & `sirag_mcp.mjs` stdio protocol tested locally; live Codex host loading remains `NOT_RUN`.
