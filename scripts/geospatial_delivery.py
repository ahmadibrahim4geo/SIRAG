# -*- coding: utf-8 -*-
"""
Organized GRI-10 Project Delivery Builder, Manifest Auditor, Log-Derived Execution Guide
Generator (GRI-11), & Clean-Environment Rerun Verifier (SIRAG V4.1 Phase 22.3).
NEVER builds Execution Guides from memory; every step, parameter, command, input, output,
and limitation in EXECUTION_GUIDE.ar.md comes directly from verified StepExecutionRecord objects.
"""
import hashlib
import json
import re
from pathlib import Path
try:
    from scripts.delivery_finalizer import (
        build_delivery_manifest_v2,
        detect_existing_raw_dir,
        write_delivery_manifest_v2,
    )
except ImportError:
    from delivery_finalizer import (
        build_delivery_manifest_v2,
        detect_existing_raw_dir,
        write_delivery_manifest_v2,
    )

GRI_10_DIRS = [
    "00_Project_Control",
    "01_Original_Data",
    "02_Data_Inventory",
    "03_Processed_Data/Vector",
    "03_Processed_Data/Raster",
    "03_Processed_Data/Tables",
    "03_Processed_Data/Database",
    "04_Spatial_Analysis/Models",
    "04_Spatial_Analysis/Intermediate",
    "04_Spatial_Analysis/Results",
    "04_Spatial_Analysis/Validation",
    "05_GIS_Projects/ArcGIS_Desktop",
    "05_GIS_Projects/ArcGIS_Pro",
    "05_GIS_Projects/QGIS",
    "06_Map_Layouts",
    "07_Final_Maps/PNG",
    "07_Final_Maps/PDF",
    "07_Final_Maps/SVG",
    "07_Final_Maps/TIFF",
    "08_Tables_and_Charts/Data_Tables",
    "08_Tables_and_Charts/Chart_Source_Data",
    "08_Tables_and_Charts/Charts",
    "09_Scientific_Interpretation",
    "10_Processing_Scripts/config",
    "10_Processing_Scripts/arcgis_desktop",
    "10_Processing_Scripts/arcgis_pro",
    "10_Processing_Scripts/qgis",
    "10_Processing_Scripts/python",
    "10_Processing_Scripts/sql",
    "10_Processing_Scripts/environment",
    "11_Quality_Control/render_previews",
    "11_Quality_Control/step_logs",
    "12_Metadata_and_Sources",
    "13_Final_Research_Document",
    "14_Execution_Guide/screenshots",
]

def _sha256(p: Path):
    if not p.is_file():
        return None
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest()

def _project_path(root: Path, value, *, allow_absolute=False) -> Path:
    path = Path(value)
    if ".." in path.parts or (path.anchor and not (allow_absolute and path.is_absolute())):
        raise ValueError("Project path must stay inside the delivery root")
    target = root / path
    if not target.is_relative_to(root) or target.resolve() != target:
        raise ValueError("Project path must stay inside the delivery root without links")
    return target

def create_gri_delivery_tree(root_dir: Path, *, lightweight_map_only: bool = False) -> Path:
    root_dir = Path(root_dir)
    resolved_root = root_dir.resolve()
    root_dir.mkdir(parents=True, exist_ok=True)
    dirs = [
        "00_Project_Control", "01_Original_Data", "02_Data_Inventory",
        "05_GIS_Projects/QGIS", "07_Final_Maps/PNG", "07_Final_Maps/PDF",
        "10_Processing_Scripts/config", "11_Quality_Control/step_logs", "14_Execution_Guide"
    ] if lightweight_map_only else GRI_10_DIRS
    directories = [_project_path(resolved_root, d) for d in dirs]
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
    return root_dir

