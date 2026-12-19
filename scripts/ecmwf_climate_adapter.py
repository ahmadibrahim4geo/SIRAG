# -*- coding: utf-8 -*-
"""SIRAG ECMWF & Copernicus Climate/Weather Plan-Only & Verification Adapter (S5 / R9).

Dual-path design:
  1. Keyless, stdlib-only deterministic path: product catalog lookup,
     credential inspection (separating ~/.cdsapirc vs ~/.adsapirc without
     exposing secrets), CDS/ADS request validation (calendar checks, Lambert
     area+grid guard, cost estimate), ERA5 point dry-run generation, K->degC
     conversion, same-cycle/member deaccumulation, forecast-vs-observation
     verification (Bias/MAE/RMSE), and `study_request`/`run_receipt` contract
     verification.
  2. Authorized live retrieval remains opt-in and isolated outside stdlib core.

Pure Python 3.9+ standard library.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

REGISTRY_PATH = Path(__file__).resolve().parents[1] / "libraries" / "data-source-registry" / "weather_climate_products.json"


def load_weather_products() -> list[dict[str, Any]]:
    data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    return list(data.get("products") or [])


def describe_product(product_id: str) -> dict[str, Any]:
    for p in load_weather_products():
        if p["id"] == product_id:
            return {"status": "FOUND", "product": p}
    return {"status": "NOT_FOUND", "product_id": product_id, "known_ids": [p["id"] for p in load_weather_products()]}


def search_products(query: str) -> dict[str, Any]:
    q = str(query or "").strip().lower()
    hits = [
        p for p in load_weather_products()
        if not q or q in json.dumps(p, ensure_ascii=False).lower()
    ]
    return {"status": "OK", "query": query, "count": len(hits), "products": hits}


def check_credentials(store: str = "cds", home_dir: Path | None = None) -> dict[str, Any]:
    """Check whether ~/.cdsapirc or ~/.adsapirc exists and has url+key fields without returning secrets."""
    home = home_dir or Path.home()
    st = store.lower()
    target = home / (".adsapirc" if st == "ads" else ".cdsapirc")
    other = home / (".cdsapirc" if st == "ads" else ".adsapirc")
    if not target.is_file():
        return {
            "store": st,
            "credentials_present": False,
            "expected_file": str(target.name),
            "other_store_file_present": other.is_file(),
            "status": "BLOCKED_MISSING_KEY",
            "note": f"No {target.name} found. Plan-only / dry-run validation remains fully available without a key.",
        }
    text = target.read_text(encoding="utf-8", errors="replace")
    has_url = any(line.strip().lower().startswith("url:") for line in text.splitlines())
    has_key = any(line.strip().lower().startswith("key:") for line in text.splitlines())
    if not (has_url and has_key):
        return {
            "store": st,
            "credentials_present": False,
            "expected_file": str(target.name),
            "status": "BLOCKED_MALFORMED_KEY",
            "note": f"{target.name} exists but is missing required `url:` or `key:` entry.",
        }
    return {
        "store": st,
        "credentials_present": True,
        "expected_file": str(target.name),
        "status": "CREDENTIALS_FILE_PRESENT_UNVERIFIED_OFFLINE",
        "note": "Credentials file structure is valid; live server validation requires explicit network approval.",
    }


def _parse_iso_date(s: str) -> dt.date:
    try:
        return dt.date.fromisoformat(str(s).strip()[:10])
    except Exception as exc:
        raise ValueError(f"Invalid calendar date '{s}' (expected YYYY-MM-DD)") from exc


def validate_cds_request(dataset_id: str, request: dict[str, Any]) -> dict[str, Any]:
    desc = describe_product(dataset_id)
    errors: list[str] = []
    warnings: list[str] = []
    prod = desc.get("product") if desc["status"] == "FOUND" else None

    if not isinstance(request, dict) or not request:
        errors.append("Non-empty CDS/ADS request dictionary required")
        return {"valid": False, "dataset_id": dataset_id, "errors": errors, "warnings": warnings}

    variables = request.get("variable")
    if not variables:
        errors.append("Missing required field: `variable`")
    var_list = [variables] if isinstance(variables, str) else list(variables or [])

    # Validate Lambert subsetting rule for CARRA / CERRA
    if prod and prod.get("requires_area_with_grid") and "area" in request and "grid" not in request:
        errors.append(f"{dataset_id} uses a Lambert grid; `area` cannot be passed without `grid` (MARS cannot crop Lambert grids).")
    elif prod and prod.get("requires_area_with_grid") and "area" in request and "grid" in request:
        warnings.append("Output will be regridded from native Lambert projection to regular lat/lon; disclose as modified data.")

    # Validate area order [N, W, S, E]
    area = request.get("area")
    if area is not None:
        if not isinstance(area, (list, tuple)) or len(area) != 4:
            errors.append("`area` must be [north, west, south, east]")
        else:
            n, w, s, e = [float(x) for x in area]
            if not (-90 <= s <= n <= 90) or not (-180 <= w <= 180) or not (-180 <= e <= 180):
                errors.append(f"Invalid `area` bounds [N,W,S,E]: {area}")

    # Validate calendar dates if date/year+month+day provided
    time_steps = 1
    if "date" in request:
        dval = request["date"]
        if isinstance(dval, str) and "/" in dval:
            p1, p2 = dval.split("/", 1)
            d1, d2 = _parse_iso_date(p1), _parse_iso_date(p2)
            if d2 < d1:
                errors.append("End date precedes start date")
            time_steps = max(1, (d2 - d1).days + 1) * max(1, len(request.get("time") or [1]))
        elif isinstance(dval, list):
            for item in dval:
                _parse_iso_date(str(item))
            time_steps = len(dval) * max(1, len(request.get("time") or [1]))
        else:
            _parse_iso_date(str(dval))
    elif "year" in request and "month" in request:
        yrs = request["year"] if isinstance(request["year"], list) else [request["year"]]
        mos = request["month"] if isinstance(request["month"], list) else [request["month"]]
        days = request.get("day") or ["01"]
        days = days if isinstance(days, list) else [days]
        for y in yrs:
            for m in mos:
                for d in days:
                    try:
                        dt.date(int(y), int(m), int(d))
                    except ValueError:
                        # Allow standard CDS requests listing 01..31 across months of varying lengths only if multi-month
                        if len(mos) == 1:
                            errors.append(f"Invalid calendar date {y}-{m}-{d}")
        time_steps = len(yrs) * len(mos) * len(days) * max(1, len(request.get("time") or [1]))

    # Rough uncompressed size estimate (distinct from server compressed cost)
    grid_pts = 1
    if area and len(area) == 4 and not errors:
        deg = 0.1 if "land" in dataset_id else 0.25
        n, w, s, e = [float(x) for x in area]
        grid_pts = max(1, int(math.ceil((n - s) / deg) + 1) * int(math.ceil(abs(e - w) / deg) + 1))
    est_bytes = grid_pts * max(1, len(var_list)) * max(1, time_steps) * 4

    return {
        "schema_version": "1.0",
        "valid": len(errors) == 0,
        "dataset_id": dataset_id,
        "store": prod["store"] if prod else "unknown",
        "errors": errors,
        "warnings": warnings,
        "licences": {"state": "not_checked_offline", "required": prod["license"] if prod else "UNKNOWN"},
        "size_estimate": {
            "uncompressed_bytes_approx": est_bytes,
            "grid_points_approx": grid_pts,
            "time_steps_approx": time_steps,
            "variables_count": len(var_list),
            "note": "Local uncompressed estimate only; server queue cost and compressed NetCDF/GRIB size differ.",
        },
        "doi": prod["doi"] if prod else None,
        "attribution": prod["attribution"] if prod else None,
        "download_authorized": False,
    }


def plan_era5_point(
    lat: float,
    lon: float,
    start_date: str,
    end_date: str,
    variables: list[str] | str = "2m_temperature",
) -> dict[str, Any]:
    if not (-90.0 <= float(lat) <= 90.0 and -180.0 <= float(lon) <= 180.0):
        raise ValueError("Latitude must be in [-90, 90] and longitude in [-180, 180]")
    d1, d2 = _parse_iso_date(start_date), _parse_iso_date(end_date)
    if d2 < d1:
        raise ValueError("end_date must be on or after start_date")
    vars_list = [variables] if isinstance(variables, str) else list(variables)
    req = {
        "variable": vars_list,
        "location": {"longitude": float(lon), "latitude": float(lat)},
        "date": f"{d1.isoformat()}/{d2.isoformat()}",
        "data_format": "csv",
    }
    val = validate_cds_request("reanalysis-era5-single-levels-timeseries", req)
    return {
        "schema_version": "1.0",
        "mode": "dry_run_plan_only",
        "dataset_id": "reanalysis-era5-single-levels-timeseries",
        "request": req,
        "validation": val,
        "doi": "10.24381/1cf1ad76",
        "attribution": val["attribution"],
        "download_authorized": False,
    }


def convert_temperature_k_to_c(kelvin: float) -> float:
    return round(float(kelvin) - 273.15, 6)


def deaccumulate_series(records: list[dict[str, Any]], *, value_key: str = "accum_m", scale_to_mm: float = 1000.0) -> list[dict[str, Any]]:
    """Deaccumulate cumulative forecast/reanalysis fields strictly within the same (run_id, member_id) cycle.

    Never subtracts across distinct forecast cycles or ensemble members, and never
    turns a missing step (`None`) into zero.
    """
    out: list[dict[str, Any]] = []
    prev_by_cycle: dict[tuple[str, str], float | None] = {}
    for rec in records:
        cycle = (str(rec.get("run_id", "default")), str(rec.get("member_id", "0")))
        val = rec.get(value_key)
        if val is None:
            out.append({**rec, "increment_mm": None, "status": "MISSING_STEP_PRESERVED"})
            prev_by_cycle[cycle] = None
            continue
        fval = float(val)
        if cycle not in prev_by_cycle:
            # First step of a new cycle starts from 0 within that cycle
            inc = round(fval * scale_to_mm, 6)
            status = "FIRST_STEP_IN_CYCLE"
        elif prev_by_cycle[cycle] is None:
            # Prior step was missing -> increment is unknown, NOT zero!
            inc = None
            status = "UNKNOWN_PREVIOUS_STEP_MISSING"
        else:
            inc = round((fval - prev_by_cycle[cycle]) * scale_to_mm, 6)
            status = "DEACCUMULATED"
        prev_by_cycle[cycle] = fval
        out.append({**rec, "increment_mm": inc, "status": status})
    return out


def verify_forecast_against_observations(pairs: list[dict[str, Any]]) -> dict[str, Any]:
    valid_diffs: list[float] = []
    excluded = 0
    for p in pairs:
        f, o = p.get("forecast"), p.get("observed")
        if f is None or o is None:
            excluded += 1
            continue
        valid_diffs.append(float(f) - float(o))
    if not valid_diffs:
        return {"status": "NO_VALID_PAIRS", "paired_count": 0, "excluded_missing_count": excluded, "bias": None, "mae": None, "rmse": None}
    n = len(valid_diffs)
    bias = sum(valid_diffs) / n
    mae = sum(abs(d) for d in valid_diffs) / n
    rmse = math.sqrt(sum(d * d for d in valid_diffs) / n)
    return {
        "status": "COMPUTED",
        "paired_count": n,
        "excluded_missing_count": excluded,
        "bias": round(bias, 6),
        "mae": round(mae, 6),
        "rmse": round(rmse, 6),
    }


def _canonical_json_bytes(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def evaluate_study_request(request: dict[str, Any], *, incoming_receipt: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate & issue/verify the SIRAG <-> GIS Development `study_request` / `run_receipt` contract."""
    if not isinstance(request, dict) or request.get("kind") != "study_request":
        raise ValueError("Valid `study_request` object with kind='study_request' required")
    req_sha = hashlib.sha256(_canonical_json_bytes(request)).hexdigest()
    study_id = str(request.get("study_id") or "")
    revision = int(request.get("revision", 1))
    mode = str(request.get("mode") or "plan_only")

    if incoming_receipt is not None:
        r_sha = str(incoming_receipt.get("request_sha256") or "")
        r_rev = incoming_receipt.get("revision")
        r_sid = str(incoming_receipt.get("study_id") or "")
        if r_sha != req_sha or r_rev != revision or r_sid != study_id:
            return {
                "schema_version": "1.0",
                "accepted": False,
                "status": "REJECTED_STALE_OR_MISMATCHED_RECEIPT",
                "expected_request_sha256": req_sha,
                "received_request_sha256": r_sha,
                "expected_revision": revision,
                "received_revision": r_rev,
            }
        return {
            "schema_version": "1.0",
            "accepted": True,
            "status": "RECEIPT_VERIFIED",
            "request_sha256": req_sha,
            "receipt_status": incoming_receipt.get("status"),
        }

    # Plan-only never runs computations and returns NOT_RUN with empty artifacts
    if mode == "plan_only":
        return {
            "schema_version": "1.0",
            "kind": "run_receipt",
            "study_id": study_id,
            "revision": revision,
            "request_sha256": req_sha,
            "status": "NOT_RUN",
            "artifacts": [],
            "checks": [
                {"check": "mode_plan_only_guard", "status": "PASS", "detail": "Zero calculations executed in plan_only mode."}
            ],
            "limitations": [
                "Plan-only request; execution requires an updated request and explicit authorization in the runtime environment."
            ],
        }
    return {
        "schema_version": "1.0",
        "kind": "run_receipt",
        "study_id": study_id,
        "revision": revision,
        "request_sha256": req_sha,
        "status": "BLOCKED",
        "artifacts": [],
        "checks": [],
        "limitations": ["Execution outside plan_only requires explicit runtime authorization and verified local inputs."],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG ECMWF Climate & Weather Adapter")
    ap.add_argument("--stdin-json", action="store_true")
    args = ap.parse_args(argv)
    if args.stdin_json:
        p = json.loads(sys.stdin.read() or "{}")
        act = p.get("action")
        if act == "describe":
            res = describe_product(str(p.get("product_id") or ""))
        elif act == "search":
            res = search_products(str(p.get("query") or ""))
        elif act == "check_credentials":
            res = check_credentials(str(p.get("store") or "cds"))
        elif act == "validate_request":
            res = validate_cds_request(str(p.get("dataset_id") or ""), p.get("request") or {})
        elif act == "era5_point_plan":
            res = plan_era5_point(float(p["lat"]), float(p["lon"]), str(p["start_date"]), str(p["end_date"]), p.get("variables") or "2m_temperature")
        elif act == "deaccumulate":
            res = {"records": deaccumulate_series(p.get("records") or [])}
        elif act == "verify_obs":
            res = verify_forecast_against_observations(p.get("pairs") or [])
        elif act == "study_request":
            res = evaluate_study_request(p.get("request") or {}, incoming_receipt=p.get("incoming_receipt"))
        else:
            raise ValueError(f"Unsupported ecmwf_climate_adapter action: {act}")
        print(json.dumps(res, ensure_ascii=False))
        return 0
    ap.error("Use --stdin-json")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
