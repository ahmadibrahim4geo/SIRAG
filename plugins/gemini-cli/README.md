# SIRAG — Gemini CLI Extension Adapter

- **Official Documentation Reviewed (2026-12-02):** https://geminicli.com/docs/
- **Extension Manifest:** [gemini-extension.json](./gemini-extension.json) exposes `SKILL.md` context and the 10-tool `sirag` MCP server (`scripts/sirag_mcp.mjs`). Also stage local skills via `python scripts/install_local_skill.py --target gemini-cli` or `.gemini/skills/sirag`.
- **Install & Manage:** `gemini extensions install ./plugins/gemini-cli` (from repo root) or unzip [sirag-gemini-cli-dev.zip](../packages/sirag-gemini-cli-dev.zip).
- **Verification Status:** `sirag_mcp.mjs` tested via stdio suite; live Gemini CLI extension installation remains `NOT_RUN`.
