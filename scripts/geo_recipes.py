# -*- coding: utf-8 -*-
"""
SIRAG Phase 16 (P16.36) — Typed Multi-Step Geo-Recipe Registry & Batch Runner.
"""
from __future__ import annotations

import itertools
import json
from pathlib import Path
from typing import Any

from geo_research_plan import compile_spatial_plan

ROOT = Path(__file__).resolve().parents[1]
RECIPES_PATH = ROOT / "knowledge" / "geospatial" / "recipes.json"


def load_recipes() -> list[dict[str, Any]]:
    data = json.loads(RECIPES_PATH.read_text(encoding="utf-8"))
    return data.get("recipes", [])


def compile_recipe_for_aoi(recipe_id: str, *, aoi_name: str, crs: str, vertical_datum: str | None = "EGM2008") -> dict[str, Any]:
    recipes = {r["recipe_id"]: r for r in load_recipes()}
    if recipe_id not in recipes:
        raise KeyError(f"Unknown recipe_id: {recipe_id}")
    rec = recipes[recipe_id]
    plan = {
        "plan_id": f"PLAN-{recipe_id}",
        "gri_intent": rec["gri_intent"],
        "research_question": rec["title_en"],
        "aoi": {"name": aoi_name, "crs": crs, **({"vertical_datum": vertical_datum} if vertical_datum else {})},
        "steps": rec["steps"],
        "status": "PLANNED",
    }
    compiled = compile_spatial_plan(plan, dry_run=True)
    return {
        "recipe_id": recipe_id,
        "branch": rec["branch"],
        "method_ids": rec["method_ids"],
        "qc_invariants": rec["qc_invariants"],
        "manual_steps": rec["manual_steps"],
        "compiled_plan": compiled,
    }


def plan_batch_matrix(
    recipe_id: str,
    *,
    aois: list[str],
    periods: list[str],
    parameter_sets: list[dict[str, Any]],
    max_runs: int = 25,
) -> dict[str, Any]:
    """Generate a bounded cross-product batch preview without silent overwrite or budget overflow."""
    if not aois or not periods or not parameter_sets:
        raise ValueError("Non-empty aois, periods, and parameter_sets required")
    total = len(aois) * len(periods) * len(parameter_sets)
    if total > max_runs:
        return {
            "status": "BLOCKED_BATCH_LIMIT_EXCEEDED",
            "recipe_id": recipe_id,
            "cross_product_count": total,
            "max_runs": max_runs,
            "runs": [],
        }
    runs = []
    for idx, (aoi, period, pset) in enumerate(itertools.product(aois, periods, parameter_sets), 1):
        runs.append({
            "batch_run_id": f"{recipe_id}__{idx:03d}__{aoi}__{period}",
            "aoi": aoi,
            "period": period,
            "parameters": pset,
            "units_isolation": "EXPLICIT_PER_RUN",
        })
    return {
        "status": "BATCH_PREVIEW_READY",
        "recipe_id": recipe_id,
        "cross_product_count": total,
        "max_runs": max_runs,
        "unique_ids": len({r["batch_run_id"] for r in runs}) == len(runs),
        "runs": runs,
    }


