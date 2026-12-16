"""Read the Phase 15 gate plan or consolidate later, version-bound gate receipts."""

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from graphlib import TopologicalSorter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "execution/P15/acceptance_plan.json"
STATUSES = {"PASS", "FAIL", "PARTIAL", "BLOCKED_EXTERNAL", "NOT_RUN", "DEFERRED_ROADMAP", "NOT_APPLICABLE", "SUPERSEDED"}
SHA256 = re.compile(r"[a-f0-9]{64}")
REVISION = re.compile(r"[a-f0-9]{40,64}")


def evidence_intact(rows, root):
    if not isinstance(rows, list) or not rows:
        return False
    for row in rows:
        path = Path(row["path"])
        if path.is_absolute() or not SHA256.fullmatch(row["sha256"]):
            return False
        try:
            origin = (root / path).resolve(strict=True)
            if not origin.is_relative_to(root) or not origin.is_file():
                return False
            with origin.open("rb") as handle:
                if hashlib.file_digest(handle, "sha256").hexdigest() != row["sha256"]:
                    return False
        except OSError:
            return False
    return True


def evaluate_receipt(gate, receipt, root, revision, plan_sha256):
    if receipt is None:
        return "NOT_RUN", "RECEIPT_MISSING"
    try:
        status = receipt["status_v14"]
        if status not in STATUSES or receipt["revision"] != revision or receipt["plan_sha256"] != plan_sha256:
            return "FAIL", "UNEXPECTED_STATUS_OR_REVISION"
        if status != "PASS":
            return status, receipt.get("reason", "GATE_NOT_ACCEPTED")
        observed_at = datetime.fromisoformat(receipt["observed_at"])
        if (observed_at.utcoffset() is None or not receipt["environment"] or
                type(receipt["cases"]) is not int or receipt["cases"] < 1):
            return "FAIL", "INCOMPLETE_OBSERVATION"
        if not set(gate["evidence_kinds"]) <= set(receipt["evidence_kinds"]):
            return "FAIL", "REQUIRED_EVIDENCE_KIND_MISSING"
        if not evidence_intact(receipt["artifacts"], root):
            return "FAIL", "EVIDENCE_FILE_MISSING_OR_CHANGED"
        if "criteria" not in gate:
            return status, None
        for metric, criterion in gate["criteria"].items():
            value = receipt["measurements"][metric]
            if (type(value) not in (int, float) or not math.isfinite(value) or
                    ("min" in criterion and value < criterion["min"]) or
                    ("max" in criterion and value > criterion["max"])):
                return "FAIL", f"THRESHOLD_NOT_MET:{metric}"
    except (KeyError, TypeError, AttributeError, ValueError):
        return "FAIL", "MALFORMED_RECEIPT"
    return status, None


def consolidate(plan, receipt_rows, evidence_root, revision, stage):
    if not REVISION.fullmatch(revision):
        raise ValueError("Use the full Git revision under evaluation")
    receipts = {}
    allowed = {gate["id"] for gate in plan["gates"]}
    for row in receipt_rows:
        if row["gate"] not in allowed or row["gate"] in receipts:
            raise ValueError(f"Unexpected or duplicate gate receipt: {row['gate']}")
        receipts[row["gate"]] = row
    gates = []
    for gate in plan["gates"]:
        if stage == "pre-push" and gate["stage"] == "post-push":
            gates.append({"id": gate["id"], "required_for_stage": False, "status_v14": "NOT_RUN",
                          "reason": "REQUIRES_PUBLISHED_REVISION"})
            continue
        status, reason = evaluate_receipt(gate, receipts.get(gate["id"]), evidence_root, revision, plan["plan_sha256"])
        gates.append({"id": gate["id"], "required_for_stage": True, "status_v14": status, "reason": reason})
    required = [gate for gate in gates if gate["required_for_stage"]]
    status = "PASS" if all(gate["status_v14"] == "PASS" for gate in required) else "PARTIAL"
    return {"schema_version": 1, "status_v14": status, "stage": stage, "revision": revision,
            "plan_sha256": plan["plan_sha256"], "gates": gates}


