"""Layouts for the development packages that include SIRAG's local MCP runtime."""
import json
import re

PLUGIN_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
MCP_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"
SERVER_PATH = "framework/scripts/sirag_mcp.mjs"
ANTIGRAVITY_SKILL_PATH = "plugins/antigravity/SKILL.md"
ANTIGRAVITY_SKILL_BODY_LIMIT = 24_000

# Host-specific configuration files and the path variables each loader expands.
PROFILES = {
    "codex": ("mcp.json", "${PLUGIN_ROOT}"),
    "github-copilot": ("mcp.json", "${PLUGIN_ROOT}"),
    "claude-code": (".mcp.json", "${CLAUDE_PLUGIN_ROOT}"),
    "cursor": ("mcp.json", "${CURSOR_PLUGIN_ROOT}"),
    "antigravity": ("mcp_config.json", "${PLUGIN_ROOT}"),
    "gemini-cli": ("gemini-extension.json", "${extensionPath}"),
}


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def bundled_reference_paths(cache):
    """Return sorted self-contained standalone reference guides present in the bundle cache."""
    return sorted(
        key for key in cache
        if key.startswith("references/") and key.endswith(".md") and key != "references/README.md"
    )


def skill_sources(host, cache):
    refs = {ref: ref for ref in bundled_reference_paths(cache)}
    if host != "antigravity":
        return {"SKILL.md": "standalone/SKILL.md", "NOTICE.md": "NOTICE.md", **refs}
    entry = cache[ANTIGRAVITY_SKILL_PATH]
    if len(entry) > ANTIGRAVITY_SKILL_BODY_LIMIT or b"(WORKFLOW.md)" not in entry:
        raise ValueError("Antigravity skill entry exceeds the load limit or lacks the bundled workflow link")
    return {"WORKFLOW.md": "standalone/SKILL.md", "SKILL.md": ANTIGRAVITY_SKILL_PATH, "NOTICE.md": "NOTICE.md", **refs}


def native_files(host, cache):
    config_path, root_variable = PROFILES[host]
    source_manifest = {
        "codex": "plugin.json",
        "github-copilot": "plugin.json",
        "claude-code": ".claude-plugin/plugin.json",
        "cursor": ".cursor-plugin/plugin.json",
        "antigravity": "plugin.json",
        "gemini-cli": "gemini-extension.json",
    }[host]
    source = json.loads(cache[f"plugins/{host}/{source_manifest}"])
    manifest = {key: source[key] for key in ("name", "description", "version")}
    skill_version = re.search(rb'^  version: "([0-9A-Za-z.+-]+)"$', cache["standalone/SKILL.md"], re.M)
    if skill_version is None or manifest["version"] != skill_version.group(1).decode("ascii"):
        raise ValueError(f"Plugin version differs from the canonical skill for {host}")
    server = {"command": "node", "args": [f"{root_variable}/{SERVER_PATH}"]}
    files = {}

    if host in {"codex", "github-copilot"}:
        manifest.update({"$schema": PLUGIN_SCHEMA, "license": "MIT"})
        if host == "codex":
            manifest["extensions"] = {"com.openai": {"requires_local_executor": True}}
        files["plugin.json"] = json_bytes(manifest)
        server["type"] = "stdio"
        files[config_path] = json_bytes({"$schema": MCP_SCHEMA, "mcpServers": {"sirag": server}})
    elif host == "gemini-cli":
        manifest["mcpServers"] = {"sirag": server}
        files[config_path] = json_bytes(manifest)
    else:
        if host == "antigravity":
            manifest.update({key: source[key] for key in ("displayName", "author", "homepage", "repository", "suggestedPrompts")})
            manifest["$schema"] = "https://antigravity.google/schemas/v1/plugin.json"
        elif host == "claude-code":
            manifest["author"] = source["author"]
            manifest["repository"] = source["repository"]
            manifest["mcpServers"] = "./.mcp.json"
            files["commands/sirag.md"] = cache[f"plugins/{host}/commands/sirag.md"]
            files["commands/sirag-review.md"] = cache[f"plugins/{host}/commands/sirag-review.md"]
        files[source_manifest] = json_bytes(manifest)
        files[config_path] = json_bytes({"mcpServers": {"sirag": server}})

    files.update({f"skills/sirag/{dest}": cache[source] for dest, source in skill_sources(host, cache).items()})
    files["LICENSE"] = cache["LICENSE"]
    files["README.md"] = (
        "# SIRAG local research plugin\n\n"
        "This development package includes the SIRAG skill and its local Node MCP server. "
        "Document and source-folder operations use Python and the documented document dependencies. "
        "Set `SIRAG_WORKSPACE_ROOT` in the MCP process environment to the absolute path of the "
        "project authorized for file operations. See the "
        "[installation guide](framework/plugins/INSTALL_EN.md).\n"
    ).encode("utf-8")
    # Keep the framework outside the host's skill discovery directory. Use the
    # same reviewed allowlist as the full bundle, including its runtime data.
    files.update({f"framework/{name}": data for name, data in cache.items()})
    return files
