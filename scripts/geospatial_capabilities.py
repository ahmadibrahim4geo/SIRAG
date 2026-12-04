# -*- coding: utf-8 -*-
"""
Geospatial Runtime & Engine Capability Probe (SIRAG V4.1 Phase 21 / GRI-04).
Builds on inspect_engines.probe() to cleanly separate ArcMap 10.x (Python 2.7 / arcpy.mapping),
ArcGIS Pro (Python 3 / arcpy.mp), QGIS Desktop / PyQGIS, Python Open-Source Geo stack,
R-spatial, GRASS, SAGA, WhiteboxTools, GDAL CLI, and PostGIS.
"""
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
from pathlib import Path

from inspect_engines import probe as base_probe, probe_esri_runtime

DEFAULT_ARCMAP_PY = Path(r"C:\Python27\ArcGIS10.8\python.exe")
DEFAULT_PRO_PY = Path(r"C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe")

def find_qgis_python():
    env_q = os.environ.get("SIRAG_QGIS_PYTHON")
    if env_q and Path(env_q).is_file():
        return Path(env_q)
    for base in (Path(r"C:\Program Files"), Path(r"C:\OSGeo4W\bin")):
        if base.is_dir():
            for cand in sorted(base.glob("QGIS*/bin/python-qgis*.bat"), reverse=True):
                return cand
            for cand in sorted(base.glob("QGIS*/apps/Python*/python.exe"), reverse=True):
                return cand
    return shutil.which("qgis_process")

def probe_qgis_runtime(timeout=20):
    qpath = find_qgis_python()
    if not qpath:
        return {"engine": "qgis", "status": "UNAVAILABLE", "version": None}
    qpath = Path(qpath)
    if qpath.name.lower().startswith("python-qgis"):
        try:
            run = subprocess.run(
                [str(qpath), "-c", "from qgis.core import Qgis; print(Qgis.QGIS_VERSION)"],
                capture_output=True, text=True, timeout=timeout, check=False
            )
            if run.returncode == 0 and run.stdout.strip():
                return {"engine": "qgis", "status": "INITIALIZED", "version": run.stdout.strip().splitlines()[-1], "executable": str(qpath)}
            return {"engine": "qgis", "status": "PROCESS_FAILED", "executable": str(qpath), "exit_code": run.returncode}
        except subprocess.TimeoutExpired:
            return {"engine": "qgis", "status": "TIMED_OUT", "executable": str(qpath)}
    return {"engine": "qgis", "status": "DISCOVERED_CLI", "executable": str(qpath)}

def probe_all_geospatial_engines(*, check_esri=True, arcmap_python=None, pro_python=None, timeout=18):
    base = base_probe()
    mod_map = {m["module"]: m for m in base.get("modules", [])}

    arcmap_exec = Path(arcmap_python) if arcmap_python else (DEFAULT_ARCMAP_PY if DEFAULT_ARCMAP_PY.is_file() else None)
    pro_exec = Path(pro_python) if pro_python else (DEFAULT_PRO_PY if DEFAULT_PRO_PY.is_file() else None)

    if check_esri and arcmap_exec and arcmap_exec.is_file():
        arcmap_res = probe_esri_runtime("arcmap", str(arcmap_exec), timeout=timeout)
        arcmap_res["executable"] = str(arcmap_exec)
    else:
        arcmap_res = {"engine": "arcmap", "status": "NOT_CHECKED" if not check_esri else "INTERPRETER_UNAVAILABLE"}

    if check_esri and pro_exec and pro_exec.is_file():
        pro_res = probe_esri_runtime("arcgis-pro", str(pro_exec), timeout=min(timeout, 12))
        pro_res["executable"] = str(pro_exec)
    else:
        pro_res = {"engine": "arcgis-pro", "status": "NOT_CHECKED" if not check_esri else "INTERPRETER_UNAVAILABLE"}

    qgis_res = probe_qgis_runtime(timeout=min(timeout, 20))

    engines = {
        "python_geo": {
            "status": "INITIALIZED" if (mod_map.get("geopandas", {}).get("discoverable") and mod_map.get("pyproj", {}).get("discoverable")) else "UNAVAILABLE",
            "geopandas": mod_map.get("geopandas", {}).get("distribution_version"),
            "rasterio": mod_map.get("rasterio", {}).get("distribution_version"),
            "pyproj": mod_map.get("pyproj", {}).get("distribution_version"),
            "scipy": mod_map.get("scipy", {}).get("distribution_version"),
            "matplotlib_available": importlib.util.find_spec("matplotlib") is not None,
        },
        "arcmap_10x": arcmap_res,
        "arcgis_pro": pro_res,
        "qgis": qgis_res,
        "gdal_cli": {"status": "INITIALIZED" if base["commands"].get("gdalinfo") else "UNAVAILABLE"},
        "r_spatial": {"status": "INITIALIZED" if base["commands"].get("Rscript") else "UNAVAILABLE"},
        "grass": {"status": "INITIALIZED" if base["commands"].get("grass") else "UNAVAILABLE"},
        "whitebox_tools": {"status": "INITIALIZED" if base["commands"].get("whitebox_tools") else "UNAVAILABLE"},
        "postgis": {"status": "DISCOVERABLE" if importlib.util.find_spec("psycopg") else "UNAVAILABLE"},
    }

    ready_engines = [k for k, v in engines.items() if v.get("status") == "INITIALIZED"]
    return {
        "status": "CAPABILITY_PROBE_COMPLETE",
        "ready_engines": ready_engines,
        "engines": engines,
        "strict_separation_note": "ArcMap 10.x (Python 2.7 + arcpy.mapping + MXD/MDB) is strictly isolated from ArcGIS Pro (Python 3 + arcpy.mp + APRX) and QGIS/Python Geo."
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--no-esri", action="store_true", help="Skip live Esri COM/ArcPy checks")
    p.add_argument("--timeout", type=int, default=15)
    a = p.parse_args()
    print(json.dumps(probe_all_geospatial_engines(check_esri=not a.no_esri, timeout=a.timeout), ensure_ascii=False, indent=2))
