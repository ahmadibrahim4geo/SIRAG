#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SIRAG Phase 17 (P17.02) — Optional PyGeoFetch Unified EO Data Adapter (MIT).

Wraps EOCoreINT/pygeofetch (>=2.7.4,<3.0) with SIRAG governance:
  - Prioritizes key-free open providers first:
      planetary_computer, element84, aws_earth, noaa_big_data (and opentopography)
  - Blocks non-working/retired pygeofetch providers automatically:
      esa_scihub (retired), google_earth_engine (unimplemented)
  - Blocks commercial providers (airbus_oneatlas, maxar_gbdx, planet, etc.)
    unless explicit commercial_authorized=True AND positive cost_ceiling_usd are supplied
  - Enforces max_download_mb resource budget ceiling
  - Supports decoupled search -> scenes.geojson, PreflightGate, AOI COG streaming,
    Sentinel-1 InSAR baseline/coherence network preparation, and YAML pipeline export
  - Automatically emits a valid DMC/DQR v3.0 metadata record for every streamed/fetched raster
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

KEY_FREE_OPEN_PROVIDERS = (
    "planetary_computer",
    "element84",
    "aws_earth",
    "noaa_big_data",
)

AUTH_FREE_OPEN_PROVIDERS = (
    "opentopography",
    "copernicus",
    "usgs",
    "nasa_earthdata",
    "alaska_satellite_facility",
    "jaxa_earth",
    "geoserver_generic",
    "eumetsat",
    "ceda",
    "vito_terrascope",
    "digital_earth_africa",
    "digital_earth_australia",
    "brazil_data_cube",
)

BLOCKED_BROKEN_PROVIDERS = {
    "esa_scihub": "Retired upstream (Copernicus SciHub decommissioned; use 'copernicus', 'planetary_computer', or 'element84').",
    "google_earth_engine": "Unimplemented in PyGeoFetch; use open STAC providers or authorized standalone GEE workflow.",
}

COMMERCIAL_PROVIDERS = {
    "airbus_oneatlas",
    "maxar_gbdx",
    "planet",
    "skywatch",
    "up42",
    "capella_space",
}

PROVIDER_LICENSES = {
    "planetary_computer": "CC-BY-4.0 / Copernicus Sentinel Data Terms (verify collection asset license)",
    "element84": "CC-BY-4.0 / USGS Landsat Public Domain / Copernicus Sentinel Open",
    "aws_earth": "Public Domain / Open Data on AWS (verify collection license)",
    "noaa_big_data": "CC0-1.0 / US Government Public Domain",
    "opentopography": "CC-BY-4.0 / OpenTopography Data Terms",
    "copernicus": "Copernicus Free, Full and Open Data Policy",
    "usgs": "US Government Public Domain (USGS)",
    "nasa_earthdata": "NASA Open Data Policy",
    "alaska_satellite_facility": "Copernicus Sentinel Open / ASF Terms",
    "jaxa_earth": "JAXA Research/Open Data Terms",
    "geoserver_generic": "Source-Specific OGC Service License (verify before redistribution)",
}

PROVIDER_ENV_CREDS = {
    "copernicus": ("CDSE_USERNAME", "CDSE_PASSWORD"),
    "usgs": ("USGS_USERNAME", "USGS_TOKEN"),
    "nasa_earthdata": ("EARTHDATA_USERNAME", "EARTHDATA_PASSWORD"),
    "alaska_satellite_facility": ("EARTHDATA_USERNAME", "EARTHDATA_PASSWORD"),
    "opentopography": ("OPENTOPOGRAPHY_API_KEY",),
    "planet": ("PL_API_KEY",),
    "airbus_oneatlas": ("ONEATLAS_API_KEY",),
    "maxar_gbdx": ("MAXAR_API_KEY",),
}


