#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SIRAG Phase 17 (P17.04) — Clean-Room Geospatial Post-Run Validator & Data Smells Auditor.

Provides deterministic, stdlib-only spatial preflight ("data smells" & analysis readiness)
and 5-axis quantitative post-run validation:
  1. count_delta            (zero output, unexpected explosion/collapse)
  2. extent_and_crs         (CRS drift, unit drift, disjoint/collapsed extent)
  3. null_and_id_spikes     (NULL spikes > threshold, key uniqueness collapse)
  4. geometry_sanity        (empty geometries, invalid/self-intersections, sliver ratio)
  5. schema_and_domain_drift(missing required fields, type drift, lost coded domains)

Returns standardized verdict (PASS | WARN | FAIL), confidence_score (0..100),
numeric anomalies, limitations for DC-xxx linkage, next_actions, and SHA-256 receipt.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

GEOGRAPHIC_CRS_RE = re.compile(r"EPSG:4326|EPSG:4269|WGS\s*84|NAD\s*83|CRS:84|geographic", re.IGNORECASE)
GENERIC_FIELD_RE = re.compile(r"^(?:Field\d+|F\d+|OBJECTID_\d+|FID_\d+|Unnamed:\s*\d+)$", re.IGNORECASE)
SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}


def _sha256_canonical(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _is_nonblank(val: Any) -> bool:
    return isinstance(val, str) and bool(val.strip())


def _is_geographic_crs(crs: Any) -> bool:
    return _is_nonblank(crs) and bool(GEOGRAPHIC_CRS_RE.search(str(crs)))


def _bboxes_overlap(b1: Any, b2: Any) -> bool | None:
    if not (isinstance(b1, (list, tuple)) and isinstance(b2, (list, tuple)) and len(b1) == 4 and len(b2) == 4):
        return None
    try:
        minx1, miny1, maxx1, maxy1 = [float(x) for x in b1]
        minx2, miny2, maxx2, maxy2 = [float(x) for x in b2]
    except (TypeError, ValueError):
        return None
    return not (maxx2 < minx1 or minx2 > maxx1 or maxy2 < miny1 or miny2 > maxy1)


def _bbox_area(b: Any) -> float | None:
    if not (isinstance(b, (list, tuple)) and len(b) == 4):
        return None
    try:
        minx, miny, maxx, maxy = [float(x) for x in b]
    except (TypeError, ValueError):
        return None
    return max(0.0, maxx - minx) * max(0.0, maxy - miny)


def audit_spatial_data_smells(layer_summary: dict[str, Any] | None = None, operation_spec: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    Pre-run analysis readiness & data smells inspector.
    Enforces dry_run=True by default and emits a deterministic preflight_receipt.
    """
    layer = layer_summary or {}
    op = operation_spec or {}
    risks: list[dict[str, Any]] = []

    def add_risk(code: str, severity: str, category: str, message: str, evidence: dict[str, Any]) -> None:
        risks.append({
            "code": code,
            "severity": severity,
            "category": category,
            "message": message,
            "evidence": evidence,
        })

    crs = str(layer.get("crs") or "").strip()
    metric_required = bool(op.get("operation_requires_meters") or op.get("metric_operation"))
    if not crs or crs.lower() == "unknown":
        add_risk(
            "SMELL_UNKNOWN_CRS",
            "CRITICAL",
            "crs",
            "Layer CRS is missing or UNKNOWN; spatial operations are blocked until authoritative CRS is verified.",
            {"crs": crs or None},
        )
    elif metric_required and _is_geographic_crs(crs) and not op.get("reprojected_to_projected_crs"):
        add_risk(
            "SMELL_GEOGRAPHIC_CRS_FOR_METRIC_OP",
            "CRITICAL",
            "crs",
            f"Geographic CRS '{crs}' (degrees) is incompatible with metric operation '{op.get('operation', 'metric')}'.",
            {"crs": crs, "operation": op.get("operation")},
        )

    feature_count = layer.get("feature_count")
    if isinstance(feature_count, (int, float)) and feature_count == 0:
        add_risk(
            "SMELL_EMPTY_INPUT_LAYER",
            "CRITICAL",
            "completeness",
            "Input layer contains 0 features.",
            {"feature_count": 0},
        )

    # NULL rates across key fields
    null_rates = layer.get("null_rates") if isinstance(layer.get("null_rates"), dict) else {}
    key_fields = set(op.get("key_fields") or layer.get("key_fields") or [])
    for field, rate in null_rates.items():
        if not isinstance(rate, (int, float)):
            continue
        is_key = field in key_fields
        if rate >= 0.50 or (is_key and rate > 0.0):
            add_risk(
                "SMELL_KEY_OR_SEVERE_NULLS",
                "HIGH" if is_key or rate >= 0.50 else "MEDIUM",
                "nulls",
                f"Field '{field}' has {rate * 100:.1f}% NULL values{' (key field)' if is_key else ''}.",
                {"field": field, "null_rate": round(float(rate), 4), "is_key_field": is_key},
            )
        elif rate >= 0.20:
            add_risk(
                "SMELL_MODERATE_NULLS",
                "MEDIUM",
                "nulls",
                f"Field '{field}' has {rate * 100:.1f}% NULL values; document missingness explicitly.",
                {"field": field, "null_rate": round(float(rate), 4)},
            )

    if layer.get("missing_replaced_with_zero") is True:
        add_risk(
            "SMELL_MISSING_AS_ZERO",
            "CRITICAL",
            "nulls",
            "Missing/NoData values appear silently replaced with zero (violates SIRAG E11).",
            {"missing_replaced_with_zero": True},
        )

    # Geometry health
    inv_geom = int(layer.get("invalid_geometry_count") or 0)
    empty_geom = int(layer.get("empty_geometry_count") or 0)
    self_int = int(layer.get("self_intersection_count") or 0)
    if inv_geom > 0 or empty_geom > 0 or self_int > 0:
        add_risk(
            "SMELL_CORRUPT_GEOMETRIES",
            "HIGH",
            "geometry",
            f"Corrupt geometries detected (invalid={inv_geom}, empty={empty_geom}, self_intersections={self_int}).",
            {
                "invalid_geometry_count": inv_geom,
                "empty_geometry_count": empty_geom,
                "self_intersection_count": self_int,
            },
        )

    # Duplicate IDs
    dup_ids = int(layer.get("duplicate_id_count") or 0)
    if dup_ids > 0:
        add_risk(
            "SMELL_DUPLICATE_KEY_IDS",
            "HIGH",
            "identifiers",
            f"Detected {dup_ids} duplicate key identifier(s); joins may fan out unexpectedly.",
            {"duplicate_id_count": dup_ids},
        )

    # Units & domains & schema smells
    if not _is_nonblank(layer.get("units")):
        add_risk(
            "SMELL_MISSING_UNITS",
            "MEDIUM",
            "schema",
            "Layer measurement units are undeclared.",
            {"units": layer.get("units")},
        )
    if op.get("require_domains") and not layer.get("domains"):
        add_risk(
            "SMELL_MISSING_CODED_DOMAINS",
            "MEDIUM",
            "schema",
            "Expected coded-value domains are missing on the layer.",
            {"domains_present": False},
        )
    fields = layer.get("fields") or {}
    field_names = list(fields.keys()) if isinstance(fields, dict) else [str(f) for f in fields if f]
    generic_fields = [f for f in field_names if GENERIC_FIELD_RE.match(f)]
    if generic_fields:
        add_risk(
            "SMELL_GENERIC_SCHEMA_NAMES",
            "LOW",
            "schema",
            f"Suspicious generic/auto-generated field names detected: {', '.join(generic_fields[:5])}.",
            {"generic_fields": generic_fields},
        )

    risks.sort(key=lambda r: (SEVERITY_ORDER.get(r["severity"], 9), r["code"]))
    has_critical = any(r["severity"] == "CRITICAL" for r in risks)
    has_high = any(r["severity"] == "HIGH" for r in risks)
    readiness = "NOT_READY" if has_critical else ("READY_WITH_WARNINGS" if (has_high or risks) else "READY")

    # Enforce dry_run=True by default unless explicitly opted out AND confirmed AND not blocked
    dry_run = True if op.get("dry_run") is None else bool(op.get("dry_run"))
    confirm_write = bool(op.get("confirm_write") is True or op.get("confirm") is True)
    write_authorized = (not dry_run) and confirm_write and (not has_critical)

    receipt_core = {
        "layer_name": layer.get("layer_name") or layer.get("dataset_id") or "unnamed_layer",
        "operation": op.get("operation") or "inspect",
        "dry_run": dry_run,
        "confirm_write": confirm_write,
        "write_authorized": write_authorized,
        "analysis_readiness": readiness,
        "risk_codes": [r["code"] for r in risks],
    }
    preflight_receipt = {
        **receipt_core,
        "receipt_id": f"PFR-{_sha256_canonical(receipt_core)[:10].upper()}",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "sha256": _sha256_canonical(receipt_core),
    }

    return {
        "status": "BLOCKED" if has_critical else ("WARN" if risks else "PASS"),
        "analysis_readiness": readiness,
        "dry_run": dry_run,
        "write_authorized": write_authorized,
        "risk_count": len(risks),
        "risks": risks,
        "preflight_receipt": preflight_receipt,
    }


def evaluate_post_run_spatial_validation(
    before_summary: dict[str, Any] | None = None,
    after_summary: dict[str, Any] | None = None,
    operation_spec: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    5-axis quantitative Post-Run Spatial Validation Gate.
    Returns verdict (PASS|WARN|FAIL), confidence_score (0..100), axes, anomalies,
    limitations (for DC-xxx), next_actions, and SHA-256 receipt.
    """
    before = before_summary or {}
    after = after_summary or {}
    op = operation_spec or {}

    anomalies: list[dict[str, Any]] = []
    limitations: list[str] = []
    next_actions: list[str] = []
    score = 100

    def record(axis: str, code: str, severity: str, deduction: int, message: str, evidence: dict[str, Any], action: str | None = None) -> None:
        nonlocal score
        anomalies.append({
            "axis": axis,
            "code": code,
            "severity": severity,
            "message": message,
            "evidence": evidence,
        })
        score -= deduction
        limitations.append(f"[{code}] {message}")
        if action and action not in next_actions:
            next_actions.append(action)

    # ------------------------------------------------------------------
    # Axis 1: count_delta
    # ------------------------------------------------------------------
    b_cnt = before.get("feature_count")
    a_cnt = after.get("feature_count")
    op_name = str(op.get("operation") or "geoprocessing").lower()
    allow_zero = bool(op.get("allow_zero_output", False))
    max_growth_ratio = float(op.get("max_growth_ratio", 3.0 if "join" in op_name or "intersect" in op_name else 1.5))
    max_drop_ratio = float(op.get("max_drop_ratio", 0.90))

    axis1_status = "PASS"
    count_delta = None
    count_ratio = None
    if isinstance(b_cnt, (int, float)) and isinstance(a_cnt, (int, float)):
        count_delta = int(a_cnt - b_cnt)
        count_ratio = round(float(a_cnt) / float(b_cnt), 4) if b_cnt > 0 else (0.0 if a_cnt == 0 else float("inf"))
        if a_cnt == 0 and b_cnt > 0 and not allow_zero:
            axis1_status = "FAIL"
            record(
                "count_delta",
                "POST_RUN_ZERO_OUTPUT",
                "FAIL",
                55,
                f"Operation '{op_name}' produced 0 features from {int(b_cnt)} input features.",
                {"before_count": int(b_cnt), "after_count": 0, "delta": count_delta},
                "Verify AOI overlap, CRS alignment, attribute filter predicates, and snap/tolerance settings.",
            )
        elif b_cnt > 0 and a_cnt > b_cnt * max_growth_ratio:
            axis1_status = "FAIL"
            record(
                "count_delta",
                "POST_RUN_FEATURE_EXPLOSION",
                "FAIL",
                35,
                f"Feature count inflated from {int(b_cnt)} to {int(a_cnt)} ({count_ratio}x > {max_growth_ratio}x limit).",
                {"before_count": int(b_cnt), "after_count": int(a_cnt), "ratio": count_ratio, "limit": max_growth_ratio},
                "Inspect join cardinality (many-to-many fan-out) or multipart/overlay splits.",
            )
        elif b_cnt > 0 and op_name in ("clip", "dissolve", "select", "filter") and a_cnt > b_cnt:
            axis1_status = "WARN"
            record(
                "count_delta",
                "POST_RUN_UNEXPECTED_GROWTH",
                "WARN",
                15,
                f"Operation '{op_name}' unexpectedly increased feature count from {int(b_cnt)} to {int(a_cnt)}.",
                {"before_count": int(b_cnt), "after_count": int(a_cnt), "delta": count_delta},
                "Check multipart splitting or duplicate source geometries.",
            )
        elif b_cnt > 0 and (b_cnt - a_cnt) / b_cnt > max_drop_ratio and not op.get("expected_heavy_reduction"):
            axis1_status = "WARN"
            record(
                "count_delta",
                "POST_RUN_SEVERE_COUNT_DROP",
                "WARN",
                20,
                f"Feature count dropped sharply from {int(b_cnt)} to {int(a_cnt)} ({(1 - count_ratio) * 100:.1f}% reduction).",
                {"before_count": int(b_cnt), "after_count": int(a_cnt), "ratio": count_ratio},
                "Confirm whether heavy filtering/clipping matches the study AOI and criteria.",
            )

    # ------------------------------------------------------------------
    # Axis 2: extent_and_crs
    # ------------------------------------------------------------------
    axis2_status = "PASS"
    expected_crs = str(op.get("expected_crs") or before.get("crs") or "").strip()
    after_crs = str(after.get("crs") or "").strip()
    if not after_crs or after_crs.lower() == "unknown":
        axis2_status = "FAIL"
        record(
            "extent_and_crs",
            "POST_RUN_MISSING_OUTPUT_CRS",
            "FAIL",
            45,
            "Output layer CRS is missing or UNKNOWN after execution.",
            {"expected_crs": expected_crs or None, "after_crs": after_crs or None},
            "Inspect output spatial reference and re-run with explicit output CRS.",
        )
    elif expected_crs and after_crs.upper() != expected_crs.upper():
        axis2_status = "FAIL"
        record(
            "extent_and_crs",
            "POST_RUN_CRS_DRIFT",
            "FAIL",
            45,
            f"CRS shifted unexpectedly from '{expected_crs}' to '{after_crs}'.",
            {"expected_crs": expected_crs, "after_crs": after_crs},
            "Confirm explicit datum transformation and expected target CRS before accepting output.",
        )

    expected_units = str(op.get("expected_units") or before.get("units") or "").strip()
    after_units = str(after.get("units") or "").strip()
    if expected_units and after_units and expected_units.lower() != after_units.lower():
        axis2_status = "FAIL"
        record(
            "extent_and_crs",
            "POST_RUN_UNITS_DRIFT",
            "FAIL",
            30,
            f"Spatial/measurement units drifted from '{expected_units}' to '{after_units}'.",
            {"expected_units": expected_units, "after_units": after_units},
            "Reconcile units explicitly before area/distance or statistical aggregation.",
        )

    b_bbox = before.get("bbox") or before.get("extent")
    a_bbox = after.get("bbox") or after.get("extent")
    overlap = _bboxes_overlap(b_bbox, a_bbox)
    if overlap is False and not op.get("reproject_changes_extent_units"):
        axis2_status = "FAIL"
        record(
            "extent_and_crs",
            "POST_RUN_DISJOINT_EXTENT",
            "FAIL",
            40,
            "Output bounding box does not overlap the input extent.",
            {"before_bbox": b_bbox, "after_bbox": a_bbox},
            "Check for datum shift, axis-order swap (lon/lat vs lat/lon), or wrong projection.",
        )
    a_area = _bbox_area(a_bbox)
    b_area = _bbox_area(b_bbox)
    if a_area is not None and b_area is not None and b_area > 0 and a_area == 0 and isinstance(a_cnt, (int, float)) and a_cnt > 1:
        if axis2_status != "FAIL":
            axis2_status = "WARN"
        record(
            "extent_and_crs",
            "POST_RUN_COLLAPSED_EXTENT",
            "WARN",
            20,
            "Output extent collapsed to zero area despite multiple output features.",
            {"before_bbox": b_bbox, "after_bbox": a_bbox, "after_count": a_cnt},
            "Inspect coordinate precision and snapping tolerances.",
        )

    # ------------------------------------------------------------------
    # Axis 3: null_and_id_spikes
    # ------------------------------------------------------------------
    axis3_status = "PASS"
    null_fail_delta = float(op.get("null_spike_fail_delta", 0.30))
    null_warn_delta = float(op.get("null_spike_warn_delta", 0.10))
    b_nulls = before.get("null_rates") if isinstance(before.get("null_rates"), dict) else {}
    a_nulls = after.get("null_rates") if isinstance(after.get("null_rates"), dict) else {}
    all_null_fields = sorted(set(b_nulls.keys()) | set(a_nulls.keys()))
    max_null_delta = 0.0
    for field in all_null_fields:
        bv = float(b_nulls.get(field, 0.0) or 0.0)
        av = float(a_nulls.get(field, 0.0) or 0.0)
        delta = round(av - bv, 4)
        max_null_delta = max(max_null_delta, delta)
        if delta > null_fail_delta:
            axis3_status = "FAIL"
            record(
                "null_and_id_spikes",
                "POST_RUN_NULL_SPIKE_CRITICAL",
                "FAIL",
                35,
                f"Field '{field}' NULL rate spiked by +{delta * 100:.1f}% (from {bv * 100:.1f}% to {av * 100:.1f}%).",
                {"field": field, "before_null_rate": bv, "after_null_rate": av, "delta": delta, "threshold": null_fail_delta},
                f"Inspect join key matching, field mapping, or truncation affecting '{field}'.",
            )
        elif delta > null_warn_delta:
            if axis3_status != "FAIL":
                axis3_status = "WARN"
            record(
                "null_and_id_spikes",
                "POST_RUN_NULL_SPIKE_MODERATE",
                "WARN",
                12,
                f"Field '{field}' NULL rate rose by +{delta * 100:.1f}% (from {bv * 100:.1f}% to {av * 100:.1f}%).",
                {"field": field, "before_null_rate": bv, "after_null_rate": av, "delta": delta, "threshold": null_warn_delta},
                f"Document unmatched records and missingness in '{field}' inside study limitations.",
            )

    b_dup = int(before.get("duplicate_id_count") or 0)
    a_dup = int(after.get("duplicate_id_count") or 0)
    if a_dup > b_dup:
        sev = "FAIL" if (isinstance(a_cnt, (int, float)) and a_cnt > 0 and (a_dup / a_cnt) > 0.10) else "WARN"
        if sev == "FAIL" or axis3_status == "PASS":
            axis3_status = sev
        record(
            "null_and_id_spikes",
            "POST_RUN_DUPLICATE_ID_GROWTH",
            sev,
            30 if sev == "FAIL" else 12,
            f"Duplicate key IDs increased from {b_dup} to {a_dup}.",
            {"before_duplicate_ids": b_dup, "after_duplicate_ids": a_dup},
            "Resolve duplicate keys or aggregate many-to-one matches explicitly.",
        )

    # ------------------------------------------------------------------
    # Axis 4: geometry_sanity
    # ------------------------------------------------------------------
    axis4_status = "PASS"
    empty_g = int(after.get("empty_geometry_count") or 0)
    invalid_g = int(after.get("invalid_geometry_count") or 0)
    self_int_g = int(after.get("self_intersection_count") or 0)
    sliver_count = int(after.get("sliver_count") or 0)
    sliver_ratio = after.get("sliver_ratio")
    if sliver_ratio is None and isinstance(a_cnt, (int, float)) and a_cnt > 0 and sliver_count > 0:
        sliver_ratio = round(sliver_count / float(a_cnt), 4)
    sliver_ratio = float(sliver_ratio or 0.0)
    sliver_warn = float(op.get("sliver_warn_ratio", 0.05))
    sliver_fail = float(op.get("sliver_fail_ratio", 0.15))

    if empty_g > 0:
        axis4_status = "FAIL"
        record(
            "geometry_sanity",
            "POST_RUN_EMPTY_GEOMETRIES",
            "FAIL",
            35,
            f"Output contains {empty_g} empty geometry record(s).",
            {"empty_geometry_count": empty_g},
            "Repair or filter empty geometries and verify source overlay topology.",
        )
    if invalid_g > 0 or self_int_g > 0:
        axis4_status = "FAIL"
        record(
            "geometry_sanity",
            "POST_RUN_INVALID_TOPOLOGY",
            "FAIL",
            35,
            f"Output contains topology errors (invalid={invalid_g}, self_intersections={self_int_g}).",
            {"invalid_geometry_count": invalid_g, "self_intersection_count": self_int_g},
            "Run geometry repair (Check/Repair Geometry or make_valid) and re-validate.",
        )
    if sliver_ratio > sliver_fail:
        axis4_status = "FAIL"
        record(
            "geometry_sanity",
            "POST_RUN_EXCESSIVE_SLIVERS",
            "FAIL",
            30,
            f"Sliver polygon ratio reached {sliver_ratio * 100:.1f}% (limit {sliver_fail * 100:.1f}%).",
            {"sliver_count": sliver_count, "sliver_ratio": sliver_ratio, "fail_threshold": sliver_fail},
            "Inspect XY cluster tolerance, boundary alignment, and apply documented sliver cleanup.",
        )
    elif sliver_ratio > sliver_warn:
        if axis4_status != "FAIL":
            axis4_status = "WARN"
        record(
            "geometry_sanity",
            "POST_RUN_SLIVERS_DETECTED",
            "WARN",
            12,
            f"Sliver polygon ratio is {sliver_ratio * 100:.1f}% (warn threshold {sliver_warn * 100:.1f}%).",
            {"sliver_count": sliver_count, "sliver_ratio": sliver_ratio, "warn_threshold": sliver_warn},
            "Review boundary alignment and disclose minor sliver artifacts in limitations.",
        )

    # ------------------------------------------------------------------
    # Axis 5: schema_and_domain_drift
    # ------------------------------------------------------------------
    axis5_status = "PASS"
    b_fields = before.get("fields") if isinstance(before.get("fields"), dict) else {}
    a_fields = after.get("fields") if isinstance(after.get("fields"), dict) else {}
    required_fields = list(op.get("required_fields") or [])
    missing_req = [f for f in required_fields if f not in a_fields]
    if missing_req:
        axis5_status = "FAIL"
        record(
            "schema_and_domain_drift",
            "POST_RUN_MISSING_REQUIRED_FIELDS",
            "FAIL",
            35,
            f"Required output field(s) missing: {', '.join(missing_req)}.",
            {"missing_fields": missing_req},
            "Verify field mappings and export driver limits (e.g., Shapefile 10-char truncation).",
        )

    type_changes = []
    for fname, btype in b_fields.items():
        if fname in a_fields and str(a_fields[fname]).lower() != str(btype).lower():
            type_changes.append({"field": fname, "before": btype, "after": a_fields[fname]})
    if type_changes:
        if axis5_status != "FAIL":
            axis5_status = "WARN"
        record(
            "schema_and_domain_drift",
            "POST_RUN_FIELD_TYPE_DRIFT",
            "WARN",
            12,
            f"Field type changed for {len(type_changes)} field(s): {', '.join(t['field'] for t in type_changes[:5])}.",
            {"type_changes": type_changes},
            "Confirm numeric precision and string length preservation after type conversion.",
        )

    b_domains = set(before.get("domains") or [])
    a_domains = set(after.get("domains") or [])
    lost_domains = sorted(b_domains - a_domains)
    if lost_domains:
        if axis5_status != "FAIL":
            axis5_status = "WARN"
        record(
            "schema_and_domain_drift",
            "POST_RUN_LOST_DOMAINS",
            "WARN",
            10,
            f"Coded-value domain(s) dropped during operation: {', '.join(lost_domains)}.",
            {"lost_domains": lost_domains},
            "Reattach geodatabase coded domains or export lookup table alongside output.",
        )

    # ------------------------------------------------------------------
    # Aggregate verdict & confidence score (0..100)
    # ------------------------------------------------------------------
    axis_statuses = {
        "count_delta": axis1_status,
        "extent_and_crs": axis2_status,
        "null_and_id_spikes": axis3_status,
        "geometry_sanity": axis4_status,
        "schema_and_domain_drift": axis5_status,
    }
    if any(s == "FAIL" for s in axis_statuses.values()):
        verdict = "FAIL"
        confidence_score = max(0, min(49, score))
    elif any(s == "WARN" for s in axis_statuses.values()):
        verdict = "WARN"
        confidence_score = max(50, min(89, score))
    else:
        verdict = "PASS"
        confidence_score = max(90, min(100, score))

    result = {
        "schema_version": "1.0.0",
        "phase": "P17.04",
        "verdict": verdict,
        "status_v14": verdict,
        "confidence_score": int(confidence_score),
        "eligible_for_verified_citation_card": verdict != "FAIL",
        "axes": {
            "count_delta": {
                "status": axis1_status,
                "before_count": b_cnt,
                "after_count": a_cnt,
                "delta": count_delta,
                "ratio": count_ratio,
            },
            "extent_and_crs": {
                "status": axis2_status,
                "expected_crs": expected_crs or None,
                "after_crs": after_crs or None,
                "expected_units": expected_units or None,
                "after_units": after_units or None,
                "bbox_overlap": overlap,
            },
            "null_and_id_spikes": {
                "status": axis3_status,
                "max_null_delta": round(max_null_delta, 4),
                "before_duplicate_ids": b_dup,
                "after_duplicate_ids": a_dup,
            },
            "geometry_sanity": {
                "status": axis4_status,
                "empty_geometry_count": empty_g,
                "invalid_geometry_count": invalid_g,
                "self_intersection_count": self_int_g,
                "sliver_count": sliver_count,
                "sliver_ratio": round(sliver_ratio, 4),
            },
            "schema_and_domain_drift": {
                "status": axis5_status,
                "missing_required_fields": missing_req,
                "type_changes": type_changes,
                "lost_domains": lost_domains,
            },
        },
        "anomalies": anomalies,
        "limitations": limitations,
        "next_actions": next_actions,
    }
    result["receipt_sha256"] = _sha256_canonical(result)
    return result


def dispatch_payload(payload: dict[str, Any]) -> dict[str, Any]:
    mode = str(payload.get("mode") or "post_run").lower()
    if mode in ("data_smells", "preflight"):
        return audit_spatial_data_smells(payload.get("layer_summary") or payload.get("before_summary"), payload.get("operation_spec"))
    if mode == "full":
        pre = audit_spatial_data_smells(payload.get("layer_summary") or payload.get("before_summary"), payload.get("operation_spec"))
        post = evaluate_post_run_spatial_validation(payload.get("before_summary"), payload.get("after_summary"), payload.get("operation_spec"))
        return {
            "mode": "full",
            "verdict": "FAIL" if (pre["status"] == "BLOCKED" or post["verdict"] == "FAIL") else ("WARN" if (pre["status"] == "WARN" or post["verdict"] == "WARN") else "PASS"),
            "confidence_score": post["confidence_score"],
            "preflight_data_smells": pre,
            "post_run_validation": post,
        }
    return evaluate_post_run_spatial_validation(payload.get("before_summary"), payload.get("after_summary"), payload.get("operation_spec"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG P17.04 Geospatial Post-Run Validator & Data Smells Auditor")
    ap.add_argument("--stdin-json", action="store_true", help="Read JSON payload from stdin")
    ap.add_argument("--file", type=str, help="Path to JSON payload file")
    args = ap.parse_args(argv)

    if args.stdin_json:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    elif args.file:
        payload = json.loads(Path(args.file).read_text(encoding="utf-8"))
    else:
        ap.error("Provide --stdin-json or --file <path>")
        return 2

    out = dispatch_payload(payload)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
