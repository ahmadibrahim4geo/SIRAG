"""Inspect local modules and optionally check explicitly selected Esri runtimes."""
import argparse
import importlib.util, importlib.metadata, shutil, json, sys
from importlib.metadata import PackageNotFoundError
from pathlib import Path
import subprocess


# The subprocess source also runs under ArcGIS Desktop's Python 2.7.
_ESRI_CHILD = r"""
import json
import sys

expected_major = int(sys.argv[1])
namespace = sys.argv[2]
result = {"python": ".".join(map(str, sys.version_info[:3]))}
if sys.version_info[0] != expected_major or (
    expected_major == 2 and sys.version_info[1] != 7
):
    result["status"] = "INCOMPATIBLE_RUNTIME"
else:
    try:
        import arcpy

        result["application_version"] = arcpy.GetInstallInfo().get("Version")
        result["product_license"] = arcpy.ProductInfo()
        result["mapping_namespace"] = namespace if hasattr(arcpy, namespace) else None
        if not result["mapping_namespace"] or not result["application_version"]:
            result["status"] = "INCOMPATIBLE_RUNTIME"
        elif result["product_license"] not in ("ArcView", "ArcEditor", "ArcInfo"):
            result["status"] = "DESKTOP_LICENSE_NOT_CONFIRMED"
        else:
            result["status"] = "INITIALIZED"
    except Exception as exc:
        result["status"] = "INITIALIZATION_FAILED"
        result["error_type"] = type(exc).__name__
print(json.dumps(result, ensure_ascii=True))
"""


def probe_esri_runtime(engine, interpreter, *, timeout=30):
    major, namespace = {"arcmap": (2, "mapping"), "arcgis-pro": (3, "mp")}[engine]
    if not 0 < timeout <= 60:
        raise ValueError("Probe timeout must be in (0, 60] seconds")
    evidence = {"engine": engine, "algorithm_status": "NOT_RUN", "map_export_status": "NOT_RUN"}
    try:
        executable = Path(interpreter).resolve(strict=True)
        if not executable.is_file() or not executable.name.lower().startswith("python"):
            raise ValueError("Expected a local Python executable")
        run = subprocess.run(
            [str(executable), "-B", "-c", _ESRI_CHILD, str(major), namespace],
            capture_output=True, timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired:
        return {**evidence, "status": "TIMED_OUT"}
    except (ValueError, OSError) as exc:
        return {**evidence, "status": "INTERPRETER_UNAVAILABLE", "error_type": type(exc).__name__}
    if run.returncode:
        return {**evidence, "status": "PROCESS_FAILED", "exit_code": run.returncode}
    try:
        result = json.loads(run.stdout.splitlines()[-1])
    except (ValueError, IndexError):
        return {**evidence, "status": "PROBE_OUTPUT_INVALID"}
    if not isinstance(result, dict) or "status" not in result:
        return {**evidence, "status": "PROBE_OUTPUT_INVALID"}
    return {**result, **evidence}


def probe(*, modules=None, commands=None):
    if modules is None:
        modules = ("arcpy", "qgis", "osgeo", "rasterio", "pyogrio", "geopandas", "pyproj", "numpy", "scipy", "networkx", "xarray", "docx")
    if commands is None:
        commands = ("qgis", "gdalinfo", "Rscript", "grass", "whitebox_tools", "node")
    result=[]
    for name in modules:
        try: found=importlib.util.find_spec(name) is not None
        except (ImportError,ValueError): found=False
        try: version=importlib.metadata.version(name)
        except PackageNotFoundError: version=None
        result.append({"module":name,"discoverable":found,"distribution_version":version,"license_status":"UNVERIFIED","algorithm_status":"NOT_RUN"})
    return {"python":sys.version,"modules":result,"commands":{x:bool(shutil.which(x)) for x in commands},"limitations":"Discovery only; native initialization, tool availability and licensing require independent checks."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arcmap-python", help="Explicit path to ArcGIS Desktop Python 2.7")
    parser.add_argument("--pro-python", help="Explicit path to ArcGIS Pro Python 3")
    parser.add_argument("--timeout", type=int, default=30)
    args = parser.parse_args()
    result = probe()
    requested = [(name, path) for name, path in (
        ("arcmap", args.arcmap_python), ("arcgis-pro", args.pro_python)
    ) if path]
    if requested:
        result["esri_runtime_checks"] = [
            probe_esri_runtime(name, path, timeout=args.timeout) for name, path in requested
        ]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
