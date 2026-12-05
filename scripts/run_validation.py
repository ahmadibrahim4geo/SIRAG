"""Run the repository's JavaScript and Python tests and keep one local receipt."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import mkdtemp


ROOT = Path(__file__).resolve().parents[1]


def summarize(log, kind):
    if kind == "node":
        stats = {key: int(value) for key, value in re.findall(
            r"^# (tests|pass|fail|cancelled|skipped|todo) (\d+)$", log, re.M
        )}
        return ({"total": stats["tests"], "passed": stats.get("pass", 0),
                 "failed": stats.get("fail", 0), "skipped": stats.get("skipped", 0),
                 "cancelled": stats.get("cancelled", 0), "todo": stats.get("todo", 0)} if "tests" in stats else {},
                re.findall(r"^[ \t]*not ok \d+ - (.+)$", log, re.M),
                re.findall(r"^[ \t]*ok \d+ - (.+[ \t]# SKIP[^\r\n]*)$", log, re.M | re.I))

    run = re.search(r"^Ran (\d+) tests? in ", log, re.M)
    stats = {key: int(value) for key, value in re.findall(
        r"(failures|errors|skipped|expected failures|unexpected successes)=(\d+)", log[run.end():] if run else ""
    )}
    failed = sum(stats.get(key, 0) for key in ("failures", "errors", "unexpected successes"))
    skipped = stats.get("skipped", 0)
    expected = stats.get("expected failures", 0)
    total = int(run[1]) if run else 0
    return ({"total": total, "passed": total - failed - skipped - expected,
             "failed": failed, "skipped": skipped, "expected_failures": expected} if run else {},
            re.findall(r"^(?:FAIL|ERROR|UNEXPECTED SUCCESS): (.+)\n-{20,}$", log, re.M),
            re.findall(r"^(.+ \.\.\. skipped .+)$", log, re.M))


def run_suites(suites, output, root=ROOT, require_no_skips=False, desktop_gis=False):
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "SIRAG_PYTHON": sys.executable,
           "SIRAG_VALIDATION_OUTPUT": str(output),
           "SIRAG_VALIDATION_DEFER_DESKTOP_GIS": "0" if desktop_gis else "1"}
    results = []
    for kind, command in suites:
        log_path = output / f"{kind}.log"
        print(f"Running {kind}; log: {log_path}", flush=True)
        try:
            with log_path.open("wb") as log:
                process = subprocess.run(command, cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT)
            exit_code = process.returncode
        except OSError as exc:
            log_path.write_text(f"Could not start {kind}: {exc}\n", encoding="utf-8")
            exit_code = None
        counts, failures, skips = summarize(log_path.read_text(encoding="utf-8", errors="replace"), kind)
        incomplete = any(counts.get(key, 0) for key in ("skipped", "todo", "expected_failures"))
        if exit_code is None:
            status = "NOT_RUN"
        elif exit_code or not counts.get("total") or counts.get("failed") or counts.get("cancelled"):
            status = "FAIL"
        else:
            status = "PARTIAL" if incomplete else "PASS"
        print(f"{kind}: {status} {counts}", flush=True)
        results.append({"suite": kind, "command": list(command), "exit_code": exit_code, "status": status,
                        "counts": counts, "failures": failures, "skips": skips, "log": log_path.name})

    statuses = {result["status"] for result in results}
    overall = next((status for status in ("FAIL", "NOT_RUN", "PARTIAL") if status in statuses), "PASS")
    exit_code = int(overall in {"FAIL", "NOT_RUN"} or require_no_skips and overall == "PARTIAL")
    receipt = {"status": overall, "exit_code": exit_code, "require_no_skips": require_no_skips,
               "desktop_gis_requested": desktop_gis, "suites": results}
    (output / "summary.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Validation {overall}; receipt: {output / 'summary.json'}", flush=True)
    return exit_code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "dist" / "validation",
                        help="parent directory for a fresh run and its logs")
    parser.add_argument("--require-no-skips", action="store_true", help="return failure for skipped or pending cases")
    parser.add_argument("--desktop-gis", action="store_true", help="include real desktop GIS host fixtures")
    args = parser.parse_args()
    parent = args.out.resolve()
    parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output = Path(mkdtemp(prefix=f"{stamp}-", dir=parent))
    return run_suites([
        ("node", ("node", "scripts/run_node_tests.mjs", "--tap")),
        ("python", (sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v")),
    ], output, require_no_skips=args.require_no_skips, desktop_gis=args.desktop_gis)


if __name__ == "__main__":
    raise SystemExit(main())
