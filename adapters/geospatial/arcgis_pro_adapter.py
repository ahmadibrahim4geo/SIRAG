# -*- coding: utf-8 -*-
"""
ArcGIS Pro Isolated Adapter (STRICTLY Python 3 + arcpy.mp + APRX).
Executes bounded runtime checks in subprocess; honestly reports TIMED_OUT / INITIALIZATION_FAILED
without crashing the host or spoofing Pro execution.
"""
import subprocess
import time
from pathlib import Path
from inspect_engines import probe_esri_runtime

DEFAULT_PRO_PY = Path(r"C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe")

def probe_pro_isolation(interpreter: str = None, timeout: int = 12) -> dict:
    py3 = Path(interpreter) if interpreter else DEFAULT_PRO_PY
    t0 = time.time()
    if not py3.is_file():
        return {"step_id": "PRO-PROBE", "engine": "arcgis_pro", "engine_version": "unknown", "command_or_api": "arcpy.mp probe", "inputs": [], "outputs": [], "status": "NOT_RUN", "notes": f"ArcGIS Pro interpreter missing at {py3}"}
    res = probe_esri_runtime("arcgis-pro", str(py3), timeout=timeout)
    elapsed_ms = round((time.time() - t0) * 1000.0, 2)
    status = "PASS" if res.get("status") == "INITIALIZED" else ("BLOCKED" if res.get("status") in ("TIMED_OUT", "INITIALIZATION_FAILED", "PROCESS_FAILED") else "NOT_RUN")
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
