# -*- coding: utf-8 -*-
"""
GeoResearchPlan DAG Compiler, SpatialTypeContract Checker & Prerequisite Validator
(SIRAG V4.1 Phase 20 / GRI-06 + Phase 16 P16.29 Spatial Plan Compiler).
"""
from collections import deque
from functools import lru_cache
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "core" / "geospatial" / "capability-registry.json"

METRIC_AREA_METHODS = {"buffer", "kde", "choropleth", "density", "slope", "watershed", "d8_catchment", "rusle"}
VERTICAL_DATUM_METHODS = {"slope", "aspect", "curvature", "viewshed", "watershed", "d8_catchment", "profiles", "terrain_panorama", "theis-1935", "modflow6-manual-deck-probe"}
SPATIAL_TYPES = {"vector", "raster", "table", "point_cloud", "time_series", "network", "mesh_3d", "layout", "model_state"}
PLACEHOLDER_TOKENS = {"approved_method", "approved_algorithm", "approved_outlet", "tbd", "todo", "placeholder", "null", "none"}

_MAP_ONLY_FORBIDDEN_METHODS = {"moran-i", "lisa", "gwr-mgwr", "spatial-regression", "modflow6-manual-deck-probe", "random-forest", "xgboost"}
_ANALYSIS_ONLY_FORBIDDEN_CAPS = {"geo.cartography.render"}


@lru_cache(maxsize=64)
def metric_crs_status(crs: str) -> str:
    try:
        from pyproj import CRS
        from pyproj.exceptions import CRSError
    except ImportError:
        return "CRS_VERIFIER_UNAVAILABLE"
    try:
        parsed = CRS.from_user_input(crs)
    except CRSError:
        return "UNKNOWN_OR_INVALID_CRS"
    axes = parsed.axis_info[:2]
    if not parsed.is_projected or len(axes) != 2 or any(axis.unit_conversion_factor != 1.0 for axis in axes):
        return "NON_METRIC_PROJECTED_CRS"
    return "VALID_METRIC_PROJECTED_CRS"


def _load_registry_caps() -> dict:
    if not REGISTRY_PATH.is_file():
        return {}
    data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    return {c["capability_id"]: c for c in data.get("capabilities", [])}


