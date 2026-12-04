"""CLI entrypoint for SIRAG Benchmark (sirag_bench)."""
import argparse
import json
from pathlib import Path

from .generators import generate_synthetic_shards
from .manifest import load_manifest, verify_manifest_integrity
from .report import build_report_payload, save_report
from .runner import ROOT, run_benchmark


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sirag_bench", description="SIRAG TR & DIA Benchmark CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_inv = sub.add_parser("inventory", help="Validate and inspect a benchmark manifest")
    p_inv.add_argument("--manifest", required=True)

    p_gen = sub.add_parser("generate", help="Generate deterministic synthetic benchmark shards")
    p_gen.add_argument("--task", required=True, choices=["dia", "tr", "translation"])
    p_gen.add_argument("--tier", default="synthetic", choices=["synthetic"])
    p_gen.add_argument("--count", type=int, required=True)
    p_gen.add_argument("--seed", type=int, default=20261204)
    p_gen.add_argument("--shard-size", type=int, default=10000)
    p_gen.add_argument("--format", default="jsonl", choices=["jsonl", "parquet"])
    p_gen.add_argument("--out-dir", default=str(ROOT / "dist" / "benchmarks"))

    p_run = sub.add_parser("run", help="Run a benchmark suite")
    p_run.add_argument("--suite", required=True, choices=["smoke", "unit", "integration", "regression", "scale"])
    p_run.add_argument("--task", default="both", choices=["both", "dia", "tr", "translation"])
    p_run.add_argument("--shard-dir", default=None)
    p_run.add_argument("--manifest", default=str(ROOT / "benchmarks" / "manifests" / "b0_manifest.json"))
    p_run.add_argument("--checkpoint", default=None)
    p_run.add_argument("--resume", action="store_true")
    p_run.add_argument("--max-cases", type=int, default=None)
    p_run.add_argument("--offline", action="store_true", default=True)
    p_run.add_argument("--save-dir", default=None)
    p_run.add_argument("--stem", default="latest_run")

    p_eval = sub.add_parser("evaluate", help="Evaluate gated Gold / human suites (honest BLOCKED check)")
    p_eval.add_argument("--suite", required=True, choices=["gold_release", "human_eval"])
    p_eval.add_argument("--task", default="both")
    p_eval.add_argument("--direction", default=None)

    p_rep = sub.add_parser("report", help="Inspect benchmark report status")
    p_rep.add_argument("--input", required=True)

    args = parser.parse_args(argv)

    if args.cmd == "inventory":
        man = load_manifest(args.manifest)
        res = verify_manifest_integrity(man)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["status"] == "PASS" else 1

    if args.cmd == "generate":
        sub_dir = Path(args.out_dir) / ("dia" if args.task == "dia" else "translation")
        man = generate_synthetic_shards(
            task=args.task,
            count=args.count,
            out_dir=sub_dir,
            seed=args.seed,
            shard_size=args.shard_size,
            fmt=args.format,
        )
        print(json.dumps(man, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "run":
        res = run_benchmark(
            suite=args.suite,
            task=args.task,
            shard_dir=args.shard_dir,
            manifest_path=args.manifest,
            checkpoint_path=args.checkpoint,
            resume=args.resume,
            max_cases=args.max_cases,
            offline=args.offline,
        )
        man = load_manifest(args.manifest) if Path(args.manifest).exists() else {}
        payload = build_report_payload(res, man)
        if args.save_dir:
            save_report(payload, args.save_dir, args.stem)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if res["status"] == "PASS" else 1

    if args.cmd == "evaluate":
        res = run_benchmark(suite=args.suite, task=args.task)
        payload = build_report_payload(res, {"skill_version": "0.9.0-rc"})
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if res["status"] == "PASS" else 2

    if args.cmd == "report":
        data = json.loads(Path(args.input).read_text(encoding="utf-8"))
        print(json.dumps({"status": data.get("run", {}).get("status"), "generated_at": data.get("generated_at")}, ensure_ascii=False))
        return 0

    return 1
