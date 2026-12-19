# -*- coding: utf-8 -*-
"""SIRAG EO Calibration, Classification Accuracy, Object-Detection GSD/Cleaning/Scoring & GIS Tool Wrapper (S5).

Implements:
  - Sentinel-2 L2A Processing Baseline 04.00+ offset detector & calibrated NDVI
    with SCL cloud masking and NIR water physical sanity check (no double-offset).
  - Classification accuracy assessment (confusion matrix, OA, Kappa, PA, UA).
  - Object-detection GSD gate (3-5 px detection, >=10 px clean outlines),
    basemap & VLM counter prohibition, AGPL license warning.
  - Tile-overlap detection deduplication (IoU) and 1-to-1 Precision/Recall/F1
    scoring in pure Python 3.9+ stdlib (no required GeoPandas dependency).
  - Parameterized ArcGIS Pro (.pyt) & QGIS Processing Script wrapper generator
    for SIRAG's `research-tool-generation` skill.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from typing import Any

try:
    from scripts.crs_measurement_guard import check_measurement_crs
except ImportError:
    from crs_measurement_guard import check_measurement_crs

_SCL_MASK_CODES = {0, 1, 3, 8, 9, 10, 11}  # NoData, saturated, shadow, cloud med/high, cirrus, snow/ice

_GSD_REFERENCE_M = {
    "car": {"typical_min_m": 1.8, "max_gsd_m": 0.3, "usable_sources": ["aerial orthophoto", "drone"]},
    "solar_panel": {"typical_min_m": 1.0, "max_gsd_m": 0.3, "usable_sources": ["aerial orthophoto", "drone"]},
    "tree_crown": {"typical_min_m": 3.0, "max_gsd_m": 0.5, "usable_sources": ["aerial orthophoto", "drone", "VHR satellite"]},
    "building": {"typical_min_m": 8.0, "max_gsd_m": 0.5, "usable_sources": ["aerial orthophoto", "VHR satellite (1m for large buildings only)"]},
    "swimming_pool": {"typical_min_m": 4.0, "max_gsd_m": 0.5, "usable_sources": ["aerial orthophoto", "drone"]},
    "ship_large": {"typical_min_m": 10.0, "max_gsd_m": 3.0, "usable_sources": ["VHR satellite", "Sentinel-1/2 for very large vessels only"]},
    "field_or_water_body": {"typical_min_m": 100.0, "max_gsd_m": 10.0, "usable_sources": ["Sentinel-2 L2A", "Landsat C2 L2"]},
}

_FORBIDDEN_BASEMAPS = {"google_basemap", "bing_basemap", "esri_basemap", "mapbox_basemap"}


def check_sentinel2_offset(stac_meta: dict[str, Any]) -> dict[str, Any]:
    """Decide exact Sentinel-2 L2A reflectance formula from STAC item/properties metadata."""
    props = stac_meta.get("properties") if isinstance(stac_meta.get("properties"), dict) else stac_meta
    collection = str(stac_meta.get("collection") or props.get("collection") or "").lower()
    baseline_raw = str(props.get("s2:processing_baseline") or props.get("processing_baseline") or "").strip()
    dt_str = str(props.get("datetime") or props.get("date") or "").strip()
    already_float = bool(props.get("already_reflectance") is True or "harmonized" in collection)

    if already_float:
        return {
            "formula": "DN / 10000 (or identity if already 0..1 float)",
            "offset": 0,
            "scale": 10000,
            "baseline": baseline_raw or "harmonized",
            "apply_pb04_offset": False,
            "warning": "Do NOT subtract 1000 from already-harmonized or float reflectance collections.",
        }

    pb_num = None
    if baseline_raw:
        try:
            pb_num = float(baseline_raw)
        except ValueError:
            pb_num = None

    is_pb04_plus = (pb_num is not None and pb_num >= 4.0) or (pb_num is None and dt_str >= "2022-01-25")
    if is_pb04_plus:
        return {
            "formula": "(DN - 1000) / 10000",
            "offset": -1000,
            "scale": 10000,
            "baseline": baseline_raw or ">=04.00 (by date >= 2022-01-25)",
            "apply_pb04_offset": True,
            "scl_mask_codes": sorted(_SCL_MASK_CODES),
        }
    return {
        "formula": "DN / 10000",
        "offset": 0,
        "scale": 10000,
        "baseline": baseline_raw or "<04.00",
        "apply_pb04_offset": False,
        "scl_mask_codes": sorted(_SCL_MASK_CODES),
    }


def compute_ndvi_calibrated(
    red: float,
    nir: float,
    *,
    baseline: str = "04.00",
    already_reflectance: bool = False,
    scl_code: int | None = 4,
) -> dict[str, Any]:
    if scl_code is not None and int(scl_code) in _SCL_MASK_CODES:
        return {"valid": False, "masked_reason": f"SCL={scl_code} (cloud/shadow/NoData/snow)", "red_refl": None, "nir_refl": None, "ndvi": None}
    if not already_reflectance and (red == 0 or nir == 0):
        return {"valid": False, "masked_reason": "DN=0 is NoData", "red_refl": None, "nir_refl": None, "ndvi": None}

    if already_reflectance:
        r_ref, n_ref = float(red), float(nir)
        offset_applied = 0
    else:
        meta = check_sentinel2_offset({"s2:processing_baseline": baseline})
        offset_applied = meta["offset"]
        r_ref = (float(red) + offset_applied) / float(meta["scale"])
        n_ref = (float(nir) + offset_applied) / float(meta["scale"])

    denom = n_ref + r_ref
    if abs(denom) < 1e-12:
        return {"valid": False, "masked_reason": "Zero denominator (NIR + Red == 0)", "red_refl": r_ref, "nir_refl": n_ref, "ndvi": None}
    ndvi = (n_ref - r_ref) / denom
    return {
        "valid": True,
        "offset_applied": offset_applied,
        "red_refl": round(r_ref, 6),
        "nir_refl": round(n_ref, 6),
        "ndvi": round(ndvi, 6),
    }


def check_nir_physical_sanity(water_nir_median: float | None = None, veg_nir_median: float | None = None) -> dict[str, Any]:
    alerts = []
    if water_nir_median is not None and float(water_nir_median) > 0.1:
        alerts.append(f"Clear-water NIR median ({water_nir_median}) > 0.10: likely missing Sentinel-2 PB 04.00 (-1000) offset.")
    if veg_nir_median is not None and not (0.2 <= float(veg_nir_median) <= 0.75):
        alerts.append(f"Dense vegetation NIR median ({veg_nir_median}) outside typical 0.30-0.50 range; verify DN scaling.")
    return {"sane": len(alerts) == 0, "alerts": alerts}


def classification_accuracy(y_true: list[Any], y_pred: list[Any]) -> dict[str, Any]:
    if not y_true or len(y_true) != len(y_pred):
        raise ValueError("Non-empty equal-length y_true and y_pred lists required")
    labels = sorted(set(y_true) | set(y_pred), key=str)
    n = len(y_true)
    cm: dict[str, dict[str, int]] = {str(a): {str(b): 0 for b in labels} for a in labels}
    for t, p in zip(y_true, y_pred):
        cm[str(t)][str(p)] += 1

    correct = sum(cm[str(c)][str(c)] for c in labels)
    oa = correct / n
    pe = sum(
        (sum(cm[str(c)].values()) / n) * (sum(cm[str(r)][str(c)] for r in labels) / n)
        for c in labels
    )
    kappa = (oa - pe) / (1.0 - pe) if abs(1.0 - pe) > 1e-12 else None

    per_class = {}
    for c in labels:
        sc = str(c)
        row_sum = sum(cm[sc].values())
        col_sum = sum(cm[str(r)][sc] for r in labels)
        tp = cm[sc][sc]
        per_class[sc] = {
            "support": row_sum,
            "producers_accuracy": round(tp / row_sum, 4) if row_sum else None,
            "users_accuracy": round(tp / col_sum, 4) if col_sum else None,
        }
    return {
        "schema_version": "1.0",
        "samples": n,
        "overall_accuracy": round(oa, 4),
        "cohen_kappa": round(kappa, 4) if kappa is not None else None,
        "per_class": per_class,
        "confusion_matrix": cm,
    }


def check_object_detection_gsd(
    object_type: str,
    image_gsd_m: float,
    *,
    object_min_size_m: float | None = None,
    source_kind: str = "orthophoto",
    model_kind: str = "pretrained_detector",
    model_license: str = "MIT",
) -> dict[str, Any]:
    gsd = float(image_gsd_m)
    if gsd <= 0:
        raise ValueError("image_gsd_m must be > 0")
    ref = _GSD_REFERENCE_M.get(object_type.lower())
    min_dim = float(object_min_size_m) if object_min_size_m is not None else (ref["typical_min_m"] if ref else None)
    issues: list[str] = []
    status = "SUITABLE_FOR_DETECTION"

    if source_kind.lower() in _FORBIDDEN_BASEMAPS:
        status = "BLOCKED_BASEMAP_TOS"
        issues.append(f"Source '{source_kind}' is a commercial basemap tile; terms forbid analysis and capture date is unknown.")
    if model_kind.lower() in ("vlm", "vlm_counter", "chat_vlm"):
        status = "BLOCKED_UNRELIABLE_VLM_COUNTER"
        issues.append("General vision-language models are unreliable overhead object counters (GEOBench-VLM ICCV 2025 best ~41.7%); use triage only.")
    if "agpl" in str(model_license or "").lower():
        issues.append("AGPL-3.0 detector (e.g., Ultralytics YOLO) is incompatible with MIT core distribution; prefer MIT/Apache-2.0 options (geoai-py, samgeo, torchgeo, Detectron2).")

    px_across = (min_dim / gsd) if min_dim is not None else None
    if px_across is not None:
        if px_across < 3.0:
            if status == "SUITABLE_FOR_DETECTION":
                status = "UNSUITABLE_RESOLUTION_TOO_COARSE"
            issues.append(f"Target spans only {px_across:.2f} pixels (minimum 3-5 pixels needed for detection, >=10 for clean outlines). Never upsample to fake detail.")
        elif px_across < 10.0 and status == "SUITABLE_FOR_DETECTION":
            status = "DETECTION_POSSIBLE_OUTLINES_COARSE"
            issues.append(f"Target spans {px_across:.2f} pixels (enough for detection/points, below 10 pixels recommended for clean polygon outlines).")

    return {
        "schema_version": "1.0",
        "object_type": object_type,
        "image_gsd_m": gsd,
        "object_min_size_m": min_dim,
        "pixels_across_target": round(px_across, 2) if px_across is not None else None,
        "status": status,
        "issues": issues,
        "recommended_sources": ref["usable_sources"] if ref else ["Verify imagery GSD <= target_min_size / 5"],
        "alternative_suggestion": "Consider fractional cover / area percentage estimation if imagery is too coarse for individual counts." if status == "UNSUITABLE_RESOLUTION_TOO_COARSE" else None,
    }


def bbox_iou(b1: list[float] | tuple[float, ...], b2: list[float] | tuple[float, ...]) -> float:
    x1 = max(float(b1[0]), float(b2[0]))
    y1 = max(float(b1[1]), float(b2[1]))
    x2 = min(float(b1[2]), float(b2[2]))
    y2 = min(float(b1[3]), float(b2[3]))
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    if inter <= 0.0:
        return 0.0
    a1 = max(0.0, float(b1[2]) - float(b1[0])) * max(0.0, float(b1[3]) - float(b1[1]))
    a2 = max(0.0, float(b2[2]) - float(b2[0])) * max(0.0, float(b2[3]) - float(b2[1]))
    union = a1 + a2 - inter
    return inter / union if union > 0 else 0.0


def clean_tile_detections(
    detections: list[dict[str, Any]],
    *,
    crs: str = "EPSG:32636",
    iou_threshold: float = 0.5,
    min_area_m2: float = 1.0,
) -> dict[str, Any]:
    crs_chk = check_measurement_crs(crs, operation="area")
    if not crs_chk["safe_for_metric_measurement"]:
        return {"status": "BLOCKED_UNSAFE_CRS", "crs_check": crs_chk, "kept": [], "removed": []}

    valid_items = []
    removed = []
    for idx, d in enumerate(detections):
        did = str(d.get("id") or f"det_{idx + 1}")
        box = d.get("bbox")
        if not isinstance(box, (list, tuple)) or len(box) != 4 or box[2] <= box[0] or box[3] <= box[1]:
            removed.append({"id": did, "reason": "INVALID_GEOMETRY_BBOX"})
            continue
        area = (float(box[2]) - float(box[0])) * (float(box[3]) - float(box[1]))
        if area < float(min_area_m2):
            removed.append({"id": did, "reason": f"BELOW_MIN_AREA({area:.2f}<{min_area_m2})"})
            continue
        valid_items.append({**d, "id": did, "area_m2": round(area, 4), "score": float(d.get("score", 1.0)), "class": str(d.get("class", "object"))})

    # Greedy NMS per class (highest score kept; tile-edge duplicates removed with provenance)
    valid_items.sort(key=lambda x: (-x["score"], x["id"]))
    kept: list[dict[str, Any]] = []
    for cand in valid_items:
        dup_of = None
        for prev in kept:
            if prev["class"] == cand["class"] and bbox_iou(prev["bbox"], cand["bbox"]) >= iou_threshold:
                dup_of = prev["id"]
                break
        if dup_of:
            removed.append({"id": cand["id"], "reason": f"TILE_OVERLAP_DUPLICATE_OF:{dup_of}", "iou_threshold": iou_threshold})
        else:
            kept.append(cand)

    return {
        "schema_version": "1.0",
        "status": "CLEANED",
        "crs": crs,
        "raw_count": len(detections),
        "kept_count": len(kept),
        "removed_count": len(removed),
        "kept": kept,
        "removed": removed,
    }


def score_detections(
    predictions: list[dict[str, Any]],
    references: list[dict[str, Any]] | None,
    *,
    iou_threshold: float = 0.5,
) -> dict[str, Any]:
    if not references:
        return {
            "schema_version": "1.0",
            "status": "UNVALIDATED_CANDIDATE_COUNT",
            "candidate_count": len(predictions),
            "tp": None,
            "fp": None,
            "fn": None,
            "precision": None,
            "recall": None,
            "f1": None,
            "note": "No independent reference sample supplied; count is an unvalidated candidate count only.",
        }
    preds_sorted = sorted(predictions, key=lambda x: (-float(x.get("score", 1.0)), str(x.get("id", ""))))
    matched_refs: set[int] = set()
    tp = 0
    for pred in preds_sorted:
        pcls = str(pred.get("class", "object"))
        best_iou, best_j = 0.0, -1
        for j, ref in enumerate(references):
            if j in matched_refs:
                continue
            if str(ref.get("class", "object")) != pcls:
                continue
            ov = bbox_iou(pred["bbox"], ref["bbox"])
            if ov >= iou_threshold and ov > best_iou:
                best_iou, best_j = ov, j
        if best_j >= 0:
            matched_refs.add(best_j)
            tp += 1
    fp = len(preds_sorted) - tp
    fn = len(references) - tp
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    return {
        "schema_version": "1.0",
        "status": "SCORED_AGAINST_REFERENCE",
        "iou_threshold": iou_threshold,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(prec, 6),
        "recall": round(rec, 6),
        "f1": round(f1, 6),
    }


def generate_gis_tool_wrapper(tool_name: str, description: str, script_rel_path: str, *, target: str = "arcgis_pyt") -> dict[str, Any]:
    """Generate a reusable ArcGIS Pro (.pyt) or QGIS Processing wrapper around a SIRAG research script."""
    safe_cls = re.sub(r"[^A-Za-z0-9]", "", tool_name.title()) or "SiragTool"
    if target == "arcgis_pyt":
        code = f'''# -*- coding: utf-8 -*-
"""Auto-generated SIRAG ArcGIS Pro Python Toolbox wrapper (`{safe_cls}`).
Status: NOT_RUN inside ArcGIS Pro until validated in an authorized ArcGIS Pro host.
"""
import json, subprocess, sys
import arcpy  # Available inside ArcGIS Pro runtime only


class Toolbox:
    def __init__(self):
        self.label = "SIRAG Research Tools"
        self.alias = "sirag_tools"
        self.tools = [{safe_cls}]


class {safe_cls}:
    def __init__(self):
        self.label = {tool_name!r}
        self.description = {description!r}

    def getParameterInfo(self):
        p_in = arcpy.Parameter(displayName="Input JSON/Dataset", name="input_path", datatype="DEFile", parameterType="Required", direction="Input")
        p_out = arcpy.Parameter(displayName="Output Folder", name="output_dir", datatype="DEFolder", parameterType="Required", direction="Input")
        return [p_in, p_out]

    def execute(self, parameters, messages):
        payload = {{"input_path": parameters[0].valueAsText, "output_dir": parameters[1].valueAsText}}
        res = subprocess.run([sys.executable, {script_rel_path!r}, "--stdin-json"], input=json.dumps(payload), text=True, capture_output=True, check=False)
        messages.addMessage(res.stdout or res.stderr)
'''
        ext = ".pyt"
    elif target == "qgis_processing":
        code = f'''# -*- coding: utf-8 -*-
"""Auto-generated SIRAG QGIS Processing Script wrapper (`{safe_cls}`).
Status: NOT_RUN inside QGIS until validated in an authorized QGIS runtime.
"""
import json, subprocess, sys
from qgis.core import QgsProcessingAlgorithm, QgsProcessingParameterFile, QgsProcessingParameterFolderDestination


class {safe_cls}Algorithm(QgsProcessingAlgorithm):
    def name(self): return {safe_cls.lower()!r}
    def displayName(self): return {tool_name!r}
    def shortHelpString(self): return {description!r}
    def createInstance(self): return {safe_cls}Algorithm()
    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterFile("INPUT", "Input File"))
        self.addParameter(QgsProcessingParameterFolderDestination("OUTPUT", "Output Folder"))
    def processAlgorithm(self, parameters, context, feedback):
        payload = {{"input_path": self.parameterAsFile(parameters, "INPUT", context), "output_dir": self.parameterAsString(parameters, "OUTPUT", context)}}
        res = subprocess.run([sys.executable, {script_rel_path!r}, "--stdin-json"], input=json.dumps(payload), text=True, capture_output=True, check=False)
        feedback.pushInfo(res.stdout or res.stderr)
        return {{"OUTPUT": payload["output_dir"]}}
'''
        ext = ".py"
    else:
        raise ValueError(f"Unsupported GIS tool target: {target}")

    return {
        "schema_version": "1.0",
        "target": target,
        "suggested_filename": f"{safe_cls.lower()}{ext}",
        "execution_status": "NOT_RUN",
        "code": code,
        "limitations": "Generated wrapper has NOT been executed inside ArcGIS Pro / QGIS; verify in target desktop runtime before operational use.",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG EO Calibration & Detection Engine")
    ap.add_argument("--stdin-json", action="store_true")
    args = ap.parse_args(argv)
    if args.stdin_json:
        p = json.loads(sys.stdin.read() or "{}")
        act = p.get("action")
        if act == "s2_offset":
            res = check_sentinel2_offset(p.get("stac_meta") or {})
        elif act == "ndvi":
            res = compute_ndvi_calibrated(float(p["red"]), float(p["nir"]), baseline=str(p.get("baseline", "04.00")), already_reflectance=bool(p.get("already_reflectance")), scl_code=p.get("scl_code", 4))
        elif act == "accuracy":
            res = classification_accuracy(p.get("y_true") or [], p.get("y_pred") or [])
        elif act == "gsd_gate":
            res = check_object_detection_gsd(str(p.get("object_type", "")), float(p["image_gsd_m"]), object_min_size_m=p.get("object_min_size_m"), source_kind=str(p.get("source_kind", "orthophoto")), model_kind=str(p.get("model_kind", "pretrained_detector")), model_license=str(p.get("model_license", "MIT")))
        elif act == "clean_detections":
            res = clean_tile_detections(p.get("detections") or [], crs=str(p.get("crs", "EPSG:32636")), iou_threshold=float(p.get("iou_threshold", 0.5)), min_area_m2=float(p.get("min_area_m2", 1.0)))
        elif act == "score_detections":
            res = score_detections(p.get("predictions") or [], p.get("references"), iou_threshold=float(p.get("iou_threshold", 0.5)))
        elif act == "gis_tool_wrapper":
            res = generate_gis_tool_wrapper(str(p.get("tool_name", "SIRAG Tool")), str(p.get("description", "")), str(p.get("script_rel_path", "scripts/ecmwf_climate_adapter.py")), target=str(p.get("target", "arcgis_pyt")))
        else:
            raise ValueError(f"Unsupported eo_calibration_and_detection action: {act}")
        print(json.dumps(res, ensure_ascii=False))
        return 0
    ap.error("Use --stdin-json")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
