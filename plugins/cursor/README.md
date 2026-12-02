# SIRAG — Cursor Adapter

- **Project-local Skill:** `.cursor/skills/sirag/SKILL.md` — stage via `python scripts/install_local_skill.py --target cursor` (or extract [sirag-cursor-dev.zip](../packages/sirag-cursor-dev.zip)).
- **Cursor MCP Integration:** Copy [mcp.json](./mcp.json) to `.cursor/mcp.json` to connect `scripts/sirag_mcp.mjs` tools inside Cursor Agent.
- **Chat Invocation:** Type `/sirag` in Cursor Agent chat to run it once, or `@sirag` / `@SKILL.md` to attach its instructions as context.
- **Official Reference:** https://cursor.com/docs/skills
- **Verification Status:** `sirag_mcp.mjs` stdio test passes locally; Cursor desktop loading remains `NOT_RUN`.
