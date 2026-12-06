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

Copilot CLI 1.0.119 on Windows installed SIRAG from the local marketplace in an isolated profile (`0.4.0-dev` baseline). In a test with a scripted loopback provider, the CLI loaded the packaged skill, launched MCP and returned the result of one offline metadata planning call. For `4.1.0` (`39` MCP tools, `20,263` GeoLex concepts, `30` §5.1 branches, Quality Max V2), native archive bytes and isolated MCP stdio passed locally while live Copilot Chat/CLI execution stays `NOT_RUN`. Copilot 1.0.119 marks direct-path plugin installation as deprecated. [Compatibility evidence](../../docs/PLATFORM_COMPATIBILITY.md)

## VS Code workspace skill

Stage the portable skill with `python scripts/install_local_skill.py --target github-copilot`. The folder is `.github/skills/sirag/`. Use `/sirag` where supported, or reference `#file:standalone/SKILL.md` in a repository checkout. The native CLI installation described above uses the generated plugin archive. [GitHub agent skill guide](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills)
