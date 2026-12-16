#!/usr/bin/env python3
"""Unified local quality entry point aligned with GitHub Actions & GQG preflight."""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_step(label: str, cmd: list[str], env: dict[str, str] | None = None) -> None:
    print(f"[quality-check] {label} ...", flush=True)
    res = subprocess.run(cmd, cwd=ROOT, env=env)
    if res.returncode != 0:
        raise SystemExit(f"[quality-check] FAILED at '{label}' (exit {res.returncode})")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fast", action="store_true", help="Skip slow full Python discovery (run fast gates + Node)")
    args = parser.parse_args()

    py = sys.executable
    env = {
        **os.environ,
        "PYTHONDONTWRITEBYTECODE": "1",
        "SIRAG_VALIDATION_DEFER_DESKTOP_GIS": "1",
        "SIRAG_VALIDATION_DEFER_WORD_COM": "1",
    }

    run_step("Workflow & YAML gate", [py, "scripts/check_workflows.py"], env)
    run_step("Canonical registry sync", ["node", "scripts/v10_canonical_registry.mjs", "--check"], env)
    run_step("Docs index sync", [py, "scripts/generate_docs_index.py", "--check"], env)
    run_step("Derived SQLite/FTS5 index drift", [py, "scripts/check_derived_indexes.py"], env)
    run_step("Overclaim & governance lint", [py, "scripts/overclaim_lint.py", "execution", "reports", "--strict-critical"], env)
    run_step("Tracked plugin archives sync", [py, "scripts/check_skill_archives.py", "--tracked-only"], env)
    run_step("Node component test suite", ["node", "scripts/run_node_tests.mjs"], env)

    if not args.fast:
        run_step("Python offline unit tests", [py, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"], env)

    print("[quality-check] ALL CHECKS PASSED.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
