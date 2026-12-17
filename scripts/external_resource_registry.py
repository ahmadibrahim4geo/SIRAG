"""SIRAG External Resource Registry & Local Git/Tool Discovery.

Manages out-of-repo immutable caches, provenance/license metadata, integrity
verification, safe archive inspection, and non-invasive Git discovery without
mutating system PATH or storing external datasets/credentials inside Git.

CLI:
  python scripts/external_resource_registry.py git-check
  python scripts/external_resource_registry.py discover
  python scripts/external_resource_registry.py status [--offline]
  python scripts/external_resource_registry.py plan --resource <id>
  python scripts/external_resource_registry.py fetch --resource <id> --allow-network [--dry-run]
  python scripts/external_resource_registry.py register --resource <id> --file <path> --canonical-url <url> --license-id <lic> ...
  python scripts/external_resource_registry.py verify [--resource <id>]
  python scripts/external_resource_registry.py test
  python scripts/external_resource_registry.py purge --resource <id> --confirm
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

USER_AGENT = "SIRAG-ExternalResourceRegistry/1.0 (local-eval; reference-only; no-telemetry)"

REQUIRED_SCHEMA_FIELDS = (
    "resource_id",
    "purpose",
    "wp",
    "canonical_url",
    "distribution_url",
    "publisher",
    "version",
    "commit_or_release",
    "retrieved_at",
    "sha256",
    "upstream_checksum",
    "integrity_level",
    "license_id",
    "additional_terms",
    "attribution",
    "access_mode",
    "redistribution_allowed",
    "cache_path",
    "parser_version",
    "coverage",
    "test_receipt",
    "failure_reason",
)

ALLOWED_INTEGRITY_LEVELS = {
    "UPSTREAM_CHECKSUM_VERIFIED",
    "CROSSCHECKED_DISTRIBUTION",
    "LOCAL_HASH_ONLY",
    "UNVERIFIED",
}

BLOCKED_EXECUTABLE_EXTENSIONS = {
    ".exe", ".bat", ".cmd", ".ps1", ".vbs", ".js", ".jse", ".wsf",
    ".scr", ".msi", ".msp", ".com", ".pif", ".dll", ".ocx", ".sys",
    ".sh", ".so", ".dylib",
}

DEFAULT_MAX_DOWNLOAD_BYTES = 250 * 1024 * 1024  # 250 MiB
DEFAULT_MAX_ARCHIVE_FILES = 5000
DEFAULT_MAX_ARCHIVE_UNCOMPRESSED = 1024 * 1024 * 1024  # 1 GiB
DEFAULT_MAX_COMPRESSION_RATIO = 200.0
DEFAULT_TIMEOUT_SECONDS = 60

KNOWN_RESOURCES: dict[str, dict[str, Any]] = {
    "tanzil_simple": {
        "purpose": "Verified Quranic Arabic text (Hafs, simple orthography) for Q1/Q2/Q4/Q5/G9 gates",
        "wp": "WP-16",
        "canonical_url": "https://tanzil.net/download/",
        "distribution_url": "https://tanzil.net/pub/download/index.php?marks=false&sajdah=false&rub=false&tatweel=false&quranType=simple&outType=txt-2&agree=true",
        "allowed_hosts": ["tanzil.net"],
        "publisher": "Tanzil Project",
        "version": "1.1",
        "license_id": "CC-BY-3.0",
        "additional_terms": "Verbatim copies only; no modification of Quranic text; attribution + link to https://tanzil.net required",
        "attribution": "Tanzil Quran Text (https://tanzil.net)",
        "access_mode": "DIRECT_HTTPS",
        "redistribution_allowed": False,
        "cache_relpath": "quran/tanzil_simple.download",
    },
    "qac_morphology_0_4": {
        "purpose": "Quranic Arabic Corpus 0.4 word/segment morphological annotation for Q3/Q4",
        "wp": "WP-16",
        "canonical_url": "https://corpus.quran.com/download/",
        "distribution_url": "https://raw.githubusercontent.com/q-ran/quran/master/sources/1.0/quranic-corpus-morphology-0.4.txt",
        "secondary_distribution_url": "https://raw.githubusercontent.com/bnjasim/quranic-corpus/master/quranic-corpus-morphology-0.4.txt",
        "allowed_hosts": ["corpus.quran.com", "raw.githubusercontent.com", "github.com"],
        "publisher": "Kais Dukes (University of Leeds); public verbatim distribution",
        "version": "0.4",
        "license_id": "GPL-3.0-or-later",
        "additional_terms": "Verbatim copies only; no modification; attribution + link to https://corpus.quran.com required; never include in MIT repo or ZIP",
        "attribution": "Quranic Arabic Corpus 0.4 (C) Kais Dukes (https://corpus.quran.com)",
        "access_mode": "AUTHORIZED_VERBATIM_DISTRIBUTION",
        "redistribution_allowed": False,
        "cache_relpath": "quran/qac_morphology.txt",
    },
    "masaq_quran_morphology": {
        "purpose": "Independent morphological & syntactic Quranic dataset (MASAQ) for Q3 cross-validation",
        "wp": "WP-16",
        "canonical_url": "https://doi.org/10.17632/9yvrzxktmr.6",
        "distribution_url": "https://data.mendeley.com/public-api/datasets/9yvrzxktmr/files",
        "allowed_hosts": ["doi.org", "data.mendeley.com", "prod-dcd-datasets-cache-zipfiles.s3.eu-west-1.amazonaws.com", "prod-dcd-datasets-public-files-eu-west-1.s3.eu-west-1.amazonaws.com"],
        "publisher": "MASAQ Authors via Mendeley Data",
        "version": "v6",
        "license_id": "CC-BY-4.0",
        "additional_terms": "Attribution required; cached outside repo",
        "attribution": "MASAQ Dataset (Mendeley Data, DOI: 10.17632/9yvrzxktmr.6)",
        "access_mode": "DIRECT_HTTPS",
        "redistribution_allowed": False,
        "cache_relpath": "quran/masaq/",
    },
    "ud_arabic_padt": {
        "purpose": "Universal Dependencies Arabic-PADT MSA treebank for Q1-MSA and Q3-MSA",
        "wp": "WP-16",
        "canonical_url": "https://universaldependencies.org/treebanks/ar_padt/index.html",
        "distribution_url": "https://raw.githubusercontent.com/UniversalDependencies/UD_Arabic-PADT/master/ar_padt-ud-test.conllu",
        "allowed_hosts": ["universaldependencies.org", "raw.githubusercontent.com", "github.com"],
        "publisher": "Universal Dependencies / Prague Arabic Dependency Treebank",
        "version": "master",
        "license_id": "CC-BY-NC-SA-3.0",
        "additional_terms": "Non-commercial local evaluation only; never bundle into MIT release",
        "attribution": "UD Arabic-PADT (CC BY-NC-SA 3.0)",
        "access_mode": "DIRECT_HTTPS",
        "redistribution_allowed": False,
        "cache_relpath": "ud_arabic_padt/ar_padt-ud-test.conllu",
    },
    "flores200_dataset": {
        "purpose": "FLORES-200 public multilingual translation benchmark (dev/devtest) for WP-17",
        "wp": "WP-17",
        "canonical_url": "https://github.com/facebookresearch/flores/blob/main/flores200/README.md",
        "distribution_url": "https://tinyurl.com/flores200dataset",
        "allowed_hosts": ["tinyurl.com", "dl.fbaipublicfiles.com", "github.com", "raw.githubusercontent.com"],
        "publisher": "Meta AI / NLLB Team",
        "version": "flores200",
        "license_id": "CC-BY-SA-4.0",
        "additional_terms": "Local evaluation cache only; never commit devtest to Git to prevent contamination",
        "attribution": "Meta AI FLORES-200 (CC BY-SA 4.0)",
        "access_mode": "DIRECT_HTTPS",
        "redistribution_allowed": False,
        "cache_relpath": "flores200/flores200_dataset.tar.gz",
    },
    "isotc211_mlgt": {
        "purpose": "ISO/TC 211 Multi-Lingual Glossary of Terms (EN<->AR) for WP-18 GeoLex",
        "wp": "WP-18",
        "canonical_url": "https://github.com/ISO-TC211/TMG",
        "distribution_url": "https://raw.githubusercontent.com/ISO-TC211/TMG/master/isotc211-full.gcr",
        "allowed_hosts": ["github.com", "raw.githubusercontent.com"],
        "publisher": "ISO/TC 211 Terminology Maintenance Group",
        "version": "master",
        "license_id": "ISO-TC211-REFERENCE",
        "additional_terms": "Reference-only matching; store term pair + locator, never redistribute full database",
        "attribution": "ISO/TC 211 Multi-Lingual Glossary of Terms",
        "access_mode": "DIRECT_HTTPS",
        "redistribution_allowed": False,
        "cache_relpath": "isotc211/isotc211-full.gcr",
    },
    "waraqa_v1_onnx": {
        "purpose": "Waraqa v1 FP16 ONNX offline Arabic OCR weights (~24 MB CPU) for modern & Turath printed books",
        "wp": "WP-03",
        "canonical_url": "https://huggingface.co/ieasybooks-org/waraqa",
        "distribution_url": "https://huggingface.co/ieasybooks-org/waraqa/resolve/main/README.md",
        "allowed_hosts": ["huggingface.co", "cdn-lfs.hf.co", "cdn-lfs-us-1.hf.co"],
        "publisher": "ieasybooks (الكتب المُيسّرة)",
        "version": "v1",
        "license_id": "Apache-2.0",
        "additional_terms": "Optional local CPU OCR weights cached outside repository; never bundle into MIT archives; verify SHA-256 on download",
        "attribution": "Waraqa OCR by ieasybooks (https://github.com/ieasybooks/waraqa, Apache-2.0)",
        "access_mode": "DIRECT_HTTPS",
        "redistribution_allowed": False,
        "cache_relpath": "waraqa/v1/",
    },
    "waraqa_v1_int8_onnx": {
        "purpose": "Waraqa v1-int8 quantized ONNX offline Arabic OCR weights (~14.4 MB CPU) for lightweight edge devices",
        "wp": "WP-03",
        "canonical_url": "https://huggingface.co/ieasybooks-org/waraqa",
        "distribution_url": "https://huggingface.co/ieasybooks-org/waraqa/resolve/main/README.md",
        "allowed_hosts": ["huggingface.co", "cdn-lfs.hf.co", "cdn-lfs-us-1.hf.co"],
        "publisher": "ieasybooks (الكتب المُيسّرة)",
        "version": "v1-int8",
        "license_id": "Apache-2.0",
        "additional_terms": "Optional quantized local CPU OCR weights cached outside repository; never bundle into MIT archives",
        "attribution": "Waraqa OCR by ieasybooks (https://github.com/ieasybooks/waraqa, Apache-2.0)",
        "access_mode": "DIRECT_HTTPS",
        "redistribution_allowed": False,
        "cache_relpath": "waraqa/v1-int8/",
    },
    "paddleocr_vl_1_8": {
        "purpose": "PaddleOCR-VL-1.8 (0.9B VLM + PP-DocLayoutV4) optional local GPU parser for complex tables, LaTeX formulas & multilingual scans",
        "wp": "WP-03",
        "canonical_url": "https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8",
        "distribution_url": "https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8/resolve/main/README.md",
        "allowed_hosts": ["huggingface.co", "cdn-lfs.hf.co", "cdn-lfs-us-1.hf.co"],
        "publisher": "PaddlePaddle (Baidu)",
        "version": "1.8",
        "license_id": "VERIFY_MODEL_CARD_BEFORE_USE",
        "additional_terms": "Verify exact Hugging Face model card license before installation; optional isolated GPU runtime (venv312); never bundle in MIT archives",
        "attribution": "PaddlePaddle/PaddleOCR-VL-1.8 (https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8)",
        "access_mode": "DIRECT_HTTPS",
        "redistribution_allowed": False,
        "cache_relpath": "paddleocr_vl_1_8/",
    },
}


def find_repo_root(start: Path | None = None) -> Path | None:
    cur = (start or Path(__file__)).resolve()
    for p in (cur, *cur.parents):
        if (p / "SKILL.md").exists() and (p / "AGENTS.md").exists():
            return p
    return None


def get_cache_root() -> Path:
    env_dir = os.environ.get("SIRAG_CACHE_DIR")
    if env_dir:
        root = Path(env_dir).expanduser()
    elif os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
        root = base / "SIRAG" / "cache"
    else:
        xdg = os.environ.get("XDG_CACHE_HOME")
        root = (Path(xdg) if xdg else Path.home() / ".cache") / "sirag"
    root = root.resolve()
    assert_outside_repo(root)
    root.mkdir(parents=True, exist_ok=True)
    return root


def assert_outside_repo(path: Path, repo_root: Path | None = None) -> None:
    root = repo_root or find_repo_root()
    if root is None:
        return
    resolved = path.resolve()
    root_resolved = root.resolve()
    if resolved == root_resolved or root_resolved in resolved.parents:
        raise PermissionError(f"Refusing to place external resource cache inside Git repository: {resolved}")


def registry_path(cache_root: Path | None = None) -> Path:
    return (Path(cache_root).resolve() if cache_root is not None else get_cache_root()) / "external_resource_registry.json"


@contextlib.contextmanager
def _registry_lock(cache_root: Path, timeout_s: float = 15.0):
    lock_file = cache_root / ".registry.lock"
    deadline = time.monotonic() + timeout_s
    fd = None
    while True:
        try:
            fd = os.open(str(lock_file), os.O_CREAT | os.O_EXCL | os.O_RDWR)
            os.write(fd, f"{os.getpid()} {time.time():.3f}\n".encode("ascii"))
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Timed out waiting for registry lock: {lock_file}")
            time.sleep(0.05)
    try:
        yield
    finally:
        if fd is not None:
            os.close(fd)
        try:
            lock_file.unlink(missing_ok=True)
        except OSError:
            pass


def load_registry(cache_root: Path | None = None) -> dict[str, Any]:
    p = registry_path(cache_root)
    if not p.exists():
        return {"schema_version": "1.0", "updated_at": None, "resources": {}}
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("resources"), dict):
        raise ValueError(f"Corrupted external resource registry: {p}")
    return data


def save_registry(data: dict[str, Any], cache_root: Path | None = None) -> Path:
    root = Path(cache_root).resolve() if cache_root is not None else get_cache_root()
    assert_outside_repo(root)
    p = registry_path(root)
    data["schema_version"] = "1.0"
    data["updated_at"] = _dt.datetime.now(_dt.timezone.utc).isoformat()
    payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    with _registry_lock(root):
        tmp = p.with_suffix(".json.tmp")
        tmp.write_text(payload, encoding="utf-8")
        os.replace(tmp, p)
    return p


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_https_url(url: str, allowed_hosts: list[str] | None = None) -> urllib.parse.ParseResult:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme.lower() != "https":
        raise ValueError(f"Only HTTPS URLs are permitted (got scheme={parsed.scheme!r}): {url}")
    host = (parsed.hostname or "").lower()
    if not host:
        raise ValueError(f"URL missing hostname: {url}")
    if allowed_hosts:
        allowed_norm = {h.lower() for h in allowed_hosts}
        if host not in allowed_norm:
            raise PermissionError(f"Host {host!r} not in allowed_hosts {sorted(allowed_norm)}")
    return parsed


def detect_bad_text_payload(sample: bytes, *, expect_html: bool = False) -> str | None:
    head = sample[:2048].lstrip()
    if head.startswith(b"version https://git-lfs.github.com/spec/v1"):
        return "GIT_LFS_POINTER_NOT_REAL_CONTENT"
    if not expect_html:
        low = head[:512].lower()
        if low.startswith(b"<!doctype html") or low.startswith(b"<html") or b"<title>404" in low or b"<title>sign in" in low:
            return "HTML_ERROR_OR_LOGIN_PAGE_INSTEAD_OF_DATA"
    return None


def safe_extract_archive(
    archive_path: Path,
    dest_dir: Path,
    *,
    max_files: int = DEFAULT_MAX_ARCHIVE_FILES,
    max_uncompressed: int = DEFAULT_MAX_ARCHIVE_UNCOMPRESSED,
    max_ratio: float = DEFAULT_MAX_COMPRESSION_RATIO,
    allow_executables: bool = False,
) -> list[str]:
    """Safely extract .zip or .tar.gz/.tgz/.tar with traversal, zip-bomb, and executable guards."""
    assert_outside_repo(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_resolved = dest_dir.resolve()
    extracted: list[str] = []
    total_size = 0

    def _check_member_path(name: str) -> Path:
        norm = name.replace("\\", "/")
        while norm.startswith("./"):
            norm = norm[2:]
        if not norm or norm == "." or norm.startswith("/") or re.match(r"^[A-Za-z]:", norm):
            raise ValueError(f"Absolute or drive path blocked in archive: {name!r}")
        parts = [p for p in norm.split("/") if p]
        if any(p in (".", "..") for p in parts):
            raise ValueError(f"Path traversal blocked in archive: {name!r}")
        target = (dest_resolved / Path(*parts)).resolve()
        if dest_resolved not in target.parents and target != dest_resolved:
            raise ValueError(f"Resolved archive path escapes destination: {name!r}")
        ext = target.suffix.lower()
        if not allow_executables and ext in BLOCKED_EXECUTABLE_EXTENSIONS:
            raise PermissionError(f"Untrusted executable blocked in data archive: {name!r}")
        return target

    name_lower = archive_path.name.lower()
    if name_lower.endswith(".zip"):
        with zipfile.ZipFile(archive_path, "r") as zf:
            infos = zf.infolist()
            if len(infos) > max_files:
                raise ValueError(f"Archive file count {len(infos)} exceeds limit {max_files}")
            for info in infos:
                if info.is_dir():
                    continue
                # Reject symlinks (Unix mode 0120000)
                if (info.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ValueError(f"Symlink blocked in zip archive: {info.filename!r}")
                if info.file_size < 0:
                    raise ValueError(f"Invalid size in zip archive: {info.filename!r}")
                if info.compress_size > 0 and (info.file_size / info.compress_size) > max_ratio and info.file_size > 1_000_000:
                    raise ValueError(f"Potential zip bomb (ratio > {max_ratio}) on {info.filename!r}")
                total_size += info.file_size
                if total_size > max_uncompressed:
                    raise ValueError(f"Archive uncompressed size exceeds limit {max_uncompressed}")
                target = _check_member_path(info.filename)
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src, target.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
                extracted.append(str(target.relative_to(dest_resolved)).replace("\\", "/"))
    elif name_lower.endswith((".tar.gz", ".tgz", ".tar.bz2", ".tar.xz", ".tar")):
        with tarfile.open(archive_path, "r:*") as tf:
            members = tf.getmembers()
            if len(members) > max_files:
                raise ValueError(f"Tar archive member count {len(members)} exceeds limit {max_files}")
            for member in members:
                if member.isdir():
                    continue
                if member.issym() or member.islnk() or member.isdev():
                    raise ValueError(f"Special file/symlink blocked in tar archive: {member.name!r}")
                if member.size < 0:
                    raise ValueError(f"Invalid tar member size: {member.name!r}")
                total_size += member.size
                if total_size > max_uncompressed:
                    raise ValueError(f"Tar archive uncompressed size exceeds limit {max_uncompressed}")
                target = _check_member_path(member.name)
                target.parent.mkdir(parents=True, exist_ok=True)
                src = tf.extractfile(member)
                if src is None:
                    continue
                with src, target.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
                extracted.append(str(target.relative_to(dest_resolved)).replace("\\", "/"))
    else:
        raise ValueError(f"Unsupported archive format: {archive_path.name}")
    return extracted


def validate_entry(entry: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for k in REQUIRED_SCHEMA_FIELDS:
        if k not in entry:
            errors.append(f"Missing required field: {k}")
    if not entry.get("license_id"):
        errors.append("license_id must be non-empty")
    if entry.get("integrity_level") not in ALLOWED_INTEGRITY_LEVELS:
        errors.append(f"Invalid integrity_level: {entry.get('integrity_level')!r}")
    if not entry.get("canonical_url"):
        errors.append("canonical_url must be non-empty")
    return errors


def build_entry(**kwargs: Any) -> dict[str, Any]:
    entry = {k: None for k in REQUIRED_SCHEMA_FIELDS}
    entry.update(kwargs)
    if entry["retrieved_at"] is None:
        entry["retrieved_at"] = _dt.datetime.now(_dt.timezone.utc).isoformat()
    if entry["integrity_level"] is None:
        entry["integrity_level"] = "LOCAL_HASH_ONLY"
    if entry["redistribution_allowed"] is None:
        entry["redistribution_allowed"] = False
    errs = validate_entry(entry)
    if errs:
        raise ValueError("Invalid registry entry: " + "; ".join(errs))
    return entry


def register_resource(
    *,
    resource_id: str,
    file_path: Path,
    canonical_url: str,
    license_id: str,
    purpose: str = "",
    wp: str = "",
    distribution_url: str | None = None,
    publisher: str = "",
    version: str = "unknown",
    commit_or_release: str | None = None,
    upstream_checksum: str | None = None,
    integrity_level: str = "LOCAL_HASH_ONLY",
    additional_terms: str = "",
    attribution: str = "",
    access_mode: str = "LOCAL_REGISTER",
    redistribution_allowed: bool = False,
    parser_version: str = "1.0",
    coverage: dict[str, Any] | None = None,
    test_receipt: str | None = None,
    cache_root: Path | None = None,
    dest_relpath: str | None = None,
) -> dict[str, Any]:
    root = Path(cache_root).resolve() if cache_root is not None else get_cache_root()
    assert_outside_repo(root)
    src = Path(file_path).resolve()
    if not src.exists():
        raise FileNotFoundError(f"Resource file not found: {src}")
    if not license_id or not license_id.strip():
        raise ValueError("Missing license_id — refusing to register resource without verified license")
    validate_https_url(canonical_url)
    if distribution_url:
        validate_https_url(distribution_url)

    if dest_relpath:
        target = (root / dest_relpath).resolve()
    else:
        target = (root / resource_id / src.name).resolve()
    assert_outside_repo(target)
    if root not in target.parents and target != root:
        raise ValueError(f"Target escapes cache root: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    if src != target:
        tmp = target.with_suffix(target.suffix + ".tmp")
        shutil.copyfile(src, tmp)
        os.replace(tmp, target)

    digest = sha256_file(target)
    if upstream_checksum and upstream_checksum.lower() != digest.lower():
        raise ValueError(f"SHA-256 mismatch for {resource_id}: expected {upstream_checksum}, got {digest}")
    if upstream_checksum and integrity_level == "LOCAL_HASH_ONLY":
        integrity_level = "UPSTREAM_CHECKSUM_VERIFIED"

    entry = build_entry(
        resource_id=resource_id,
        purpose=purpose,
        wp=wp,
        canonical_url=canonical_url,
        distribution_url=distribution_url or canonical_url,
        publisher=publisher,
        version=version,
        commit_or_release=commit_or_release,
        retrieved_at=_dt.datetime.now(_dt.timezone.utc).isoformat(),
        sha256=digest,
        upstream_checksum=upstream_checksum,
        integrity_level=integrity_level,
        license_id=license_id,
        additional_terms=additional_terms,
        attribution=attribution,
        access_mode=access_mode,
        redistribution_allowed=redistribution_allowed,
        cache_path=str(target),
        parser_version=parser_version,
        coverage=coverage,
        test_receipt=test_receipt,
        failure_reason=None,
    )
    reg = load_registry(root)
    reg["resources"][resource_id] = entry
    save_registry(reg, root)
    return entry


def fetch_url_safely(
    url: str,
    dest_path: Path,
    *,
    allowed_hosts: list[str] | None = None,
    allow_network: bool = False,
    offline: bool = False,
    dry_run: bool = False,
    max_bytes: int = DEFAULT_MAX_DOWNLOAD_BYTES,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    retries: int = 2,
    expect_html: bool = False,
    opener: Any = None,
) -> dict[str, Any]:
    if offline or not allow_network:
        raise PermissionError("Network fetch blocked (--offline or missing --allow-network)")
    validate_https_url(url, allowed_hosts)
    assert_outside_repo(dest_path)
    if dry_run:
        return {"status": "DRY_RUN", "url": url, "dest_path": str(dest_path)}

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest_path.with_suffix(dest_path.suffix + ".part")
    last_err: Exception | None = None

    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            open_fn = opener or urllib.request.urlopen
            with open_fn(req, timeout=timeout) as resp:
                final_url = getattr(resp, "geturl", lambda: url)()
                validate_https_url(final_url, allowed_hosts)
                first_chunk = resp.read(4096)
                bad = detect_bad_text_payload(first_chunk, expect_html=expect_html)
                if bad:
                    raise ValueError(f"Rejected payload from {final_url}: {bad}")
                written = 0
                with tmp_path.open("wb") as out:
                    if first_chunk:
                        out.write(first_chunk)
                        written += len(first_chunk)
                    while True:
                        chunk = resp.read(65536)
                        if not chunk:
                            break
                        written += len(chunk)
                        if written > max_bytes:
                            raise ValueError(f"Download exceeded max_bytes ({max_bytes}) for {url}")
                        out.write(chunk)
            os.replace(tmp_path, dest_path)
            return {
                "status": "FETCHED",
                "url": url,
                "final_url": final_url,
                "bytes": written,
                "sha256": sha256_file(dest_path),
                "dest_path": str(dest_path),
            }
        except urllib.error.HTTPError as exc:
            tmp_path.unlink(missing_ok=True)
            if exc.code in (401, 403, 404, 410):
                raise PermissionError(f"HTTP {exc.code} from {url}: {exc.reason}") from exc
            last_err = exc
            if attempt < retries:
                time.sleep(min(2 * attempt, 5))
        except Exception as exc:
            tmp_path.unlink(missing_ok=True)
            last_err = exc
            if isinstance(exc, (PermissionError, ValueError)):
                raise
            if attempt < retries:
                time.sleep(min(2 * attempt, 5))
    raise RuntimeError(f"Failed fetching {url} after {retries} attempts: {last_err}") from last_err


def verify_registry(cache_root: Path | None = None, resource_id: str | None = None) -> dict[str, Any]:
    root = Path(cache_root).resolve() if cache_root is not None else get_cache_root()
    reg = load_registry(root)
    targets = {resource_id: reg["resources"][resource_id]} if resource_id and resource_id in reg["resources"] else reg["resources"]
    results = []
    ok_all = True
    for rid, entry in targets.items():
        errs = validate_entry(entry)
        p = Path(entry["cache_path"]) if entry.get("cache_path") else None
        actual_hash = None
        exists = bool(p and p.exists())
        if exists and p is not None:
            actual_hash = sha256_file(p)
            if actual_hash != entry.get("sha256"):
                errs.append(f"SHA-256 mismatch: recorded={entry.get('sha256')} actual={actual_hash}")
        else:
            errs.append(f"Cached file missing: {entry.get('cache_path')}")
        item_ok = len(errs) == 0
        if not item_ok:
            ok_all = False
        results.append({
            "resource_id": rid,
            "ok": item_ok,
            "exists": exists,
            "integrity_level": entry.get("integrity_level"),
            "license_id": entry.get("license_id"),
            "sha256": actual_hash,
            "errors": errs,
        })
    return {"status": "PASS" if ok_all else "FAIL", "count": len(results), "results": results}


def discover_git(repo_root: Path | None = None) -> dict[str, Any]:
    """Non-invasive Git discovery across PATH, Program Files, GitHub Desktop, VS Code, and SIRAG tools."""
    candidates: list[str] = []
    which_git = shutil.which("git")
    if which_git:
        candidates.append(which_git)

    if os.name == "nt":
        pf = os.environ.get("ProgramFiles", r"C:\Program Files")
        pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        local_app = os.environ.get("LOCALAPPDATA", "")
        candidates.extend([
            str(Path(pf) / "Git" / "cmd" / "git.exe"),
            str(Path(pf86) / "Git" / "cmd" / "git.exe"),
        ])
        if local_app:
            candidates.extend([
                str(Path(local_app) / "Programs" / "Git" / "cmd" / "git.exe"),
                str(Path(local_app) / "SIRAG" / "tools" / "git" / "cmd" / "git.exe"),
            ])
            ghd = sorted(
                glob.glob(str(Path(local_app) / "GitHubDesktop" / "app-*" / "resources" / "app" / "git" / "cmd" / "git.exe")),
                reverse=True,
            )
            candidates.extend(ghd)
        # Inspect VS Code user settings.json for git.path if present
        appdata = os.environ.get("APPDATA", "")
        if appdata:
            vsc_settings = Path(appdata) / "Code" / "User" / "settings.json"
            if vsc_settings.exists():
                try:
                    raw = json.loads(vsc_settings.read_text(encoding="utf-8"))
                    gp = raw.get("git.path")
                    if isinstance(gp, str):
                        candidates.append(gp)
                    elif isinstance(gp, list):
                        candidates.extend(x for x in gp if isinstance(x, str))
                except Exception:
                    pass
    else:
        candidates.extend(["/usr/bin/git", "/usr/local/bin/git", "/opt/homebrew/bin/git"])

    found: list[str] = []
    seen: set[str] = set()
    for c in candidates:
        p = Path(c)
        if p.is_file():
            key = str(p.resolve()).lower()
            if key not in seen:
                seen.add(key)
                found.append(str(p.resolve()))

    if not found:
        return {
            "status": "NOT_FOUND",
            "git_in_path": bool(which_git),
            "discovered_paths": [],
            "selected": None,
            "recommended_portable_url": "https://git-scm.com/downloads/win",
        }

    selected = found[0]
    root = repo_root or find_repo_root() or Path.cwd()

    def _run(args: list[str]) -> tuple[int, str]:
        proc = subprocess.run([selected, *args], cwd=str(root), capture_output=True, text=True, timeout=15)
        return proc.returncode, (proc.stdout or proc.stderr).strip()

    rc_v, ver = _run(["--version"])
    rc_t, toplevel = _run(["rev-parse", "--show-toplevel"])
    rc_h, head = _run(["rev-parse", "HEAD"])
    rc_b, branch = _run(["rev-parse", "--abbrev-ref", "HEAD"])
    rc_s, status_short = _run(["status", "--short"])
    return {
        "status": "DISCOVERED" if rc_v == 0 else "ERROR",
        "git_in_path": bool(which_git),
        "discovered_paths": found,
        "selected": selected,
        "version": ver,
        "repo_toplevel": toplevel if rc_t == 0 else None,
        "branch": branch if rc_b == 0 else None,
        "head_commit": head if rc_h == 0 else None,
        "dirty_entries_count": len([l for l in status_short.splitlines() if l.strip()]) if rc_s == 0 else None,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG External Resource Registry & Git Discovery")
    ap.add_argument("--offline", action="store_true", help="Disable all network calls")
    ap.add_argument("--dry-run", action="store_true", help="Plan actions without writing/downloading")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("git-check", help="Discover Git executable safely without modifying PATH")
    sub.add_parser("discover", help="List known external resources and existing cache files")
    sub.add_parser("status", help="Show registry status")

    p_plan = sub.add_parser("plan", help="Show fetch/verify plan for a known resource")
    p_plan.add_argument("--resource", required=True)

    p_fetch = sub.add_parser("fetch", help="Fetch a known resource into out-of-repo cache")
    p_fetch.add_argument("--resource", required=True)
    p_fetch.add_argument("--allow-network", action="store_true")

    p_reg = sub.add_parser("register", help="Register an already-downloaded local resource")
    p_reg.add_argument("--resource", required=True)
    p_reg.add_argument("--file", required=True)
    p_reg.add_argument("--canonical-url", required=True)
    p_reg.add_argument("--distribution-url", default=None)
    p_reg.add_argument("--license-id", required=True)
    p_reg.add_argument("--purpose", default="")
    p_reg.add_argument("--wp", default="")
    p_reg.add_argument("--publisher", default="")
    p_reg.add_argument("--version", default="unknown")
    p_reg.add_argument("--commit-or-release", default=None)
    p_reg.add_argument("--upstream-checksum", default=None)
    p_reg.add_argument("--integrity-level", default="LOCAL_HASH_ONLY")

    p_ver = sub.add_parser("verify", help="Verify SHA-256 and schema of registered resources")
    p_ver.add_argument("--resource", default=None)

    sub.add_parser("test", help="Run registry self-verification check")

    p_purge = sub.add_parser("purge", help="Remove a cached resource entry")
    p_purge.add_argument("--resource", required=True)
    p_purge.add_argument("--confirm", action="store_true")

    args = ap.parse_args(argv)
    if args.cmd == "git-check":
        print(json.dumps(discover_git(), ensure_ascii=False, indent=2))
        return 0

    root = get_cache_root()
    if args.cmd == "discover":
        existing = [str(p.relative_to(root)).replace("\\", "/") for p in root.rglob("*") if p.is_file()]
        print(json.dumps({
            "cache_root": str(root),
            "known_resources": list(KNOWN_RESOURCES.keys()),
            "existing_cache_files": sorted(existing),
        }, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "status":
        reg = load_registry(root)
        print(json.dumps({
            "cache_root": str(root),
            "registry_file": str(registry_path(root)),
            "registered_count": len(reg["resources"]),
            "resources": {k: {
                "wp": v.get("wp"),
                "integrity_level": v.get("integrity_level"),
                "license_id": v.get("license_id"),
                "sha256": v.get("sha256"),
                "exists": bool(v.get("cache_path") and Path(v["cache_path"]).exists()),
            } for k, v in reg["resources"].items()},
        }, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "plan":
        spec = KNOWN_RESOURCES.get(args.resource)
        if not spec:
            print(json.dumps({"error": f"Unknown resource {args.resource}"}, ensure_ascii=False))
            return 2
        print(json.dumps({"resource_id": args.resource, "cache_root": str(root), **spec}, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "fetch":
        spec = KNOWN_RESOURCES.get(args.resource)
        if not spec:
            raise ValueError(f"Unknown resource: {args.resource}")
        dest = root / spec["cache_relpath"]
        res = fetch_url_safely(
            spec["distribution_url"],
            dest,
            allowed_hosts=spec.get("allowed_hosts"),
            allow_network=args.allow_network,
            offline=args.offline,
            dry_run=args.dry_run,
        )
        if not args.dry_run:
            entry = register_resource(
                resource_id=args.resource,
                file_path=dest,
                canonical_url=spec["canonical_url"],
                distribution_url=res.get("final_url", spec["distribution_url"]),
                license_id=spec["license_id"],
                purpose=spec["purpose"],
                wp=spec["wp"],
                publisher=spec["publisher"],
                version=spec["version"],
                additional_terms=spec["additional_terms"],
                attribution=spec["attribution"],
                access_mode=spec["access_mode"],
                redistribution_allowed=spec["redistribution_allowed"],
                cache_root=root,
                dest_relpath=spec["cache_relpath"],
            )
            res["entry"] = entry
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "register":
        entry = register_resource(
            resource_id=args.resource,
            file_path=Path(args.file),
            canonical_url=args.canonical_url,
            distribution_url=args.distribution_url,
            license_id=args.license_id,
            purpose=args.purpose,
            wp=args.wp,
            publisher=args.publisher,
            version=args.version,
            commit_or_release=args.commit_or_release,
            upstream_checksum=args.upstream_checksum,
            integrity_level=args.integrity_level,
            cache_root=root,
        )
        print(json.dumps(entry, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "verify":
        rep = verify_registry(root, args.resource)
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0 if rep["status"] == "PASS" else 1

    if args.cmd == "test":
        rep = verify_registry(root)
        git_info = discover_git()
        print(json.dumps({"registry_verify": rep, "git_discovery": git_info}, ensure_ascii=False, indent=2))
        return 0 if rep["status"] == "PASS" else 1

    if args.cmd == "purge":
        if not args.confirm:
            raise PermissionError("Refusing to purge without --confirm")
        reg = load_registry(root)
        entry = reg["resources"].pop(args.resource, None)
        if entry and entry.get("cache_path"):
            p = Path(entry["cache_path"])
            assert_outside_repo(p)
            p.unlink(missing_ok=True)
        save_registry(reg, root)
        print(json.dumps({"purged": args.resource, "existed": entry is not None}, ensure_ascii=False, indent=2))
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
