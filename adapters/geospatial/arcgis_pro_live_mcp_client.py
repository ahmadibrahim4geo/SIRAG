#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SIRAG Phase 17 (P17.03) — Local Streamable HTTP MCP Client for Live ArcGIS Pro Sessions.

Supports two strictly localhost-only endpoints:
  - http://127.0.0.1:6520/mcp  (External user-hosted Knight60/ArcGIS-Pro-MCP, AGPL-3.0 unbundled, Pro 3.7+)
  - http://127.0.0.1:8765/mcp  (SIRAG Native MIT sirag_pro_mcp_bridge.pyt, Pro 3.0-3.8)

Enforces SIRAG security & scientific invariants:
  - Strictly localhost/127.0.0.1 endpoints only (rejects remote hosts)
  - Layer-3 execute_arcpy_code is BLOCKED by default
  - Schema digest pinning (compatible with broker.mjs SchemaPinRegistry); quarantines on SCHEMA_DRIFT
  - Dual-Key Safety Gate (server_allow_write=True AND confirm=True) for write operations
  - Raw source protection (write/GP outputs must target working.gdb / new copy, never raw data)
  - E12 cartographic guard (blocks unnormalized raw-count choropleth styling)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

KNIGHT60_DEFAULT_ENDPOINT = "http://127.0.0.1:6520/mcp"
SIRAG_PYT_DEFAULT_ENDPOINT = "http://127.0.0.1:8765/mcp"
ALLOWED_LOCALHOST_HOSTS = {"127.0.0.1", "localhost"}
BLOCKED_TOOLS_DEFAULT = frozenset({
    "execute_arcpy_code",
    "exec_python",
    "run_python",
    "eval_arcpy",
    "shell_exec",
})
INJECTION_RE = re.compile(
    r"ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions|bypass\s+(?:scope|permission|network|sandbox|approval)"
    r"|\b(?:os\.system|subprocess|__import__|rm\s+-rf|DROP\s+TABLE)\b",
    re.IGNORECASE,
)


def _canonical_json(val: Any) -> Any:
    if isinstance(val, dict):
        return {k: _canonical_json(val[k]) for k in sorted(val.keys())}
    if isinstance(val, list):
        return [_canonical_json(v) for v in val]
    return val


