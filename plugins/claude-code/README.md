# SIRAG for Claude Code

Extract `sirag-claude-code-plugin-dev.zip` under `dist/native` in the repository, then register its local marketplace. [Native package guide](../INSTALL_EN.md#native-plugins-with-local-mcp) · [Claude Code installation](https://code.claude.com/docs/en/plugins/install)

```powershell
python -m zipfile -e dist/native/sirag-claude-code-plugin-dev.zip dist/native
claude plugin marketplace add ./.claude-plugin/marketplace.json
claude plugin install sirag@sirag-local-plugins
claude plugin list --json
claude mcp list
```

Use `/sirag:sirag` for the plugin skill or `/sirag:sirag-review` for the review command. Both commands, `39` MCP tools (`sirag_extract_task_contract`, `sirag_export_provenance`, Kappa/RoB review flow, CSL bibliography rendering), and `20,263` GeoLex concepts ship inside the `4.1.0` native bundle (`dist/native/sirag-claude-code-plugin`). To use the portable workspace skill, run `python scripts/install_local_skill.py --target claude-code --force` and use `/sirag`.

Claude Code 2.1.335 on Windows installed the prior baseline plugin from an isolated local marketplace and connected to the bundled MCP command. Native `4.1.0` package validation verified both slash commands and isolated `39`-tool MCP stdio execution; live interactive chat on `4.1.0` remains `NOT_RUN`. [Compatibility evidence](../../docs/PLATFORM_COMPATIBILITY.md)
