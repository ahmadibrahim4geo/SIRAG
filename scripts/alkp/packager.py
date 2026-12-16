"""Optional ALKP packager, offline installer, updater, and uninstaller (P15B-16)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Any

from scripts.alkp import ALKP_DIR, ROOT
from scripts.alkp.build_index import DEFAULT_DB_PATH, build_alkp_index

ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)
ALLOWED_PACK_EXTS = {".md", ".json", ".jsonl", ".sqlite"}


def default_external_pack_root() -> Path:
    base = os.environ.get("SIRAG_ALKP_HOME")
    if base:
        return Path(base)
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "SIRAG" / "cache" / "linguistic-pack"
    return Path.home() / ".cache" / "sirag" / "linguistic-pack"


def _assert_safe_dir(path: Path) -> None:
    if str(path).startswith(("\\\\", "//")):
        raise ValueError(f"UNC paths forbidden: {path}")
    for p in (path, *path.parents):
        if p.exists() and p.is_symlink():
            raise ValueError(f"Symlink path forbidden: {p}")


def build_alkp_archive(out_dir: Path, pack_dir: Path = ALKP_DIR) -> dict[str, Any]:
    """Build deterministic optional `sirag-alkp-dev.zip` + SHA256SUMS."""
    _assert_safe_dir(pack_dir.resolve(strict=True))
    _assert_safe_dir(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    archive_path = out_dir / "sirag-alkp-dev.zip"
    if archive_path.exists():
        raise FileExistsError(f"Archive already exists (use a fresh output dir): {archive_path}")

    if not (pack_dir / "indexes" / "alkp_fts5.sqlite").is_file():
        build_alkp_index(pack_dir, pack_dir / "indexes" / "alkp_fts5.sqlite")

    entries: list[tuple[str, bytes]] = []
    for p in sorted(pack_dir.rglob("*")):
        if not p.is_file():
            continue
        if p.is_symlink():
            raise ValueError(f"Symlink excluded from ALKP archive: {p}")
        if p.suffix.lower() not in ALLOWED_PACK_EXTS:
            continue
        rel = p.relative_to(pack_dir).as_posix()
        # Never bundle held-out split evaluations into distribution runtime if excluded, or keep benchmarks manifest separately
        if rel.startswith("benchmarks/heldout_"):
            continue
        raw = p.read_bytes()
        if p.suffix.lower() in {".md", ".json", ".jsonl"}:
            raw = raw.replace(b"\r\n", b"\n")
        entries.append((f"sirag-alkp/{rel}", raw))

    tmp_dir = Path(tempfile.mkdtemp(prefix=".alkp-zip-", dir=str(out_dir)))
    tmp_zip = tmp_dir / "stage.zip"
    try:
        with zipfile.ZipFile(tmp_zip, "x", zipfile.ZIP_DEFLATED) as z:
            for arcname, data in entries:
                zi = zipfile.ZipInfo(arcname, ZIP_TIMESTAMP)
                zi.create_system = 3
                zi.external_attr = 0o100644 << 16
                z.writestr(zi, data, compress_type=zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(tmp_zip) as z:
            if z.testzip() is not None:
                raise ValueError("ZIP testzip failed")
        os.replace(tmp_zip, archive_path)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    sha = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    (out_dir / "SHA256SUMS").write_text(f"{sha}  sirag-alkp-dev.zip\n", encoding="ascii", newline="\n")
    return {
        "status": "PASS",
        "archive_name": "sirag-alkp-dev.zip",
        "sha256": sha,
        "entries_count": len(entries),
        "size_bytes": archive_path.stat().st_size,
    }


def install_alkp_offline(
    archive_path: Path,
    expected_sha256: str,
    target_dir: Path | None = None,
) -> dict[str, Any]:
    """Install or upgrade ALKP offline into target_dir after verifying archive SHA-256 and ZIP-slip."""
    target = target_dir or default_external_pack_root()
    _assert_safe_dir(archive_path.resolve(strict=True))
    _assert_safe_dir(target)
    actual_sha = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    if actual_sha != expected_sha256:
        raise ValueError(f"SHA-256 mismatch for {archive_path.name}: expected {expected_sha256}, got {actual_sha}")

    # Preserve any user settings file across upgrade
    user_prefs_file = target.parent / "user_writing_profile.json"
    saved_prefs = user_prefs_file.read_bytes() if user_prefs_file.is_file() else None

    target.parent.mkdir(parents=True, exist_ok=True)
    staging = target.parent / (target.name + ".staging")
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(archive_path) as z:
        for member in z.infolist():
            name = member.filename
            if not name.startswith("sirag-alkp/") or ".." in Path(name).parts or "\\" in name or ":" in name:
                raise ValueError(f"Unsafe ZIP member rejected: {name}")
            rel = name[len("sirag-alkp/"):]
            if not rel or member.is_dir():
                continue
            dest = (staging / rel).resolve()
            if not dest.is_relative_to(staging.resolve()):
                raise ValueError(f"ZIP-slip blocked: {name}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(z.read(member))

    if target.exists():
        shutil.rmtree(target)
    os.replace(staging, target)
    if saved_prefs is not None:
        user_prefs_file.write_bytes(saved_prefs)

    return {
        "status": "PASS",
        "installed_entries": sum(1 for _ in target.rglob("*") if _.is_file()),
        "user_prefs_preserved": saved_prefs is not None,
    }


def remove_alkp_offline(target_dir: Path | None = None) -> dict[str, Any]:
    """Uninstall optional ALKP directory cleanly without touching user profile or Core."""
    target = target_dir or default_external_pack_root()
    _assert_safe_dir(target)
    user_prefs_file = target.parent / "user_writing_profile.json"
    prefs_before = user_prefs_file.is_file()
    if target.exists():
        shutil.rmtree(target)
    return {
        "status": "PASS",
        "removed": not target.exists(),
        "user_prefs_preserved": (not prefs_before) or user_prefs_file.is_file(),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--out", type=Path, required=True)
    ins = sub.add_parser("install")
    ins.add_argument("--archive", type=Path, required=True)
    ins.add_argument("--sha256", required=True)
    ins.add_argument("--target", type=Path)
    rem = sub.add_parser("remove")
    rem.add_argument("--target", type=Path)
    args = ap.parse_args(argv)
    if args.cmd == "build":
        print(json.dumps(build_alkp_archive(args.out), ensure_ascii=False, indent=2))
    elif args.cmd == "install":
        print(json.dumps(install_alkp_offline(args.archive, args.sha256, args.target), ensure_ascii=False, indent=2))
    else:
        print(json.dumps(remove_alkp_offline(args.target), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
