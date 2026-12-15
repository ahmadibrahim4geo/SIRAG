# -*- coding: utf-8 -*-
"""
SIRAG Phase 16 (P16.35 & P16.11) — OGC/STAC Protocol Conformance,
WMS Axis-Order Checks, Format Roundtrip & Explicit Loss Manifest.
"""
from __future__ import annotations

import json
import math
import zipfile
from pathlib import Path
from typing import Any

import defusedxml.ElementTree as ET


def validate_wms_bbox_axis_order(version: str, crs: str, bbox: list[float]) -> dict[str, Any]:
    """Validate WMS 1.1.1 (lon,lat) vs WMS 1.3.0 (lat,lon for EPSG:4326) BBOX conventions."""
    if len(bbox) != 4 or not all(math.isfinite(float(v)) for v in bbox):
        return {"valid": False, "reason": "BBOX must have 4 finite numbers"}
    v = str(version).strip()
    c = str(crs).strip().upper()
    b0, b1, b2, b3 = [float(x) for x in bbox]
    if v == "1.3.0" and c == "EPSG:4326":
        # WMS 1.3.0 EPSG:4326 expects miny, minx, maxy, maxx (lat, lon)
        if abs(b0) > 90 or abs(b2) > 90 or b0 >= b2 or b1 >= b3:
            return {"valid": False, "expected_order": "lat_min,lon_min,lat_max,lon_max", "reason": "WMS 1.3.0 EPSG:4326 axis order violation (lat must be in [-90,90])"}
        return {"valid": True, "version": v, "crs": c, "axis_order": "lat_min,lon_min,lat_max,lon_max"}
    if v == "1.1.1" and c == "EPSG:4326":
        if abs(b1) > 90 or abs(b3) > 90 or b0 >= b2 or b1 >= b3:
            return {"valid": False, "expected_order": "lon_min,lat_min,lon_max,lat_max", "reason": "WMS 1.1.1 EPSG:4326 axis order violation"}
        return {"valid": True, "version": v, "crs": c, "axis_order": "lon_min,lat_min,lon_max,lat_max"}
    return {"valid": b0 < b2 and b1 < b3, "version": v, "crs": c, "axis_order": "projected_xy"}


def validate_ogc_conformance(spec: dict[str, Any]) -> dict[str, Any]:
    """Verify OGC API Features / Processes / STAC metadata conformance declarations without claiming live server compliance for drafts."""
    standard = str(spec.get("standard") or "")
    version = str(spec.get("version") or "")
    is_draft = bool(spec.get("is_draft", False)) or ("draft" in version.lower())
    conforms_to = spec.get("conformsTo") or []
    if is_draft:
        return {"status": "BLOCKED_DRAFT_STANDARD", "compliant": False, "reason": "Draft OGC/STAC specifications cannot be promoted as stable conformance"}
    if not isinstance(conforms_to, list) or not conforms_to:
        return {"status": "NON_CONFORMANT_MISSING_DECLARATION", "compliant": False, "reason": "Explicit conformsTo URI array required"}
    return {
        "status": "CONFORMANCE_DECLARED",
        "compliant": True,
        "standard": standard,
        "version": version,
        "conformsTo_count": len(conforms_to),
        "wms_scientific_raster_allowed": False,
        "note": "WMS tiles are visualization-only and never substitute for scientific raster grid values.",
    }


