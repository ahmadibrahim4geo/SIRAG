#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SIRAG Phase 17 (P17.03) — Opt-In Client for Esri Official MCP Servers.

Covers Esri's two official Streamable HTTP MCP offerings:
  1. esri_location_platform_mcp (ArcGIS Location Platform / Location Services):
     Geocoding/Places, Routing/Logistics, GeoEnrichment/Demographics, Elevation/Terrain, Static Maps.
     Requires explicit opt-in consent, credits disclosure acknowledgment, and evaluates free/open alternatives first.
  2. esri_enterprise_mcp (ArcGIS Enterprise):
     Organization-governed private maps, layers, and Enterprise Geoprocessing tools under RBAC.
     Requires explicit opt-in consent, HTTPS enterprise portal endpoint, and RBAC auth presence (never logs tokens).

Never auto-enabled; strictly opt-in under SIRAG TaskContract & network_policy=ALLOW.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.parse
from typing import Any

LOCATION_SERVICES_FREE_ALTERNATIVES = {
    "geocoding": ["Nominatim / OpenStreetMap (open)", "SIRAG local gazetteer (15,873 entries, offline)"],
    "places": ["OpenStreetMap Overpass API (open)", "Overture Maps Places (open)"],
    "routing": ["Local NetworkX / OSMnx road graph (offline)", "OSRM / Valhalla (open self-hosted)"],
    "elevation": ["OpenTopography Copernicus GLO-30 / SRTM (open via PyGeoFetch)", "Local DEM raster"],
    "geoenrichment": ["National official census / WorldPop / HDX (open)"],
    "static_maps": ["SIRAG local scientific cartography (map_native.py / QGIS / Matplotlib)"],
}


def authorize_esri_location_platform_call(
    *,
    service: str,
    opt_in_consent: bool = False,
    credits_disclosure_acknowledged: bool = False,
    network_policy: str = "DENY",
    prefer_free_checked: bool = False,
    api_key_present: bool = False,
    estimated_credits: float | None = None,
    max_credits_budget: float | None = None,
) -> dict[str, Any]:
    """Gate opt-in ArcGIS Location Platform MCP calls with explicit credits disclosure and free-first preference."""
    svc = str(service or "").strip().lower()
    blockers: list[str] = []

    if svc not in LOCATION_SERVICES_FREE_ALTERNATIVES:
        blockers.append(f"UNSUPPORTED_ESRI_LOCATION_SERVICE:{svc}")
    if str(network_policy).upper() != "ALLOW":
        blockers.append("NETWORK_DENIED: Explicit network_policy=ALLOW required for Esri cloud MCP.")
    if opt_in_consent is not True:
        blockers.append("OPT_IN_CONSENT_REQUIRED: Esri Location Platform MCP is commercial opt-in and never auto-enabled.")
    if credits_disclosure_acknowledged is not True:
        blockers.append("CREDITS_DISCLOSURE_REQUIRED: User must acknowledge Esri service credit consumption before execution.")
    if prefer_free_checked is not True:
        blockers.append("FREE_FIRST_CHECK_REQUIRED: Evaluate free/open alternatives before authorizing paid Esri credits.")
    if api_key_present is not True:
        blockers.append("MISSING_ESRI_CREDENTIALS: Provide authorized ArcGIS Location Platform API key/OAuth token via environment.")
    if estimated_credits is not None and max_credits_budget is not None and float(estimated_credits) > float(max_credits_budget):
        blockers.append(f"CREDITS_BUDGET_EXCEEDED:{estimated_credits}>{max_credits_budget}")

    return {
        "authorized": len(blockers) == 0,
        "status": "AUTHORIZED_OPT_IN_ESRI_LOCATION" if not blockers else "BLOCKED",
        "provider_id": "esri_location_platform_mcp",
        "service": svc,
        "free_open_alternatives": LOCATION_SERVICES_FREE_ALTERNATIVES.get(svc, []),
        "auto_enabled": False,
        "blockers": blockers,
    }


def authorize_esri_enterprise_call(
    *,
    portal_mcp_url: str,
    operation: str = "inspect_layers",
    opt_in_consent: bool = False,
    network_policy: str = "DENY",
    rbac_token_present: bool = False,
    rbac_role: str | None = None,
    confirm_write: bool = False,
) -> dict[str, Any]:
    """Gate opt-in ArcGIS Enterprise MCP calls under HTTPS + institutional RBAC."""
    blockers: list[str] = []
    parsed = urllib.parse.urlparse(str(portal_mcp_url or "").strip())
    if parsed.scheme != "https" or not parsed.hostname:
        blockers.append("HTTPS_ENTERPRISE_ENDPOINT_REQUIRED: ArcGIS Enterprise MCP requires a valid HTTPS portal URL.")
    if str(network_policy).upper() != "ALLOW":
        blockers.append("NETWORK_DENIED: Explicit network_policy=ALLOW required for ArcGIS Enterprise MCP.")
    if opt_in_consent is not True:
        blockers.append("OPT_IN_CONSENT_REQUIRED: ArcGIS Enterprise MCP requires explicit researcher/institution opt-in.")
    if rbac_token_present is not True:
        blockers.append("RBAC_AUTH_REQUIRED: Institutional OAuth/RBAC token must be supplied via secure environment (never logged).")
    if str(operation).lower() in ("gp_run", "edit_features", "publish") and confirm_write is not True:
        blockers.append("ENTERPRISE_WRITE_CONFIRMATION_REQUIRED: Explicit confirm_write=True required for mutating Enterprise operations.")

    return {
        "authorized": len(blockers) == 0,
        "status": "AUTHORIZED_OPT_IN_ESRI_ENTERPRISE" if not blockers else "BLOCKED",
        "provider_id": "esri_enterprise_mcp",
        "portal_host": parsed.hostname,
        "operation": operation,
        "rbac_role": rbac_role,
        "auto_enabled": False,
        "blockers": blockers,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG P17.03 Esri Official MCP Opt-In Client")
    ap.add_argument("--stdin-json", action="store_true")
    args = ap.parse_args(argv)
    if args.stdin_json:
        payload = json.loads(sys.stdin.read() or "{}")
        target = str(payload.get("target") or "location_platform").lower()
        if target == "enterprise":
            out = authorize_esri_enterprise_call(
                portal_mcp_url=payload.get("portal_mcp_url", ""),
                operation=payload.get("operation", "inspect_layers"),
                opt_in_consent=bool(payload.get("opt_in_consent", False)),
                network_policy=str(payload.get("network_policy", "DENY")),
                rbac_token_present=bool(payload.get("rbac_token_present", False)),
                rbac_role=payload.get("rbac_role"),
                confirm_write=bool(payload.get("confirm_write", False)),
            )
        else:
            out = authorize_esri_location_platform_call(
                service=payload.get("service", ""),
                opt_in_consent=bool(payload.get("opt_in_consent", False)),
                credits_disclosure_acknowledged=bool(payload.get("credits_disclosure_acknowledged", False)),
                network_policy=str(payload.get("network_policy", "DENY")),
                prefer_free_checked=bool(payload.get("prefer_free_checked", False)),
                api_key_present=bool(payload.get("api_key_present", False)),
                estimated_credits=payload.get("estimated_credits"),
                max_credits_budget=payload.get("max_credits_budget"),
            )
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    print(json.dumps({
        "client": "esri_official_mcp_client",
        "auto_enabled": False,
        "supported_targets": ["location_platform", "enterprise"],
        "location_services": sorted(LOCATION_SERVICES_FREE_ALTERNATIVES.keys()),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
