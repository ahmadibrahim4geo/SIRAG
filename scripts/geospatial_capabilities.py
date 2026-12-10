# -*- coding: utf-8 -*-
"""
Discover local GIS libraries. Initialize a desktop backend only when explicitly requested.
"""
import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

from inspect_engines import probe as base_probe, probe_esri_runtime

DEFAULT_ARCMAP_PY = Path(r"C:\Python27\ArcGIS10.8\python.exe")
DEFAULT_PRO_PY = Path(r"C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe")
DESKTOP_ENGINES = ("arcmap", "arcgis-pro", "qgis")
GEO_LIBRARIES = (
    "numpy", "scipy", "pandas", "geopandas", "shapely", "pyogrio", "pyproj",
    "osgeo", "rasterio", "xarray", "networkx", "matplotlib", "PIL", "psycopg",
)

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

def probe_all_geospatial_engines(*, check_esri=False, arcmap_python=None, pro_python=None,
                                 timeout=45, desktop_engines=()):
    requested = set(desktop_engines)
    if not requested.issubset(DESKTOP_ENGINES):
        raise ValueError("Unknown desktop engine")
    if check_esri:
        requested.update(("arcmap", "arcgis-pro"))
    if arcmap_python:
        requested.add("arcmap")
    if pro_python:
        requested.add("arcgis-pro")

    base = base_probe(modules=GEO_LIBRARIES, commands=("gdalinfo", "Rscript", "grass", "whitebox_tools"))
    mod_map = {m["module"]: m for m in base["modules"]}
    local_modules_found = any(row["discoverable"] for name, row in mod_map.items() if name != "psycopg")
    desktop = {}
    for name, executable, wait in (
        ("arcmap", arcmap_python or DEFAULT_ARCMAP_PY, min(timeout, 60)),
        ("arcgis-pro", pro_python or DEFAULT_PRO_PY, min(timeout, 60)),
    ):
        desktop[name] = (probe_esri_runtime(name, str(executable), timeout=wait) if name in requested
                         else {"engine": name, "status": "NOT_REQUESTED"})
        if name in requested and desktop[name]["status"] != "INTERPRETER_UNAVAILABLE":
            desktop[name]["executable"] = str(executable)

    engines = {
        "python_geo": {
            "status": "DISCOVERABLE" if local_modules_found else "UNAVAILABLE",
            "geopandas": mod_map.get("geopandas", {}).get("distribution_version"),
            "rasterio": mod_map.get("rasterio", {}).get("distribution_version"),
            "pyproj": mod_map.get("pyproj", {}).get("distribution_version"),
            "scipy": mod_map.get("scipy", {}).get("distribution_version"),
            "matplotlib_available": mod_map["matplotlib"]["discoverable"],
        },
        "arcmap_10x": desktop["arcmap"],
        "arcgis_pro": desktop["arcgis-pro"],
        "qgis": probe_qgis_runtime(timeout=min(timeout, 20)) if "qgis" in requested else {"engine": "qgis", "status": "NOT_REQUESTED"},
        "gdal_cli": {"status": "DISCOVERABLE" if base["commands"]["gdalinfo"] else "UNAVAILABLE"},
        "r_spatial": {"status": "DISCOVERABLE" if base["commands"]["Rscript"] else "UNAVAILABLE"},
        "grass": {"status": "DISCOVERABLE" if base["commands"]["grass"] else "UNAVAILABLE"},
        "whitebox_tools": {"status": "DISCOVERABLE" if base["commands"]["whitebox_tools"] else "UNAVAILABLE"},
        "postgis": {"status": "DISCOVERABLE" if mod_map["psycopg"]["discoverable"] else "UNAVAILABLE"},
    }

    ready_engines = [k for k, v in engines.items() if v.get("status") == "INITIALIZED"]
    return {
        "status": "CAPABILITY_PROBE_COMPLETE",
        "execution_strategy": "REQUESTED_DESKTOP_CHECK" if requested else "LIBRARY_FIRST",
        "requested_desktop_engines": sorted(requested),
        "libraries": base["modules"],
        "ready_engines": ready_engines,
        "engines": engines,
        "strict_separation_note": "ArcMap 10.x (Python 2.7 + arcpy.mapping + MXD/MDB) is strictly isolated from ArcGIS Pro (Python 3 + arcpy.mp + APRX) and QGIS/Python Geo."
    }

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--desktop", action="append", choices=DESKTOP_ENGINES, default=[],
                   help="Initialize only this requested desktop backend; repeat for specific backends")
    p.add_argument("--no-esri", action="store_true", help="Suppress Esri checks when selecting desktop backends")
    p.add_argument("--timeout", type=int, default=45)
    a = p.parse_args()
    requested = [engine for engine in a.desktop if not a.no_esri or engine == "qgis"]
    print(json.dumps(probe_all_geospatial_engines(desktop_engines=requested, timeout=a.timeout), ensure_ascii=False, indent=2))