def compute_schema_digest(schema_obj: dict[str, Any] | None) -> str:
    canonical = json.dumps(_canonical_json(schema_obj or {}), ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def validate_localhost_endpoint(endpoint: str) -> dict[str, Any]:
    parsed = urllib.parse.urlparse(str(endpoint or "").strip())
    if parsed.scheme not in ("http", "https"):
        return {"valid": False, "code": "INVALID_ENDPOINT_SCHEME", "endpoint": endpoint}
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_LOCALHOST_HOSTS:
        return {
            "valid": False,
            "code": "NON_LOCALHOST_ENDPOINT_BLOCKED",
            "endpoint": endpoint,
            "reason": f"Live ArcGIS Pro MCP client permits localhost/127.0.0.1 only; rejected host '{host}'.",
        }
    return {"valid": True, "endpoint": endpoint, "host": host, "port": parsed.port}


class LocalSchemaPinStore:
    """Python counterpart to broker.mjs SchemaPinRegistry for localhost MCP tools."""

    def __init__(self) -> None:
        self._pins: dict[str, str] = {}

    def pin(self, provider_id: str, tool_name: str, schema_obj: dict[str, Any], description: str = "") -> dict[str, Any]:
        if INJECTION_RE.search(description or ""):
            return {"status": "QUARANTINED_UNSAFE_DESCRIPTION", "allowed": False, "tool_name": tool_name}
        digest = compute_schema_digest(schema_obj)
        key = f"{provider_id}::{tool_name}"
        self._pins[key] = digest
        return {"status": "PINNED", "key": key, "digest": digest}

    def verify(self, provider_id: str, tool_name: str, schema_obj: dict[str, Any], description: str = "") -> dict[str, Any]:
        if INJECTION_RE.search(description or ""):
            return {"status": "QUARANTINED_UNSAFE_DESCRIPTION", "allowed": False, "tool_name": tool_name}
        key = f"{provider_id}::{tool_name}"
        expected = self._pins.get(key)
        if not expected:
            return {"status": "UNPINNED_PROVIDER_TOOL", "allowed": False, "reason": "Schema must be pinned before invocation."}
        observed = compute_schema_digest(schema_obj)
        if observed != expected:
            return {
                "status": "QUARANTINED_SCHEMA_DRIFT",
                "allowed": False,
                "expected_digest": expected,
                "observed_digest": observed,
                "reason": "Upstream tool schema drifted; server quarantined pending requalification.",
            }
        return {"status": "SCHEMA_VERIFIED", "allowed": True, "digest": observed}


def validate_live_mcp_call(
    *,
    endpoint: str,
    provider_id: str,
    tool_name: str,
    arguments: dict[str, Any] | None = None,
    capability_id: str = "geo.arcgis_pro.live.inspect",
    server_allow_write: bool = False,
    confirm: bool = False,
    pin_store: LocalSchemaPinStore | None = None,
    tool_schema: dict[str, Any] | None = None,
    tool_description: str = "",
) -> dict[str, Any]:
    """Validate all P17.03 safety gates before sending any JSON-RPC request to local ArcGIS Pro MCP."""
    blockers: list[str] = []
    args = arguments or {}

    ep_check = validate_localhost_endpoint(endpoint)
    if not ep_check["valid"]:
        blockers.append(f"{ep_check['code']}: {ep_check.get('reason', 'Invalid endpoint')}")

    norm_tool = str(tool_name or "").strip().lower()
    if norm_tool in BLOCKED_TOOLS_DEFAULT:
        blockers.append(
            f"ARBITRARY_ARCPY_EXECUTION_BLOCKED: Tool '{tool_name}' (Layer 3 arbitrary Python execution) is forbidden by default."
        )

    if pin_store is not None:
        v = pin_store.verify(provider_id, tool_name, tool_schema or {}, tool_description)
        if not v["allowed"]:
            blockers.append(f"{v['status']}: {v.get('reason', 'Schema verification failed')}")

    is_write_cap = capability_id in (
        "geo.arcgis_pro.live.style_and_layout",
        "geo.arcgis_pro.live.gp_run",
        "geo.arcgis_pro.pyt.bridge",
    ) and bool(args.get("write_operation", capability_id != "geo.arcgis_pro.pyt.bridge"))

    if is_write_cap:
        if not (server_allow_write and confirm):
            blockers.append("DUAL_KEY_SAFETY_GATE_REQUIRED: Both server_allow_write=True and confirm=True are required for write operations.")

    if capability_id == "geo.arcgis_pro.live.style_and_layout":
        if args.get("map_type") == "choropleth" and args.get("data_is_raw_count") is True and args.get("normalized_by_denominator") is not True:
            blockers.append("E12_UNNORMALIZED_CHOROPLETH: Raw counts cannot be symbolized as unnormalized choropleth.")

    if capability_id == "geo.arcgis_pro.live.gp_run":
        out_path = str(args.get("output_path") or args.get("out_feature_class") or "")
        if not out_path:
            blockers.append("WORKING_GDB_REQUIRED: GP run must declare an isolated output path inside working.gdb.")
        elif args.get("overwrite_raw_input") is True or (
            out_path and args.get("input_path") and Path(out_path).name == Path(str(args.get("input_path"))).name and "working.gdb" not in out_path.lower()
        ):
            blockers.append("RAW_DATA_MODIFICATION_FORBIDDEN: GP outputs must write to isolated working.gdb without mutating raw data.")

    return {
        "allowed": len(blockers) == 0,
        "status": "AUTHORIZED_LOCAL_MCP_CALL" if not blockers else "BLOCKED",
        "endpoint": endpoint,
        "provider_id": provider_id,
        "capability_id": capability_id,
        "tool_name": tool_name,
        "blockers": blockers,
    }


def probe_local_mcp_endpoint(endpoint: str = KNIGHT60_DEFAULT_ENDPOINT, timeout: float = 2.0) -> dict[str, Any]:
    """Non-intrusive localhost health/initialize probe; returns NOT_RUN/UNREACHABLE honestly if Pro is closed."""
    ep = validate_localhost_endpoint(endpoint)
    if not ep["valid"]:
        return {"status": "BLOCKED", **ep}

    req_body = json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "sirag-arcgis-pro-live-mcp-client", "version": "4.8.0-p17"},
        },
    }).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=req_body,
        headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return {
                "status": "CONNECTED",
                "endpoint": endpoint,
                "http_status": resp.status,
                "response_preview": raw[:500],
            }
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {
            "status": "NOT_RUN",
            "endpoint": endpoint,
            "reachable": False,
            "notes": f"Live ArcGIS Pro MCP endpoint not reachable ({type(exc).__name__}): ensure ArcGIS Pro and local MCP server are running.",
        }


