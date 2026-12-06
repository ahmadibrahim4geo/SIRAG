# SIRAG — Cursor Adapter

## Project setup

1. From the SIRAG checkout, stage the skill with `python scripts/install_local_skill.py --target cursor` or extract the [portable archive](../packages/sirag-cursor-dev.zip) into the project.
2. Create `.cursor/mcp.json` in the checkout using [the project config](mcp.json). If that file exists, merge the `sirag` entry into `mcpServers` and keep the other entries. The relative Node argument resolves from the checkout root. Set `SIRAG_WORKSPACE_ROOT` in the server environment to the absolute path of the authorized research workspace for file operations.
3. From the Git project root, run `agent mcp enable sirag`, `agent mcp list`, and `agent mcp list-tools sirag`. In desktop chat, use `/sirag` or attach the staged `SKILL.md`. [Project and user MCP configuration](https://docs.grok.com/build/agents-window/mcp#configuration-locations)

## Native plugin

Extract `sirag-cursor-plugin-dev.zip` from the [development package bundle](../INSTALL_EN.md#native-plugins-with-local-mcp). For desktop, follow the client's [local plugin instructions](https://docs.grok.com/build/agents-window/plugins#test-plugins-locally). Cursor CLI `2026.12.02-8b70b6c` exposes `--plugin-dir <path>` for the extracted plugin folder. Its stock `mcp list` inspects project and user MCP configuration. Use the project setup above to verify a direct connection.

## Windows verification

Cursor desktop `3.32.25` loaded the extracted plugin from `~/.cursor/plugins/local` in Windows Sandbox with networking disabled. The installed skill matched the published skill by SHA-256. `Cursor Plugins.log` reported one loaded plugin with zero failures, and the workbench registered `plugin-sirag-cursor-plugin-sirag` from the package. Opening the MCP connection failed at `api2.cursor.sh` in the offline guest, and chat showed the sign-in screen. Skill invocation and desktop tool execution remain unverified.

Cursor CLI `2026.12.02-8b70b6c` previously approved the shipped project configuration, reported `sirag: ready`, and listed the then-17 tools against the extracted `0.4.0-dev` runtime in an isolated Git project; the `4.1.0` native bundle (`39` MCP tools, `20,263` GeoLex concepts, `30` §5.1 branches, Quality Max V2) passes isolated stdio verification while live Cursor UI/chat invocation remains unverified. [Compatibility matrix](../../docs/PLATFORM_COMPATIBILITY.md)
