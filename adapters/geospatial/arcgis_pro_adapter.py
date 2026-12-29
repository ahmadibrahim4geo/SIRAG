# -*- coding: utf-8 -*-
"""
ArcGIS Pro Isolated Adapter (STRICTLY Python 3 + arcpy.mp + APRX).
Executes bounded runtime checks in subprocess; honestly reports TIMED_OUT / INITIALIZATION_FAILED
without crashing the host or spoofing Pro execution.
"""
import hashlib
import json
import subprocess
import time
from pathlib import Path
from inspect_engines import probe_esri_runtime

DEFAULT_PRO_PY = Path(r"C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe")

_PRO_BUFFER_CHILD = r"""
import json
import sys
import arcpy

in_fc, out_fc, dist_str = sys.argv[1], sys.argv[2], sys.argv[3]
arcpy.env.overwriteOutput = False
arcpy.analysis.Buffer(in_fc, out_fc, dist_str)
desc = arcpy.Describe(out_fc)
count = int(arcpy.management.GetCount(out_fc)[0])
sr = desc.spatialReference
print(json.dumps({
    "status": "PASS",
    "version": arcpy.GetInstallInfo().get("Version"),
    "license": arcpy.ProductInfo(),
    "has_mp": hasattr(arcpy, "mp"),
    "feature_count": count,
    "crs_name": sr.name if sr else None,
    "epsg": sr.factoryCode if sr else None,
}, ensure_ascii=True))
"""


def probe_pro_isolation(interpreter: str = None, timeout: int = 45) -> dict:
    py3 = Path(interpreter) if interpreter else DEFAULT_PRO_PY
    t0 = time.time()
    if not py3.is_file():
        return {"step_id": "PRO-PROBE", "engine": "arcgis_pro", "engine_version": "unknown", "command_or_api": "arcpy.mp probe", "inputs": [], "outputs": [], "status": "NOT_RUN", "notes": f"ArcGIS Pro interpreter missing at {py3}"}
    res = probe_esri_runtime("arcgis-pro", str(py3), timeout=timeout)
    elapsed_ms = round((time.time() - t0) * 1000.0, 2)
    status = "PASS" if res.get("status") == "INITIALIZED" else ("BLOCKED" if res.get("status") in ("TIMED_OUT", "INITIALIZATION_FAILED", "PROCESS_FAILED", "DESKTOP_LICENSE_NOT_CONFIRMED") else "NOT_RUN")
    return {
        "step_id": "PRO-PROBE",
        "engine": "arcgis_pro",
        "engine_version": res.get("application_version") or "unknown",
        "command_or_api": "inspect_engines.probe_esri_runtime('arcgis-pro')",
        "inputs": [], "outputs": [], "elapsed_ms": elapsed_ms,
        "status": status,
        "probe_detail": res,
        "notes": f"Strict Pro subprocess check status={res.get('status')}; never falls back silently without logging."
    }


