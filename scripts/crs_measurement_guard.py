# -*- coding: utf-8 -*-
"""SIRAG CRS Measurement Guard, UTM Zone Picker, and Open-Data Attribution Helper (S5).

Pure Python 3.9+ standard library. Enforces safe metric measurement CRS rules,
distinguishes relabeling (`-a_srs` / Set CRS) from reprojection (`-t_srs`),
checks vertical datum compatibility (EGM2008 vs EGM96 vs ellipsoidal), and
generates required license attribution lines.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from typing import Any

_ATTRIBUTIONS = {
    "osm": {
        "source": "OpenStreetMap",
        "license": "ODbL-1.0",
        "credit": "© OpenStreetMap contributors (ODbL)",
        "commercial_ok": True,
        "share_alike_note": "Derivative databases must be shared under ODbL; produced works (maps) require attribution.",
    },
    "overture": {
        "source": "Overture Maps Foundation",
        "license": "CDLA-Permissive-2.0 / ODbL (per theme)",
        "credit": "Overture Maps Foundation (check theme-specific licenses: buildings/places CDLA-Permissive-2.0; OSM-derived themes ODbL).",
        "commercial_ok": True,
        "share_alike_note": "Check per-theme source licenses in release metadata.",
    },
    "sentinel-2": {
        "source": "Copernicus Sentinel-2",
        "license": "Copernicus Open Access",
        "credit": "Contains modified Copernicus Sentinel data [year].",
        "commercial_ok": True,
        "share_alike_note": "Credit required; state processing baseline and modifications.",
    },
    "landsat": {
        "source": "USGS Landsat Collection 2",
        "license": "USGS Public Domain",
        "credit": "Landsat Collection 2 imagery courtesy of the U.S. Geological Survey.",
        "commercial_ok": True,
        "share_alike_note": "No restriction; cite DOI 10.5066/P9OGBGM6.",
    },
    "era5": {
        "source": "Copernicus C3S ERA5",
        "license": "Copernicus C3S / CC-BY-4.0",
        "credit": "Generated using Copernicus Climate Change Service information [year]. Neither the European Commission nor ECMWF is responsible for any use that may be made of the Copernicus information or data it contains.",
        "commercial_ok": True,
        "share_alike_note": "Cite dataset DOI and accept CDS licence once.",
    },
    "ecmwf-open-data": {
        "source": "ECMWF Open Data",
        "license": "CC-BY-4.0",
        "credit": "Copyright European Centre for Medium-Range Weather Forecasts (ECMWF), CC-BY-4.0.",
        "commercial_ok": True,
        "share_alike_note": "State model run time and that data is not an official weather warning.",
    },
}


def utm_epsg(lon: float, lat: float) -> dict[str, Any]:
    lon_f, lat_f = float(lon), float(lat)
    if not (-180.0 <= lon_f <= 180.0 and -90.0 <= lat_f <= 90.0):
        raise ValueError("Longitude must be in [-180, 180] and latitude in [-90, 90]")
    if lat_f > 84.0:
        return {"zone": None, "hemisphere": "N", "epsg": "EPSG:3413", "crs_name": "WGS 84 / NSIDC Sea Ice Polar Stereographic North", "polar_fallback": True}
    if lat_f < -80.0:
        return {"zone": None, "hemisphere": "S", "epsg": "EPSG:3031", "crs_name": "WGS 84 / Antarctic Polar Stereographic", "polar_fallback": True}
    zone = min(60, max(1, int(math.floor((lon_f + 180.0) / 6.0)) + 1))
    hemi = "N" if lat_f >= 0 else "S"
    code = (32600 if hemi == "N" else 32700) + zone
    return {"zone": zone, "hemisphere": hemi, "epsg": f"EPSG:{code}", "crs_name": f"WGS 84 / UTM zone {zone}{hemi}", "polar_fallback": False}


def check_measurement_crs(crs: str | None, *, operation: str = "area", lon: float | None = None, lat: float | None = None) -> dict[str, Any]:
    raw = str(crs or "").strip().upper()
    suggested = utm_epsg(lon, lat)["epsg"] if (lon is not None and lat is not None) else "appropriate national grid or local UTM / EPSG:6933"
    if not raw or raw in ("UNKNOWN", "NONE"):
        return {
            "safe_for_metric_measurement": False,
            "status": "BLOCKED_UNKNOWN_CRS",
            "crs": raw or "UNKNOWN",
            "operation": operation,
            "reason": "Unknown CRS blocks metric distance/area calculation; inspect source metadata first (never guess CRS).",
            "recommendation": f"Identify true CRS before reprojecting (`-t_srs {suggested}`). Use `-a_srs` ONLY when true CRS is verified.",
        }
    m = re.search(r"EPSG:(\d+)", raw)
    code = int(m.group(1)) if m else None
    if code in (4326, 4269, 4258, 4674) or "CRS84" in raw:
        return {
            "safe_for_metric_measurement": False,
            "status": "UNSAFE_GEOGRAPHIC_DEGREES",
            "crs": raw,
            "operation": operation,
            "reason": f"{raw} uses angular degrees; planar {operation} measurements are invalid.",
            "recommendation": f"Reproject with `-t_srs {suggested}` (or use geodesic/ellipsoidal calculation).",
        }
    if code == 3857:
        return {
            "safe_for_metric_measurement": False,
            "status": "UNSAFE_WEB_MERCATOR_DISTORTION",
            "crs": raw,
            "operation": operation,
            "reason": "EPSG:3857 (Web Mercator) severely distorts distances and areas away from the equator.",
            "recommendation": f"Reproject with `-t_srs {suggested}` (or EPSG:6933 for continental equal-area).",
        }
    is_utm = code is not None and ((32601 <= code <= 32660) or (32701 <= code <= 32760))
    is_eq_area = code in (6933, 3035, 5070, 8857)
    is_national_metric = code in (22992, 22993, 22994, 2154, 27700, 25832, 25833)
    if is_utm or is_eq_area or is_national_metric:
        return {
            "safe_for_metric_measurement": True,
            "status": "SAFE_METRIC_PROJECTED",
            "crs": raw,
            "operation": operation,
            "reason": f"{raw} is a verified metric projected CRS suitable for {operation} within its domain of validity.",
        }
    return {
        "safe_for_metric_measurement": False,
        "status": "REVIEW_REQUIRED_UNLISTED_CRS",
        "crs": raw,
        "operation": operation,
        "reason": f"CRS {raw} units and distortion properties were not verified offline; confirm linear unit (meters) and area/distance suitability.",
    }


def check_vertical_datum_pair(datum_a: str, datum_b: str) -> dict[str, Any]:
    da, db = str(datum_a or "UNKNOWN").strip().upper(), str(datum_b or "UNKNOWN").strip().upper()
    if "UNKNOWN" in (da, db):
        return {"compatible": False, "status": "BLOCKED_UNKNOWN_VERTICAL_DATUM", "datum_a": da, "datum_b": db, "note": "Do not mix elevations with an unknown vertical datum."}
    if da == db:
        return {"compatible": True, "status": "MATCHING_VERTICAL_DATUM", "datum_a": da, "datum_b": db}
    return {
        "compatible": False,
        "status": "VERTICAL_DATUM_MISMATCH",
        "datum_a": da,
        "datum_b": db,
        "note": f"Cannot mix {da} and {db} directly (e.g., Copernicus DEM uses EGM2008, SRTM uses EGM96, raw GPS uses WGS84 ellipsoidal height); apply geoid grid transformation first.",
    }


def attribution_for_source(source_key: str) -> dict[str, Any]:
    key = str(source_key or "").strip().lower()
    if key in _ATTRIBUTIONS:
        return {"status": "FOUND", **_ATTRIBUTIONS[key]}
    return {"status": "UNKNOWN_SOURCE", "source_key": key, "known_sources": sorted(_ATTRIBUTIONS.keys())}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG CRS Measurement Guard")
    ap.add_argument("--stdin-json", action="store_true")
    args = ap.parse_args(argv)
    if args.stdin_json:
        p = json.loads(sys.stdin.read() or "{}")
        act = p.get("action")
        if act == "utm_epsg":
            res = utm_epsg(float(p["lon"]), float(p["lat"]))
        elif act == "check_crs":
            res = check_measurement_crs(p.get("crs"), operation=str(p.get("operation", "area")), lon=p.get("lon"), lat=p.get("lat"))
        elif act == "check_vertical_datum":
            res = check_vertical_datum_pair(str(p.get("datum_a", "")), str(p.get("datum_b", "")))
        elif act == "attribution":
            res = attribution_for_source(str(p.get("source_key", "")))
        else:
            raise ValueError(f"Unsupported crs_measurement_guard action: {act}")
        print(json.dumps(res, ensure_ascii=False))
        return 0
    ap.error("Use --stdin-json")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
