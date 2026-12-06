# SIRAG — Anthropic Claude AI & Claude Desktop Adapter

- **Claude.ai Web / Custom Skill Upload:** Upload [sirag-claude-ai-dev.zip](../packages/sirag-claude-ai-dev.zip) in Claude Capabilities / Custom Skills (where your plan supports Custom Skills).
- **Claude Desktop MCP Integration:** Merge [claude_desktop_config.json](./claude_desktop_config.json) into your `claude_desktop_config.json` replacing `/ABSOLUTE/PATH/TO/SIRAG/scripts/sirag_mcp.mjs` with your local path to `scripts/sirag_mcp.mjs`.
- **Official Reference:** https://support.claude.com/en/articles/12512198-how-to-create-custom-skills
- **Release `4.1.0` Scope:** Includes canonical `61`-skill workflow (`20,263` GeoLex concepts, `30` §5.1 branches, independent Groundwater Research, GCC/Egypt drainage codes, GeoAI/EO, read-only IoT, Kappa/RoB/CSL review) and `39`-tool local MCP desktop adapter (`sirag_mcp.mjs`).
- **Verification Status:** ZIP bytes & `39`-tool `sirag_mcp.mjs` stdio protocol verified locally; Claude Desktop/Web upload & runtime execution for `4.1.0` remain `NOT_RUN`.
