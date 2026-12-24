"""Safe JSON stdin/stdout bridge called by sirag_mcp.mjs via runPythonScript."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.v10_local_policy import bridge_contracts, require_local_actions, require_translation_memory, require_private_file


def dispatch_action(action: str, args: dict) -> dict:
    for contract in bridge_contracts(args):
        require_local_actions(contract, ("run",))
        if action == "tm":
            require_translation_memory(contract, args)

    if action == "dia":
        from scripts.diacritization.operations import run_dia_operation
        text = str(args.get("text", ""))
        brief = args.get("brief") or {
            "operation": args.get("operation", "ADD"),
            "mode": args.get("mode", "D1"),
            "backend": args.get("backend", "auto"),
            "protected_spans": args.get("protected_spans", []),
            "preserve_existing_marks": args.get("preserve_existing_marks", True),
            "allow_mark_correction": args.get("allow_mark_correction", False),
            "remove_policy": args.get("remove_policy", "all"),
            "custom_scope": args.get("custom_scope"),
            "proposed_text": args.get("proposed_text"),
            "alkp_mode": args.get("alkp_mode", "OFF"),
            "external_services_allowed": False,
        }
        return run_dia_operation(text, brief)
    elif action == "tr_audit":
        from scripts.translation.pipeline import audit_translation_pair
        return audit_translation_pair(
            source_text=str(args.get("source_text", "")),
            target_text=str(args.get("target_text", "")),
            direction=str(args.get("direction", "en-ar")),
            protected_spans=args.get("protected_spans"),
            project_glossary=args.get("project_glossary"),
            locked_entities=args.get("locked_entities"),
            requested_level=str(args.get("requested_level", "L2")),
            target_diacritization_mode=str(args.get("target_diacritization_mode", "D0")),
            mqm_profile=str(args.get("mqm_profile", "SIRAG-MQM-derived-1-5-10")),
            geolex_concept_ids=args.get("geolex_concept_ids"),
        )
    elif action == "tm":
        from scripts.translation.translation_memory import TranslationMemoryStore
        contracts = bridge_contracts(args)
        persistent = "store_path" in args or "save_path" in args
        if persistent and not contracts:
            raise ValueError("Persistent TM requires explicit V10 contract")
        if persistent:
            for c in contracts:
                if "store_path" in args:
                    require_private_file(c, args["store_path"], "read")
                if "save_path" in args:
                    require_private_file(c, args["save_path"], "write")
        tm = TranslationMemoryStore(args.get("store_path"), contract=contracts[0] if contracts else None)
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
        if "save_path" in args:
            out["snapshot"] = tm.save(args["save_path"])
        return out
    elif action == "benchmark_status":
        from scripts.benchmark.manifest import load_manifest, verify_manifest_integrity
        from scripts.benchmark.runner import run_benchmark
        mpath = ROOT / "benchmarks" / "manifests" / "b0_manifest.json"
        b4path = ROOT / "benchmarks" / "manifests" / "b4_target_manifest.json"
        man = load_manifest(mpath) if mpath.exists() else {}
        b4 = load_manifest(b4path) if b4path.exists() else {}
        gate_check = None
        if args.get("check_gate") in ("gold_release", "human_eval"):
            gate_check = run_benchmark(args["check_gate"], task=str(args.get("task", "both")))
        return {
            "b0_manifest": verify_manifest_integrity(man) if man else {"status": "MISSING"},
            "b4_targets": b4.get("tier_breakdown", {}),
            "gold_status": man.get("gold_status", "BLOCKED"),
            "gate_check": gate_check,
        }
    elif action == "geolex":
        from scripts.geolex.lookup import load_domain_pack_lazy, lookup_geolex
        if args.get("sub_action") == "domain_pack" and args.get("domain_pack"):
            return {"domain_pack": load_domain_pack_lazy(str(args["domain_pack"])), "lazy_loaded": True}
        return lookup_geolex(
            query=str(args.get("query", "")),
            primary_domain=args.get("primary_domain"),
            geology_track=args.get("geology_track"),
            domain_pack=args.get("domain_pack"),
            limit=int(args.get("limit", 10)),
            include_context=bool(args.get("include_context", True)),
        )
    elif action == "resolve_entity":
        from scripts.geolex.entity_resolver import resolve_entity
        return resolve_entity(
            query=str(args.get("query", "")),
            context_type=str(args.get("context_type", "auto")),
            hint_country=args.get("hint_country"),
            target_year=args.get("target_year"),
            text_context=str(args.get("text_context", "")),
        )
    elif action == "domain_qa":
        from scripts.geolex.domain_qa import (
            audit_domain_claims,
            circular_mean_deg,
            validate_laboratory_record,
            validate_map_cross_section_spec,
            validate_structural_observation,
        )
        mode_qa = str(args.get("mode", "claims"))
        if mode_qa == "circular_mean":
            return {"circular_mean_deg": circular_mean_deg([float(x) for x in args.get("angles_deg", [])])}
        elif mode_qa == "structural":
            return validate_structural_observation(
                float(args.get("strike_deg", 0.0)),
                float(args.get("dip_deg", 0.0)),
                args.get("convention"),
                float(args["dip_direction_deg"]) if args.get("dip_direction_deg") is not None else None,
            )
        elif mode_qa == "laboratory":
            return validate_laboratory_record(
                args.get("value_raw", ""),
                str(args.get("unit", "")),
                str(args.get("technique", "")),
                float(args["lod"]) if args.get("lod") is not None else None,
            )
        elif mode_qa == "map_spec":
            return validate_map_cross_section_spec(args.get("spec") or {})
        else:
            claims_findings = audit_domain_claims(str(args.get("text", "")), args.get("metadata") or {})
            return {"finding_count": len(claims_findings), "findings": claims_findings}
    elif action == "alkp_retrieve":
        from scripts.alkp.retriever import retrieve_rules
        return retrieve_rules(
            str(args.get("query", "")),
            scope=args.get("scope") or {},
            budget=args.get("budget"),
            mode=str(args.get("mode", "AUTO")),
            limit=int(args.get("limit", 10)),
        )
    elif action == "alkp_audit":
        from scripts.alkp.contextual_auditor import audit_arabic_text_contextual
        return audit_arabic_text_contextual(
            str(args.get("text", "")),
            saved_profile=args.get("saved_profile"),
            turn_request=args.get("turn_request") or args.get("writing_contract"),
            surrounding_context=str(args.get("surrounding_context", "")),
        )
    else:
        raise ValueError(f"Unsupported bridge action: {action}")


ALLOWED_WORKER_ACTIONS = frozenset({
    "dia",
    "tr_audit",
    "tm",
    "benchmark_status",
    "geolex",
    "resolve_entity",
    "domain_qa",
    "alkp_retrieve",
    "alkp_audit",
})


def run_worker_loop() -> int:
    """Serialized JSON-Lines persistent worker loop with strict action allowlist."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        req_id = None
        try:
            req = json.loads(line)
            if not isinstance(req, dict):
                raise ValueError("Worker request must be a JSON object")
            req_id = req.get("id")
            action = req.get("action")
            if action == "__shutdown__":
                sys.stdout.write(json.dumps({"id": req_id, "ok": True, "result": {"shutdown": True}}) + "\n")
                sys.stdout.flush()
                return 0
            if not isinstance(action, str) or action not in ALLOWED_WORKER_ACTIONS:
                raise ValueError(f"Unsupported or disallowed worker action: {action}")
            args = req.get("args") or {}
            if not isinstance(args, dict):
                raise ValueError("Worker args must be a JSON object")
            result = dispatch_action(action, args)
            resp = {"id": req_id, "ok": True, "result": result}
        except Exception as exc:
            resp = {"id": req_id, "ok": False, "error": str(exc)}
        sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
        sys.stdout.flush()
    return 0


def main() -> int:
    if "--worker" in sys.argv[1:]:
        return run_worker_loop()
    raw = sys.stdin.read()
    req = json.loads(raw) if raw.strip() else {}
    action = req.get("action")
    args = req.get("args") or {}
    out = dispatch_action(action, args)
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
