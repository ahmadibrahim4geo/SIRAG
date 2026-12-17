# -*- coding: utf-8 -*-
"""
SIRAG v4.6.0 — Unified Python Delivery Finalizer (schema_version 2.0, status_v14, E-T0..E-T5).
Supports existing-project folder respect, raw-data reuse, path redaction, Windows safety
checks, atomic staging/locks via DurableGeoRunStore, and README_AR.md generation.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

STATUS_V14_VALUES = frozenset({
    "PASS",
    "PARTIAL",
    "FAIL",
    "NOT_RUN",
    "BLOCKED_EXTERNAL",
    "DEFERRED_ROADMAP",
    "NOT_APPLICABLE",
    "SUPERSEDED",
})

WINDOWS_RESERVED_RE = re.compile(r"^(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?$", re.IGNORECASE)
EXISTING_RAW_CANDIDATES = (
    "Raw_Data",
    "raw_data",
    "02_Raw_Data",
    "01_Original_Data",
    "البيانات الخام",
    "البيانات_الخام",
)


def normalize_status_v14(status: str | None) -> str:
    if status in ("BLOCKED", None):
        return "BLOCKED_EXTERNAL" if status == "BLOCKED" else "PARTIAL"
    if status == "DELIVERED":
        return "PASS"
    if status == "MISSING":
        return "FAIL"
    if status in STATUS_V14_VALUES:
        return status
    raise ValueError(f"Unrecognized status_v14 value: {status}")


def redact_local_path(value: str) -> str:
    s = str(value).replace("\\", "/")
    s = re.sub(r"^[A-Za-z]:/Users/[^/]+/", "<USER_HOME>/", s, flags=re.IGNORECASE)
    s = re.sub(r"^/(?:home|Users)/[^/]+/", "<USER_HOME>/", s)
    return s


def validate_safe_relative_path(rel: str, *, root: Path | None = None, max_path_chars: int = 240) -> Path:
    if not isinstance(rel, str) or not rel.strip() or "\x00" in rel or rel.startswith(("\\\\", "//")):
        raise ValueError(f"Unsafe relative path: {rel!r}")
    parts = [p for p in re.split(r"[\\/]+", rel) if p]
    for part in parts:
        if part in (".", ".."):
            raise ValueError(f"Traversal segment forbidden: {rel!r}")
        if WINDOWS_RESERVED_RE.match(part) or part.endswith((".", " ")):
            raise ValueError(f"Windows reserved or trailing-dot/space segment: {part!r}")
    rel_path = Path(*parts)
    if root is not None:
        full = (root.resolve() / rel_path)
        if os.name == "nt" and len(str(full)) > max_path_chars:
            raise ValueError(f"Target path exceeds Windows safety threshold ({max_path_chars} chars): {len(str(full))}")
    return rel_path


def detect_existing_raw_dir(project_root: Path) -> Path | None:
    root = Path(project_root).resolve()
    if not root.is_dir():
        return None
    for name in EXISTING_RAW_CANDIDATES:
        cand = root / name
        if cand.is_dir() and not cand.is_symlink():
            return cand
    return None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_delivery_manifest_v2(
    *,
    run_id: str,
    artifacts: list[dict[str, Any]],
    checks: list[dict[str, Any]] | None = None,
    limitations: list[str] | None = None,
    source_sha256: str | None = None,
    existing_project_mode: bool = False,
    reused_raw_dir: str | None = None,
) -> dict[str, Any]:
    norm_artifacts = []
    seen_ids: set[str] = set()
    for idx, item in enumerate(artifacts):
        aid = str(item.get("artifact_id") or item.get("id") or f"A-{idx + 1:02d}")
        if aid in seen_ids:
            raise ValueError(f"Duplicate artifact_id: {aid}")
        seen_ids.add(aid)
        st = normalize_status_v14(item.get("status_v14") or item.get("status") or "PARTIAL")
        norm_artifacts.append({
            "artifact_id": aid,
            "path": redact_local_path(str(item.get("path") or "")),
            "media_type": item.get("media_type"),
            "purpose": item.get("purpose") or item.get("kind"),
            "role_producer": item.get("role_producer"),
            "tool_version": item.get("tool_version") or "4.6.0",
            "source_ids": list(item.get("source_ids") or []),
            "run_id": item.get("run_id") or run_id,
            "idempotency_key": item.get("idempotency_key"),
            "checksum": item.get("checksum") or item.get("sha256"),
            "companion_paths": [redact_local_path(str(p)) for p in (item.get("companion_paths") or [])],
            "version_link": item.get("version_link"),
            "status": "BLOCKED" if st == "BLOCKED_EXTERNAL" else st,
            "status_v14": st,
            "evidence_tier": item.get("evidence_tier") or "E-T0",
            "evidence_locators": list(item.get("evidence_locators") or []),
            "limitations": list(item.get("limitations") or []),
            "open_instructions": item.get("open_instructions"),
        })

    check_list = checks or []
    any_fail = any(a["status_v14"] == "FAIL" for a in norm_artifacts) or any(
        normalize_status_v14(c.get("status_v14") or c.get("status")) == "FAIL" for c in check_list
    )
    all_pass = (
        bool(norm_artifacts)
        and all(a["status_v14"] in ("PASS", "NOT_APPLICABLE", "SUPERSEDED") for a in norm_artifacts)
        and all(normalize_status_v14(c.get("status_v14") or c.get("status")) == "PASS" for c in check_list)
    )
    overall = "FAIL" if any_fail else ("PASS" if all_pass and check_list else "PARTIAL")
    return {
        "schema_version": "2.0",
        "run_id": run_id,
        "status": overall,
        "status_v14": overall,
        "source_sha256": source_sha256,
        "existing_project_mode": bool(existing_project_mode),
        "reused_raw_dir": redact_local_path(reused_raw_dir) if reused_raw_dir else None,
        "redacted_paths": True,
        "publication_allowed": False,
        "checks": check_list,
        "artifacts": norm_artifacts,
        "limitations": list(limitations or []),
    }


def render_delivery_readme_ar(
    *,
    project_title: str,
    run_id: str,
    primary_artifact: dict[str, Any] | None,
    manifest: dict[str, Any],
) -> str:
    lines = [
        f"# ابدأ من هنا — {project_title}",
        "",
        f"- **معرّف التشغيل (`run_id`)**: `{run_id}`",
        f"- **حالة التسليم (`status_v14`)**: `{manifest['status_v14']}`",
    ]
    if primary_artifact:
        lines.append(
            f"- **الملف الرئيسي للفتح أولًا**: `{primary_artifact['path']}` (`{primary_artifact['status_v14']}`)"
        )
    if manifest.get("reused_raw_dir"):
        lines.append(f"- **مجلد البيانات الخام المُعاد استخدامه في مكانه**: `{manifest['reused_raw_dir']}`")
    lines.extend(["", "## قائمة المخرجات", ""])
    for art in manifest["artifacts"]:
        lines.append(
            f"- **`{art['artifact_id']}`** — `{art['path']}` | `{art['status_v14']}` | {art.get('purpose') or ''}"
        )
    if manifest.get("limitations"):
        lines.extend(["", "## القيود وما لم يُنفّذ", ""])
        for lim in manifest["limitations"]:
            lines.append(f"- {lim}")
    return "\n".join(lines) + "\n"


def write_delivery_manifest_v2(target_path: Path, manifest: dict[str, Any], *, overwrite: bool = False) -> Path:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    mode = "w" if overwrite else "x"
    with target_path.open(mode, encoding="utf-8", newline="\n") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return target_path