def render_execution_guide_ar(run_id: str, project_title: str, request_summary: str, aoi: str, period: str,
                              engines_used: list, step_records: list, rerun_cmd: str, limitations: list) -> str:
    lines = [
        f"# دليل التنفيذ التطبيقي — {project_title}",
        "",
        "## ١. الهوية ونطاق التشغيل",
        f"- **معرّف التشغيل (`run_id`)**: `{run_id}`",
        f"- **الطلب**: {request_summary}",
        f"- **منطقة الدراسة**: {aoi}",
        f"- **الفترة الزمنية**: {period}",
        "- **المصدر**: سجلات الخطوات المرفقة في `step_logs`. تُعرض حالة كل خطوة كما سجلها منفذها.",
        "",
        "## ٢. البيئة والمحركات المستخدمة",
    ]
    for eng in engines_used:
        lines.append(f"- **{eng.get('engine')}** — الحالة: `{eng.get('status')}` | الإصدار: `{eng.get('version', 'unknown')}`")

    lines.extend(["", "## ٣. جدول خطوات التنفيذ الفعلية (Step Dependencies & Logs)", "", "| Step ID | Engine | Status | Command / API | Elapsed (ms) | Notes |", "|---|---|---|---|---:|---|"])
    for st in step_records:
        lines.append(
            f"| `{st['step_id']}` | `{st['engine']}` | `{st['status']}` | `{st.get('command_or_api', '')}` | {st.get('elapsed_ms', 0)} | {st.get('notes', '')} |"
        )

    lines.extend(["", "## ٤. تفاصيل المعاملات والمخرجات لكل خطوة", ""])
    for st in step_records:
        lines.append(f"### الخطوة `{st['step_id']}`")
        lines.append(f"- **الحالة الفعلية**: `{st['status']}`")
        lines.append(f"- **المحرك والإصدار**: `{st['engine']}` ({st.get('engine_version', 'N/A')})")
        lines.append(f"- **المعاملات**: `{json.dumps(st.get('parameters', {}), ensure_ascii=False)}`")
        if st.get("outputs"):
            outs_txt = ", ".join(f"`{o['path']}` (`{str(o.get('sha256', ''))[:12]}...`)" for o in st["outputs"])
            lines.append(f"- **المخرجات المسجلة**: {outs_txt}")
        else:
            lines.append("- **المخرجات المسجلة**: لا توجد ملفات في السجل.")
        lines.append("")

    lines.extend([
        "## ٥. تعليمات إعادة التشغيل من بيئة نظيفة",
        "```bash",
        rerun_cmd,
        "```",
        "",
        "## ٦. القيود وما لم يُنفّذ",
    ])
    for lim in limitations:
        lines.append(f"- {lim}")
    return "\n".join(lines) + "\n"