def audit_traceability(root, plan, master_plan=None):
    """Verify the links and report observed coverage for the whole phase."""
    def load(name):
        return json.loads((root / name).read_text(encoding="utf8"))

    def index(rows, key, label):
        result = {row[key]: row for row in rows}
        if len(result) != len(rows):
            raise ValueError(f"Duplicate {label} ID")
        return result

    matrix = load("execution/P15/traceability_matrix.json")
    ledger = load("execution/P15/metrics_ledger.json")
    inventory = load("knowledge/academic-sources/mos_source_crosswalk.json")
    appendix_review = load("execution/P15/p15_appendix_review.json")
    endpoint_review = load("execution/P15/receipt_p15_appendix_endpoint_checks.json")
    rights_review_path = "execution/P15/receipt_p15_open_material_rights.json"
    rights_review = load(rights_review_path)
    official_items = load("execution/P15/receipt_p15_official_item_followup.json")
    expected_hash = plan["plan_sha256"]
    if any(data["plan_sha256"] != expected_hash for data in (
            matrix, ledger, inventory, appendix_review, endpoint_review, rights_review, official_items)):
        raise ValueError("Phase 15 records refer to different source plans")
    if master_plan is not None:
        with master_plan.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected_hash:
                raise ValueError("Master plan differs from the tracked fingerprint")

    packages = index(plan["packages"], "id", "planned work package")
    gates = index(plan["gates"], "id", "planned gate")
    tracked_packages = index(matrix["work_packages"], "id", "tracked work package")
    tracked_gates = index(matrix["acceptance_gates"], "id", "tracked gate")
    if packages.keys() != tracked_packages.keys() or gates.keys() != tracked_gates.keys():
        raise ValueError("Plan and traceability use different work package or gate IDs")
    dependencies = {key: set(row.get("depends_on", ())) for key, row in packages.items()}
    if any(deps - packages.keys() for deps in dependencies.values()):
        raise ValueError("A work package depends on an unknown ID")
    tuple(TopologicalSorter(dependencies).static_order())

    def require_paths(paths, *, allow_directory=False):
        for value in paths:
            path = (root / value).resolve()
            if (Path(value).is_absolute() or not path.is_relative_to(root) or
                    not (path.is_file() or (allow_directory and path.is_dir()))):
                raise ValueError(f"Phase 15 path unavailable: {value}")

    for key, row in packages.items():
        tracked = tracked_packages[key]
        linked = set(row["gates"])
        if (row["plan_line"] != tracked["plan_line"] or linked != set(tracked["gate_ids"]) or
                linked - gates.keys() or any(key not in gates[g]["packages"] for g in linked)):
            raise ValueError(f"Inconsistent gate mapping on {key}")
        require_paths(tracked.get("evidence", []))
    for key, row in gates.items():
        tracked = tracked_gates[key]
        if (any(row[field] != tracked[field] for field in ("plan_line", "stage", "implementation_entry_point")) or
                any(p not in packages or key not in packages[p]["gates"] for p in row["packages"])):
            raise ValueError(f"Inconsistent implementation or package link on {key}")
        require_paths([row["implementation_entry_point"]], allow_directory=True)
        if "current_round_receipt" in tracked:
            require_paths([tracked["current_round_receipt"]])

    metrics = index(ledger["metrics"], "id", "metric")
    require_paths(row["receipt"] for row in metrics.values() if row.get("receipt"))
    entries = index(inventory["entries"], "entry_id", "appendix entry")
    sources = index(inventory["sources"], "source_id", "canonical source")
    candidates = index(inventory["academic_candidates"], "candidate_id", "academic candidate")
    sections = index(inventory["shamela_plan_sections"], "label", "Shamela section")
    reviews = index(appendix_review["rows"], "id", "appendix review")
    notes = index(appendix_review["observations"], "id", "source observation")
    if reviews.keys() != entries.keys() | candidates.keys():
        raise ValueError("Appendix review must cover every source entry and academic candidate")
    for key, row in reviews.items():
        planned = entries.get(key) or candidates[key]
        if (row["plan_line"] != planned["plan_line"] or row["appendix"] != planned["appendix"] or
                any(note not in notes or key not in notes[note]["plan_rows"] for note in row["evidence_ids"])):
            raise ValueError(f"Appendix evidence or plan line mismatch: {key}")
    for key, note in notes.items():
        if any(row not in reviews or key not in reviews[row]["evidence_ids"] for row in note["plan_rows"]):
            raise ValueError(f"Source observation not linked from the review: {key}")
        if note.get("receipt"):
            require_paths([note["receipt"]])
    endpoints = index(endpoint_review["observations"], "requested_url", "endpoint check")
    endpoint_ids = Counter()
    plan_rows = entries | candidates
    for row in endpoints.values():
        observations = [row, row["retry"]] if "retry" in row else [row]
        if any(attempt["license_scope"] != "ENDPOINT_ONLY" or attempt["item_reuse_verified"] is not False or
               attempt["requested_url"] != row["requested_url"] for attempt in observations):
            raise ValueError("Endpoint checks cannot verify rights for individual works")
        for row_id in row["plan_rows"]:
            original = plan_rows[row_id]["urls"][0].split("#", 1)[0]
            if original.startswith("http://"):
                original = "https://" + original[len("http://"):]
            if row["requested_url"] != original:
                raise ValueError(f"Endpoint check uses an unexpected plan URL: {row_id}")
        endpoint_ids.update(row["plan_rows"])
    if (endpoint_ids != dict.fromkeys(reviews, 1) or endpoint_review["unique_requested_endpoints"] != len(endpoints) or
            endpoint_review["planned_rows"] != len(reviews) or
            endpoint_review["endpoint_results"] != Counter(row["result"] for row in endpoints.values()) or
            endpoint_review["effective_endpoint_results"] != Counter(
                row.get("retry", row)["result"] for row in endpoints.values())):
        raise ValueError("Endpoint evidence does not match the appendix rows and counts")
    rights_rows = index(rights_review["rows"], "id", "open rights review")
    rights_endpoints = rights_review["endpoint_evidence"]
    covered_items = {key for key, row in reviews.items() if row["status_v14"] == "NOT_RUN"
                     or any(notes[note].get("receipt") == rights_review_path for note in row["evidence_ids"])}
    if (rights_rows.keys() != covered_items or
            rights_endpoints.keys() != {row["endpoint"] for row in rights_rows.values()} or
            rights_review["distinct_endpoints"] != len(rights_endpoints) or
            rights_review["row_results"] != Counter(row["result"] for row in rights_rows.values())):
        raise ValueError("Missing or unlinked appendix rights follow-up")
    for key, row in rights_rows.items():
        result = rights_endpoints[row["endpoint"]]
        expected_notes = {note for note in reviews[key]["evidence_ids"] if notes[note].get("receipt") == rights_review_path}
        if (row["endpoint"] not in endpoints or key not in endpoints[row["endpoint"]]["plan_rows"] or
                row["result"] != result["state"] or row["item_reuse_verified"] is not False or
                not row["required_evidence"] or set(row["item_sample_evidence_ids"]) != expected_notes or
                row["item_coverage"] != ("PARTIAL" if expected_notes else "BLOCKED")):
            raise ValueError(f"Invalid rights scope or provenance: {key}")
    official_rows = index(official_items["rows"], "id", "official work rights follow-up")
    official_notes = index(official_items["official_item_observations"], "id", "official item rights sample")
    if (official_rows.keys() != {key for key, row in rights_rows.items() if not row["item_sample_evidence_ids"]} or
            official_items["row_results"] != Counter(row["result"] for row in official_rows.values()) or
            official_items["official_item_samples"] != len(official_notes)):
        raise ValueError("Incomplete follow-up for the outstanding appendix rights rows")
    for key, row in official_rows.items():
        if (row["endpoint"] != rights_rows[key]["endpoint"] or row["item_reuse_verified"] is not False or
                not row["required_evidence"] or any(
                    item not in official_notes or key not in official_notes[item]["plan_rows"]
                    for item in row["official_item_evidence_ids"])):
            raise ValueError(f"Invalid official item rights scope: {key}")
    for key, note in official_notes.items():
        if (not note["plan_rows"] or any(
                row not in official_rows or key not in official_rows[row]["official_item_evidence_ids"] for row in note["plan_rows"])):
            raise ValueError(f"Unlinked official work rights evidence: {key}")
    covered_entries = Counter()
    for source_id, row in sources.items():
        for entry_id in row["entry_ids"]:
            if entry_id not in entries or entries[entry_id]["source_id"] != source_id:
                raise ValueError(f"Appendix source link mismatch: {entry_id}")
            covered_entries[entry_id] += 1
    if covered_entries != dict.fromkeys(entries, 1):
        raise ValueError("Each source entry must appear once in the canonical registry")
    for key, row in candidates.items():
        if (set(row["matched_source_ids"]) | set(row["mentioned_source_ids"])) - sources.keys():
            raise ValueError(f"Unregistered source in candidate {key}")

    def status_counts(rows, label):
        counts = Counter(row[label] for row in rows)
        if counts.keys() - STATUSES:
            raise ValueError(f"Unrecognized phase status in {label}")
        return counts

    return {"scope":"LOCAL_TRACEABILITY_INTEGRITY", "status_v14":"PASS",
            "master_plan_fingerprint_checked":master_plan is not None,
            "work_packages":len(packages), "gates":len(gates), "metrics":len(metrics),
            "appendix_entries":len(entries), "canonical_source_ids":len(sources),
            "appendix_review_rows":len(reviews), "scoped_source_observations":len(notes),
            "unique_public_endpoints_checked":len(endpoints),
            "initial_endpoint_results":endpoint_review["endpoint_results"],
            "effective_endpoint_results":endpoint_review["effective_endpoint_results"],
            "appendix_rights_followup_rows":len(rights_rows),
            "appendix_rights_followup_results":rights_review["row_results"],
            "official_items_followup_rows":len(official_rows),
            "official_item_rights_samples":len(official_notes),
            "shamela_sections_in_plan":len(sections), "academic_candidates":len(candidates),
            "gate_observations":status_counts(tracked_gates.values(), "current_round_validation"),
            "metric_observations":status_counts(metrics.values(), "status_v14"),
            "configured_catalogue_routes":sum(len(source["configured_routes"]) for source in sources.values()),
            "owner_burden":matrix["owner_burden"],
            "source_access_observations":status_counts(sources.values(), "access_status")}


