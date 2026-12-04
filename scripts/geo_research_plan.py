# -*- coding: utf-8 -*-
"""
GeoResearchPlan DAG Compiler, Cycle & Prerequisite Validator (SIRAG V4.1 Phase 20 / GRI-06).
"""
import json
from pathlib import Path

METRIC_AREA_METHODS = {"buffer", "kde", "choropleth", "density", "slope", "watershed", "d8_catchment", "rusle"}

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

    queue = [sid for sid, d in indeg.items() if d == 0]
    order = []
    while queue:
        cur = queue.pop(0)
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
        if method in METRIC_AREA_METHODS and step_crs in ("EPSG:4326", "WGS84", "CRS84", "GEOGRAPHIC", ""):
            issues.append({
                "step_id": sid,
                "severity": "BLOCKING",
                "reason": f"Method '{method}' requires an explicit metric projected CRS rather than '{step_crs or 'UNKNOWN'}'."
            })
        if not st.get("qa_checks"):
            issues.append({
                "step_id": sid,
                "severity": "MAJOR",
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
