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
