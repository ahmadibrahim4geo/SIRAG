# -*- coding: utf-8 -*-
"""
SIRAG Phase 16 (P16.33) — Geodetic Precision, Vertical Datum, Dynamic Epoch,
Axis-Order, Antimeridian & Survey Control Validation.
"""
from __future__ import annotations

import math
import re
from typing import Any


DMS_RE = re.compile(
    r"^\s*([+-]?\d{1,3})\s*[°d\s]\s*(\d{1,2})\s*['m\s]\s*(\d{1,2}(?:\.\d+)?)\s*[\"s]?\s*([NSEWnsew])?\s*$"
)


def parse_dms_or_dd(value: str | float | int, *, hemisphere_axis: str = "lat") -> float:
    """Parse DD or DMS string strictly, guarding hemisphere sign errors."""
    if isinstance(value, (int, float)):
        val = float(value)
        if not math.isfinite(val):
            raise ValueError("Non-finite coordinate")
        limit = 90.0 if hemisphere_axis == "lat" else 180.0
        if abs(val) > limit:
            raise ValueError(f"Coordinate {val} exceeds +/-{limit}")
        return val
    s = str(value).strip()
    m = DMS_RE.match(s)
    if m:
        deg, mins, secs, hemi = int(m.group(1)), int(m.group(2)), float(m.group(3)), (m.group(4) or "").upper()
        if mins >= 60 or secs >= 60:
            raise ValueError(f"Invalid DMS minutes/seconds in '{s}'")
        if deg < 0 and hemi:
            raise ValueError("Ambiguous signed degrees with explicit hemisphere letter")
        sign = -1.0 if (deg < 0 or hemi in ("S", "W")) else 1.0
        val = sign * (abs(deg) + mins / 60.0 + secs / 3600.0)
        limit = 90.0 if hemisphere_axis == "lat" else 180.0
        if abs(val) > limit:
            raise ValueError(f"DMS coordinate {val} exceeds +/-{limit}")
        return val
    try:
        val = float(s)
    except ValueError as exc:
        raise ValueError(f"Unparseable coordinate: '{s}'") from exc
    return parse_dms_or_dd(val, hemisphere_axis=hemisphere_axis)


def inspect_crs_transformation(
    source_crs: str,
    target_crs: str,
    *,
    required_accuracy_m: float | None = None,
    epoch_source: float | None = None,
    epoch_target: float | None = None,
    allow_ballpark: bool = False,
    vertical_transform_requested: bool = False,
) -> dict[str, Any]:
    """Inspect pyproj CRS transformation pipeline, axis order, area of use, grids & accuracy."""
    from pyproj import CRS
    from pyproj.transformer import TransformerGroup

    src = CRS.from_user_input(source_crs)
    dst = CRS.from_user_input(target_crs)
    if src.is_compound != dst.is_compound and not vertical_transform_requested:
        return {
            "status": "BLOCKED_VERTICAL_DATUM_MISMATCH",
            "allowed": False,
            "reason": "Compound (3D/vertical) vs 2D CRS mismatch without explicit vertical_transform_requested=True.",
        }
    if (epoch_source != epoch_target) and (epoch_source is None or epoch_target is None):
        return {
            "status": "BLOCKED_INCOMPLETE_EPOCH",
            "allowed": False,
            "reason": "Time-dependent transformation requires both epoch_source and epoch_target.",
        }

    tg = TransformerGroup(src, dst, always_xy=True)
    missing_grids = [
        {"name": g.name, "url": g.url, "direct_download": g.direct_download}
        for op in tg.unavailable_operations
        for g in getattr(op, "grids", ())
    ]
    best = tg.transformers[0] if tg.transformers else None
    accuracy = getattr(best, "accuracy", None) if best else None
    same_datum = bool(src.datum is not None and dst.datum is not None and src.datum == dst.datum)
    desc_ballpark = bool(best is None or "ballpark" in (best.description or "").lower())
    unknown_cross_datum = (not same_datum) and (accuracy is None or accuracy < 0)
    is_ballpark = desc_ballpark or unknown_cross_datum
    if same_datum and not is_ballpark and (accuracy is None or accuracy < 0):
        accuracy = 0.0

    if is_ballpark and not allow_ballpark:
        return {
            "status": "BLOCKED_BALLPARK_OR_MISSING_GRID",
            "allowed": False,
            "source_crs": src.to_string(),
            "target_crs": dst.to_string(),
            "missing_grids": missing_grids,
            "accuracy_m": accuracy,
            "reason": "High-accuracy datum/grid operation unavailable offline (ballpark fallback blocked).",
        }
    if required_accuracy_m is not None and (accuracy is None or accuracy > required_accuracy_m):
        return {
            "status": "BLOCKED_INSUFFICIENT_ACCURACY",
            "allowed": False,
            "accuracy_m": accuracy,
            "required_accuracy_m": required_accuracy_m,
            "missing_grids": missing_grids,
            "reason": f"Transformation accuracy {accuracy}m exceeds required {required_accuracy_m}m.",
        }

    return {
        "status": "TRANSFORM_QUALIFIED",
        "allowed": True,
        "source_crs": src.to_string(),
        "target_crs": dst.to_string(),
        "source_axis_units": [a.unit_name for a in src.axis_info],
        "target_axis_units": [a.unit_name for a in dst.axis_info],
        "pipeline_description": best.description if best else None,
        "proj_pipeline": best.to_proj4() if hasattr(best, "to_proj4") else str(best),
        "accuracy_m": accuracy,
        "is_ballpark": is_ballpark,
        "missing_grids": missing_grids,
        "z_preserved": not vertical_transform_requested,
        "epoch_source": epoch_source,
        "epoch_target": epoch_target,
    }


