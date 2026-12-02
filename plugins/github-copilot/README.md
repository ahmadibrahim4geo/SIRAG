# SIRAG — GitHub Copilot CLI & VS Code Adapter

- **Official Documentation Reviewed (2026-12-02):** https://docs.github.com/ (Agent Plugins 1.0 & Copilot Customizations).
- **Capabilities Distinction:**
  - **GitHub Copilot CLI:** Extract `sirag-github-copilot-plugin-dev.zip` and install the plugin from its local folder. The repo marketplace expects that folder under `dist/native`. [Installation instructions](../INSTALL_EN.md#native-plugins-with-local-mcp)
  - **VS Code Copilot Chat / Agent Customizations:** Discovers project skills in `.github/skills/sirag/SKILL.md` (stage with `python scripts/install_local_skill.py --target github-copilot`), MCP via `.vscode/mcp.json` or [mcp.json](./mcp.json), and file/workspace references (`#file:standalone/SKILL.md`).
- **Chat Invocation:** Reference `#file:standalone/SKILL.md` in VS Code Agent chat or enable the plugin in **Agent Customizations / Configure Marketplaces**, then describe your task in Quick/Guided/Expert mode.
- **Verification Status:** Manifest JSON valid; live Copilot CLI and VS Code runtime installation remain `NOT_RUN`.
