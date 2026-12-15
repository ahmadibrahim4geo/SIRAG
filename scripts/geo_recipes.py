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