def execute_recipe(
    recipe_id: str,
    *,
    workspace_root: str | Path,
    aoi_name: str,
    crs: str,
    vertical_datum: str | None = "EGM2008",
    parameters: dict[str, Any] | None = None,
    run_id: str | None = None,
) -> dict[str, Any]:
    """Compile a typed recipe, verify execution eligibility, record SQLite atomic checkpoint, and execute deterministic step."""
    import hashlib
    from geospatial_run_store import DurableGeoRunStore, compute_idempotency_key
    import p16_method_completion as mc

    compiled_bundle = compile_recipe_for_aoi(recipe_id, aoi_name=aoi_name, crs=crs, vertical_datum=vertical_datum)
    compiled = compiled_bundle["compiled_plan"]
    if not compiled.get("execution_allowed"):
        return {
            "status": compiled.get("status", "BLOCKED"),
            "recipe_id": recipe_id,
            "execution_allowed": False,
            "diagnostics": compiled.get("diagnostics", []),
        }

    ws = Path(workspace_root).resolve()
    store = DurableGeoRunStore(ws)
    rid = run_id or f"RUN-{recipe_id}"
    plan_hash = compiled.get("plan_hash") or hashlib.sha256(recipe_id.encode("utf-8")).hexdigest()[:16]
    store.create_run(rid, plan_hash)
    params = dict(parameters or {})
    params.setdefault("crs", crs)

    def _compute_sample() -> dict[str, Any]:
        branch = compiled_bundle["branch"]
        mids = set(compiled_bundle["method_ids"])
        if "rusle" in mids or "erosion" in mids:
            return mc.rusle_and_flood_erosion(
                float(params.get("r_factor", 120.0)),
                float(params.get("k_factor", 0.25)),
                float(params.get("ls_factor", 1.8)),
                float(params.get("c_factor", 0.3)),
                float(params.get("p_factor", 0.8)),
                float(params.get("area_ha", 10.0)),
            )
        if "ahp" in mids or "suitability" in mids:
            return mc.ahp_weights_and_consistency(params.get("pairwise_matrix", [[1, 2, 4], [0.5, 1, 2], [0.25, 0.5, 1]]))
        if "drought" in mids:
            return mc.standardized_precipitation_index(params.get("precip_series", [10, 20, 30, 15, 25, 35, 12, 22, 32, 18, 28, 38]))
        if "urban-sprawl" in mids:
            return mc.shannon_urban_sprawl_entropy(params.get("zone_built_areas", [10.0, 15.0, 25.0, 50.0]))
        if "lisa" in mids or "spatial-autocorrelation" in mids:
            return mc.local_moran_and_gi_star(params.get("values", [10, 12, 2, 1]), params.get("weights", [[0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]]), crs)
        if "coastal-risk" in mids:
            return mc.coastal_vulnerability_index(params.get("ranks", {"geomorphology": 2, "slope_pct": 2, "sea_level_rise": 3, "shoreline_erosion": 2, "tide_range": 1, "wave_height": 2}))
        if "climate-extremes" in mids:
            return mc.climate_extremes_and_spacetime(params.get("temps_c", [25.0, 36.5, 31.0, 37.0]), params.get("precip_mm", [0.0, 0.0, 22.0, 1.0]))
        if "fill-breach" in mids or "watershed" in mids:
            return mc.dem_pit_fill(params.get("dem", [[5, 5, 5], [5, 1, 5], [5, 5, 5]]), vertical_metres=True)
        return {"recipe_id": recipe_id, "branch": branch, "method_ids": compiled_bundle["method_ids"], "status": "STEP_EXECUTED", "crs": crs}

    result_payload = _compute_sample()
    idem = compute_idempotency_key(
        plan_hash=plan_hash,
        input_hashes={"recipe": hashlib.sha256(recipe_id.encode("utf-8")).hexdigest()},
        parameters=params,
        provider_version="sgme-2.0.0",
        schema_digest=plan_hash,
        crs=crs,
        write_root=str(ws),
    )

    def _producer(staged_path: Path):
        out_doc = {
            "schema_version": "1.0.0",
            "run_id": rid,
            "recipe_id": recipe_id,
            "crs": crs,
            "vertical_datum": vertical_datum,
            "result": result_payload,
            "qc_invariants": compiled_bundle["qc_invariants"],
        }
        staged_path.write_text(json.dumps(out_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return [staged_path]

    commit = store.execute_step(
        run_id=rid,
        step_id="STEP-RECIPE-01",
        idempotency_key=idem,
        final_relpath=f"outputs/{rid}_result.json",
        producer_fn=_producer,
        is_mutating=True,
    )
    return {
        "status": "RECIPE_EXECUTED",
        "run_id": rid,
        "recipe_id": recipe_id,
        "branch": compiled_bundle["branch"],
        "compiled_status": compiled.get("status"),
        "commit_status": commit.get("status"),
        "outputs": commit.get("outputs", []),
        "result": result_payload,
        "manual_steps": compiled_bundle["manual_steps"],
    }


if __name__ == "__main__":
    import argparse
    import sys

    ap = argparse.ArgumentParser(description="Compile or execute typed SIRAG Geo-Recipes.")
    ap.add_argument("--execute-stdin", action="store_true")
    ap.add_argument("--compile-stdin", action="store_true")
    args = ap.parse_args()
    payload = json.loads(sys.stdin.read() or "{}")
    if args.compile_stdin:
        print(json.dumps(compile_recipe_for_aoi(
            payload["recipe_id"],
            aoi_name=payload.get("aoi_name", "AOI"),
            crs=payload.get("crs", "EPSG:32636"),
            vertical_datum=payload.get("vertical_datum", "EGM2008"),
        ), ensure_ascii=False))
    elif args.execute_stdin:
        print(json.dumps(execute_recipe(
            payload["recipe_id"],
            workspace_root=payload["workspace_root"],
            aoi_name=payload.get("aoi_name", "AOI"),
            crs=payload.get("crs", "EPSG:32636"),
            vertical_datum=payload.get("vertical_datum", "EGM2008"),
            parameters=payload.get("parameters"),
            run_id=payload.get("run_id"),
        ), ensure_ascii=False))
    else:
        print(json.dumps({"recipes_count": len(load_recipes())}))