def render_requirements(root, plan, master_plan):
    """Render one inventory against the owner's fingerprinted plan and local ledgers."""
    audit_traceability(root, plan, master_plan)
    base = root / "execution/P15"
    matrix = json.loads((base / "traceability_matrix.json").read_text(encoding="utf8"))
    ledger = json.loads((base / "metrics_ledger.json").read_text(encoding="utf8"))
    appendix = json.loads((base / "p15_appendix_review.json").read_text(encoding="utf8"))
    source_lines = master_plan.read_text(encoding="utf-8-sig").splitlines()
    tracked_packages = {row["id"]: row for row in matrix["work_packages"]}
    tracked_gates = {row["id"]: row for row in matrix["acceptance_gates"]}
    lines = ["# متطلبات المرحلة 15 ومواضع التحقق", "",
             f"بصمة خطة المالك `{plan['plan_sha256']}`. الحالات أدناه هي آخر حالة مثبتة في سجل المرحلة.", "",
             "[مسارات التنفيذ](traceability_matrix.json) · [عقود البوابات](acceptance_plan.json) · "
             "[الأعمال المؤجلة ومعوقات القبول](P15_DEFERRED_INTEGRATION_AND_VERIFICATION_AR.md)", "",
             "## حزم العمل", "",
             "| الحزمة والسطر | العمل | الاعتماديات والبوابات | الحالة والمتبقي |",
             "|---|---|---|---|"]

    def add_row(*fields):
        cells = [" ".join(str(field).split()).replace("|", r"\|") for field in fields]
        lines.append("| " + " | ".join(cells) + " |")

    for package in plan["packages"]:
        key = package["id"]
        line = package["plan_line"]
        entry = source_lines[line - 1].strip()
        title = entry.split("|")[2].strip() if entry.startswith("|") else entry.split(" — ", 1)[-1]
        tracked = tracked_packages[key]
        links = package.get("depends_on", []) + package["gates"]
        add_row(f"`{key}` · {line}", title, "، ".join(links),
                f"`{tracked['current_round_validation']}` {tracked.get('remaining', '')} [السجل](traceability_matrix.json)")

    lines.extend(["", "## بوابات القبول", "",
                  "| البوابة والسطر | شرط القبول والهدف | المسار والمرحلة | حالة الدليل |", "|---|---|---|---|"])
    for gate in plan["gates"]:
        key = gate["id"]
        tracked = tracked_gates[key]
        add_row(f"`{key}` · {gate['plan_line']}", f"{gate['requirement']} · {gate['target_or_metrics']}",
                f"`{gate['implementation_entry_point']}` · `{gate['stage']}`",
                f"`{tracked['current_round_validation']}` {tracked['observation']} [عقد القبول](acceptance_plan.json)")

    lines.extend(["", "## مؤشرات القياس", "", "| المؤشر والسطر | تعريفه وأهدافه | حالة الدليل |", "|---|---|---|"])
    for metric in ledger["metrics"]:
        add_row(f"`{metric['id']}` · {metric['plan_line']}", " · ".join(metric["definition_and_targets"]),
                f"`{metric['status_v14']}` [الهدف والمقام](metrics_ledger.json)")

    lines.extend(["", "## الملاحق وفروع الشاملة", "",
                  "تبدأ الملاحق أ وب وج عند السطور 928 و1184 و1590. "
                  "تربط صفوف [سجل الملاحق](p15_appendix_review.json) كل إدراج بهوية المصدر ومسار الاستعمال ودليل الحقوق أو سبب التعذر.",
                  "", "| الإدراج والسطر | الملحق | المطلوب للاعتماد | الحالة |", "|---|---|---|---|"])
    for row in appendix["rows"]:
        add_row(f"`{row['id']}` · {row['plan_line']}", row["appendix"], row["required_for_acceptance"],
                f"`{row['status_v14']}`")
    lines.extend(["", "| فرع الشاملة والسطر | العدد في الخطة | حالة إثبات الطبعة |", "|---|---|---|"])
    for section in appendix["shamela_sections"]:
        add_row(f"{section['label']} · {section['plan_line']}", section["catalogue_count_in_plan"],
                f"`{section['edition_validation']}`")
    lines.extend(["", "## الخاتمة", "", source_lines[1669], ""])
    return "\n".join(lines)