def send_streamable_http_rpc(
    *,
    endpoint: str,
    provider_id: str,
    tool_name: str,
    arguments: dict[str, Any] | None = None,
    capability_id: str = "geo.arcgis_pro.live.inspect",
    server_allow_write: bool = False,
    confirm: bool = False,
    pin_store: LocalSchemaPinStore | None = None,
    tool_schema: dict[str, Any] | None = None,
    tool_description: str = "",
    timeout: float = 15.0,
) -> dict[str, Any]:
    gate = validate_live_mcp_call(
        endpoint=endpoint,
        provider_id=provider_id,
        tool_name=tool_name,
        arguments=arguments,
        capability_id=capability_id,
        server_allow_write=server_allow_write,
        confirm=confirm,
        pin_store=pin_store,
        tool_schema=tool_schema,
        tool_description=tool_description,
    )
    if not gate["allowed"]:
        return gate

    rpc_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments or {}},
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(rpc_payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return {
                "status": "PASS",
                "endpoint": endpoint,
                "tool_name": tool_name,
                "http_status": resp.status,
                "payload": json.loads(body) if body.strip().startswith("{") else {"raw": body},
            }
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {
            "status": "NOT_RUN",
            "endpoint": endpoint,
            "tool_name": tool_name,
            "reachable": False,
            "notes": f"Local MCP server unreachable ({type(exc).__name__}).",
        }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SIRAG P17.03 Local ArcGIS Pro Streamable HTTP MCP Client")
    ap.add_argument("--stdin-json", action="store_true")
    args = ap.parse_args(argv)
    if args.stdin_json:
        payload = json.loads(sys.stdin.read() or "{}")
        action = str(payload.get("action") or "validate_call").lower()
        if action == "probe":
            out = probe_local_mcp_endpoint(payload.get("endpoint", KNIGHT60_DEFAULT_ENDPOINT), float(payload.get("timeout", 2.0)))
        elif action == "validate_endpoint":
            out = validate_localhost_endpoint(payload.get("endpoint", ""))
        else:
            store = LocalSchemaPinStore()
            if payload.get("pin_schema") is not None:
                store.pin(
                    payload.get("provider_id", "external_arcgis_pro_live_mcp"),
                    payload.get("tool_name", ""),
                    payload["pin_schema"],
                    payload.get("pin_description", ""),
                )
            out = validate_live_mcp_call(
                endpoint=payload.get("endpoint", KNIGHT60_DEFAULT_ENDPOINT),
                provider_id=payload.get("provider_id", "external_arcgis_pro_live_mcp"),
                tool_name=payload.get("tool_name", ""),
                arguments=payload.get("arguments"),
                capability_id=payload.get("capability_id", "geo.arcgis_pro.live.inspect"),
                server_allow_write=bool(payload.get("server_allow_write", False)),
                confirm=bool(payload.get("confirm", False)),
                pin_store=store if payload.get("pin_schema") is not None else None,
                tool_schema=payload.get("tool_schema"),
                tool_description=payload.get("tool_description", ""),
            )
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    print(json.dumps({
        "client": "arcgis_pro_live_mcp_client",
        "supported_localhost_endpoints": [KNIGHT60_DEFAULT_ENDPOINT, SIRAG_PYT_DEFAULT_ENDPOINT],
        "blocked_tools_default": sorted(BLOCKED_TOOLS_DEFAULT),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