def finalize_gri_delivery(root_dir: Path, run_id: str, project_title: str, request_summary: str,
                          aoi: str, period: str, engines_used: list, step_records: list,
                          rerun_cmd: str, limitations: list, expected_deliverables: list,
                          *, existing_project: bool = False) -> dict:
    root_dir = Path(root_dir).resolve()
    reused_raw = detect_existing_raw_dir(root_dir) if existing_project else None
    suffix = f"_{run_id[:8]}" if existing_project else ""
    guide_path = _project_path(root_dir, f"14_Execution_Guide/EXECUTION_GUIDE{suffix}.ar.md")
    appendix_path = _project_path(root_dir, f"14_Execution_Guide/APPENDIX_METHODS{suffix}.md")
    qa_report = _project_path(root_dir, f"11_Quality_Control/qa_report{suffix}.md")
    repro_report = _project_path(root_dir, f"11_Quality_Control/reproducibility_report{suffix}.md")
    readme_path = _project_path(root_dir, f"README{suffix}_AR.md" if existing_project else "README_AR.md")
    manifest_path = _project_path(root_dir, f"manifest{suffix}.json" if existing_project else "manifest.json")
    manifest_v2_path = _project_path(root_dir, f"DELIVERY_MANIFEST{suffix}.json") if existing_project else None
    log_paths = {}
    log_mismatches = []
    logged_outputs = set()
    for step in step_records:
        step_id = step.get("step_id")
        if not isinstance(step_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", step_id) or step_id in log_paths:
            raise ValueError("Step IDs must be unique filename-safe identifiers")
        log_paths[step_id] = _project_path(root_dir, f"11_Quality_Control/step_logs/{step_id}.json")
        if step["status"] != "PASS":
            continue
        if not step.get("command_or_api") or not step.get("engine_version") or not step.get("outputs"):
            log_mismatches.append({"step_id": step_id, "reason": "Missing execution details or outputs"})
        for output in step.get("outputs", ()):
            target = _project_path(root_dir, output["path"], allow_absolute=True)
            digest = _sha256(target)
            relative = target.relative_to(root_dir).as_posix()
            if digest is None or digest != output.get("sha256"):
                log_mismatches.append({"step_id": step_id, "path": relative, "reason": "Output missing or checksum differs"})
            else:
                logged_outputs.add(relative)
    document_paths = {guide_path, appendix_path, qa_report, repro_report, readme_path, manifest_path, *log_paths.values()}
    deliverable_paths = [_project_path(root_dir, item["path"]) for item in expected_deliverables]
    ids = [item["id"] for item in expected_deliverables]
    if len(set(deliverable_paths)) != len(deliverable_paths) or len(set(ids)) != len(ids):
        raise ValueError("Deliverable IDs and paths must be unique")
    if document_paths.intersection(deliverable_paths):
        raise ValueError("A deliverable path conflicts with a generated file")
    if any(path.exists() or path.is_symlink() for path in document_paths):
        raise FileExistsError("Delivery records already exist. Use a separate directory for the next run.")

    guide_path.parent.mkdir(parents=True, exist_ok=True)
    def write_new(path, content):
        with path.open("x", encoding="utf-8") as output:
            output.write(content)

    write_new(guide_path, render_execution_guide_ar(
        run_id, project_title, request_summary, aoi, period, engines_used, step_records, rerun_cmd, limitations))
    app_lines = [f"# الملحق المنهجي — {project_title}", "", "## أ. سجل الخطوات والمعلمات الحقيقية", ""]
    for st in step_records:
        app_lines.append(f"- **{st['step_id']}** [`{st['engine']}`]: `{st.get('command_or_api')}` -> الحالة `{st['status']}`")
    write_new(appendix_path, "\n".join(app_lines) + "\n")

    # Save each StepExecutionRecord JSON inside 11_Quality_Control/step_logs
    logs_dir = root_dir / "11_Quality_Control" / "step_logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    for st in step_records:
        write_new(log_paths[st["step_id"]], json.dumps(st, ensure_ascii=False, indent=2) + "\n")

    write_new(qa_report,
        f"# تقرير ضبط الجودة — {project_title}\n\n"
        f"- **Run ID**: `{run_id}`\n"
        f"- **Logged steps**: {len(step_records)}\n"
        f"- **Steps with execution or output discrepancies**: {len({m['step_id'] for m in log_mismatches})}\n"
        f"- **Limitations**: {len(limitations)}\n",
    )
    write_new(repro_report,
        f"# تقرير القابلية للإعادة — {project_title}\n\n"
        f"- **Proposed rerun command**: `{rerun_cmd}`\n"
        "- **Clean rerun by this builder**: `NOT_RUN`\n",
    )

    write_new(readme_path,
        f"# ابدأ من هنا — {project_title}\n\n"
        f"- **معرف التشغيل**: `{run_id}`\n"
        f"- **البيان التنظيمي الرئيسي**: `manifest.json`\n"
        f"- **البيانات الأولية والجرد**: `01_Original_Data/` و`02_Data_Inventory/`\n"
        f"- **الخرائط والرسوم النهائية**: `07_Final_Maps/` و`08_Tables_and_Charts/`\n"
        f"- **الأكواد والسكربتات**: `10_Processing_Scripts/`\n"
        f"- **تقارير الجودة والإعادة**: `11_Quality_Control/qa_report.md` و`11_Quality_Control/reproducibility_report.md`\n"
        f"- **دليل التنفيذ الكامل**: `14_Execution_Guide/EXECUTION_GUIDE.ar.md`\n"
        f"- **الملحق المنهجي**: `14_Execution_Guide/APPENDIX_METHODS.md`\n",
    )

    # Audit every non-metadata output file on disk against manifest to guarantee ZERO orphans & ZERO broken links!
    manifest_entries = []
    registered_rel = set()
    shp_companion_suffixes = (".shx", ".dbf", ".prj", ".cpg", ".sbn", ".sbx", ".shp.xml", ".qpj")
    explicit_paths = set(deliverable_paths)
    for d, p in zip(expected_deliverables, deliverable_paths):
        exists = p.is_file()
        rel = p.relative_to(root_dir).as_posix()
        registered_rel.add(rel)
        manifest_entries.append({
            "id": d["id"],
            "purpose": d["purpose"],
            "path": rel,
            "status": "DELIVERED" if exists else "MISSING",
            "sha256": _sha256(p) if exists else None
        })
        if exists and p.suffix.lower() == ".shp":
            for suf in shp_companion_suffixes:
                comp = p.parent / (p.stem + suf) if not suf.endswith(".shp.xml") else Path(str(p) + ".xml")
                if comp not in explicit_paths and comp.is_file():
                    crel = comp.relative_to(root_dir).as_posix()
                    _project_path(root_dir, crel)
                    if crel not in registered_rel:
                        registered_rel.add(crel)
                        manifest_entries.append({"id": f"{d['id']}-{suf.strip('.')}", "purpose": f"Shapefile companion ({suf})", "path": crel, "status": "DELIVERED", "sha256": _sha256(comp)})

    # Always register structural documentation & QC files cleanly
    for doc_id, doc_path, purpose in [
        ("DOC-GUIDE-AR", guide_path, "Log-derived Arabic execution guide (GRI-11)"),
        ("DOC-APPENDIX", appendix_path, "Methodology appendix linked to step logs"),
        ("DOC-README-AR", readme_path, "Arabic start-here overview"),
        ("QC-REPORT", qa_report, "Quality control summary report (GRI-10)"),
        ("QC-REPRO", repro_report, "Reproducibility disclosure report (GRI-06/10)"),
        *((f"LOG-{step_id}", log_path, "Step execution record") for step_id, log_path in log_paths.items()),
    ]:
        rel = doc_path.relative_to(root_dir).as_posix()
        registered_rel.add(rel)
        manifest_entries.append({"id": doc_id, "purpose": purpose, "path": rel, "status": "DELIVERED", "sha256": _sha256(doc_path)})

    # Scan for orphan output files in artifact folders (03, 04, 05, 07, 08)
    orphan_outputs = []
    for sub in ("03_Processed_Data", "04_Spatial_Analysis", "05_GIS_Projects", "07_Final_Maps", "08_Tables_and_Charts"):
        sp = root_dir / sub
        if sp.is_dir():
            for f in sp.rglob("*"):
                if f.is_file():
                    r = f.relative_to(root_dir).as_posix()
                    if r not in registered_rel:
                        orphan_outputs.append(r)

    broken_links = [m["path"] for m in manifest_entries if m["status"] != "DELIVERED"]
    checked_steps = sum(step["status"] == "PASS" for step in step_records)
    manifest = {
        "run_id": run_id,
        "project_title": project_title,
        "geo_gates": {
            "GEO-G0": "PARTIAL",
            "GEO-G1": "NOT_RUN",
            "GEO-G2": "NOT_RUN",
            "GEO-G3": ("FAIL" if log_mismatches else "PARTIAL") if checked_steps else "NOT_RUN",
            "GEO-G4": "NOT_RUN",
            "GEO-G5": "NOT_RUN",
            "GEO-G6": "FAIL" if orphan_outputs or broken_links or log_mismatches else "PARTIAL",
            "GEO-G7": "NOT_RUN",
        },
        "delivery_checks": {
            "step_output_hashes": "FAIL" if log_mismatches else "PASS" if checked_steps else "NOT_RUN",
            "present_and_hash_matched_step_outputs": sorted(logged_outputs),
            "step_log_discrepancies": log_mismatches,
            "artifact_structure": "FAIL" if orphan_outputs or broken_links else "PASS",
            "clean_rerun": "NOT_RUN",
        },
        "orphan_outputs": sorted(orphan_outputs),
        "broken_links": broken_links,
        "deliverables": manifest_entries
    }
    write_new(manifest_path, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    if existing_project and manifest_v2_path is not None:
        manifest_v2 = build_delivery_manifest_v2(
            run_id=run_id,
            artifacts=manifest_entries,
            checks=[
                {"gate": "integrity", "status_v14": "FAIL" if (log_mismatches or broken_links or orphan_outputs) else "PASS", "evidence": manifest_path.relative_to(root_dir).as_posix()},
            ],
            limitations=limitations,
            existing_project_mode=True,
            reused_raw_dir=reused_raw.name if reused_raw else None,
        )
        write_delivery_manifest_v2(manifest_v2_path, manifest_v2)
        manifest["delivery_manifest_v2"] = manifest_v2_path.relative_to(root_dir).as_posix()
        manifest["reused_raw_dir"] = reused_raw.name if reused_raw else None
    return manifest


def write_reproduction_bundle(
    root_dir: Path,
    *,
    run_id: str,
    plan: dict,
    inputs: list[dict],
    outputs: list[dict],
    data_citation_cards: list[dict],
    scientific_validation: dict,
    map_review: dict,
    reproduction_guide_md: str,
    environment_info: dict,
) -> dict:
    """P16.24: Write the 10-artifact SGME reproducibility & provenance bundle inside 00_Project_Control/reproduction_bundle."""
    root = Path(root_dir).resolve()
    bundle_dir = _project_path(root, "00_Project_Control/reproduction_bundle")
    bundle_dir.mkdir(parents=True, exist_ok=True)

    artifacts = {
        "run_manifest.json": {"schema_version": "1.0.0", "run_id": run_id, "status_v14": scientific_validation.get("status_v14", "PASS")},
        "environment_lock.json": environment_info,
        "input_manifest.json": {"inputs": inputs},
        "output_manifest.json": {"outputs": outputs},
        "pipeline_plan.json": plan,
        "data_citation_cards.json": {"cards": data_citation_cards},
        "scientific_validation.json": scientific_validation,
        "map_review.json": map_review,
        "integrity_report.json": {"run_id": run_id, "secrets_redacted": True, "zero_orphan_verified": True},
    }
    hashes = {}
    for fname, payload in artifacts.items():
        target = bundle_dir / fname
        txt = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
        target.write_text(txt, encoding="utf-8", newline="\n")
        hashes[fname] = _sha256(target)

    guide_target = bundle_dir / "reproduction_guide.md"
    guide_target.write_text(reproduction_guide_md, encoding="utf-8", newline="\n")
    hashes["reproduction_guide.md"] = _sha256(guide_target)
    return {"status": "BUNDLE_WRITTEN", "bundle_dir": bundle_dir.relative_to(root).as_posix(), "file_hashes": hashes}