def run_local_commands(output, *, master_plan=None, word_source=None, model_manifest=None, aud03_cache=None,
                       tanzil_split=None, frozen_aud03=None, training_inventory=None):
    """Run the existing local suites in one round and leave each gate evidence distinct."""
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    archives = output / "archives"
    traceability = ["scripts/p15_acceptance.py", "--audit-traceability"]
    if master_plan:
        traceability.extend(("--master-plan", str(master_plan.resolve(strict=True))))
    commands = [
        ("traceability", traceability, ["G15-13", "G15-27", "G15-28"]),
        ("workflows", ["scripts/check_workflows.py"], ["G15-10", "G15-24"]),
        ("derived-indexes", ["scripts/check_derived_indexes.py"], ["G15-11", "G15-24"]),
        ("compact-skill", ["scripts/verify_compact_skill_gate.py"], ["G15-10", "G15-11"]),
        ("governance", ["scripts/overclaim_lint.py", "execution", "reports", "--strict", "--strict-critical"], ["G15-10"]),
        ("node-and-python", ["scripts/run_validation.py", "--out", str(output / "test-suites")], ["G15-11", "G15-24"]),
        ("build-archives", ["scripts/build_skill_bundle.py", "--out", str(archives), "--native"], ["G15-11", "G15-25"]),
        ("built-archives", ["scripts/check_skill_archives.py", str(archives), "--native", "--built-only"], ["G15-08", "G15-25"]),
        ("tracked-archives", ["scripts/check_skill_archives.py", "--tracked-only"], ["G15-11", "G15-25"]),
    ]
    if aud03_cache:
        commands.append(("aud03-diagnostic", ["-m", "scripts.evaluate_p15_aud03", "--model-manifest",
                         str(model_manifest.resolve(strict=True)), "--cache", str(aud03_cache.resolve(strict=True)),
                         "--tanzil-split", str(tanzil_split.resolve(strict=True)), "--out",
                         str(output / "aud03-diagnostic.json")], ["G15-01", "G15-02", "G15-03", "G15-21"]))
    if frozen_aud03:
        commands.append(("aud03-frozen", ["-m", "scripts.evaluate_p15_aud03", "--model-manifest",
                         str(model_manifest.resolve(strict=True)), "--frozen-manifest", str(frozen_aud03.resolve(strict=True)),
                         "--out", str(output / "aud03-frozen.json")], ["G15-01", "G15-02", "G15-03", "G15-21"]))
    if training_inventory:
        commands.append(("aud03-training-audit", ["-m", "scripts.evaluate_p15_aud03", "--audit-training-overlap",
                         str(training_inventory.resolve(strict=True)), "--out", str(output / "aud03-training-audit.json")],
                         ["G15-02", "G15-03", "G15-21"]))
    if word_source:
        commands.append(("word-source-audit", ["scripts/unified_docx_review.py", str(word_source.resolve(strict=True)),
                         "--mode", "audit", "--categories", "citation"], ["G15-51"]))
    observations = []
    for name, args, gates in commands:
        log = output / f"{name}.log"
        command = [sys.executable, *args]
        with log.open("xb") as stream:
            try:
                code = subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, timeout=1800).returncode
            except (OSError, subprocess.TimeoutExpired) as exc:
                stream.write((str(exc) + "\n").encode("utf8", errors="replace"))
                code = None
        observations.append({"runner":name, "related_gates":gates, "command":command, "exit_code":code, "log":log.name})
    with (output / "command-observations.json").open("x", encoding="utf8") as handle:
        json.dump({"schema_version":1,"status_v14":"PARTIAL","observations":observations}, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    return int(any(row["exit_code"] != 0 for row in observations))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="Print gate requirements without running them")
    parser.add_argument("--audit-traceability", action="store_true", help="Validate the local plan, registry and evidence links")
    parser.add_argument("--write-requirements", type=Path, metavar="NEW_MARKDOWN", help="Render the complete requirements inventory")
    parser.add_argument("--master-plan", type=Path, help="Optionally verify the owner's master plan fingerprint")
    parser.add_argument("--run-local", type=Path, metavar="NEW_OUTPUT_DIR", help="Run local suites and store raw logs outside the source tree")
    parser.add_argument("--word-source", type=Path, help="Include read-only citation audit on this authorized DOCX")
    parser.add_argument("--model-manifest", type=Path, help="Include ONNX diagnostics in the local batch")
    parser.add_argument("--aud03-cache", type=Path, help="Cached public diagnostic corpora")
    parser.add_argument("--tanzil-split", type=Path, help="Public diagnostic split manifest")
    parser.add_argument("--frozen-aud03", type=Path, help="Include a separately frozen benchmark manifest")
    parser.add_argument("--training-inventory", type=Path, help="Include a model-bound training overlap audit")
    parser.add_argument("--receipts", type=Path, help="JSON list of actual gate receipts")
    parser.add_argument("--evidence-root", type=Path, default=ROOT)
    parser.add_argument("--revision")
    parser.add_argument("--stage", choices=("pre-push", "final"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    plan = json.loads(PLAN.read_text(encoding="utf8"))
    if args.list:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0
    if args.audit_traceability:
        print(json.dumps(audit_traceability(ROOT, plan, args.master_plan), ensure_ascii=False, indent=2))
        return 0
    if args.write_requirements:
        if not args.master_plan:
            parser.error("--write-requirements requires --master-plan")
        report = render_requirements(ROOT, plan, args.master_plan)
        with args.write_requirements.open("x", encoding="utf8", newline="\n") as output:
            output.write(report)
        return 0
    if args.run_local:
        diagnostic_args = (args.aud03_cache, args.tanzil_split)
        if any(diagnostic_args) and not all((*diagnostic_args, args.model_manifest)):
            parser.error("Local ONNX diagnostics require --model-manifest, --aud03-cache and --tanzil-split")
        if args.frozen_aud03 and not args.model_manifest:
            parser.error("A frozen benchmark requires --model-manifest")
        return run_local_commands(args.run_local, master_plan=args.master_plan, word_source=args.word_source,
                                  model_manifest=args.model_manifest, aud03_cache=args.aud03_cache,
                                  tanzil_split=args.tanzil_split, frozen_aud03=args.frozen_aud03,
                                  training_inventory=args.training_inventory)
    if not all((args.receipts, args.revision, args.stage, args.out)):
        parser.error("Supply receipts, revision, stage, and a new output path")
    receipts = json.loads(args.receipts.read_text(encoding="utf8"))
    report = consolidate(plan, receipts, args.evidence_root.resolve(strict=True), args.revision, args.stage)
    with args.out.open("x", encoding="utf8", newline="\n") as output:
        json.dump(report, output, ensure_ascii=False, indent=2)
        output.write("\n")
    return int(report["status_v14"] != "PASS")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
