# SIRAG — Antigravity Plugin & Skill Adapter

- **Skill Staging (`workspace` / `global`):** `.agents/skills/sirag/SKILL.md` (already staged in repo) or `~/.gemini/config/skills/sirag/SKILL.md` via `python scripts/install_local_skill.py --target antigravity-global`.
- **Plugin Manifest & MCP Config:** [plugin.json](./plugin.json) and [mcp_config.json](./mcp_config.json) (exposing `scripts/sirag_mcp.mjs` stdio tools: `sirag_discover_geodata`, `sirag_discover_literature`, `sirag_audit_source_report`, `sirag_audit_academic_text`, `sirag_plan_page_budget`, `sirag_source_learning_plan`, `sirag_search_methods`).
- **Chat Invocation:** Type `/sirag` (where skill slash-commands are enabled), reference `@standalone/SKILL.md`, or paste a structured prompt from `index.html`; Antigravity also loads `.agents/skills/sirag/SKILL.md` progressively when prompts match its bilingual description.
- **Official Reference:** https://antigravity.google/docs/skills
- **Verification Status:** `sirag_mcp.mjs` tested locally via stdio JSON-RPC test; host Antigravity plugin installation remains `NOT_RUN` (check permissions before running external network search tools).
