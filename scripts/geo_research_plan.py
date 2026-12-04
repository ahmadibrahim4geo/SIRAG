# -*- coding: utf-8 -*-
"""
GeoResearchPlan DAG Compiler, Cycle & Prerequisite Validator (SIRAG V4.1 Phase 20 / GRI-06).
"""
from collections import deque
from functools import lru_cache
import json

METRIC_AREA_METHODS = {"buffer", "kde", "choropleth", "density", "slope", "watershed", "d8_catchment", "rusle"}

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
                    "severity": "BLOCKING",
                    "reason": f"Method '{method}' requires a verified projected CRS with metre axes.",
                    "crs_status": crs_status
                })
        if not st.get("qa_checks"):
            issues.append({
                "step_id": sid,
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

if __name__ == "__main__":
    import sys
    p = json.loads(sys.stdin.read())
    print(json.dumps(validate_geo_research_plan(p), ensure_ascii=False, indent=2))