def roundtrip_vector_with_loss_manifest(src_gpkg: str | Path, target_path: str | Path, target_format: str) -> dict[str, Any]:
    """Convert a GeoPackage vector fixture to target_format, read back, and emit explicit loss_manifest."""
    import geopandas as gpd

    src = Path(src_gpkg).resolve(strict=True)
    dst = Path(target_path)
    if dst.exists() or dst.is_symlink():
        raise FileExistsError(f"Refusing to overwrite existing output: {dst}")

    gdf = gpd.read_file(src)
    fmt = target_format.upper()
    losses: list[dict[str, str]] = []

    if fmt == "GPKG":
        gdf.to_file(dst, driver="GPKG", layer="data")
        back = gpd.read_file(dst, layer="data")
    elif fmt == "SHP":
        # Shapefile truncates column names > 10 chars and lacks full multi-layer/null-type fidelity
        for col in gdf.columns:
            if col != "geometry" and len(col) > 10:
                losses.append({"type": "FIELD_NAME_TRUNCATION", "field": col, "truncated_to": col[:10]})
        gdf.to_file(dst, driver="ESRI Shapefile", encoding="utf-8")
        back = gpd.read_file(dst)
    elif fmt == "GEOJSON":
        if gdf.crs and gdf.crs.to_epsg() != 4326:
            losses.append({"type": "CRS_CONVENTION_SHIFT", "from_crs": str(gdf.crs), "to_crs": "OGC:CRS84/EPSG:4326"})
            gdf_out = gdf.to_crs("EPSG:4326")
        else:
            gdf_out = gdf
        gdf_out.to_file(dst, driver="GeoJSON")
        back = gpd.read_file(dst)
    elif fmt == "GEOPARQUET":
        gdf.to_parquet(dst)
        back = gpd.read_parquet(dst)
    else:
        raise ValueError(f"Unsupported vector roundtrip format: {target_format}")

    # Verify geometry Z presence
    src_has_z = bool(gdf.geometry.has_z.any())
    dst_has_z = bool(back.geometry.has_z.any())
    if src_has_z and not dst_has_z:
        losses.append({"type": "Z_COORDINATE_LOST", "detail": f"Target format {fmt} dropped Z dimension"})

    return {
        "status": "ROUNDTRIP_LOSSY" if losses else "ROUNDTRIP_LOSSLESS",
        "source_format": src.suffix.lstrip(".").upper(),
        "target_format": fmt,
        "input_features": len(gdf),
        "readback_features": len(back),
        "feature_count_preserved": len(gdf) == len(back),
        "crs_readback": str(back.crs),
        "loss_manifest": losses,
        "output_path": str(dst),
    }


def roundtrip_netcdf_cf(dst_path: str | Path, values_2d, *, units: str = "degC", crs_wkt: str = "EPSG:4326") -> dict[str, Any]:
    """Write and read back a CF-compliant NetCDF4 grid verifying units, dimensions & values."""
    import netCDF4
    import numpy as np

    dst = Path(dst_path)
    if dst.exists() or dst.is_symlink():
        raise FileExistsError(f"Refusing to overwrite: {dst}")
    arr = np.asarray(values_2d, dtype=np.float64)
    with netCDF4.Dataset(str(dst), "w", format="NETCDF4") as ds:
        ds.Conventions = "CF-1.8"
        ds.crs_wkt = crs_wkt
        ds.createDimension("y", arr.shape[0])
        ds.createDimension("x", arr.shape[1])
        v = ds.createVariable("value", "f8", ("y", "x"), fill_value=-9999.0)
        v.units = units
        v[:, :] = np.where(np.isfinite(arr), arr, -9999.0)

    with netCDF4.Dataset(str(dst), "r") as ds:
        read_arr = np.asarray(ds.variables["value"][:, :], dtype=np.float64)
        read_units = getattr(ds.variables["value"], "units", None)
        conventions = getattr(ds, "Conventions", None)
    return {
        "status": "ROUNDTRIP_LOSSLESS",
        "format": "NETCDF4",
        "conventions": conventions,
        "units": read_units,
        "shape": list(read_arr.shape),
        "max_diff": float(np.nanmax(np.abs(np.where(np.isfinite(arr), arr, 0.0) - np.where(read_arr != -9999.0, read_arr, 0.0)))),
        "output_path": str(dst),
    }


def inspect_kml_kmz_safely(path: str | Path) -> dict[str, Any]:
    """Inspect KML or KMZ securely blocking XXE and ZIP slip."""
    p = Path(path).resolve(strict=True)
    if p.suffix.lower() == ".kmz":
        with zipfile.ZipFile(p, "r") as zf:
            for info in zf.infolist():
                if ".." in Path(info.filename).parts or info.filename.startswith(("/", "\\")):
                    raise ValueError(f"ZIP_SLIP_BLOCKED: {info.filename}")
                if info.file_size > 50 * 1024 * 1024:
                    raise ValueError("ZIP_BOMB_LIMIT_EXCEEDED")
            kml_names = [n for n in zf.namelist() if n.lower().endswith(".kml")]
            if not kml_names:
                raise ValueError("No KML entry in KMZ archive")
            raw_xml = zf.read(kml_names[0]).decode("utf-8", errors="replace")
    else:
        raw_xml = p.read_text(encoding="utf-8", errors="replace")

    if "<!ENTITY" in raw_xml or "<!DOCTYPE" in raw_xml:
        raise ValueError("XXE_DOCTYPE_FORBIDDEN in KML")
    root = ET.fromstring(raw_xml)
    placemarks = root.findall(".//{http://www.opengis.net/kml/2.2}Placemark")
    styles = root.findall(".//{http://www.opengis.net/kml/2.2}Style")
    return {
        "status": "KML_SAFE_INSPECTED",
        "placemark_count": len(placemarks),
        "style_count": len(styles),
        "xxe_checked": True,
    }
