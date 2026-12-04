"""Audit-grade JSON and Markdown reporting for SIRAG Benchmark runs (§13.3)."""
import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_GIT_FALLBACK = Path(r"C:\Users\ahmad\AppData\Local\GitHubDesktop\app-3.7.1\resources\app\git\cmd\git.exe")


def _get_git_head() -> str:
    git_bin = str(_GIT_FALLBACK) if _GIT_FALLBACK.exists() else "git"
    try:
        out = subprocess.check_output([git_bin, "rev-parse", "--short", "HEAD"], cwd=str(ROOT), stderr=subprocess.DEVNULL)
        return out.decode("utf-8").strip()
    except Exception:
        return "unavailable"


def build_report_payload(run_result: dict, manifest: dict | None = None) -> dict:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    man = manifest or {}
    return {
        "report_version": "1.0",
        "generated_at": now,
        "commit_hash": _get_git_head(),
        "os_platform": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "python_version": platform.python_version(),
        "skill_version": man.get("skill_version", "0.9.0-rc"),
        "dataset_version": man.get("dataset_version", "v1.0"),
        "dataset_hash": man.get("dataset_hash", "none"),
        "seed": man.get("seed", 20261204),
        "split_policy_ref": man.get("split_policy_ref", "benchmarks/split_policy.md"),
        "run": run_result,
        "external_resources": [
            "none_required_offline" if run_result.get("offline", True) else "external_adapters_optional",
        ],
    }


def render_markdown_report(payload: dict) -> str:
    r = payload["run"]
    lines = [
        f"# SIRAG Benchmark Report — {r.get('suite')} ({r.get('task')})",
        "",
        f"- **Status:** `{r.get('status')}`",
        f"- **Generated:** `{payload['generated_at']}` | **Commit:** `{payload['commit_hash']}` | **Platform:** `{payload['os_platform']}`",
        f"- **Dataset Hash:** `{payload['dataset_hash']}` | **Seed:** `{payload['seed']}` | **Split Policy:** `{payload['split_policy_ref']}`",
        f"- **Engine Modes:** `{', '.join(r.get('engine_modes', [])) or 'N/A'}`",
        f"- **Gold Status:** {r.get('gold_status', 'BLOCKED')}",
        "",
        "## Execution Counters",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Unique cases run | {r.get('unique_case_count', 0)} |",
        f"| Executed | {r.get('executed_count', 0)} |",
        f"| Passed | {r.get('passed_count', 0)} |",
        f"| Failed | {r.get('failed_count', 0)} |",
        f"| Skipped (resumed) | {r.get('skipped_count', 0)} |",
        f"| Blocked | {r.get('blocked_count', 0)} |",
        f"| Elapsed (s) | {r.get('elapsed_seconds', 0.0)} |",
        f"| Latency p50 / p95 (ms) | {r.get('p50_ms', 0.0)} / {r.get('p95_ms', 0.0)} |",
        f"| Peak Memory (MB) | {r.get('peak_memory_mb', 0.0)} |",
    ]
    if r.get("by_domain"):
        lines.extend(["", "## Breakdown by Domain", "", "| Domain | Executed | Passed | Failed |", "|---|---:|---:|---:|"])
        for dom, st in sorted(r["by_domain"].items()):
            lines.append(f"| {dom} | {st['executed']} | {st['passed']} | {st['failed']} |")
    if r.get("critical_failures"):
        lines.extend(["", "## Failures (sample)", ""])
        for cf in r["critical_failures"]:
            lines.append(f"- `{cf['case_id']}` ({cf['family_id']}, {cf['severity']}): {cf['issues']}")
    return "\n".join(lines) + "\n"


def save_report(payload: dict, out_dir: str | Path, stem: str) -> dict:
    """Save report without erasing prior failure history (writes timestamped archive if stem exists)."""
    d = Path(out_dir)
    d.mkdir(parents=True, exist_ok=True)
    jpath = d / f"{stem}.json"
    mpath = d / f"{stem}.md"
    if jpath.exists():
        prev = json.loads(jpath.read_text(encoding="utf-8"))
        if prev.get("run", {}).get("status") == "FAIL":
            hist = d / "history"
            hist.mkdir(exist_ok=True)
            ts = prev.get("generated_at", "prev").replace(":", "-")
            (hist / f"{stem}_{ts}.json").write_text(json.dumps(prev, ensure_ascii=False, indent=2), encoding="utf-8")
    jpath.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    mpath.write_text(render_markdown_report(payload), encoding="utf-8")
    return {"json": str(jpath), "markdown": str(mpath)}