def _find_placeholders(obj, prefix: str = "") -> list[str]:
    hits = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            hits.extend(_find_placeholders(v, f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hits.extend(_find_placeholders(v, f"{prefix}[{i}]"))
    elif isinstance(obj, str) and obj.strip().lower() in PLACEHOLDER_TOKENS:
        hits.append(f"{prefix}={obj}")
    return hits


def validate_geo_research_plan(plan: dict) -> dict:
    """Topologically validate DAG steps, CRS suitability for metric area/distance methods, and QA gates."""
    steps = plan.get("steps", [])
    if not isinstance(steps, list) or not steps:
        raise ValueError("GeoResearchPlan requires a non-empty steps list")

    by_id = {}
    for st in steps:
        sid = st.get("step_id")
        if not sid or sid in by_id:
            raise ValueError(f"Duplicate or missing step_id: {sid}")
        by_id[sid] = st

    # Cycle detection & topological order (Kahn's algorithm)
    indeg = {sid: 0 for sid in by_id}
    adj = {sid: [] for sid in by_id}
    for sid, st in by_id.items():
        for dep in st.get("depends_on", []):
            if dep not in by_id:
                raise ValueError(f"Step {sid} depends on unknown step {dep}")
            adj[dep].append(sid)
            indeg[sid] += 1

    queue = deque(sid for sid, d in indeg.items() if d == 0)
    order = []
    while queue:
        cur = queue.popleft()
        order.append(cur)
        for nxt in adj[cur]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                queue.append(nxt)

    if len(order) != len(by_id):
        raise ValueError("DAG cycle detected in GeoResearchPlan steps")

    # Domain scientific safety checks
    crs = str(plan.get("aoi", {}).get("crs", "")).upper()
    issues = []
    for sid in order:
        st = by_id[sid]
        method = str(st.get("method_id", "")).lower()
        step_crs = str(st.get("parameters", {}).get("crs", crs)).upper()
        if method in METRIC_AREA_METHODS:
            crs_status = metric_crs_status(step_crs)
            if crs_status != "VALID_METRIC_PROJECTED_CRS":
                issues.append({
                    "step_id": sid,
                    "code": "E_METRIC_CRS_REQUIRED",
                    "severity": "BLOCKING",
                    "reason": f"Method '{method}' requires a verified projected CRS with metre axes.",
                    "crs_status": crs_status
                })
        if not st.get("qa_checks"):
            issues.append({
                "step_id": sid,
                "code": "E_MISSING_QA",
                "severity": "BLOCKING",
                "reason": f"Step '{sid}' is missing explicit qa_checks."
            })

    return {
        "status": "VALIDATED_READY" if not any(i["severity"] == "BLOCKING" for i in issues) else "BLOCKED",
        "plan_id": plan.get("plan_id"),
        "gri_intent": plan.get("gri_intent"),
        "execution_order": order,
        "step_count": len(order),
        "issues": issues
    }


def compile_spatial_plan(plan: dict, *, dry_run: bool = True) -> dict:
    """P16.29: Full 6-stage Spatial Plan Compiler & SpatialTypeContract validator.

    Never executes tools, never writes files, never triggers hidden CRS conversions.
    Rejects cycles, placeholders, missing dependencies, intent violations, and unit/CRS/datum mismatches.
    """
    diagnostics: list[dict] = []
    if not isinstance(plan, dict) or not plan.get("plan_id"):
        return {"status": "BLOCKED", "compiled": False, "execution_allowed": False, "diagnostics": [{"code": "E_INVALID_PLAN", "severity": "BLOCKING", "message": "plan_id required"}]}

    intent = str(plan.get("gri_intent") or "").upper()
    steps = plan.get("steps") or []
    if not isinstance(steps, list) or not steps:
        return {"status": "BLOCKED", "compiled": False, "execution_allowed": False, "diagnostics": [{"code": "E_EMPTY_STEPS", "severity": "BLOCKING", "message": "Non-empty steps required"}]}

    try:
        dag_res = validate_geo_research_plan(plan)
    except ValueError as exc:
        msg = str(exc)
        code = "E_CYCLE" if "cycle" in msg.lower() else ("E_MISSING_DEP" if "unknown step" in msg.lower() else "E_INVALID_STEP")
        return {"status": "BLOCKED", "compiled": False, "execution_allowed": False, "diagnostics": [{"code": code, "severity": "BLOCKING", "message": msg}]}

    for iss in dag_res.get("issues", []):
        diagnostics.append({"code": iss.get("code", "E_DAG_ISSUE"), "severity": iss["severity"], "step_id": iss["step_id"], "message": iss["reason"]})

    reg_caps = _load_registry_caps()
    contracts = plan.get("spatial_contracts") or {}
    aoi_crs = str(plan.get("aoi", {}).get("crs") or "").strip()
    if not aoi_crs or aoi_crs.upper() == "UNKNOWN":
        diagnostics.append({"code": "E_UNKNOWN_CRS", "severity": "BLOCKING", "message": "Plan AOI CRS is unknown or missing."})

    by_id = {st["step_id"]: st for st in steps}
    est_mem_mb = 256
    est_disk_mb = 32
    est_net_calls = 0
    compiled_steps = []
    intent_trace = []

    for sid in dag_res["execution_order"]:
        st = by_id[sid]
        method = str(st.get("method_id") or "").lower()
        cap_id = st.get("capability_id")
        params = st.get("parameters") or {}

        # Placeholder rejection (§5.5 illustrative plan must fail operational compilation)
        ph = _find_placeholders(params)
        if ph:
            diagnostics.append({"code": "E_PLACEHOLDER", "severity": "BLOCKING", "step_id": sid, "message": f"Unresolved placeholder parameters: {', '.join(ph)}"})

        # Registry capability verification
        if cap_id and reg_caps and cap_id not in reg_caps:
            diagnostics.append({"code": "E_UNKNOWN_CAPABILITY", "severity": "BLOCKING", "step_id": sid, "message": f"Unregistered capability_id: {cap_id}"})

        # Intent scope isolation
        if intent == "MAP_ONLY" and method in _MAP_ONLY_FORBIDDEN_METHODS:
            diagnostics.append({"code": "E_INTENT_SCOPE_VIOLATION", "severity": "BLOCKING", "step_id": sid, "message": f"MAP_ONLY cannot schedule heavy statistical/model method '{method}'"})
        if intent == "ANALYSIS_ONLY" and (cap_id in _ANALYSIS_ONLY_FORBIDDEN_CAPS or st.get("spatial_type") == "layout" or method == "choropleth"):
            diagnostics.append({"code": "E_INTENT_SCOPE_VIOLATION", "severity": "BLOCKING", "step_id": sid, "message": "ANALYSIS_ONLY forbids unrequested cartographic map outputs"})

        # SpatialTypeContract & CRS/Units/Vertical Datum checks
        stype = st.get("spatial_type")
        if stype is not None and stype not in SPATIAL_TYPES:
            diagnostics.append({"code": "E_TYPE_MISMATCH", "severity": "BLOCKING", "step_id": sid, "message": f"Unsupported spatial_type '{stype}'"})

        in_contract = st.get("input_contract") or contracts.get(st["inputs"][0], {}) if st.get("inputs") else {}
        out_contract = st.get("output_contract") or {}
        if in_contract and out_contract:
            in_crs = in_contract.get("crs")
            out_crs = out_contract.get("crs")
            if in_crs and out_crs and in_crs != out_crs and cap_id != "geo.crs.reproject" and method != "reproject":
                diagnostics.append({
                    "code": "E_SILENT_CRS_CONVERSION",
                    "severity": "BLOCKING",
                    "step_id": sid,
                    "message": f"Input CRS '{in_crs}' != output CRS '{out_crs}' without explicit geo.crs.reproject node",
                })
            in_unit = in_contract.get("unit")
            out_unit = out_contract.get("unit")
            if in_unit and out_unit and in_unit != out_unit and cap_id != "geo.crs.reproject" and not params.get("unit_conversion_explicit"):
                diagnostics.append({
                    "code": "E_UNIT_MISMATCH",
                    "severity": "BLOCKING",
                    "step_id": sid,
                    "message": f"Unit mismatch '{in_unit}' -> '{out_unit}' without explicit conversion node",
                })

        if method in VERTICAL_DATUM_METHODS and not (params.get("vertical_datum") or in_contract.get("vertical_datum") or plan.get("aoi", {}).get("vertical_datum")):
            diagnostics.append({
                "code": "E_VERTICAL_DATUM_REQUIRED",
                "severity": "BLOCKING",
                "step_id": sid,
                "message": f"Method '{method}' requires explicit vertical_datum",
            })

        cost = st.get("estimated_cost") or {}
        est_mem_mb = max(est_mem_mb, int(cost.get("memory_mb", 512)))
        est_disk_mb += int(cost.get("disk_mb", 64))
        est_net_calls += int(cost.get("network_calls", 0))

        compiled_steps.append({
            "step_id": sid,
            "capability_id": cap_id,
            "method_id": method,
            "spatial_type": stype or "vector",
            "depends_on": st.get("depends_on", []),
            "inputs": st.get("inputs", []),
            "outputs": st.get("outputs", []),
            "parameters": params,
        })
        intent_trace.append(f"{intent or 'PLAN'}:{sid}->{cap_id or method}")

    # Permission & network check
    net_policy = str(plan.get("network_policy", "DENY")).upper()
    if est_net_calls > 0 and net_policy != "ALLOW":
        diagnostics.append({"code": "E_PERMISSION_DENIED", "severity": "BLOCKING", "message": "Network calls planned while network_policy != ALLOW"})

    has_blocking = any(d["severity"] == "BLOCKING" for d in diagnostics)
    execution_allowed = (not has_blocking) and intent not in ("GUIDE_ONLY", "REVIEW_EXISTING")
    if intent == "GUIDE_ONLY":
        status = "GUIDE_COMPILED_NO_EXECUTION" if not has_blocking else "BLOCKED"
    elif intent == "REVIEW_EXISTING":
        status = "REVIEW_COMPILED_READ_ONLY" if not has_blocking else "BLOCKED"
    else:
        status = "VALIDATED_READY" if not has_blocking else "BLOCKED"

    plan_hash = hashlib.sha256(json.dumps(compiled_steps, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    return {
        "schema_version": "2.0.0",
        "status": status,
        "compiled": not has_blocking,
        "dry_run": dry_run,
        "execution_allowed": execution_allowed,
        "plan_id": plan.get("plan_id"),
        "plan_sha256": plan_hash,
        "gri_intent": intent,
        "execution_order": dag_res["execution_order"],
        "compiled_steps": compiled_steps,
        "intent_trace": intent_trace,
        "resource_estimate": {
            "peak_memory_mb": est_mem_mb,
            "temp_disk_mb": est_disk_mb,
            "network_calls": est_net_calls,
            "cancellable": True,
        },
        "diagnostics": diagnostics,
    }


if __name__ == "__main__":
    import sys
    p = json.loads(sys.stdin.read())
    mode = p.pop("_compiler_mode", "validate")
    res = compile_spatial_plan(p) if mode == "compile" else validate_geo_research_plan(p)
    print(json.dumps(res, ensure_ascii=False, indent=2))
