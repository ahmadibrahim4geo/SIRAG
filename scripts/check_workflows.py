"""SIRAG GitHub Actions Workflow & YAML Integrity Gate.

Validates every `.github/workflows/*.yml` and `*.yaml` file for:
1. Valid YAML syntax (via PyYAML when installed PLUS deterministic stdlib YAML
   scalar/structure guards that catch #258-style unquoted `:` in `run:` scalars
   even in minimal Python environments without PyYAML).
2. Security hygiene: pinned 40-char commit SHAs on all external `uses:` actions,
   explicit least-privilege `permissions:` block, and zero `continue-on-error: true`.
3. Required SIRAG validation jobs and gates present in `validate.yml`.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS_DIR = ROOT / ".github" / "workflows"

SHA_USES_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@[0-9a-f]{40}(?:\s+#.*)?$")
LOCAL_USES_RE = re.compile(r"^\./")
DOCKER_USES_RE = re.compile(r"^docker://")
KEY_VALUE_RE = re.compile(r"^(\s*(?:-\s+)?)([A-Za-z0-9_.-]+)\s*:(.*)$")

REQUIRED_VALIDATE_JOBS = {
    "offline",
    "windows-offline",
    "tracked-package-sync",
    "native-fixtures",
    "academic-render",
}

REQUIRED_VALIDATE_COMMANDS = (
    "scripts/check_workflows.py",
    "scripts/run_node_tests.mjs",
    "scripts/check_derived_indexes.py",
    "scripts/overclaim_lint.py",
    "scripts/build_skill_bundle.py",
    "scripts/check_skill_archives.py",
    "scripts/run_native_tests.py",
    "scripts.geolex.run_v4_diagnostics",
)


def _strip_inline_comment(value: str) -> str:
    in_single = False
    in_double = False
    for idx, ch in enumerate(value):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double and (idx == 0 or value[idx - 1].isspace()):
            return value[:idx].rstrip()
    return value.rstrip()


def _unquoted_colon_hazard(raw_value: str) -> bool:
    """Detect YAML plain-scalar ': ' / ':\\n' hazards such as `--only-binary=:all:` (#258).

    In YAML 1.2, a plain (unquoted) scalar inside a mapping value cannot contain
    `": "` (colon followed by whitespace) or end with `":"` safely — nor contain
    certain flag patterns with colons in ambiguous positions. Notably `#258` broke
    GitHub Actions YAML parsing with:
        run: python -m pip install --only-binary=:all: -r requirements-core-ci.txt
    because `: ` followed `:all:`!
    """
    val = _strip_inline_comment(raw_value.strip())
    if not val or val in ("|", ">", "|-", ">-", "|+", ">+"):
        return False
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        return False
    if val.startswith("{") or val.startswith("["):
        return False
    # Check for ': ' outside quotes or trailing ':'
    if ": " in val or ":\t" in val or val.endswith(":"):
        return True
    return False


def validate_workflow_text(name: str, text: str, *, enforce_sirag_validate_gates: bool = False) -> dict:
    errors: list[str] = []
    warnings: list[str] = []

    if "\t" in text:
        for i, line in enumerate(text.splitlines(), 1):
            if "\t" in line:
                errors.append(f"{name}:{i}: Tab character forbidden in YAML indentation")

    # 1. Optional PyYAML strict parse when installed
    parsed_yaml = None
    pyyaml_used = False
    try:
        import yaml  # type: ignore
        pyyaml_used = True
        try:
            parsed_yaml = yaml.safe_load(text)
            if not isinstance(parsed_yaml, dict):
                errors.append(f"{name}: Root YAML document must be a mapping")
        except Exception as exc:
            errors.append(f"{name}: PyYAML parse error: {exc}")
    except ImportError:
        pyyaml_used = False

    # 2. Deterministic line-by-line structural & security scan (always runs, stdlib-only)
    lines = text.splitlines()
    in_block_scalar = False
    block_indent = 0
    top_keys: set[str] = set()
    jobs_found: set[str] = set()
    in_jobs = False
    jobs_indent = None
    uses_count = 0

    for lineno, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        indent = len(line) - len(line.lstrip(" "))
        if in_block_scalar:
            if indent > block_indent:
                continue
            in_block_scalar = False

        # Track top-level keys and job names
        if indent == 0 and not stripped.startswith("-"):
            in_jobs = False
            m_top = re.match(r"^([A-Za-z0-9_.-]+)\s*:(.*)$", line)
            if m_top:
                k = m_top.group(1)
                top_keys.add(k)
                if k == "jobs":
                    in_jobs = True
                    jobs_indent = None
        elif in_jobs:
            if jobs_indent is None and not stripped.startswith("-"):
                jobs_indent = indent
            if jobs_indent is not None and indent == jobs_indent and not stripped.startswith("-"):
                m_job = re.match(r"^\s*([A-Za-z0-9_.-]+)\s*:\s*(?:#.*)?$", line)
                if m_job:
                    jobs_found.add(m_job.group(1))

        m = KEY_VALUE_RE.match(line)
        if not m:
            continue
        key = m.group(2)
        val_raw = m.group(3)
        val_clean = _strip_inline_comment(val_raw.strip())

        if val_clean in ("|", ">", "|-", ">-", "|+", ">+"):
            in_block_scalar = True
            block_indent = indent
            continue

        # Catch #258-class plain scalar colon hazards on `run:` or `name:` or `if:`
        if key == "run" and _unquoted_colon_hazard(val_raw):
            errors.append(
                f"{name}:{lineno}: Unquoted YAML plain scalar with ':' hazard in `run:` "
                f"(use block scalar `run: |` to prevent #258 parse failure): {stripped[:100]}"
            )

        # Forbid continue-on-error: true hiding CI failures
        if key == "continue-on-error" and val_clean.lower() in ("true", "yes", "1"):
            errors.append(f"{name}:{lineno}: Forbidden `continue-on-error: true` hides CI failures")

        # Require SHA-pinned actions for all external `uses:`
        if key == "uses":
            uses_count += 1
            unquoted = val_clean.strip("'\"")
            if not (SHA_USES_RE.match(unquoted) or LOCAL_USES_RE.match(unquoted) or DOCKER_USES_RE.match(unquoted)):
                errors.append(f"{name}:{lineno}: Action `uses:` must be pinned to a 40-char commit SHA: {unquoted}")

    if "on" not in top_keys and True not in (parsed_yaml or {}):
        errors.append(f"{name}: Missing top-level `on:` trigger block")
    if "jobs" not in top_keys:
        errors.append(f"{name}: Missing top-level `jobs:` block")
    if "permissions" not in top_keys:
        errors.append(f"{name}: Missing explicit top-level `permissions:` block")

    if enforce_sirag_validate_gates:
        missing_jobs = sorted(REQUIRED_VALIDATE_JOBS - jobs_found)
        if missing_jobs:
            errors.append(f"{name}: Missing required validation jobs: {missing_jobs}")
        for cmd in REQUIRED_VALIDATE_COMMANDS:
            if cmd not in text:
                errors.append(f"{name}: Missing required validation command reference: {cmd}")

    return {
        "workflow": name,
        "pyyaml_used": pyyaml_used,
        "jobs": sorted(jobs_found),
        "uses_checked": uses_count,
        "errors": errors,
        "warnings": warnings,
        "status": "PASS" if not errors else "FAIL",
    }


def check_all_workflows(repo: Path = ROOT) -> dict:
    wf_dir = Path(repo) / ".github" / "workflows"
    files = sorted([*wf_dir.glob("*.yml"), *wf_dir.glob("*.yaml")])
    if not files:
        return {
            "status": "FAIL",
            "workflows_checked": 0,
            "results": [],
            "errors": ["No GitHub Actions workflow files found under .github/workflows/"],
        }
    results = []
    all_errors = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        res = validate_workflow_text(
            path.name,
            text,
            enforce_sirag_validate_gates=(path.name == "validate.yml"),
        )
        results.append(res)
        all_errors.extend(res["errors"])
    return {
        "status": "PASS" if not all_errors else "FAIL",
        "workflows_checked": len(results),
        "results": results,
        "errors": all_errors,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, default=ROOT)
    ap.add_argument("--report-json", type=Path)
    args = ap.parse_args(argv)
    report = check_all_workflows(args.repo)
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    if args.report_json:
        args.report_json.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
