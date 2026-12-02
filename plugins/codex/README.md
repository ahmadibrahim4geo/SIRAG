# SIRAG — OpenAI Codex Adapter

- **Project-local Agent Skill:** `.agents/skills/sirag/SKILL.md` (already staged in repo root; refresh or install globally via `python scripts/install_local_skill.py --target codex` or `--target codex-global`).
- **Plugin with local MCP:** Build or download `sirag-codex-plugin-dev.zip` and extract it under `dist/native` before using the repo marketplace. [Installation instructions](../INSTALL_EN.md#native-plugins-with-local-mcp)
- **Chat Invocation in Codex:** Mention `$sirag` directly in your Codex prompt (for example: `$sirag أعدّ ورقة بحثية عن... بحد أقصى 6 صفحات`), or use `/plugins` to manage installed plugins; Codex also auto-matches skills from `.agents/skills/sirag/SKILL.md`.
- **Official Reference:** https://developers.openai.com/plugins/concepts/skills
- **Verification:** Codex CLI installed the generated plugin in an isolated profile. The app server recognized its skill, listed the 17 tools and ran a local source catalog lookup. [Test scope](../../docs/PLATFORM_COMPATIBILITY.md)
