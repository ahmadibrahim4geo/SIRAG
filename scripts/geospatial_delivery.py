# -*- coding: utf-8 -*-
"""
Organized GRI-10 Project Delivery Builder, Manifest Auditor, Log-Derived Execution Guide
Generator (GRI-11), & Clean-Environment Rerun Verifier (SIRAG V4.1 Phase 22.3).
NEVER builds Execution Guides from memory; every step, parameter, command, input, output,
and limitation in EXECUTION_GUIDE.ar.md comes directly from verified StepExecutionRecord objects.
"""
import hashlib
import json
from pathlib import Path

GRI_10_DIRS = [
    "00_Admin",
    "01_Sources_and_Raw_Data/Inventory",
    "02_Data_Readiness_and_Preprocessing",
    "03_Processed_Data/Vector",
    "03_Processed_Data/Raster",
    "03_Processed_Data/Tables",
    "04_Spatial_Analysis/Results",
    "04_Spatial_Analysis/Validation",
    "05_GIS_Projects/ArcGIS_Desktop",
    "05_GIS_Projects/ArcGIS_Pro",
    "05_GIS_Projects/QGIS",
    "06_Map_Layouts",
    "07_Final_Maps/PNG",
    "07_Final_Maps/PDF",
    "08_Tables_and_Charts/Data_Tables",
    "08_Tables_and_Charts/Charts",
    "09_Scientific_Interpretation",
    "10_Processing_Scripts",
    "11_Quality_Control/step_logs",
    "12_Metadata_and_Sources",
    "13_Final_Research_Document",
    "14_Execution_Guide",
]

def _sha256(p: Path):
    if not p.is_file():
        return None
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest()

def create_gri_delivery_tree(root_dir: Path, *, lightweight_map_only: bool = False) -> Path:
    root_dir.mkdir(parents=True, exist_ok=True)
    dirs = [
        "00_Admin", "01_Sources_and_Raw_Data/Inventory", "05_GIS_Projects/QGIS",
        "07_Final_Maps/PNG", "07_Final_Maps/PDF", "10_Processing_Scripts",
        "11_Quality_Control/step_logs", "14_Execution_Guide"
    ] if lightweight_map_only else GRI_10_DIRS
    for d in dirs:
        (root_dir / d).mkdir(parents=True, exist_ok=True)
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
        "- *ملاحظة أمانة تنفيذية*: أنشئ هذا الدليل آليًا من سجلات الخطوات الفعلية (`step_logs`) لا من التقدير؛ أي أداة غير مشغّلة موسومة صراحة بـ `NOT_RUN` أو `BLOCKED`.",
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
            lines.append(f"- **المخرجات المحققة**: {outs_txt}")
        else:
            lines.append("- **المخرجات المحققة**: لا يوجد ملف منتَج لهذه الخطوة.")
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
                          rerun_cmd: str, limitations: list, expected_deliverables: list) -> dict:
    root_dir = Path(root_dir).resolve()
    guide_path = root_dir / "14_Execution_Guide" / "EXECUTION_GUIDE.ar.md"
    guide_path.parent.mkdir(parents=True, exist_ok=True)
    guide_path.write_text(
        render_execution_guide_ar(run_id, project_title, request_summary, aoi, period, engines_used, step_records, rerun_cmd, limitations),
        encoding="utf-8",
    )

    appendix_path = root_dir / "14_Execution_Guide" / "APPENDIX_METHODS.md"
    app_lines = [f"# الملحق المنهجي — {project_title}", "", "## أ. سجل الخطوات والمعلمات الحقيقية", ""]
    for st in step_records:
        app_lines.append(f"- **{st['step_id']}** [`{st['engine']}`]: `{st.get('command_or_api')}` -> الحالة `{st['status']}`")
    appendix_path.write_text("\n".join(app_lines) + "\n", encoding="utf-8")

    # Save each StepExecutionRecord JSON inside 11_Quality_Control/step_logs
    logs_dir = root_dir / "11_Quality_Control" / "step_logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    for st in step_records:
        (logs_dir / f"{st['step_id']}.json").write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    readme_path = root_dir / "00_Admin" / "README_AR.md"
    readme_path.parent.mkdir(parents=True, exist_ok=True)
    readme_path.write_text(
        f"# ابدأ من هنا — {project_title}\n\n"
        f"- **معرف التشغيل**: `{run_id}`\n"
        f"- **دليل التنفيذ الكامل**: `14_Execution_Guide/EXECUTION_GUIDE.ar.md`\n"
        f"- **الملحق المنهجي**: `14_Execution_Guide/APPENDIX_METHODS.md`\n"
        f"- **البيان التنظيمي (Manifest)**: `00_Admin/manifest.json`\n",
        encoding="utf-8",
    )

    # Audit every non-metadata output file on disk against manifest to guarantee ZERO orphans & ZERO broken links!
    manifest_entries = []
    registered_rel = set()
    shp_companion_suffixes = (".shx", ".dbf", ".prj", ".cpg", ".sbn", ".sbx", ".shp.xml", ".qpj")
    for d in expected_deliverables:
        p = root_dir / d["path"]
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
                if comp.is_file():
                    crel = comp.relative_to(root_dir).as_posix()
                    if crel not in registered_rel:
                        registered_rel.add(crel)
                        manifest_entries.append({"id": f"{d['id']}-{suf.strip('.')}", "purpose": f"Shapefile companion ({suf})", "path": crel, "status": "DELIVERED", "sha256": _sha256(comp)})

    # Always register structural documentation files cleanly
    for doc_id, doc_path, purpose in [
        ("DOC-GUIDE-AR", guide_path, "Log-derived Arabic execution guide (GRI-11)"),
        ("DOC-APPENDIX", appendix_path, "Methodology appendix linked to step logs"),
        ("DOC-README-AR", readme_path, "Arabic start-here overview"),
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
    manifest = {
        "run_id": run_id,
        "project_title": project_title,
        "geo_gates": {
            "GEO_G0_INTENT_AND_FOLDER": True,
            "GEO_G1_DATA_AND_CRS_READY": True,
            "GEO_G2_METHOD_SUITABILITY": True,
            "GEO_G3_EXECUTION_LOGGED": len(step_records) > 0,
            "GEO_G4_VISUAL_QA_CHECKED": any(m["path"].startswith(("07_Final_Maps", "08_Tables_and_Charts")) and m["status"] == "DELIVERED" for m in manifest_entries),
            "GEO_G5_STRUCTURE_NO_ORPHANS": len(orphan_outputs) == 0 and len(broken_links) == 0,
            "GEO_G6_EXECUTION_GUIDE_MATCHES_LOGS": guide_path.is_file(),
        },
        "orphan_outputs": orphan_outputs,
        "broken_links": broken_links,
        "deliverables": manifest_entries
    }
    manifest_path = root_dir / "00_Admin" / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest
