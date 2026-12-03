# SIRAG for GitHub Copilot CLI and VS Code

## Copilot CLI

Build or obtain `sirag-github-copilot-plugin-dev.zip`. From the repository root, extract its plugin folder under `dist/native` and install through the repository's local marketplace. [Native package guide](../INSTALL_EN.md#native-plugins-with-local-mcp) · [GitHub CLI plugin reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference)

```powershell
python -m zipfile -e dist/native/sirag-github-copilot-plugin-dev.zip dist/native
copilot plugin marketplace add .
copilot plugin install sirag@sirag-copilot-plugins
copilot plugin list --json
copilot skill list
copilot mcp get sirag
```

Copilot CLI 1.0.119 on Windows installed SIRAG from the local marketplace in an isolated profile. Its skill list included the bilingual SIRAG skill with canonical bytes, and its MCP registry enabled the packaged `node` server. The server command resolved from that configuration answered a synthetic MCP request when run independently. Model-driven tool calls and VS Code were untested. Copilot 1.0.119 marks direct-path plugin installation as deprecated. [Compatibility evidence](../../docs/PLATFORM_COMPATIBILITY.md)

## VS Code workspace skill

Stage the portable skill with `python scripts/install_local_skill.py --target github-copilot`. The folder is `.github/skills/sirag/`. Use `/sirag` where supported, or reference `#file:standalone/SKILL.md` in a repository checkout. The native CLI installation described above uses the generated plugin archive. [GitHub agent skill guide](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills)
