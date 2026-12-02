# SIRAG — Gemini CLI Extension Adapter

- **Official Documentation Reviewed (2026-12-02):** https://geminicli.com/docs/
- **Extension manifest:** The local skill and 17-tool MCP server are configured through the [extension manifest](gemini-extension.json). Stage the skill with `python scripts/install_local_skill.py --target gemini-cli`.
- **Install & Manage:** `gemini extensions install ./plugins/gemini-cli` (from repo root) or unzip [sirag-gemini-cli-dev.zip](../packages/sirag-gemini-cli-dev.zip).
- **Verification Status:** `sirag_mcp.mjs` tested via stdio suite; live Gemini CLI extension installation remains `NOT_RUN`.