def transform_points_with_control_qa(
    points_xyz: list[list[float]],
    source_crs: str,
    target_crs: str,
    *,
    control_points: list[dict[str, Any]] | None = None,
    max_control_rmse_m: float = 0.05,
    required_accuracy_m: float | None = None,
    allow_ballpark: bool = False,
    vertical_transform_requested: bool = False,
) -> dict[str, Any]:
    """Transform XYZ coordinates preserving Z when 2D transform requested, and check independent QA control points."""
    from pyproj import Transformer

    qual = inspect_crs_transformation(
        source_crs,
        target_crs,
        required_accuracy_m=required_accuracy_m,
        allow_ballpark=allow_ballpark,
        vertical_transform_requested=vertical_transform_requested,
    )
    if not qual["allowed"]:
        return qual

    tr = Transformer.from_crs(source_crs, target_crs, always_xy=True)
    transformed = []
    for pt in points_xyz:
        x, y = float(pt[0]), float(pt[1])
        has_z = len(pt) >= 3 and pt[2] is not None
        if has_z and vertical_transform_requested:
            nx, ny, nz = tr.transform(x, y, float(pt[2]))
            transformed.append([nx, ny, nz])
        elif has_z:
            nx, ny = tr.transform(x, y)
            transformed.append([nx, ny, float(pt[2])])  # Preserve Z untouched!
        else:
            nx, ny = tr.transform(x, y)
            transformed.append([nx, ny])

    control_qa = None
    if control_points:
        errs = []
        for cp in control_points:
            ox, oy = tr.transform(float(cp["src"][0]), float(cp["src"][1]))
            ex, ey = float(cp["expected"][0]), float(cp["expected"][1])
            errs.append(math.hypot(ox - ex, oy - ey))
        rmse = math.sqrt(sum(e * e for e in errs) / len(errs))
        if rmse > max_control_rmse_m:
            return {
                "status": "BLOCKED_CONTROL_RMSE_EXCEEDED",
                "allowed": False,
                "control_rmse_m": rmse,
                "max_control_rmse_m": max_control_rmse_m,
            }
        control_qa = {"count": len(errs), "rmse_m": rmse, "max_error_m": max(errs)}

    return {
        "status": "TRANSFORMED_VERIFIED",
        "allowed": True,
        "qualification": qual,
        "transformed_points": transformed,
        "control_qa": control_qa,
    }


def detect_antimeridian_crossing(lon_coords: list[float]) -> bool:
    """Detect whether a polygon/polyline crosses the +/-180 antimeridian."""
    for a, b in zip(lon_coords, lon_coords[1:]):
        if abs(float(a) - float(b)) > 180.0:
            return True
    return False


if __name__ == "__main__":
    import argparse
    import json
    import sys

    ap = argparse.ArgumentParser()
    ap.add_argument("--inspect-stdin", action="store_true")
    args = ap.parse_args()
    if args.inspect_stdin:
        payload = json.loads(sys.stdin.read())
        res = inspect_crs_transformation(
            payload["source_crs"],
            payload["target_crs"],
            required_accuracy_m=payload.get("required_accuracy_m"),
            allow_ballpark=bool(payload.get("allow_ballpark", False)),
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
