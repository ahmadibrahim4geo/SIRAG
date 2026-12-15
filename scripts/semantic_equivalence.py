# -*- coding: utf-8 -*-
"""
SIRAG Phase 16 (P16.32) — Semantic Fingerprints & Cross-Engine Differential Equivalence.

Prevents false cross-engine equivalence (e.g., planar vs geodesic buffer, D8 vs MFD,
different IDW powers or resampling kernels), computes independent vector/raster diff metrics,
and explicitly records shared GEOS/GDAL/PROJ dependencies.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any


FINGERPRINT_FIELDS = (
    "operation",
    "algorithm",
    "planar_or_geodesic",
    "edge_handling",
    "tolerance",
    "tolerance_units",
    "nodata_policy",
    "geometry_type",
    "units",
    "boundary_rule",
    "resampling",
    "tie_breaking",
    "seed",
    "output_type",
)


def build_semantic_fingerprint(spec: dict[str, Any]) -> dict[str, Any]:
    fp = {k: spec.get(k) for k in FINGERPRINT_FIELDS}
    fp["shared_stack"] = sorted(set(spec.get("shared_stack") or []))
    fp["fingerprint_sha256"] = hashlib.sha256(
        json.dumps(fp, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return fp


def check_semantic_compatibility(fp_a: dict[str, Any], fp_b: dict[str, Any]) -> dict[str, Any]:
    """Compare two engine capability fingerprints; reject silent non-equivalent fallback."""
    critical_fields = ("operation", "algorithm", "planar_or_geodesic", "edge_handling", "tolerance_units", "geometry_type", "units", "nodata_policy", "resampling", "boundary_rule", "output_type")
    mismatches = []
    for k in critical_fields:
        va, vb = fp_a.get(k), fp_b.get(k)
        if va != vb:
            mismatches.append({"field": k, "engine_a": va, "engine_b": vb})

    shared = sorted(set(fp_a.get("shared_stack") or []) & set(fp_b.get("shared_stack") or []))
    if mismatches:
        return {
            "status": "NON_EQUIVALENT",
            "equivalent": False,
            "silent_fallback_allowed": False,
            "mismatches": mismatches,
            "shared_underlying_dependencies": shared,
            "independent_proof_grade": "NOT_EQUIVALENT",
        }
    return {
        "status": "SEMANTICALLY_EQUIVALENT",
        "equivalent": True,
        "silent_fallback_allowed": False,
        "mismatches": [],
        "shared_underlying_dependencies": shared,
        "independent_proof_grade": "SHARED_LIBRARY_CONVERGENCE" if shared else "INDEPENDENT_ENGINE_CONVERGENCE",
    }


def compare_vector_geometries(geom_a, geom_b, *, area_tol: float = 1e-3, hausdorff_tol: float = 1e-3) -> dict[str, Any]:
    """Compute topology-aware vector equivalence (symmetric difference & Hausdorff, not raw file hash)."""
    valid_a = bool(geom_a.is_valid)
    valid_b = bool(geom_b.is_valid)
    sym_diff_area = float(geom_a.symmetric_difference(geom_b).area)
    hausdorff = float(geom_a.hausdorff_distance(geom_b))
    area_a = float(geom_a.area)
    area_b = float(geom_b.area)
    area_delta = abs(area_a - area_b)
    passed = valid_a and valid_b and sym_diff_area <= area_tol and hausdorff <= hausdorff_tol
    return {
        "status": "EQUIVALENT" if passed else "DIVERGENT",
        "passed": passed,
        "valid_a": valid_a,
        "valid_b": valid_b,
        "area_a": area_a,
        "area_b": area_b,
        "area_abs_diff": area_delta,
        "symmetric_difference_area": sym_diff_area,
        "hausdorff_distance": hausdorff,
        "tolerances": {"area_tol": area_tol, "hausdorff_tol": hausdorff_tol},
    }


def compare_raster_arrays(arr_a: np.ndarray, arr_b: np.ndarray, *, nodata: float | None = None, rmse_tol: float = 1e-6, max_tol: float = 1e-5) -> dict[str, Any]:
    """Compare two raster grids separating NoData mask XOR from valid-cell MAE/RMSE/Max."""
    import numpy as np
    a = np.asarray(arr_a, dtype=np.float64)
    b = np.asarray(arr_b, dtype=np.float64)
    if a.shape != b.shape:
        return {"status": "SHAPE_MISMATCH", "passed": False, "shape_a": list(a.shape), "shape_b": list(b.shape)}

    mask_a = ~np.isfinite(a) if nodata is None or math.isnan(nodata) else (~np.isfinite(a) | (a == nodata))
    mask_b = ~np.isfinite(b) if nodata is None or math.isnan(nodata) else (~np.isfinite(b) | (b == nodata))
    mask_xor = int(np.sum(mask_a ^ mask_b))
    both_valid = ~(mask_a | mask_b)
    valid_count = int(np.sum(both_valid))

    if valid_count == 0:
        return {"status": "NO_VALID_OVERLAP", "passed": mask_xor == 0, "mask_xor_cells": mask_xor, "valid_cells": 0}

    diff = np.abs(a[both_valid] - b[both_valid])
    mae = float(np.mean(diff))
    rmse = float(np.sqrt(np.mean(diff ** 2)))
    max_abs = float(np.max(diff))
    passed = (mask_xor == 0) and (rmse <= rmse_tol) and (max_abs <= max_tol)
    return {
        "status": "EQUIVALENT" if passed else "DIVERGENT",
        "passed": passed,
        "valid_cells": valid_count,
        "mask_xor_cells": mask_xor,
        "mae": mae,
        "rmse": rmse,
        "max_abs_diff": max_abs,
        "tolerances": {"rmse_tol": rmse_tol, "max_tol": max_tol},
    }