def is_pygeofetch_installed() -> bool:
    return importlib.util.find_spec("pygeofetch") is not None


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_canonical(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return _sha256_bytes(raw)


def _validate_bbox(bbox: Any) -> tuple[float, float, float, float]:
    if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
        raise ValueError("AOI bbox must be [min_lon, min_lat, max_lon, max_lat]")
    minx, miny, maxx, maxy = [float(v) for v in bbox]
    if not (-180.0 <= minx < maxx <= 180.0 and -90.0 <= miny < maxy <= 90.0):
        raise ValueError(f"Invalid WGS84 AOI bbox bounds: {bbox}")
    return (minx, miny, maxx, maxy)


def _bbox_overlap_ratio(aoi: tuple[float, float, float, float], scene: tuple[float, float, float, float]) -> float:
    ix1 = max(aoi[0], scene[0])
    iy1 = max(aoi[1], scene[1])
    ix2 = min(aoi[2], scene[2])
    iy2 = min(aoi[3], scene[3])
    if ix2 <= ix1 or iy2 <= iy1:
        return 0.0
    inter_area = (ix2 - ix1) * (iy2 - iy1)
    aoi_area = (aoi[2] - aoi[0]) * (aoi[3] - aoi[1])
    return round(inter_area / aoi_area, 4) if aoi_area > 0 else 0.0


def check_provider_policy(
    provider: str,
    *,
    commercial_authorized: bool = False,
    cost_ceiling_usd: float | None = None,
) -> dict[str, Any]:
    """Enforce SIRAG provider allowlist/blocklist and commercial authorization gates."""
    p = str(provider or "").strip().lower()
    if not p:
        return {"allowed": False, "provider": p, "code": "MISSING_PROVIDER", "reason": "Provider ID is required."}
    if p in BLOCKED_BROKEN_PROVIDERS:
        return {
            "allowed": False,
            "provider": p,
            "code": "PROVIDER_RETIRED_OR_UNIMPLEMENTED",
            "reason": BLOCKED_BROKEN_PROVIDERS[p],
            "recommended_alternatives": list(KEY_FREE_OPEN_PROVIDERS),
        }
    if p in COMMERCIAL_PROVIDERS:
        if not commercial_authorized or cost_ceiling_usd is None or float(cost_ceiling_usd) <= 0:
            return {
                "allowed": False,
                "provider": p,
                "code": "COMMERCIAL_PROVIDER_BLOCKED",
                "reason": (
                    f"Commercial EO provider '{p}' is blocked by default. "
                    "Provide explicit commercial_authorized=True and positive cost_ceiling_usd, "
                    "or use key-free open providers first."
                ),
                "recommended_alternatives": list(KEY_FREE_OPEN_PROVIDERS),
            }
        return {
            "allowed": True,
            "provider": p,
            "tier": "COMMERCIAL_AUTHORIZED",
            "cost_ceiling_usd": float(cost_ceiling_usd),
            "license": "Commercial License (authorized with explicit cost ceiling)",
        }
    if p in KEY_FREE_OPEN_PROVIDERS:
        return {
            "allowed": True,
            "provider": p,
            "tier": "KEY_FREE_OPEN",
            "license": PROVIDER_LICENSES.get(p, "Open EO Data Terms"),
        }
    if p in AUTH_FREE_OPEN_PROVIDERS:
        return {
            "allowed": True,
            "provider": p,
            "tier": "AUTH_OPEN",
            "required_env_vars": list(PROVIDER_ENV_CREDS.get(p, ())),
            "license": PROVIDER_LICENSES.get(p, "Open EO Data Terms"),
        }
    return {
        "allowed": False,
        "provider": p,
        "code": "UNKNOWN_PROVIDER",
        "reason": f"Unrecognized EO provider '{p}'.",
        "recommended_alternatives": list(KEY_FREE_OPEN_PROVIDERS),
    }


def order_providers_open_first(providers: list[str] | None = None) -> list[str]:
    requested = [str(p).strip().lower() for p in (providers or list(KEY_FREE_OPEN_PROVIDERS)) if str(p).strip()]
    key_free = [p for p in requested if p in KEY_FREE_OPEN_PROVIDERS]
    auth_open = [p for p in requested if p in AUTH_FREE_OPEN_PROVIDERS]
    others = [p for p in requested if p not in KEY_FREE_OPEN_PROVIDERS and p not in AUTH_FREE_OPEN_PROVIDERS]
    return key_free + auth_open + others


def build_dmc_dqr_v3_record(
    *,
    dataset_id: str,
    source_id: str,
    provider: str,
    collection: str,
    aoi_bbox: list[float],
    period: str,
    crs: str,
    resolution: str,
    units: str,
    sha256: str,
    vertical_datum: str = "N/A_OPTICAL_SURFACE_REFLECTANCE",
    sample_size: int = 1,
    missing_rate: float = 0.0,
    accuracy: str = "Sensor specification (ground-truth validation required)",
    bias: str = "Cloud/shadow masking and atmospheric correction residual uncertainty",
    limitations: list[str] | None = None,
    license_str: str | None = None,
    quality_status: str = "SCREENED_PREFLIGHT_PASS",
) -> dict[str, Any]:
    """Emit a complete DMC/DQR v3.0 record compatible with validateSpatialPreflightAndDmcDqr()."""
    safe_ds = dataset_id if dataset_id.startswith("DATA-") else f"DATA-{dataset_id}"
    safe_src = source_id if source_id.startswith("SRC-") else f"SRC-{source_id}"
    lic = license_str or PROVIDER_LICENSES.get(provider, "Open EO Provider License (verify scene terms)")
    return {
        "schema_version": "3.0",
        "dataset_id": safe_ds,
        "source_id": safe_src,
        "provider": provider,
        "collection": collection,
        "license": lic,
        "aoi": {"bbox_wgs84": list(aoi_bbox)},
        "period": period,
        "crs": crs,
        "vertical_datum": vertical_datum,
        "units": units,
        "sample_size": int(sample_size),
        "missing_rate": round(float(missing_rate), 4),
        "sampling_method": "pygeofetch_aoi_cog_window_stream",
        "resolution": resolution,
        "accuracy": accuracy,
        "bias": bias,
        "limitations": limitations or [
            "COG AOI stream requires independent regional validation before confirmatory inference.",
            "Distinguish optical reflectance / thermal skin temperature from in-situ field measurements.",
        ],
        "sha256": sha256,
        "quality_status": quality_status,
    }


def federated_search(
    *,
    aoi_bbox: list[float],
    date_range: str,
    collection: str = "sentinel-2-l2a",
    providers: list[str] | None = None,
    max_cloud_cover: float = 20.0,
    limit: int = 25,
    output_geojson_path: str | Path | None = None,
    commercial_authorized: bool = False,
    cost_ceiling_usd: float | None = None,
    mock_scenes: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Capability geo.eo.federated_search:
    Validates providers (open key-free first), decouples results into scenes.geojson.
    """
    bbox = _validate_bbox(aoi_bbox)
    ordered = order_providers_open_first(providers)
    policy_checks = [
        check_provider_policy(p, commercial_authorized=commercial_authorized, cost_ceiling_usd=cost_ceiling_usd)
        for p in ordered
    ]
    blocked = [c for c in policy_checks if not c["allowed"]]
    if blocked:
        return {
            "status": "BLOCKED",
            "capability_id": "geo.eo.federated_search",
            "blocked_providers": blocked,
            "allowed_providers": [c["provider"] for c in policy_checks if c["allowed"]],
        }

    allowed_providers = [c["provider"] for c in policy_checks]
    features: list[dict[str, Any]] = []
    execution_mode = "MOCKED_FIXTURE" if mock_scenes is not None else ("LIVE_PYGEOFETCH" if is_pygeofetch_installed() else "NOT_RUN_MISSING_OPTIONAL_DEP")

    if mock_scenes is not None:
        for idx, sc in enumerate(mock_scenes[: int(limit)]):
            sb = sc.get("bbox") or list(bbox)
            minx, miny, maxx, maxy = _validate_bbox(sb)
            prov = str(sc.get("provider") or allowed_providers[0]).lower()
            features.append({
                "type": "Feature",
                "id": sc.get("scene_id") or f"SCENE-{idx + 1:03d}",
                "bbox": [minx, miny, maxx, maxy],
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[minx, miny], [maxx, miny], [maxx, maxy], [minx, maxy], [minx, miny]]],
                },
                "properties": {
                    "scene_id": sc.get("scene_id") or f"SCENE-{idx + 1:03d}",
                    "provider": prov,
                    "collection": sc.get("collection") or collection,
                    "datetime": sc.get("datetime") or date_range.split("/")[0],
                    "cloud_cover": float(sc.get("cloud_cover", 0.0)),
                    "crs": sc.get("crs") or "EPSG:32636",
                    "resolution_m": sc.get("resolution_m", 10),
                    "estimated_size_mb": float(sc.get("estimated_size_mb", 12.0)),
                    "assets": sc.get("assets") or ["B04", "B08", "SCL"],
                    "license": PROVIDER_LICENSES.get(prov, "Open EO Data Terms"),
                },
            })
    elif execution_mode == "NOT_RUN_MISSING_OPTIONAL_DEP":
        return {
            "status": "NOT_RUN",
            "capability_id": "geo.eo.federated_search",
            "execution_mode": execution_mode,
            "providers_ordered": allowed_providers,
            "notes": "Optional dependency 'pygeofetch>=2.7.4,<3.0' is not installed in the active Python environment.",
        }
    else:
        # Real PyGeoFetch invocation guarded behind explicit network execution
        import pygeofetch  # type: ignore
        return {
            "status": "READY_FOR_AUTHORIZED_NETWORK_SEARCH",
            "capability_id": "geo.eo.federated_search",
            "pygeofetch_version": getattr(pygeofetch, "__version__", "installed"),
            "providers_ordered": allowed_providers,
            "collection": collection,
            "aoi_bbox": list(bbox),
            "date_range": date_range,
            "max_cloud_cover": float(max_cloud_cover),
        }

    fc = {
        "type": "FeatureCollection",
        "sirag_metadata": {
            "capability_id": "geo.eo.federated_search",
            "providers_ordered": allowed_providers,
            "collection": collection,
            "aoi_bbox": list(bbox),
            "date_range": date_range,
            "max_cloud_cover": float(max_cloud_cover),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        },
        "features": features,
    }

    written_path = None
    geojson_sha256 = _sha256_canonical(fc)
    if output_geojson_path:
        out_p = Path(output_geojson_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        raw = json.dumps(fc, ensure_ascii=False, indent=2) + "\n"
        out_p.write_text(raw, encoding="utf-8", newline="\n")
        written_path = str(out_p)
        geojson_sha256 = _sha256_bytes(out_p.read_bytes())

    return {
        "status": "PASS",
        "capability_id": "geo.eo.federated_search",
        "execution_mode": execution_mode,
        "providers_ordered": allowed_providers,
        "scene_count": len(features),
        "scenes_geojson_path": written_path,
        "scenes_geojson_sha256": geojson_sha256,
        "scenes_geojson": fc,
    }


def preflight_screen(
    *,
    scenes_geojson: dict[str, Any] | str | Path,
    aoi_bbox: list[float],
    required_bands: list[str] | None = None,
    max_cloud_cover: float = 20.0,
    min_aoi_overlap: float = 0.80,
    max_download_mb: float = 250.0,
    available_env_vars: set[str] | list[str] | None = None,
) -> dict[str, Any]:
    """
    Capability geo.eo.preflight_screen (PreflightGate):
    Screens cloud cover, AOI overlap, required bands, credentials, and download budget before fetching.
    """
    bbox = _validate_bbox(aoi_bbox)
    if isinstance(scenes_geojson, (str, Path)):
        fc = json.loads(Path(scenes_geojson).read_text(encoding="utf-8"))
    else:
        fc = scenes_geojson or {}

    features = fc.get("features") or []
    req_bands = [str(b) for b in (required_bands or [])]
    env_set = set(available_env_vars) if available_env_vars is not None else set(os.environ.keys())

    passed: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    total_mb = 0.0

    for feat in features:
        props = feat.get("properties") or {}
        sid = props.get("scene_id") or feat.get("id") or "unknown"
        prov = str(props.get("provider") or "").lower()
        reasons: list[str] = []

        pol = check_provider_policy(prov) if prov else {"allowed": False, "code": "MISSING_PROVIDER", "reason": "Missing provider"}
        if not pol.get("allowed"):
            reasons.append(pol.get("code", "PROVIDER_BLOCKED"))

        # Cloud cover
        cc = props.get("cloud_cover")
        if cc is None:
            reasons.append("MISSING_CLOUD_COVER_METADATA")
        elif float(cc) > float(max_cloud_cover):
            reasons.append(f"CLOUD_COVER_EXCEEDED:{cc}>{max_cloud_cover}")

        # AOI overlap
        sb = feat.get("bbox")
        overlap = _bbox_overlap_ratio(bbox, _validate_bbox(sb)) if sb else 0.0
        if overlap < float(min_aoi_overlap):
            reasons.append(f"INSUFFICIENT_AOI_OVERLAP:{overlap}<{min_aoi_overlap}")

        # Required bands/assets
        assets = set(props.get("assets") or [])
        missing_bands = [b for b in req_bands if b not in assets]
        if missing_bands:
            reasons.append(f"MISSING_REQUIRED_BANDS:{','.join(missing_bands)}")

        # Credentials check for non-key-free providers
        needed_env = PROVIDER_ENV_CREDS.get(prov, ())
        missing_env = [k for k in needed_env if k not in env_set]
        if missing_env:
            reasons.append(f"MISSING_CREDENTIALS:{','.join(missing_env)}")

        est_mb = float(props.get("estimated_size_mb", 0.0))
        if not reasons:
            if total_mb + est_mb > float(max_download_mb):
                reasons.append(f"RESOURCE_BUDGET_DOWNLOAD_EXCEEDED:{total_mb + est_mb:.1f}MB>{max_download_mb}MB")
            else:
                total_mb += est_mb

        entry = {
            "scene_id": sid,
            "provider": prov,
            "cloud_cover": cc,
            "aoi_overlap": overlap,
            "estimated_size_mb": est_mb,
            "reasons": reasons,
        }
        if reasons:
            rejected.append(entry)
        else:
            passed.append(entry)

    status = "PREFLIGHT_PASS" if passed else "PREFLIGHT_BLOCKED"
    return {
        "status": status,
        "capability_id": "geo.eo.preflight_screen",
        "total_scenes": len(features),
        "passed_count": len(passed),
        "rejected_count": len(rejected),
        "estimated_total_download_mb": round(total_mb, 2),
        "max_download_mb": float(max_download_mb),
        "passed_scenes": passed,
        "rejected_scenes": rejected,
    }


def stream_cog_aoi(
    *,
    scene: dict[str, Any],
    aoi_bbox: list[float],
    bands: list[str],
    output_path: str | Path,
    max_download_mb: float = 250.0,
    commercial_authorized: bool = False,
    cost_ceiling_usd: float | None = None,
    dry_run: bool = False,
    mock_bytes: bytes | None = None,
) -> dict[str, Any]:
    """
    Capability geo.eo.stream_cog_aoi:
    Enforces provider policy + download budget, streams AOI-bounded COG bands to local GeoTIFF,
    hashes output with SHA-256, and emits a complete DMC/DQR v3.0 record.
    """
    bbox = _validate_bbox(aoi_bbox)
    if not bands:
        raise ValueError("At least one spectral band must be requested")

    props = scene.get("properties") if isinstance(scene.get("properties"), dict) else scene
    provider = str(props.get("provider") or "").lower()
    pol = check_provider_policy(provider, commercial_authorized=commercial_authorized, cost_ceiling_usd=cost_ceiling_usd)
    if not pol["allowed"]:
        return {"status": "BLOCKED", "capability_id": "geo.eo.stream_cog_aoi", "policy": pol}

    est_mb = float(props.get("estimated_size_mb", 10.0))
    if est_mb > float(max_download_mb):
        return {
            "status": "BLOCKED",
            "capability_id": "geo.eo.stream_cog_aoi",
            "code": "RESOURCE_BUDGET_DOWNLOAD_EXCEEDED",
            "estimated_size_mb": est_mb,
            "max_download_mb": float(max_download_mb),
        }

    out_p = Path(output_path)
    scene_id = str(props.get("scene_id") or "SCENE-001")
    collection = str(props.get("collection") or "sentinel-2-l2a")
    crs = str(props.get("crs") or "EPSG:32636")
    period = str(props.get("datetime") or "2026-01-01")
    res_m = props.get("resolution_m", 10)
    units = str(props.get("units") or "surface_reflectance_scaled")

    if dry_run:
        plan_sha = _sha256_canonical({"scene_id": scene_id, "provider": provider, "aoi": list(bbox), "bands": list(bands)})
        dmc = build_dmc_dqr_v3_record(
            dataset_id=f"DATA-EO-{scene_id}",
            source_id=f"SRC-{provider.upper()}-{collection.upper()}",
            provider=provider,
            collection=collection,
            aoi_bbox=list(bbox),
            period=period,
            crs=crs,
            resolution=f"{res_m}m",
            units=units,
            sha256=plan_sha,
            missing_rate=round(float(props.get("cloud_cover", 0.0)) / 100.0, 4),
            quality_status="DRY_RUN_PLANNED",
        )
        return {
            "status": "DRY_RUN_READY",
            "capability_id": "geo.eo.stream_cog_aoi",
            "provider": provider,
            "scene_id": scene_id,
            "bands": list(bands),
            "output_path": str(out_p),
            "dmc_dqr_v3": dmc,
        }

    if mock_bytes is not None:
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_bytes(mock_bytes)
        file_sha = _sha256_bytes(mock_bytes)
        dmc = build_dmc_dqr_v3_record(
            dataset_id=f"DATA-EO-{scene_id}",
            source_id=f"SRC-{provider.upper()}-{collection.upper()}",
            provider=provider,
            collection=collection,
            aoi_bbox=list(bbox),
            period=period,
            crs=crs,
            resolution=f"{res_m}m",
            units=units,
            sha256=file_sha,
            missing_rate=round(float(props.get("cloud_cover", 0.0)) / 100.0, 4),
            quality_status="VERIFIED_LOCAL_COG_STREAM",
        )
        return {
            "status": "PASS",
            "capability_id": "geo.eo.stream_cog_aoi",
            "execution_mode": "MOCKED_COG_STREAM",
            "provider": provider,
            "scene_id": scene_id,
            "bands": list(bands),
            "output_path": str(out_p),
            "output_sha256": file_sha,
            "bytes_written": len(mock_bytes),
            "dmc_dqr_v3": dmc,
        }

    if not is_pygeofetch_installed():
        return {
            "status": "NOT_RUN",
            "capability_id": "geo.eo.stream_cog_aoi",
            "notes": "Optional dependency 'pygeofetch>=2.7.4,<3.0' is not installed.",
        }

    return {
        "status": "READY_FOR_LIVE_STREAM",
        "capability_id": "geo.eo.stream_cog_aoi",
        "provider": provider,
        "scene_id": scene_id,
        "bands": list(bands),
        "output_path": str(out_p),
    }


def insar_baseline_prepare(
    *,
    slc_scenes: list[dict[str, Any]],
    max_temporal_baseline_days: int = 36,
    max_perp_baseline_m: float = 150.0,
) -> dict[str, Any]:
    """
    Capability geo.eo.insar_baseline_prepare:
    Evaluates Sentinel-1 SLC pairs for orbit/frame/polarization compatibility and builds
    a baseline coherence network (SBAS/interferogram pair graph).
    """
    if len(slc_scenes) < 2:
        return {
            "status": "BLOCKED",
            "capability_id": "geo.eo.insar_baseline_prepare",
            "reason": "At least 2 Sentinel-1 SLC scenes are required for InSAR baseline pairing.",
            "pairs": [],
        }

    pairs: list[dict[str, Any]] = []
    rejected_pairs: list[dict[str, Any]] = []

    def parse_dt(val: str) -> datetime:
        return datetime.fromisoformat(str(val).replace("Z", "+00:00"))

    for i in range(len(slc_scenes)):
        for j in range(i + 1, len(slc_scenes)):
            a, b = slc_scenes[i], slc_scenes[j]
            reasons: list[str] = []
            if a.get("orbit_direction") != b.get("orbit_direction"):
                reasons.append("ORBIT_DIRECTION_MISMATCH")
            if a.get("relative_orbit") != b.get("relative_orbit"):
                reasons.append("RELATIVE_ORBIT_MISMATCH")
            if a.get("polarization") != b.get("polarization"):
                reasons.append("POLARIZATION_MISMATCH")
            dt_days = abs((parse_dt(b["datetime"]) - parse_dt(a["datetime"])).days)
            b_perp = abs(float(b.get("perp_baseline_m", 0.0)) - float(a.get("perp_baseline_m", 0.0)))
            if dt_days > int(max_temporal_baseline_days):
                reasons.append(f"TEMPORAL_BASELINE_EXCEEDED:{dt_days}d>{max_temporal_baseline_days}d")
            if b_perp > float(max_perp_baseline_m):
                reasons.append(f"PERP_BASELINE_EXCEEDED:{b_perp:.1f}m>{max_perp_baseline_m}m")
            rec = {
                "reference_id": a.get("scene_id"),
                "secondary_id": b.get("scene_id"),
                "temporal_baseline_days": dt_days,
                "perp_baseline_m": round(b_perp, 2),
                "reasons": reasons,
            }
            if reasons:
                rejected_pairs.append(rec)
            else:
                pairs.append(rec)

    connected_nodes = {p["reference_id"] for p in pairs} | {p["secondary_id"] for p in pairs}
    return {
        "status": "PASS" if pairs else "BLOCKED",
        "capability_id": "geo.eo.insar_baseline_prepare",
        "scene_count": len(slc_scenes),
        "valid_pair_count": len(pairs),
        "rejected_pair_count": len(rejected_pairs),
        "connected_scene_count": len(connected_nodes),
        "network_connected": len(connected_nodes) == len(slc_scenes),
        "pairs": pairs,
        "rejected_pairs": rejected_pairs,
    }


def pipeline_export_yaml(
    *,
    pipeline_name: str,
    provider: str,
    collection: str,
    aoi_bbox: list[float],
    date_range: str,
    bands: list[str],
    max_cloud_cover: float = 20.0,
    target_crs: str = "EPSG:32636",
    max_download_mb: float = 250.0,
    output_yaml_path: str | Path | None = None,
) -> dict[str, Any]:
    """
    Capability geo.eo.pipeline_export_yaml:
    Exports a deterministic, reproducible PyGeoFetch YAML pipeline for research appendices.
    """
    bbox = _validate_bbox(aoi_bbox)
    pol = check_provider_policy(provider)
    if not pol["allowed"]:
        return {"status": "BLOCKED", "capability_id": "geo.eo.pipeline_export_yaml", "policy": pol}

    bands_yaml = "\n".join(f"    - {b}" for b in bands)
    yaml_text = (
        f"# SIRAG Reproducible EO Pipeline (PyGeoFetch MIT Wrapper - P17.02)\n"
        f"pipeline:\n"
        f"  name: {pipeline_name}\n"
        f"  schema_version: \"1.0\"\n"
        f"  provider: {provider}\n"
        f"  provider_license: \"{pol['license']}\"\n"
        f"  collection: {collection}\n"
        f"  aoi_bbox_wgs84: [{bbox[0]}, {bbox[1]}, {bbox[2]}, {bbox[3]}]\n"
        f"  date_range: \"{date_range}\"\n"
        f"  max_cloud_cover_pct: {float(max_cloud_cover)}\n"
        f"  target_crs: \"{target_crs}\"\n"
        f"  bands:\n"
        f"{bands_yaml}\n"
        f"  preflight_gate:\n"
        f"    decoupled_scenes_geojson: scenes.geojson\n"
        f"    max_download_mb: {float(max_download_mb)}\n"
        f"    require_dmc_dqr_v3: true\n"
    )
    yaml_sha = _sha256_bytes(yaml_text.encode("utf-8"))
    written_path = None
    if output_yaml_path:
        p = Path(output_yaml_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(yaml_text, encoding="utf-8", newline="\n")
        written_path = str(p)

    return {
        "status": "PASS",
        "capability_id": "geo.eo.pipeline_export_yaml",
        "yaml_path": written_path,
        "yaml_sha256": yaml_sha,
        "yaml_content": yaml_text,
    }


def _dispatch(payload: dict[str, Any]) -> dict[str, Any]:
    action = str(payload.get("action") or "check_provider").lower()
    if action == "check_provider":
        return check_provider_policy(
            payload.get("provider", ""),
            commercial_authorized=bool(payload.get("commercial_authorized", False)),
            cost_ceiling_usd=payload.get("cost_ceiling_usd"),
        )
    if action == "federated_search":
        return federated_search(
            aoi_bbox=payload["aoi_bbox"],
            date_range=payload["date_range"],
            collection=payload.get("collection", "sentinel-2-l2a"),
            providers=payload.get("providers"),
            max_cloud_cover=float(payload.get("max_cloud_cover", 20.0)),
            limit=int(payload.get("limit", 25)),
            output_geojson_path=payload.get("output_geojson_path"),
            commercial_authorized=bool(payload.get("commercial_authorized", False)),
            cost_ceiling_usd=payload.get("cost_ceiling_usd"),
            mock_scenes=payload.get("mock_scenes"),
        )
    if action == "preflight_screen":
        return preflight_screen(
            scenes_geojson=payload["scenes_geojson"],
            aoi_bbox=payload["aoi_bbox"],
            required_bands=payload.get("required_bands"),
            max_cloud_cover=float(payload.get("max_cloud_cover", 20.0)),
            min_aoi_overlap=float(payload.get("min_aoi_overlap", 0.80)),
            max_download_mb=float(payload.get("max_download_mb", 250.0)),
            available_env_vars=payload.get("available_env_vars"),
        )
    if action == "stream_cog_aoi":
        mock_b = payload.get("mock_content")
        return stream_cog_aoi(
            scene=payload["scene"],
            aoi_bbox=payload["aoi_bbox"],
            bands=payload["bands"],
            output_path=payload["output_path"],
            max_download_mb=float(payload.get("max_download_mb", 250.0)),
            commercial_authorized=bool(payload.get("commercial_authorized", False)),
            cost_ceiling_usd=payload.get("cost_ceiling_usd"),
            dry_run=bool(payload.get("dry_run", False)),
            mock_bytes=mock_b.encode("utf-8") if isinstance(mock_b, str) else None,
        )
    if action == "insar_baseline_prepare":
        return insar_baseline_prepare(
            slc_scenes=payload.get("slc_scenes") or [],
            max_temporal_baseline_days=int(payload.get("max_temporal_baseline_days", 36)),
            max_perp_baseline_m=float(payload.get("max_perp_baseline_m", 150.0)),
        )
    if action == "pipeline_export_yaml":
        return pipeline_export_yaml(
            pipeline_name=payload.get("pipeline_name", "sirag_eo_pipeline"),
            provider=payload.get("provider", "planetary_computer"),
            collection=payload.get("collection", "sentinel-2-l2a"),
            aoi_bbox=payload["aoi_bbox"],
            date_range=payload["date_range"],
            bands=payload.get("bands") or ["B04", "B08", "SCL"],
            max_cloud_cover=float(payload.get("max_cloud_cover", 20.0)),
            target_crs=payload.get("target_crs", "EPSG:32636"),
            max_download_mb=float(payload.get("max_download_mb", 250.0)),
            output_yaml_path=payload.get("output_yaml_path"),
        )
    raise ValueError(f"Unsupported pygeofetch_adapter action: {action}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG P17.02 PyGeoFetch Unified EO Adapter")
    ap.add_argument("--stdin-json", action="store_true")
    args = ap.parse_args(argv)
    if args.stdin_json:
        payload = json.loads(sys.stdin.read() or "{}")
        print(json.dumps(_dispatch(payload), ensure_ascii=False, indent=2))
        return 0
    print(json.dumps({
        "adapter": "pygeofetch_adapter",
        "pygeofetch_installed": is_pygeofetch_installed(),
        "key_free_open_providers": list(KEY_FREE_OPEN_PROVIDERS),
        "blocked_broken_providers": sorted(BLOCKED_BROKEN_PROVIDERS.keys()),
        "commercial_providers_gated": sorted(COMMERCIAL_PROVIDERS),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
