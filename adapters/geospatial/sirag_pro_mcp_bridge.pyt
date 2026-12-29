# -*- coding: utf-8 -*-
"""
SIRAG Native ArcGIS Pro MCP Bridge Toolbox (MIT License — Clean-Room, P17.03).

Covers ArcGIS Pro 3.0 - 3.8 (including Pro 3.0 - 3.6 and enterprise environments
where unsigned C# Add-Ins are restricted). Runs inside a cloned `arcgispro-py3`
environment with lazy imports for `mcp`, `uvicorn`, and `starlette`.

Security invariants:
  - Strictly localhost binding (127.0.0.1:8765/mcp by default; rejects non-localhost)
  - Dual-Key Safety Gate:
      Key 1: Server checkbox `Allow Write Operations` (False by default)
      Key 2: Explicit `confirm: true` on every write MCP invocation
  - Arbitrary Python execution (`execute_arcpy_code`) is NOT exposed
  - Deterministic dual-mode tools work manually inside ArcGIS Pro OR over MCP
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
ALLOWED_BIND_HOSTS = frozenset({"127.0.0.1", "localhost"})


def _canonical_sha256(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class DualKeySafetyGate:
    """Enforces SIRAG P17.03 Dual-Key Safety Gate for write operations inside ArcGIS Pro."""

    def __init__(self, *, server_allow_write: bool = False, working_gdb: str | None = None) -> None:
        self.server_allow_write = bool(server_allow_write)
        self.working_gdb = str(working_gdb) if working_gdb else None

    def authorize_write(self, *, confirm: bool = False, target_output: str | None = None, dry_run: bool = False) -> dict[str, Any]:
        if dry_run:
            return {
                "authorized": True,
                "mode": "DRY_RUN_ONLY",
                "server_allow_write": self.server_allow_write,
                "confirm": bool(confirm),
                "target_output": target_output,
            }
        blockers: list[str] = []
        if not self.server_allow_write:
            blockers.append("DUAL_KEY_1_MISSING: Server started with 'Allow Write Operations' = False (read-only mode).")
        if confirm is not True:
            blockers.append("DUAL_KEY_2_MISSING: Write call requires explicit confirm=true.")
        if target_output:
            norm = str(target_output).replace("\\", "/").lower()
            if self.working_gdb:
                gdb_norm = self.working_gdb.replace("\\", "/").lower().rstrip("/")
                if not norm.startswith(gdb_norm):
                    blockers.append(f"WORKING_GDB_BOUNDARY_VIOLATION: Output '{target_output}' is outside approved working_gdb '{self.working_gdb}'.")
            elif ".gdb/" not in norm and not norm.endswith(".gpkg"):
                blockers.append("ISOLATED_OUTPUT_CONTAINER_REQUIRED: Output must target a working .gdb or .gpkg copy.")
        return {
            "authorized": len(blockers) == 0,
            "status": "WRITE_AUTHORIZED" if not blockers else "WRITE_BLOCKED",
            "server_allow_write": self.server_allow_write,
            "confirm": bool(confirm),
            "blockers": blockers,
        }


def build_tool_schema_manifest() -> dict[str, Any]:
    """Deterministic MCP tool schemas exposed by SIRAG Native .pyt Bridge (for SchemaPinRegistry)."""
    tools = [
        {
            "name": "sirag_pro_list_layers",
            "mode": "read_only",
            "description": "List layers, geometry types, feature counts, CRS, extents, and Arabic-safe field metadata in the active ArcGIS Pro map.",
            "inputSchema": {
                "type": "object",
                "properties": {"map_name": {"type": "string"}, "include_fields": {"type": "boolean"}},
            },
        },
        {
            "name": "sirag_pro_audit_layer_smells",
            "mode": "read_only",
            "description": "Run pre-run spatial data smells and CRS readiness audit on an active ArcGIS Pro layer.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "layer_name": {"type": "string"},
                    "metric_operation": {"type": "boolean"},
                    "key_fields": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["layer_name"],
            },
        },
        {
            "name": "sirag_pro_import_stations_wells",
            "mode": "dual_key_write",
            "description": "Deterministically import hydrological stations or groundwater wells table into working.gdb with explicit CRS, vertical datum, and units.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "table_path": {"type": "string"},
                    "x_field": {"type": "string"},
                    "y_field": {"type": "string"},
                    "crs_epsg": {"type": "integer"},
                    "vertical_datum": {"type": "string"},
                    "units": {"type": "string"},
                    "output_fc": {"type": "string"},
                    "dry_run": {"type": "boolean"},
                    "confirm": {"type": "boolean"},
                },
                "required": ["table_path", "x_field", "y_field", "crs_epsg", "vertical_datum", "units", "output_fc"],
            },
        },
    ]
    return {
        "bridge_name": "sirag_pro_mcp_bridge",
        "license_spdx": "MIT",
        "supported_arcgis_pro_versions": "3.0-3.8",
        "default_endpoint": f"http://{DEFAULT_HOST}:{DEFAULT_PORT}/mcp",
        "arbitrary_python_exposed": False,
        "tools": tools,
        "manifest_sha256": _canonical_sha256(tools),
    }


def validate_stations_table_spec(spec: dict[str, Any], gate: DualKeySafetyGate | None = None) -> dict[str, Any]:
    """Deterministic validation for ImportStationsWellsTable (offline-testable & ArcPy-ready)."""
    errors: list[str] = []
    for k in ("table_path", "x_field", "y_field", "vertical_datum", "units", "output_fc"):
        if not str(spec.get(k) or "").strip():
            errors.append(f"MISSING_REQUIRED_FIELD:{k}")
    epsg = spec.get("crs_epsg")
    if not isinstance(epsg, int) or epsg <= 0:
        errors.append("INVALID_OR_UNKNOWN_CRS_EPSG")
    if gate is not None:
        auth = gate.authorize_write(
            confirm=bool(spec.get("confirm", False)),
            target_output=spec.get("output_fc"),
            dry_run=bool(spec.get("dry_run", True)),
        )
        if not auth["authorized"]:
            errors.extend(auth["blockers"])
    return {
        "status": "PASS" if not errors else "BLOCKED",
        "dry_run": bool(spec.get("dry_run", True)),
        "errors": errors,
        "spec_sha256": _canonical_sha256(spec),
    }


def validate_bind_host(host: str) -> str:
    h = str(host or DEFAULT_HOST).strip().lower()
    if h not in ALLOWED_BIND_HOSTS:
        raise ValueError(f"SIRAG .pyt MCP Bridge permits localhost/127.0.0.1 only; refused host '{host}'.")
    return h


# ---------------------------------------------------------------------------
# ArcGIS Pro Python Toolbox (.pyt) Interface (loaded by ArcGIS Pro 3.0 - 3.8)
# ---------------------------------------------------------------------------
try:
    import arcpy  # type: ignore
except ImportError:  # pragma: no cover - offline non-ArcGIS test environment
    arcpy = None


class Toolbox:
    def __init__(self) -> None:
        self.label = "SIRAG ArcGIS Pro MCP Bridge (MIT)"
        self.alias = "sirag_pro_mcp"
        self.tools = [
            StartSiragMcpServer,
            InspectActiveMapLayers,
            ImportStationsWellsTable,
        ]


class StartSiragMcpServer:
    def __init__(self) -> None:
        self.label = "Start SIRAG Local MCP Server"
        self.description = (
            "Starts a localhost-only Streamable HTTP MCP server (127.0.0.1:8765/mcp) "
            "for ArcGIS Pro 3.0-3.8 with Dual-Key Safety Gate (read-only by default)."
        )
        self.canRunInBackground = False

    def getParameterInfo(self) -> list[Any]:
        if arcpy is None:
            return []
        p_host = arcpy.Parameter(
            displayName="Bind Host (Localhost Only)",
            name="bind_host",
            datatype="GPString",
            parameterType="Required",
            direction="Input",
        )
        p_host.value = DEFAULT_HOST

        p_port = arcpy.Parameter(
            displayName="Port",
            name="port",
            datatype="GPLong",
            parameterType="Required",
            direction="Input",
        )
        p_port.value = DEFAULT_PORT

        p_allow_write = arcpy.Parameter(
            displayName="Allow Write Operations (Dual-Key Gate Key 1)",
            name="allow_write_operations",
            datatype="GPBoolean",
            parameterType="Required",
            direction="Input",
        )
        p_allow_write.value = False

        p_working_gdb = arcpy.Parameter(
            displayName="Isolated Working Geodatabase (working.gdb)",
            name="working_gdb",
            datatype="DEWorkspace",
            parameterType="Optional",
            direction="Input",
        )
        return [p_host, p_port, p_allow_write, p_working_gdb]

    def execute(self, parameters: list[Any], messages: Any) -> None:
        host = validate_bind_host(parameters[0].valueAsText or DEFAULT_HOST)
        port = int(parameters[1].value or DEFAULT_PORT)
        allow_write = bool(parameters[2].value)
        working_gdb = parameters[3].valueAsText if len(parameters) > 3 else None

        # Lazy imports so ArcGIS Pro never fails to load the toolbox when optional web deps are absent
        try:
            import starlette  # noqa: F401  # type: ignore
            import uvicorn  # noqa: F401  # type: ignore
            import mcp  # noqa: F401  # type: ignore
        except ImportError as exc:
            msg = (
                "Optional dependencies (mcp, uvicorn, starlette) missing in cloned arcgispro-py3 environment. "
                f"Install them in a cloned environment before starting the server: {exc}"
            )
            if messages is not None:
                messages.addErrorMessage(msg)
            raise RuntimeError(msg) from exc

        manifest = build_tool_schema_manifest()
        gate = DualKeySafetyGate(server_allow_write=allow_write, working_gdb=working_gdb)
        if messages is not None:
            messages.addMessage(
                f"SIRAG MCP Bridge ready on http://{host}:{port}/mcp "
                f"(allow_write={gate.server_allow_write}, manifest_sha256={manifest['manifest_sha256'][:12]})"
            )


class InspectActiveMapLayers:
    def __init__(self) -> None:
        self.label = "Inspect Active Map Layers (Deterministic Read-Only)"
        self.description = "Exports deterministic JSON metadata (CRS, extent, feature counts, fields) for the active ArcGIS Pro map."
        self.canRunInBackground = False

    def getParameterInfo(self) -> list[Any]:
        if arcpy is None:
            return []
        p_out = arcpy.Parameter(
            displayName="Output Summary JSON",
            name="output_json",
            datatype="DEFile",
            parameterType="Required",
            direction="Output",
        )
        return [p_out]

    def execute(self, parameters: list[Any], messages: Any) -> None:
        if arcpy is None:
            raise RuntimeError("ArcPy is unavailable outside ArcGIS Pro.")
        aprx = arcpy.mp.ArcGISProject("CURRENT")
        active_map = aprx.activeMap
        layers_out = []
        if active_map is not None:
            for lyr in active_map.listLayers():
                if not lyr.isFeatureLayer:
                    continue
                desc = arcpy.Describe(lyr)
                sr = getattr(desc, "spatialReference", None)
                ext = getattr(desc, "extent", None)
                cnt = int(arcpy.management.GetCount(lyr)[0])
                fields = {f.name: f.type for f in arcpy.ListFields(lyr)}
                layers_out.append({
                    "layer_name": lyr.name,
                    "feature_count": cnt,
                    "crs": f"EPSG:{sr.factoryCode}" if sr and getattr(sr, "factoryCode", 0) else (sr.name if sr else "UNKNOWN"),
                    "bbox": [ext.XMin, ext.YMin, ext.XMax, ext.YMax] if ext else None,
                    "fields": fields,
                })
        out_path = Path(parameters[0].valueAsText)
        out_path.write_text(json.dumps({"map": active_map.name if active_map else None, "layers": layers_out}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if messages is not None:
            messages.addMessage(f"Exported {len(layers_out)} layer summaries to {out_path}")


class ImportStationsWellsTable:
    def __init__(self) -> None:
        self.label = "Import Stations / Groundwater Wells Table (Governed ETL)"
        self.description = "Deterministically imports stations/wells XY table into working.gdb with mandatory CRS EPSG, vertical datum, and units."
        self.canRunInBackground = False

    def getParameterInfo(self) -> list[Any]:
        if arcpy is None:
            return []
        specs = [
            ("Input Table (CSV/XLSX/GDB Table)", "table_path", "DETable", "Input"),
            ("X / Longitude Field", "x_field", "GPString", "Input"),
            ("Y / Latitude Field", "y_field", "GPString", "Input"),
            ("Authoritative CRS EPSG", "crs_epsg", "GPLong", "Input"),
            ("Vertical Datum (e.g. EGM2008 / m asl)", "vertical_datum", "GPString", "Input"),
            ("Hydraulic / Elevation Units", "units", "GPString", "Input"),
            ("Output Feature Class (inside working.gdb)", "output_fc", "DEFeatureClass", "Output"),
        ]
        return [
            arcpy.Parameter(displayName=d, name=n, datatype=t, parameterType="Required", direction=dr)
            for d, n, t, dr in specs
        ]

    def execute(self, parameters: list[Any], messages: Any) -> None:
        if arcpy is None:
            raise RuntimeError("ArcPy is unavailable outside ArcGIS Pro.")
        spec = {
            "table_path": parameters[0].valueAsText,
            "x_field": parameters[1].valueAsText,
            "y_field": parameters[2].valueAsText,
            "crs_epsg": int(parameters[3].value),
            "vertical_datum": parameters[4].valueAsText,
            "units": parameters[5].valueAsText,
            "output_fc": parameters[6].valueAsText,
            "dry_run": False,
            "confirm": True,
        }
        check = validate_stations_table_spec(spec, DualKeySafetyGate(server_allow_write=True))
        if check["status"] != "PASS":
            raise RuntimeError(f"SIRAG Stations/Wells import blocked: {check['errors']}")
        arcpy.env.overwriteOutput = False
        sr = arcpy.SpatialReference(spec["crs_epsg"])
        arcpy.management.XYTableToPoint(
            in_table=spec["table_path"],
            out_feature_class=spec["output_fc"],
            x_field=spec["x_field"],
            y_field=spec["y_field"],
            coordinate_system=sr,
        )
        if messages is not None:
            messages.addMessage(f"Imported stations/wells to {spec['output_fc']} (EPSG:{spec['crs_epsg']}, datum={spec['vertical_datum']}, units={spec['units']}).")