def run_pro_buffer_geoprocessing(in_fc: str | Path, out_fc: str | Path, distance_meters: float, *, interpreter: str = None, timeout: int = 60) -> dict:
    """Execute isolated ArcGIS Pro Python 3 arcpy.analysis.Buffer without touching ArcMap Python 2.7."""
    py3 = Path(interpreter) if interpreter else DEFAULT_PRO_PY
    src = Path(in_fc).resolve(strict=True)
    dst = Path(out_fc).resolve()
    if dst.exists():
        raise FileExistsError(f"Refusing to overwrite existing ArcGIS Pro output: {dst}")
    if distance_meters <= 0:
        raise ValueError("Buffer distance must be positive meters")
    t0 = time.time()
    if not py3.is_file():
        return {"step_id": "PRO-BUFFER", "engine": "arcgis_pro", "status": "NOT_RUN", "notes": f"ArcGIS Pro missing at {py3}"}
    try:
        run = subprocess.run(
            [str(py3), "-B", "-c", _PRO_BUFFER_CHILD, str(src), str(dst), f"{distance_meters} Meters"],
            capture_output=True, text=True, encoding="utf-8", timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired:
        return {"step_id": "PRO-BUFFER", "engine": "arcgis_pro", "status": "BLOCKED", "elapsed_ms": round((time.time() - t0) * 1000.0, 2), "notes": f"TIMED_OUT after {timeout}s"}
    elapsed_ms = round((time.time() - t0) * 1000.0, 2)
    if run.returncode != 0 or not dst.exists():
        return {"step_id": "PRO-BUFFER", "engine": "arcgis_pro", "status": "BLOCKED", "elapsed_ms": elapsed_ms, "exit_code": run.returncode, "stderr": (run.stderr or "")[-400:]}
    payload = json.loads(run.stdout.strip().splitlines()[-1])
    out_sha = hashlib.sha256(dst.read_bytes()).hexdigest()
    return {
        "step_id": "PRO-BUFFER",
        "engine": "arcgis_pro",
        "engine_version": payload.get("version"),
        "product_license": payload.get("license"),
        "has_arcpy_mp": payload.get("has_mp"),
        "feature_count": payload.get("feature_count"),
        "epsg": payload.get("epsg"),
        "output_path": str(dst),
        "output_sha256": out_sha,
        "elapsed_ms": elapsed_ms,
        "status": "PASS",
    }


_PRO_DESCRIBE_CHILD = r"""
import json, sys, arcpy
ds = sys.argv[1]
desc = arcpy.Describe(ds)
sr = getattr(desc, "spatialReference", None)
ext = getattr(desc, "extent", None)
fields = {f.name: f.type for f in arcpy.ListFields(ds)} if hasattr(arcpy, "ListFields") else {}
cnt = int(arcpy.management.GetCount(ds)[0]) if getattr(desc, "dataType", "") in ("FeatureClass", "ShapeFile", "Table") else None
print(json.dumps({
    "status": "PASS",
    "version": arcpy.GetInstallInfo().get("Version"),
    "data_type": getattr(desc, "dataType", None),
    "shape_type": getattr(desc, "shapeType", None),
    "feature_count": cnt,
    "crs_name": sr.name if sr else None,
    "epsg": sr.factoryCode if sr else None,
    "bbox": [ext.XMin, ext.YMin, ext.XMax, ext.YMax] if ext else None,
    "fields": fields,
}, ensure_ascii=True))
"""

_PRO_CLIP_CHILD = r"""
import json, sys, arcpy
in_fc, clip_fc, out_fc = sys.argv[1], sys.argv[2], sys.argv[3]
arcpy.env.overwriteOutput = False
arcpy.analysis.Clip(in_fc, clip_fc, out_fc)
desc = arcpy.Describe(out_fc)
sr = desc.spatialReference
print(json.dumps({
    "status": "PASS",
    "version": arcpy.GetInstallInfo().get("Version"),
    "feature_count": int(arcpy.management.GetCount(out_fc)[0]),
    "epsg": sr.factoryCode if sr else None,
}, ensure_ascii=True))
"""

_PRO_INTERSECT_CHILD = r"""
import json, sys, arcpy
in_fcs, out_fc = json.loads(sys.argv[1]), sys.argv[2]
arcpy.env.overwriteOutput = False
arcpy.analysis.Intersect(in_fcs, out_fc)
desc = arcpy.Describe(out_fc)
sr = desc.spatialReference
print(json.dumps({
    "status": "PASS",
    "version": arcpy.GetInstallInfo().get("Version"),
    "feature_count": int(arcpy.management.GetCount(out_fc)[0]),
    "epsg": sr.factoryCode if sr else None,
}, ensure_ascii=True))
"""

_PRO_ZONAL_CHILD = r"""
import json, sys, arcpy
zone_fc, zone_field, value_raster, out_table = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
arcpy.env.overwriteOutput = False
arcpy.CheckOutExtension("Spatial")
arcpy.sa.ZonalStatisticsAsTable(zone_fc, zone_field, value_raster, out_table, "DATA", "ALL")
print(json.dumps({
    "status": "PASS",
    "version": arcpy.GetInstallInfo().get("Version"),
    "row_count": int(arcpy.management.GetCount(out_table)[0]),
}, ensure_ascii=True))
"""

_PRO_EXPORT_LAYOUT_CHILD = r"""
import json, sys, arcpy
aprx_path, layout_name, out_file, dpi = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
aprx = arcpy.mp.ArcGISProject(aprx_path)
layouts = aprx.listLayouts(layout_name) if layout_name else aprx.listLayouts()
if not layouts:
    raise RuntimeError(f"Layout not found: {layout_name}")
lyt = layouts[0]
if out_file.lower().endswith(".pdf"):
    lyt.exportToPDF(out_file, resolution=dpi)
else:
    lyt.exportToPNG(out_file, resolution=dpi)
print(json.dumps({
    "status": "PASS",
    "version": arcpy.GetInstallInfo().get("Version"),
    "layout_name": lyt.name,
    "dpi": dpi,
}, ensure_ascii=True))
"""


def _run_pro_child(step_id: str, script: str, args: list[str], *, interpreter: str | None = None, timeout: int = 60, out_file: Path | None = None) -> dict:
    py3 = Path(interpreter) if interpreter else DEFAULT_PRO_PY
    t0 = time.time()
    if not py3.is_file():
        return {"step_id": step_id, "engine": "arcgis_pro", "status": "NOT_RUN", "notes": f"ArcGIS Pro missing at {py3}"}
    try:
        run = subprocess.run(
            [str(py3), "-B", "-c", script, *args],
            capture_output=True, text=True, encoding="utf-8", timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired:
        return {"step_id": step_id, "engine": "arcgis_pro", "status": "BLOCKED", "elapsed_ms": round((time.time() - t0) * 1000.0, 2), "notes": f"TIMED_OUT after {timeout}s"}
    elapsed_ms = round((time.time() - t0) * 1000.0, 2)
    if run.returncode != 0 or (out_file is not None and not out_file.exists()):
        return {"step_id": step_id, "engine": "arcgis_pro", "status": "BLOCKED", "elapsed_ms": elapsed_ms, "exit_code": run.returncode, "stderr": (run.stderr or "")[-400:]}
    payload = json.loads(run.stdout.strip().splitlines()[-1])
    res = {"step_id": step_id, "engine": "arcgis_pro", "engine_version": payload.get("version"), "elapsed_ms": elapsed_ms, "status": "PASS", **payload}
    if out_file is not None and out_file.is_file():
        res["output_path"] = str(out_file)
        res["output_sha256"] = hashlib.sha256(out_file.read_bytes()).hexdigest()
    return res


def run_pro_describe_dataset(dataset_path: str | Path, *, interpreter: str | None = None, timeout: int = 45) -> dict:
    """Isolated ArcGIS Pro Python 3 arcpy.Describe."""
    src = Path(dataset_path).resolve(strict=True)
    return _run_pro_child("PRO-DESCRIBE", _PRO_DESCRIBE_CHILD, [str(src)], interpreter=interpreter, timeout=timeout)


def run_pro_clip_geoprocessing(in_fc: str | Path, clip_fc: str | Path, out_fc: str | Path, *, interpreter: str | None = None, timeout: int = 60) -> dict:
    """Isolated ArcGIS Pro Python 3 arcpy.analysis.Clip (never overwrites existing output)."""
    src = Path(in_fc).resolve(strict=True)
    clip = Path(clip_fc).resolve(strict=True)
    dst = Path(out_fc).resolve()
    if dst.exists():
        raise FileExistsError(f"Refusing to overwrite existing ArcGIS Pro output: {dst}")
    return _run_pro_child("PRO-CLIP", _PRO_CLIP_CHILD, [str(src), str(clip), str(dst)], interpreter=interpreter, timeout=timeout, out_file=dst)


def run_pro_intersect_geoprocessing(in_fcs: list[str | Path], out_fc: str | Path, *, interpreter: str | None = None, timeout: int = 60) -> dict:
    """Isolated ArcGIS Pro Python 3 arcpy.analysis.Intersect."""
    if len(in_fcs) < 2:
        raise ValueError("Intersect requires at least 2 input feature classes")
    resolved = [str(Path(p).resolve(strict=True)) for p in in_fcs]
    dst = Path(out_fc).resolve()
    if dst.exists():
        raise FileExistsError(f"Refusing to overwrite existing ArcGIS Pro output: {dst}")
    return _run_pro_child("PRO-INTERSECT", _PRO_INTERSECT_CHILD, [json.dumps(resolved), str(dst)], interpreter=interpreter, timeout=timeout, out_file=dst)


def run_pro_zonal_statistics(zone_fc: str | Path, zone_field: str, value_raster: str | Path, out_table: str | Path, *, interpreter: str | None = None, timeout: int = 90) -> dict:
    """Isolated ArcGIS Pro Python 3 arcpy.sa.ZonalStatisticsAsTable."""
    zfc = Path(zone_fc).resolve(strict=True)
    rast = Path(value_raster).resolve(strict=True)
    dst = Path(out_table).resolve()
    if dst.exists():
        raise FileExistsError(f"Refusing to overwrite existing ArcGIS Pro output: {dst}")
    return _run_pro_child("PRO-ZONAL", _PRO_ZONAL_CHILD, [str(zfc), str(zone_field), str(rast), str(dst)], interpreter=interpreter, timeout=timeout, out_file=dst)


def run_pro_export_layout(aprx_path: str | Path, out_file: str | Path, *, layout_name: str = "", dpi: int = 300, interpreter: str | None = None, timeout: int = 90) -> dict:
    """Isolated ArcGIS Pro Python 3 arcpy.mp layout export (PNG/PDF)."""
    aprx = Path(aprx_path).resolve(strict=True)
    dst = Path(out_file).resolve()
    if dst.exists():
        raise FileExistsError(f"Refusing to overwrite existing layout export: {dst}")
    if dpi < 72 or dpi > 1200:
        raise ValueError("Export DPI must be between 72 and 1200")
    return _run_pro_child("PRO-EXPORT-LAYOUT", _PRO_EXPORT_LAYOUT_CHILD, [str(aprx), str(layout_name), str(dst), str(int(dpi))], interpreter=interpreter, timeout=timeout, out_file=dst)


def select_arcgis_pro_execution_tier(
    *,
    live_mcp_connected: bool = False,
    schema_pin_verified: bool = False,
    live_mcp_provider: str = "external_arcgis_pro_live_mcp",
    pro_headless_available: bool = False,
    alternate_engines_available: list[str] | None = None,
    fallback_consent: bool = False,
) -> dict:
    """
    Explicit P17.03 ArcGIS Pro Routing Ladder (honors P06-R02 / V10-T062 — zero silent substitution):
      1. Live Pro MCP (only when connected AND schema pin verified)
      2. Headless Subprocess (arcgis_pro_adapter.py when ArcGIS Pro Python 3 is installed & licensed)
      3. ADVISE_ONLY (never silently substitutes ArcMap 10.x or QGIS unless fallback_consent=True)
    """
    if live_mcp_connected and schema_pin_verified:
        return {
            "status": "ROUTED_LIVE_PRO_MCP",
            "selected_tier": "LIVE_PRO_MCP",
            "provider_id": live_mcp_provider,
            "execution_mode": "EXECUTE_LOCAL",
            "silent_substitution": False,
        }
    if pro_headless_available:
        return {
            "status": "ROUTED_HEADLESS_SUBPROCESS",
            "selected_tier": "HEADLESS_SUBPROCESS",
            "provider_id": "sirag_desktop_isolated",
            "execution_mode": "EXECUTE_LOCAL",
            "silent_substitution": False,
            "note": "Live Pro MCP unavailable or unpinned; routed cleanly to isolated ArcGIS Pro Python 3 subprocess.",
        }
    alts = [str(e).lower() for e in (alternate_engines_available or [])]
    if fallback_consent is True and alts:
        return {
            "status": "ROUTED_EXPLICIT_FALLBACK",
            "selected_tier": "EXPLICIT_FALLBACK",
            "selected_engine": alts[0],
            "execution_mode": "EXECUTE_LOCAL",
            "silent_substitution": False,
        }
    return {
        "status": "BLOCKED_ARCGIS_PRO_UNAVAILABLE",
        "selected_tier": "ADVISE_ONLY",
        "execution_mode": "ADVISE_ONLY",
        "silent_substitution": False,
        "available_alternatives": alts,
        "reason": "Neither Live Pro MCP (connected+pinned) nor headless ArcGIS Pro is available; silent fallback to ArcMap/QGIS is forbidden without fallback_consent=True (P06-R02 / V10-T062).",
    }
