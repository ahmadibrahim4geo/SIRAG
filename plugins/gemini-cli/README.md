# SIRAG — Gemini CLI Extension Adapter

- **Official Documentation Reviewed (2026-12-04):** https://geminicli.com/docs/
- **Extension manifest:** The local V4.0 (`4.0.0`) skill and 37-tool MCP server are configured through the [extension manifest](gemini-extension.json). Stage the skill with `python scripts/install_local_skill.py --target gemini-cli`.
- **Install & Manage:** `gemini extensions install ./dist/native/sirag-gemini-cli-plugin` or unzip [sirag-gemini-cli-dev.zip](../packages/sirag-gemini-cli-dev.zip).
- **Verification Status:** `sirag_mcp.mjs` (all 37 tools, incl. TR, DIA, GeoLex, Entity Resolver, Equations & Domain QA) and extracted native package smoke checks pass; historical Gemini CLI `0.72.0` test verified isolated installation and MCP connection on `0.4.0-dev`, while interactive `4.0.0` chat invocation remains `NOT_RUN`.
