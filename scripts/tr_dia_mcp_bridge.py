"""Safe JSON stdin/stdout bridge called by sirag_mcp.mjs via runPythonScript."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.benchmark.manifest import load_manifest, verify_manifest_integrity
from scripts.benchmark.runner import run_benchmark
from scripts.diacritization.operations import run_dia_operation
from scripts.translation.pipeline import audit_translation_pair
from scripts.translation.translation_memory import TranslationMemoryStore


def main() -> int:
    raw = sys.stdin.read()
    req = json.loads(raw) if raw.strip() else {}
    action = req.get("action")
    args = req.get("args") or {}

    if action == "dia":
        text = str(args.get("text", ""))
        brief = args.get("brief") or {
            "operation": args.get("operation", "ADD"),
            "mode": args.get("mode", "D1"),
            "protected_spans": args.get("protected_spans", []),
            "preserve_existing_marks": args.get("preserve_existing_marks", True),
            "allow_mark_correction": args.get("allow_mark_correction", False),
            "remove_policy": args.get("remove_policy", "all"),
            "custom_scope": args.get("custom_scope"),
            "external_services_allowed": False,
        }
        out = run_dia_operation(text, brief)
    elif action == "tr_audit":
        out = audit_translation_pair(
            source_text=str(args.get("source_text", "")),
            target_text=str(args.get("target_text", "")),
            direction=str(args.get("direction", "en-ar")),
            protected_spans=args.get("protected_spans"),
            project_glossary=args.get("project_glossary"),
            locked_entities=args.get("locked_entities"),
            requested_level=str(args.get("requested_level", "L2")),
            target_diacritization_mode=str(args.get("target_diacritization_mode", "D0")),
            mqm_profile=str(args.get("mqm_profile", "SIRAG-MQM-derived-1-5-10")),
        )
    elif action == "tm":
        tm = TranslationMemoryStore()
        for unit in args.get("units", []):
            tm.add_unit(
                project_id=str(unit.get("project_id", "default")),
                direction=str(unit.get("direction", "en-ar")),
                source=str(unit.get("source", "")),
                target=str(unit.get("target", "")),
                domain=str(unit.get("domain", "general")),
                confidential=bool(unit.get("confidential", False)),
            )
        if args.get("sub_action") == "export_tmx":
            out = {"format": "tmx", "content": tm.export_tmx(str(args.get("project_id", "default")))}
        elif args.get("sub_action") == "export_csv":
            out = {"format": "csv", "content": tm.export_csv(str(args.get("project_id", "default")))}
        else:
            matches = tm.lookup(
                source=str(args.get("query", "")),
                project_id=str(args.get("project_id", "default")),
                direction=str(args.get("direction", "en-ar")),
                domain=args.get("domain"),
                allow_cross_project=bool(args.get("allow_cross_project", False)),
            )
            out = {"matches": matches, "project_isolated": not bool(args.get("allow_cross_project", False))}
    elif action == "benchmark_status":
        mpath = ROOT / "benchmarks" / "manifests" / "b0_manifest.json"
        b4path = ROOT / "benchmarks" / "manifests" / "b4_target_manifest.json"
        man = load_manifest(mpath) if mpath.exists() else {}
        b4 = load_manifest(b4path) if b4path.exists() else {}
        gate_check = None
        if args.get("check_gate") in ("gold_release", "human_eval"):
            gate_check = run_benchmark(args["check_gate"], task=str(args.get("task", "both")))
        out = {
            "b0_manifest": verify_manifest_integrity(man) if man else {"status": "MISSING"},
            "b4_targets": b4.get("tier_breakdown", {}),
            "gold_status": man.get("gold_status", "BLOCKED"),
            "gate_check": gate_check,
        }
    else:
        raise ValueError(f"Unsupported bridge action: {action}")

    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
