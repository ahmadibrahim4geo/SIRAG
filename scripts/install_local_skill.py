"""Install canonical SIRAG skill or native plugin with 100% 44-tool runtime parity."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path

if __package__:
    from .native_plugin_profiles import ANTIGRAVITY_SKILL_PATH, native_files, skill_sources
else:
    from native_plugin_profiles import ANTIGRAVITY_SKILL_PATH, native_files, skill_sources

ROOT = Path(__file__).resolve().parents[1]

PROJECT_TARGETS = {
    "workspace": (".agents", "skills", "sirag"),
    "codex": (".agents", "skills", "sirag"),
    "claude-code": (".claude", "skills", "sirag"),
    "cursor": (".cursor", "skills", "sirag"),
    "gemini-cli": (".gemini", "skills", "sirag"),
    "github-copilot": (".github", "skills", "sirag"),
    "opencode": (".opencode", "skills", "sirag"),
    "antigravity": (".agents", "skills", "sirag"),
}

GLOBAL_TARGETS = {
    "antigravity-global": (".gemini", "config", "skills", "sirag"),
    "gemini-global": (".gemini", "skills", "sirag"),
    "codex-global": (".agents", "skills", "sirag"),
    "claude-global": (".claude", "skills", "sirag"),
    "cursor-global": (".cursor", "skills", "sirag"),
    "copilot-global": (".copilot", "skills", "sirag"),
    "opencode-global": (".config", "opencode", "skills", "sirag"),
}

PLUGIN_TARGETS = {
    "antigravity-plugin": ("antigravity", (".gemini", "config", "plugins", "sirag"), (".agents", "plugins", "sirag")),
}

ALL_TARGETS = [*PROJECT_TARGETS.keys(), *GLOBAL_TARGETS.keys(), *PLUGIN_TARGETS.keys()]


def detect_ocr_venv_python() -> str | None:
    if os.name == "nt":
        local_app = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        candidate = Path(local_app) / "SIRAG" / "tools" / "venv312" / "Scripts" / "python.exe"
    else:
        candidate = Path.home() / ".local" / "share" / "sirag" / "tools" / "venv312" / "bin" / "python"
    return str(candidate) if candidate.is_file() else None


def detect_canonical_version() -> str:
    text = (ROOT / "standalone" / "SKILL.md").read_text(encoding="utf-8")
    m = re.search(r'^  version:\s*"([0-9A-Za-z.+-]+)"$', text, re.M)
    return m.group(1) if m else "4.4.0"


def target_dir(target: str, project_dir: str | Path | None = None) -> Path:
    home = Path.home()
    if target in PROJECT_TARGETS:
        base = Path(project_dir).resolve() if project_dir is not None else ROOT
        return base.joinpath(*PROJECT_TARGETS[target])
    if target in GLOBAL_TARGETS:
        return home.joinpath(*GLOBAL_TARGETS[target])
    if target in PLUGIN_TARGETS:
        _, global_parts, project_parts = PLUGIN_TARGETS[target]
        if project_dir is not None:
            return Path(project_dir).resolve().joinpath(*project_parts)
        return home.joinpath(*global_parts)
    raise ValueError(f"Unsupported target: {target}")


def _reference_rel_paths() -> list[str]:
    refs_dir = ROOT / "references"
    if not refs_dir.is_dir():
        return []
    return sorted(
        f"references/{p.name}"
        for p in refs_dir.iterdir()
        if p.is_file() and p.suffix == ".md" and p.name != "README.md"
    )


def _runtime_pointer_bytes(self_contained: bool = False) -> bytes:
    version = detect_canonical_version()
    ocr_venv = detect_ocr_venv_python()
    if self_contained:
        payload = {
            "schema_version": 1,
            "product": "SIRAG",
            "version": version,
            "runtime_mode": "SELF_CONTAINED",
            "parity_status": "FULL_44_TOOL_PARITY",
            "tools_count": 44,
            "skills_count": 61,
            "cli_entry": "runtime/scripts/sirag_cli.mjs",
            "mcp_entry": "runtime/scripts/sirag_mcp.mjs",
            "ocr_venv_python": ocr_venv,
        }
    else:
        payload = {
            "schema_version": 1,
            "product": "SIRAG",
            "version": version,
            "runtime_mode": "LINKED_ENGINE",
            "parity_status": "FULL_44_TOOL_PARITY",
            "tools_count": 44,
            "skills_count": 61,
            "sirag_home": str(ROOT.resolve()),
            "cli_entry": str((ROOT / "scripts" / "sirag_cli.mjs").resolve()),
            "mcp_entry": str((ROOT / "scripts" / "sirag_mcp.mjs").resolve()),
            "ocr_venv_python": ocr_venv,
        }
    return (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _load_full_bundle_cache() -> dict[str, bytes]:
    from build_skill_bundle import canonical_bytes, safe
    explicit = json.loads((ROOT / "plugins" / "full-bundle-files.json").read_text(encoding="utf-8"))
    return {rel: canonical_bytes(safe(ROOT, rel), rel) for rel in explicit}


def canonical_payload(
    target: str = "workspace",
    *,
    with_runtime: bool = False,
    self_contained: bool = False,
) -> dict[str, bytes]:
    if target in PLUGIN_TARGETS:
        host = PLUGIN_TARGETS[target][0]
        cache = _load_full_bundle_cache()
        files = native_files(host, cache)
        # Ensure installed plugin resolves absolute framework path if host does not expand ${PLUGIN_ROOT}
        return files

    host = "antigravity" if target in {"antigravity", "antigravity-global"} else target
    paths = ["standalone/SKILL.md", "NOTICE.md", *_reference_rel_paths()]
    if host == "antigravity":
        paths.append(ANTIGRAVITY_SKILL_PATH)
    cache = {name: (ROOT / name).read_bytes().replace(b"\r\n", b"\n") for name in paths}
    payload = {dest: cache[src] for dest, src in skill_sources(host, cache).items()}
    if with_runtime or self_contained:
        payload["sirag_runtime.json"] = _runtime_pointer_bytes(self_contained=self_contained)
    if self_contained:
        full_cache = _load_full_bundle_cache()
        for rel, data in full_cache.items():
            if rel.startswith(".agents/skills/sirag/"):
                continue
            payload[f"runtime/{rel}"] = data
    return payload


def register_global_mcp(host: str = "antigravity", *, server_entry: Path | None = None, check_only: bool = False) -> dict:
    """Safely register SIRAG's 44-tool stdio MCP server in the host's global mcp_config.json."""
    if host != "antigravity":
        raise ValueError(f"Global MCP registration currently supports host='antigravity', got: {host}")
    cfg_path = Path.home() / ".gemini" / "config" / "mcp_config.json"
    mcp_script = str((server_entry or (ROOT / "scripts" / "sirag_mcp.mjs")).resolve())
    desired_entry = {
        "command": "node",
        "args": [mcp_script],
    }
    existing = {}
    if cfg_path.is_file():
        existing = json.loads(cfg_path.read_text(encoding="utf-8"))
        if not isinstance(existing, dict):
            raise ValueError(f"Unexpected JSON root in {cfg_path}")
    servers = dict(existing.get("mcpServers") or {})
    already = servers.get("sirag") == desired_entry
    if check_only:
        return {
            "mcp_config": str(cfg_path),
            "status": "IN_SYNC" if already else "OUT_OF_SYNC_OR_MISSING",
            "entry": desired_entry,
        }
    if not already:
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        servers["sirag"] = desired_entry
        existing["mcpServers"] = servers
        cfg_path.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "mcp_config": str(cfg_path),
        "status": "ALREADY_CURRENT" if already else "REGISTERED_OR_UPDATED",
        "entry": desired_entry,
    }


def _check_no_symlink_components(dest: Path, out: Path) -> None:
    cur = out
    while cur != dest and cur != cur.parent:
        if cur.is_symlink():
            raise ValueError(f"Refusing symlink target: {cur}")
        cur = cur.parent


def install(
    target: str,
    force: bool = False,
    check_only: bool = False,
    *,
    project_dir: str | Path | None = None,
    with_runtime: bool | None = None,
    self_contained: bool = False,
    register_mcp: bool = False,
) -> dict:
    dest = target_dir(target, project_dir=project_dir)
    # Default: attach sirag_runtime.json for all global installs and external project installs
    # so every Global Skill and Project Skill gets 100% 44-tool CLI parity automatically.
    # Keep repo-internal `workspace` staging clean and portable (no machine-local paths in git).
    auto_runtime = (
        target in GLOBAL_TARGETS
        or (project_dir is not None and target in PROJECT_TARGETS)
    )
    include_runtime = auto_runtime if with_runtime is None else bool(with_runtime)
    payload = canonical_payload(
        target,
        with_runtime=include_runtime,
        self_contained=self_contained,
    )

    # For installed plugins on disk, expand ${PLUGIN_ROOT} to the actual installed directory
    # so MCP works even on hosts that do not expand ${PLUGIN_ROOT} automatically.
    if target in PLUGIN_TARGETS and "mcp_config.json" in payload:
        dest_posix = dest.resolve().as_posix()
        payload["mcp_config.json"] = payload["mcp_config.json"].replace(
            b"${PLUGIN_ROOT}", dest_posix.encode("utf-8")
        )

    if check_only:
        matches = {
            name: (dest / name).is_file() and (dest / name).read_bytes() == data
            for name, data in payload.items()
        }
        result = {
            "target": target,
            "path": str(dest),
            "runtime_parity": (
                "NATIVE_PLUGIN_MCP_AND_CLI"
                if target in PLUGIN_TARGETS
                else ("SELF_CONTAINED_44_TOOLS" if self_contained else ("LINKED_ENGINE_44_TOOLS" if include_runtime else "WORKSPACE_REPO_44_TOOLS"))
            ),
            "status": "IN_SYNC" if all(matches.values()) else "OUT_OF_SYNC_OR_MISSING",
            "files": matches if len(matches) <= 30 else {"total": len(matches), "matched": sum(matches.values())},
        }
        if register_mcp:
            result["global_mcp"] = register_global_mcp("antigravity", check_only=True)
        return result

    dest.mkdir(parents=True, exist_ok=True)
    pending = {}
    unchanged = []
    for name, data in payload.items():
        out = dest / name
        _check_no_symlink_components(dest, out)
        if out.exists():
            existing = out.read_bytes()
            if existing == data:
                unchanged.append(name)
                continue
            if not force:
                raise FileExistsError(
                    f"Existing differing file at {out}; rerun with --force to update"
                )
        pending[name] = data

    for name, data in pending.items():
        out = dest / name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)

    result = {
        "target": target,
        "path": str(dest),
        "runtime_parity": (
            "NATIVE_PLUGIN_MCP_AND_CLI"
            if target in PLUGIN_TARGETS
            else ("SELF_CONTAINED_44_TOOLS" if self_contained else ("LINKED_ENGINE_44_TOOLS" if include_runtime else "WORKSPACE_REPO_44_TOOLS"))
        ),
        "status": "INSTALLED_OR_UPDATED" if pending else "ALREADY_CURRENT",
        "written_count": len(pending),
        "unchanged_count": len(unchanged),
        "written": list(pending) if len(pending) <= 30 else list(pending)[:20] + [f"... (+{len(pending) - 20} more)"],
        "unchanged": unchanged if len(unchanged) <= 30 else unchanged[:20] + [f"... (+{len(unchanged) - 20} more)"],
        "sha256": {k: hashlib.sha256(v).hexdigest() for k, v in payload.items()} if len(payload) <= 30 else {
            "total_files": len(payload),
            "manifest_sha256": hashlib.sha256(
                "\n".join(f"{k}:{hashlib.sha256(v).hexdigest()}" for k, v in sorted(payload.items())).encode("utf-8")
            ).hexdigest(),
        },
    }
    if register_mcp:
        mcp_target = (dest / "runtime" / "scripts" / "sirag_mcp.mjs") if self_contained else (
            (dest / "framework" / "scripts" / "sirag_mcp.mjs") if target in PLUGIN_TARGETS else (ROOT / "scripts" / "sirag_mcp.mjs")
        )
        result["global_mcp"] = register_global_mcp("antigravity", server_entry=mcp_target, check_only=False)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, choices=ALL_TARGETS)
    parser.add_argument("--project-dir", default=None, help="Install a project-level skill/plugin into an external research directory")
    parser.add_argument("--with-runtime", action="store_true", help="Write sirag_runtime.json pointer for 44-tool CLI parity")
    parser.add_argument("--self-contained", action="store_true", help="Bundle full reviewed SIRAG runtime inside the skill directory")
    parser.add_argument("--register-mcp", action="store_true", help="Also register SIRAG stdio MCP server in ~/.gemini/config/mcp_config.json")
    parser.add_argument("--force", action="store_true", help="Overwrite differing files")
    parser.add_argument("--check", action="store_true", help="Check installation status only")
    args = parser.parse_args()
    print(json.dumps(
        install(
            args.target,
            force=args.force,
            check_only=args.check,
            project_dir=args.project_dir,
            with_runtime=True if args.with_runtime else None,
            self_contained=args.self_contained,
            register_mcp=args.register_mcp,
        ),
        ensure_ascii=False,
        indent=2,
    ))
