"""Install canonical SIRAG standalone skill into an explicit local host directory."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def target_dir(target: str) -> Path:
    home = Path.home()
    mapping = {
        "workspace": ROOT / ".agents" / "skills" / "sirag",
        "codex": ROOT / ".agents" / "skills" / "sirag",
        "claude-code": ROOT / ".claude" / "skills" / "sirag",
        "cursor": ROOT / ".cursor" / "skills" / "sirag",
        "gemini-cli": ROOT / ".gemini" / "skills" / "sirag",
        "github-copilot": ROOT / ".github" / "skills" / "sirag",
        "opencode": ROOT / ".opencode" / "skills" / "sirag",
        "antigravity-global": home / ".gemini" / "config" / "skills" / "sirag",
        "gemini-global": home / ".gemini" / "skills" / "sirag",
        "codex-global": home / ".agents" / "skills" / "sirag",
        "claude-global": home / ".claude" / "skills" / "sirag",
        "opencode-global": home / ".config" / "opencode" / "skills" / "sirag",
    }
    if target not in mapping:
        raise ValueError(f"Unsupported target: {target}")
    return mapping[target]


def canonical_payload() -> dict[str, bytes]:
    skill = (ROOT / "standalone" / "SKILL.md").read_bytes().replace(b"\r\n", b"\n")
    notice = (ROOT / "NOTICE.md").read_bytes().replace(b"\r\n", b"\n")
    return {"SKILL.md": skill, "NOTICE.md": notice}


def install(target: str, force: bool = False, check_only: bool = False) -> dict:
    dest = target_dir(target)
    payload = canonical_payload()
    if check_only:
        matches = {
            name: (dest / name).is_file() and (dest / name).read_bytes() == data
            for name, data in payload.items()
        }
        return {
            "target": target,
            "path": str(dest),
            "status": "IN_SYNC" if all(matches.values()) else "OUT_OF_SYNC_OR_MISSING",
            "files": matches,
        }

    dest.mkdir(parents=True, exist_ok=True)
    written = []
    unchanged = []
    for name, data in payload.items():
        out = dest / name
        if out.is_symlink():
            raise ValueError(f"Refusing symlink target: {out}")
        if out.exists():
            existing = out.read_bytes()
            if existing == data:
                unchanged.append(name)
                continue
            if not force:
                raise FileExistsError(
                    f"Existing differing file at {out}; rerun with --force to update"
                )
        out.write_bytes(data)
        written.append(name)

    return {
        "target": target,
        "path": str(dest),
        "status": "INSTALLED_OR_UPDATED" if written else "ALREADY_CURRENT",
        "written": written,
        "unchanged": unchanged,
        "sha256": {k: hashlib.sha256(v).hexdigest() for k, v in payload.items()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--target",
        required=True,
        choices=[
            "workspace",
            "codex",
            "claude-code",
            "cursor",
            "gemini-cli",
            "github-copilot",
            "opencode",
            "antigravity-global",
            "gemini-global",
            "codex-global",
            "claude-global",
            "opencode-global",
        ],
    )
    parser.add_argument("--force", action="store_true", help="Overwrite differing files")
    parser.add_argument("--check", action="store_true", help="Check installation status only")
    args = parser.parse_args()
    print(json.dumps(install(args.target, force=args.force, check_only=args.check), indent=2))
