#!/usr/bin/env python3
"""Build deterministic per-platform GitHub Release ZIP assets + SHA256SUMS.txt."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import build_skill_bundle
import build_lra_bundles
from scripts.alkp.packager import build_alkp_archive

ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_deterministic_zip(dest: Path, files: list[tuple[str, bytes]]) -> None:
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for arcname, data in sorted(files, key=lambda item: item[0]):
            info = zipfile.ZipInfo(arcname, ZIP_TIMESTAMP)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            zf.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(dest, "r") as zf:
        if zf.testzip() is not None:
            raise ValueError(f"ZIP CRC integrity failure: {dest.name}")


def canonical_text(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")


def build_release_assets(version: str, out_dir: Path, sync_tracked: bool = False) -> dict:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="sirag-rel-stage-") as tmp:
        tmp_path = Path(tmp)
        native_stage = tmp_path / "native"
        lra_stage = tmp_path / "lra"
        alkp_stage = tmp_path / "alkp"
        alkp_stage.mkdir(parents=True, exist_ok=True)

        # 1. Build all 18 canonical archives (portable, framework, standalone, 10 platform, 6 native MCP plugins)
        build_skill_bundle.build(native_stage, root=ROOT, native=True)

        # Verify built 18 archives independently via check_skill_archives.py
        check_report = tmp_path / "check_native.json"
        subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "check_skill_archives.py"),
                str(native_stage),
                "--native",
                "--built-only",
                "--report-json",
                str(check_report),
            ],
            cwd=ROOT,
            check=True,
        )

        # Optional: sync tracked plugins/packages/*-dev.zip + SHA256SUMS
        if sync_tracked:
            pkg_dir = ROOT / "plugins" / "packages"
            tracked_zips = sorted(
                p
                for p in native_stage.glob("sirag-*-dev.zip")
                if p.name not in ("sirag-standalone-dev.zip", "sirag-framework-dev.zip")
                and not p.name.endswith("-plugin-dev.zip")
            )
            checksum_lines = []
            for z in tracked_zips:
                target = pkg_dir / z.name
                shutil.copy2(z, target)
                checksum_lines.append(f"{sha256_file(target)}  {z.name}")
            (pkg_dir / "SHA256SUMS").write_bytes(("\n".join(checksum_lines) + "\n").encode("utf-8"))

        # 2. Copy general/full + 6 native plugin ZIPs with clean v<version> names
        direct_copies = [
            ("sirag-framework-dev.zip", f"sirag-framework-v{version}.zip"),
            ("sirag-portable-dev.zip", f"sirag-portable-v{version}.zip"),
            ("sirag-standalone-dev.zip", f"sirag-standalone-v{version}.zip"),
            ("sirag-antigravity-plugin-dev.zip", f"sirag-antigravity-plugin-v{version}.zip"),
            ("sirag-claude-code-plugin-dev.zip", f"sirag-claude-code-plugin-v{version}.zip"),
            ("sirag-codex-plugin-dev.zip", f"sirag-codex-plugin-v{version}.zip"),
            ("sirag-cursor-plugin-dev.zip", f"sirag-cursor-plugin-v{version}.zip"),
            ("sirag-gemini-cli-plugin-dev.zip", f"sirag-gemini-cli-plugin-v{version}.zip"),
            ("sirag-github-copilot-plugin-dev.zip", f"sirag-github-copilot-plugin-v{version}.zip"),
        ]
        for src_name, dst_name in direct_copies:
            shutil.copy2(native_stage / src_name, out_dir / dst_name)

        # 3. Build config-enriched release ZIPs for OpenCode, Claude.ai/Desktop, and ChatGPT
        standalone_skill = canonical_text(ROOT / "standalone" / "SKILL.md")
        notice_bytes = canonical_text(ROOT / "NOTICE.md")
        bundled_refs = sorted(
            p for p in (ROOT / "references").glob("*.md")
            if p.is_file() and p.name != "README.md"
        )

        write_deterministic_zip(
            out_dir / f"sirag-opencode-v{version}.zip",
            [
                (".opencode/skills/sirag/SKILL.md", standalone_skill),
                (".opencode/skills/sirag/NOTICE.md", notice_bytes),
                *((f".opencode/skills/sirag/references/{r.name}", canonical_text(r)) for r in bundled_refs),
                ("opencode.json", canonical_text(ROOT / "plugins" / "opencode" / "opencode.json")),
                ("README.md", canonical_text(ROOT / "plugins" / "opencode" / "README.md")),
            ],
        )
        write_deterministic_zip(
            out_dir / f"sirag-claude-ai-v{version}.zip",
            [
                ("sirag/SKILL.md", standalone_skill),
                ("sirag/NOTICE.md", notice_bytes),
                *((f"sirag/references/{r.name}", canonical_text(r)) for r in bundled_refs),
                ("claude_desktop_config.json", canonical_text(ROOT / "plugins" / "claude-ai" / "claude_desktop_config.json")),
                ("README.md", canonical_text(ROOT / "plugins" / "claude-ai" / "README.md")),
            ],
        )
        write_deterministic_zip(
            out_dir / f"sirag-chatgpt-v{version}.zip",
            [
                ("sirag/SKILL.md", standalone_skill),
                ("sirag/NOTICE.md", notice_bytes),
                *((f"sirag/references/{r.name}", canonical_text(r)) for r in bundled_refs),
                ("custom-gpt-instructions.md", canonical_text(ROOT / "plugins" / "chatgpt" / "custom-gpt-instructions.md")),
                ("openapi-actions.json", canonical_text(ROOT / "plugins" / "chatgpt" / "openapi-actions.json")),
                ("README.md", canonical_text(ROOT / "plugins" / "chatgpt" / "README.md")),
            ],
        )

        # 4. Build optional companion bundles: ALKP + Standalone LRA
        build_alkp_archive(alkp_stage)
        shutil.copy2(alkp_stage / "sirag-alkp-dev.zip", out_dir / f"sirag-alkp-v{version}.zip")

        build_lra_bundles.build_lra(lra_stage)
        lra_standalone_src = next(lra_stage.glob("literature-review-assistant-*.zip"))
        shutil.copy2(lra_standalone_src, out_dir / f"sirag-lra-standalone-v{version}.zip")

    # 5. Generate SHA256SUMS.txt & RELEASE_MANIFEST.json
    zips = sorted(out_dir.glob("*.zip"))
    sha_lines = []
    assets_meta = []
    for z in zips:
        digest = sha256_file(z)
        with zipfile.ZipFile(z, "r") as zf:
            if zf.testzip() is not None:
                raise ValueError(f"Corrupt ZIP asset: {z.name}")
            member_count = len(zf.namelist())
        sha_lines.append(f"{digest}  {z.name}")
        assets_meta.append(
            {
                "name": z.name,
                "bytes": z.stat().st_size,
                "entries": member_count,
                "sha256": digest,
            }
        )

    (out_dir / "SHA256SUMS.txt").write_bytes(("\n".join(sha_lines) + "\n").encode("utf-8"))
    git_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    manifest = {
        "schema_version": 1,
        "product": "SIRAG",
        "version": version,
        "tag": f"v{version}",
        "git_sha": git_sha,
        "total_zip_assets": len(assets_meta),
        "assets": assets_meta,
    }
    (out_dir / "RELEASE_MANIFEST.json").write_bytes(
        (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default="4.5.0")
    parser.add_argument("--out", type=Path, default=ROOT / "dist" / "release-v4.5.0")
    parser.add_argument("--sync-tracked", action="store_true")
    args = parser.parse_args()
    manifest = build_release_assets(args.version, args.out, sync_tracked=args.sync_tracked)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
