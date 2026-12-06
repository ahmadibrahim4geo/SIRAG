# SIRAG — Gemini CLI Extension Adapter

- **Official Documentation Reviewed (2026-12-04):** https://geminicli.com/docs/
- **Extension manifest:** The local `4.1.0` skill (`61` skills, `20,263` GeoLex concepts, `30` §5.1 branches, Quality Max V2) and `39`-tool MCP server (`sirag_extract_task_contract`, `sirag_export_provenance`, Kappa/RoB/CSL, Groundwater & Hydraulics) are configured through the [extension manifest](gemini-extension.json). Stage the skill with `python scripts/install_local_skill.py --target gemini-cli --force`.
- **Install & Manage:** `gemini extensions install ./dist/native/sirag-gemini-cli-plugin` or unzip [sirag-gemini-cli-dev.zip](../packages/sirag-gemini-cli-dev.zip).
- **Verification Status:** `sirag_mcp.mjs` (all 39 tools, incl. TR, DIA, GeoLex, Entity Resolver, Equations & Domain QA) and extracted native package smoke checks pass; historical Gemini CLI `0.72.0` test verified isolated installation and MCP connection on `0.4.0-dev`, while interactive `4.1.0` chat invocation remains `NOT_RUN`.
