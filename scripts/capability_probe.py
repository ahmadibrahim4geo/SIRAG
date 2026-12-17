# -*- coding: utf-8 -*-
"""Read-only lazy capability probe for SIRAG T0/T1/T2 compute tiers and optional extras.

Never installs packages automatically (`auto_install: false`), never requests elevated
privileges, and uses `importlib.util.find_spec` so heavy libraries are never loaded
into memory during probing.
"""
import argparse
import importlib.metadata
import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TIERS = ("T0", "T1", "T2")

EXTRA_MODULES = {
    "core": (),
    "documents": ("docx", "lxml", "fitz", "openpyxl", "defusedxml"),
    "language-ar": (),
    "language-en": (),
    "language-fr": (),
    "language-es": (),
    "language-de": (),
    "language-ru": (),
    "language-zh": (),
    "geolex": ("sqlite3",),
    "geo": ("numpy", "scipy", "pandas", "geopandas", "rasterio", "shapely", "pyproj", "pyogrio", "matplotlib"),
    "geoai": ("sklearn", "xgboost", "torch", "onnxruntime"),
    "eo": ("rasterio", "xarray", "zarr", "pyarrow", "netCDF4"),
    "iot": ("paho", "httpx", "requests"),
    "hydrology": ("numpy", "scipy", "rasterio"),
    "hydraulics": ("numpy", "scipy"),
    "groundwater": ("numpy", "scipy", "flopy"),
    "ocr-ar": ("onnxruntime", "waraqa"),
    "ocr-vlm": ("paddleocr", "transformers", "torch"),
    "dev-test": ("jsonschema", "pytest"),
}

HOST_BINARIES = {
    "node": ("node",),
    "qgis": ("qgis", "qgis_process"),
    "gdalinfo": ("gdalinfo",),
    "runswmm": ("runswmm", r"C:\Program Files\EPA SWMM 5.2.4 (64-bit)\runswmm.exe"),
    "hec_hms": ("hec-hms", r"C:\Program Files\HEC\HEC-HMS\4.12\HEC-HMS.exe"),
    "hec_ras": ("ras", r"C:\Program Files (x86)\HEC\HEC-RAS\5.0.3\Ras.exe"),
    "hy8": ("hy8", r"C:\Program Files\HY-8 7.80\HY8.exe"),
    "modflow6": ("mf6", "mf6.exe"),
    "phreeqc": ("phreeqc", "phreeqc.exe"),
    "soffice": ("soffice", "libreoffice"),
    "tesseract": ("tesseract",),
    "waraqa": ("waraqa",),
    "Rscript": ("Rscript",),
    "grass": ("grass",),
    "whitebox_tools": ("whitebox_tools",),
}


def _find_spec_safe(mod_name: str) -> dict:
    try:
        spec = importlib.util.find_spec(mod_name)
        found = spec is not None
    except (ImportError, ValueError, AttributeError):
        found = False
    version = None
    if found:
        pkg = {"fitz": "PyMuPDF", "docx": "python-docx", "sklearn": "scikit-learn"}.get(mod_name, mod_name)
        try:
            version = importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            version = "stdlib_or_unknown"
    return {"module": mod_name, "discoverable": found, "version": version}


def _find_binary_safe(candidates: tuple[str, ...]) -> dict:
    for cand in candidates:
        if os.path.isabs(cand):
            p = Path(cand)
            if p.is_file():
                return {"available": True, "path": str(p)}
        else:
            found = shutil.which(cand)
            if found:
                return {"available": True, "path": found}
    return {"available": False, "path": None}


def _check_fonts_and_sqlite() -> dict:
    import sqlite3

    fts5 = False
    try:
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE VIRTUAL TABLE _t USING fts5(x)")
        conn.close()
        fts5 = True
    except sqlite3.OperationalError:
        fts5 = False

    font_candidates = [
        os.environ.get("SIRAG_TEST_ARABIC_FONT", ""),
        r"C:\Windows\Fonts\Amiri-Regular.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
    ]
    found_fonts = [p for p in font_candidates if p and Path(p).is_file()]
    return {"sqlite_fts5": fts5, "arabic_fonts_found": found_fonts}


def probe_capabilities(extras: list[str] | None = None) -> dict:
    extras_doc = json.loads((ROOT / "core/capability-discovery/extras.json").read_text(encoding="utf-8"))
    target_extras = extras or list(EXTRA_MODULES.keys())
    extra_status = {}
    for name in target_extras:
        mods = EXTRA_MODULES.get(name, ())
        checked = [_find_spec_safe(m) for m in mods]
        missing = [c["module"] for c in checked if not c["discoverable"]]
        meta = extras_doc.get("extras", {}).get(name, {})
        extra_status[name] = {
            "tier": meta.get("tier", "T0"),
            "ready": len(missing) == 0,
            "missing_modules": missing,
            "modules": checked,
            "manual_fallback": meta.get("manual_fallback", "Use T0 Markdown workflow."),
        }

    binaries = {k: _find_binary_safe(v) for k, v in HOST_BINARIES.items()}
    sys_caps = _check_fonts_and_sqlite()
    ocr_tiers = None
    try:
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from adapters.ocr.ocr_router import list_available_ocr_engines
        ocr_tiers = list_available_ocr_engines()
    except Exception:
        ocr_tiers = None
    return {
        "schema_version": "1.0.0",
        "python": sys.version.split()[0],
        "auto_install": False,
        "elevated_privileges": False,
        "lazy_probe_only": True,
        "system": sys_caps,
        "binaries": binaries,
        "ocr_tiers": ocr_tiers,
        "extras": extra_status,
        "limitations": "Read-only lazy capability probe; native initialization and domain acceptance require separate checks.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extra", action="append", default=[], help="Probe specific extra(s)")
    args = parser.parse_args(argv)
    out = probe_capabilities(args.extra or None)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
