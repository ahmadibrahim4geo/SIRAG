# -*- coding: utf-8 -*-
"""Build the unified canonical SGME geospatial capability registry (P16.04).

Single source of truth linking:
  - engine_registry
  - provider_registry
  - capability_registry (non-duplicated scientific capabilities with multi-engine bindings)
  - method_registry (cross-referenced to M1 101 + M2 27 method matrices)
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = ROOT / "core" / "geospatial" / "capability-registry.json"

FAMILY_CAPABILITY_DEFAULTS = {
    "basic-operations": ("local_library", "python_geo", ["Polygon", "LineString", "Point"], True, "preserve_nodata"),
    "proximity": ("local_library", "python_geo", ["Point", "LineString", "Polygon"], True, "preserve_nodata"),
    "networks": ("local_library", "python_geo", ["LineString", "Point"], True, "unreachable_explicit"),
    "density-pattern": ("local_library", "python_geo", ["Point", "Polygon"], True, "preserve_nodata"),
    "spatial-statistics": ("local_library", "python_geo", ["Polygon", "Point"], True, "exclude_missing"),
    "spatial-modeling": ("local_library", "python_geo", ["Polygon", "Point"], True, "exclude_missing"),
    "interpolation": ("local_library", "python_geo", ["Point"], True, "mask_outside_hull"),
    "multicriteria": ("local_library", "python_geo", ["Raster", "Polygon"], True, "mask_nodata"),
    "terrain": ("local_library", "python_geo", ["Raster"], True, "preserve_nodata"),
    "hydrology": ("local_library", "python_geo", ["Raster", "LineString", "Polygon"], True, "preserve_nodata"),
    "surface-hydrology": ("local_library", "python_geo", ["Polygon", "LineString", "TimeSeries"], False, "explicit_missing"),
    "hydraulics": ("local_library", "swmm", ["LineString", "Point", "TimeSeries"], False, "explicit_missing"),
    "groundwater": ("worker", "modflow6", ["Raster", "Point", "ModelState"], True, "explicit_missing"),
    "hazards": ("local_library", "python_geo", ["Raster", "Polygon"], True, "preserve_nodata"),
    "urban": ("local_library", "python_geo", ["Polygon", "Raster"], True, "explicit_missing"),
    "population": ("local_library", "python_geo", ["Polygon", "Table"], True, "explicit_missing"),
    "services": ("local_library", "python_geo", ["Point", "Polygon", "Network"], True, "unreachable_explicit"),
    "climate": ("local_library", "python_geo", ["TimeSeries", "Raster", "Point"], False, "explicit_missing"),
    "remote-sensing": ("local_library", "python_geo", ["Raster"], True, "qa_cloud_mask"),
    "geoai-eo": ("local_library", "python_geo", ["Raster", "Vector"], True, "qa_cloud_mask"),
    "visibility": ("local_library", "python_geo", ["Raster", "Point"], True, "preserve_nodata"),
    "landscape": ("local_library", "python_geo", ["Raster", "Polygon"], True, "preserve_nodata"),
    "spatiotemporal": ("local_library", "python_geo", ["TimeSeries", "Polygon", "Raster"], False, "explicit_missing"),
    "geoai": ("local_library", "python_geo", ["Point", "Polygon", "Raster"], True, "block_cv_required"),
    "human-geography": ("local_library", "sirag_node_equations", ["Polygon", "Point", "Table"], False, "explicit_missing"),
    "iot-aiot": ("local_library", "python_geo", ["TimeSeries", "Point"], False, "explicit_missing"),
    "security-provenance": ("local_library", "sirag_node_equations", ["Metadata"], False, "explicit_missing"),
}

EXTRA_UTILITIES = [
    {
        "capability_id": "geo.dataset.inspect",
        "method_ids": [],
        "domain": "data_io",
        "title_en": "Inspect Spatial Dataset Metadata & CRS",
        "title_ar": "فحص بيانات المصدر المكاني ونظام الإحداثيات",
        "keywords": ["inspect", "metadata", "crs", "extent", "schema", "فحص", "بيانات", "إحداثيات", "نطاق"],
        "provider_id": "sirag_local_python",
        "engine_id": "python_geo",
        "transport": "local_library",
        "native_tool_name": "scripts/geospatial_capabilities.py",
        "semantics": {"units": "source_native", "crs_constraints": ["EXPLICIT_REQUIRED"], "vertical_datum_required": False, "nodata_policy": "preserve_nodata", "supported_geometry_types": ["Vector", "Raster", "Table"]},
        "bindings": [
            {"engine_id": "python_geo", "transport": "local_library", "adapter": "scripts/geospatial_capabilities.py", "license_spdx": "MIT/BSD"},
            {"engine_id": "spatialite_sqlite", "transport": "local_library", "adapter": "adapters/geospatial/spatial_db_adapter.py", "license_spdx": "Public-Domain/MPL"},
        ],
        "permissions": {"read": ["workspace"], "write": [], "network": [], "destructive": False, "resource_budget": {"max_memory_mb": 512, "max_runtime_s": 30}},
    },
    {
        "capability_id": "geo.crs.reproject",
        "method_ids": ["reproject"],
        "domain": "crs_geodesy",
        "title_en": "Precision CRS Transformation & Datum/Epoch Validation",
        "title_ar": "تحويل الإحداثيات الدقيق والتحقق من المرجع والحقبة",
        "keywords": ["crs", "reproject", "proj", "epsg", "datum", "epoch", "mdar", "إحداثيات", "إسقاط", "تحويل"],
        "provider_id": "sirag_local_python",
        "engine_id": "python_geo",
        "transport": "local_library",
        "native_tool_name": "scripts/geodesy_precision.py",
        "semantics": {"units": "m_or_deg_explicit", "crs_constraints": ["EXPLICIT_SOURCE_AND_TARGET", "NO_SILENT_BALLPARK"], "vertical_datum_required": False, "nodata_policy": "preserve_nodata", "supported_geometry_types": ["Point", "LineString", "Polygon", "Raster"]},
        "bindings": [
            {"engine_id": "python_geo", "transport": "local_library", "adapter": "scripts/geodesy_precision.py", "license_spdx": "MIT/BSD"},
            {"engine_id": "owner_mdar", "transport": "local_library", "adapter": "adapters/owner_projects/owner_adapters.py", "license_spdx": "MIT/Owner"},
            {"engine_id": "qgis", "transport": "worker", "adapter": "adapters/geospatial/qgis_adapter.py", "license_spdx": "GPL-2.0-host-external"},
        ],
        "permissions": {"read": ["workspace"], "write": ["workspace_new_copy"], "network": [], "destructive": False, "resource_budget": {"max_memory_mb": 1024, "max_runtime_s": 60}},
    },
    {
        "capability_id": "geo.cartography.render",
        "method_ids": ["choropleth"],
        "domain": "cartography",
        "title_en": "Scientific Arabic/English Cartographic Map & Layout Export",
        "title_ar": "إنتاج الخرائط العلمية والطباعة ثلاثمائة نقطة/بوصة",
        "keywords": ["map", "cartography", "layout", "qgis", "choropleth", "arabic", "rtl", "خريطة", "كارتوغرافيا", "تخطيط"],
        "provider_id": "sirag_local_python",
        "engine_id": "python_geo",
        "transport": "local_library",
        "native_tool_name": "adapters/geospatial/python_geo_adapter.py",
        "semantics": {"units": "normalized_rate_or_metric", "crs_constraints": ["PROJECTED_METRIC_FOR_DENSITY"], "vertical_datum_required": False, "nodata_policy": "explicit_nodata_legend", "supported_geometry_types": ["Polygon", "LineString", "Point", "Raster"]},
        "permissions": {"read": ["workspace"], "write": ["workspace_new_copy"], "network": [], "destructive": False, "resource_budget": {"max_memory_mb": 2048, "max_runtime_s": 120}},
        "bindings": [
            {"engine_id": "python_geo", "transport": "local_library", "adapter": "adapters/geospatial/python_geo_adapter.py", "license_spdx": "MIT/BSD"},
            {"engine_id": "qgis", "transport": "worker", "adapter": "adapters/geospatial/qgis_adapter.py", "license_spdx": "GPL-2.0-host-external"},
        ],
    },
    {
        "capability_id": "geo.db.query_readonly",
        "method_ids": [],
        "domain": "storage_services",
        "title_en": "Read-Only Parameterized Spatial SQL Query (SpatiaLite/GeoPackage/PostGIS)",
        "title_ar": "استعلام قواعد البيانات المكانية للقراءة فقط",
        "keywords": ["sql", "postgis", "spatialite", "geopackage", "database", "query", "قاعدة بيانات", "استعلام"],
        "provider_id": "sirag_spatial_db",
        "engine_id": "spatialite_sqlite",
        "transport": "local_library",
        "native_tool_name": "adapters/geospatial/spatial_db_adapter.py",
        "semantics": {"units": "schema_explicit", "crs_constraints": ["EXPLICIT_SRID"], "vertical_datum_required": False, "nodata_policy": "sql_null_explicit", "supported_geometry_types": ["Vector", "Table"]},
        "bindings": [
            {"engine_id": "spatialite_sqlite", "transport": "local_library", "adapter": "adapters/geospatial/spatial_db_adapter.py", "license_spdx": "MIT"},
            {"engine_id": "postgis_readonly", "transport": "database_readonly", "adapter": "adapters/geospatial/spatial_db_adapter.py", "license_spdx": "MIT/External"},
        ],
        "permissions": {"read": ["workspace", "approved_db"], "write": [], "network": [], "destructive": False, "resource_budget": {"max_memory_mb": 1024, "max_runtime_s": 30}},
    },
    {
        "capability_id": "geo.stac.discover",
        "method_ids": ["stac-cog-zarr-geoparquet"],
        "domain": "storage_services",
        "title_en": "Bounded STAC / OGC / GeoData Discovery (Metadata Only)",
        "title_ar": "اكتشاف البيانات المكانية وSTAC وOGC",
        "keywords": ["stac", "ogc", "wms", "wfs", "features", "catalog", "discovery", "اكتشاف", "مصادر", "بيانات"],
        "provider_id": "sirag_stac_ogc",
        "engine_id": "sirag_node_equations",
        "transport": "approved_http",
        "native_tool_name": "scripts/geodata_discovery.mjs",
        "semantics": {"units": "wgs84_bbox_metadata", "crs_constraints": ["WGS84_BBOX_VALIDATION"], "vertical_datum_required": False, "nodata_policy": "metadata_distinct_from_asset", "supported_geometry_types": ["Metadata"]},
        "bindings": [
            {"engine_id": "sirag_node_equations", "transport": "local_library", "adapter": "scripts/geodata_discovery.mjs", "license_spdx": "MIT"},
            {"engine_id": "python_geo", "transport": "local_library", "adapter": "scripts/ogc_stac_interop.py", "license_spdx": "MIT"},
        ],
        "permissions": {"read": ["public_metadata_approved"], "write": [], "network": ["approved_public_endpoints_only"], "destructive": False, "resource_budget": {"max_memory_mb": 512, "max_runtime_s": 30}},
    },
    # -----------------------------------------------------------------------
    # Phase 17 (P17.02) — PyGeoFetch Unified EO Data Capabilities (MIT)
    # -----------------------------------------------------------------------
    {
        "capability_id": "geo.eo.federated_search",
        "method_ids": [],
        "domain": "remote-sensing",
        "title_en": "Federated EO Scene Search to scenes.geojson (PyGeoFetch Open-First)",
        "title_ar": "البحث الموحد للبيانات الفضائية وتصدير scenes.geojson",
        "keywords": ["pygeofetch", "eo", "sentinel", "landsat", "planetary_computer", "element84", "scenes.geojson", "استشعار", "قمر", "بيانات فضائية"],
        "provider_id": "sirag_eo_pygeofetch",
        "engine_id": "python_geo",
        "transport": "approved_http",
        "native_tool_name": "adapters/geospatial/pygeofetch_adapter.py",
        "semantics": {"units": "wgs84_bbox_metadata", "crs_constraints": ["WGS84_BBOX_VALIDATION"], "vertical_datum_required": False, "nodata_policy": "metadata_distinct_from_asset", "supported_geometry_types": ["Metadata", "Polygon"]},
        "bindings": [
            {"engine_id": "python_geo", "transport": "approved_http", "adapter": "adapters/geospatial/pygeofetch_adapter.py", "license_spdx": "MIT"},
        ],
        "permissions": {"read": ["public_metadata_approved"], "write": ["workspace_new_copy"], "network": ["approved_open_eo_providers"], "destructive": False, "resource_budget": {"max_memory_mb": 1024, "max_runtime_s": 60, "max_download_mb": 50}},
    },
    {
        "capability_id": "geo.eo.preflight_screen",
        "method_ids": [],
        "domain": "remote-sensing",
        "title_en": "EO PreflightGate Screening (Cloud, AOI Overlap, Bands, Credentials, Budget)",
        "title_ar": "الفحص المسبق للبيانات الفضائية PreflightGate",
        "keywords": ["pygeofetch", "preflight", "cloud", "aoi", "scenes.geojson", "سحب", "فحص مسبق"],
        "provider_id": "sirag_eo_pygeofetch",
        "engine_id": "python_geo",
        "transport": "local_library",
        "native_tool_name": "adapters/geospatial/pygeofetch_adapter.py",
        "semantics": {"units": "percent_and_ratio", "crs_constraints": ["WGS84_BBOX_VALIDATION"], "vertical_datum_required": False, "nodata_policy": "explicit_missing_metadata", "supported_geometry_types": ["Metadata"]},
        "bindings": [
            {"engine_id": "python_geo", "transport": "local_library", "adapter": "adapters/geospatial/pygeofetch_adapter.py", "license_spdx": "MIT"},
        ],
        "permissions": {"read": ["workspace"], "write": [], "network": [], "destructive": False, "resource_budget": {"max_memory_mb": 512, "max_runtime_s": 30, "max_download_mb": 0}},
    },
    {
        "capability_id": "geo.eo.stream_cog_aoi",
        "method_ids": [],
        "domain": "remote-sensing",
        "title_en": "AOI-Bounded COG Band Streaming with SHA-256 & Automatic DMC/DQR v3.0",
        "title_ar": "بث نطاقات COG لمنطقة الدراسة وتوليد بطاقة DMC/DQR v3.0",
        "keywords": ["pygeofetch", "cog", "stream", "geotiff", "aoi", "dmc", "dqr", "بث", "راستر"],
        "provider_id": "sirag_eo_pygeofetch",
        "engine_id": "python_geo",
        "transport": "approved_http",
        "native_tool_name": "adapters/geospatial/pygeofetch_adapter.py",
        "semantics": {"units": "sensor_scaled_explicit", "crs_constraints": ["EXPLICIT_CRS"], "vertical_datum_required": False, "nodata_policy": "qa_cloud_mask", "supported_geometry_types": ["Raster"]},
        "bindings": [
            {"engine_id": "python_geo", "transport": "approved_http", "adapter": "adapters/geospatial/pygeofetch_adapter.py", "license_spdx": "MIT"},
        ],
        "permissions": {"read": ["workspace", "approved_open_eo_providers"], "write": ["workspace_new_copy"], "network": ["approved_open_eo_providers"], "destructive": False, "resource_budget": {"max_memory_mb": 2048, "max_runtime_s": 180, "max_download_mb": 250}},
    },
    {
        "capability_id": "geo.eo.insar_baseline_prepare",
        "method_ids": [],
        "domain": "remote-sensing",
        "title_en": "Sentinel-1 SLC InSAR Baseline & Coherence Network Preparation",
        "title_ar": "تجهيز خطوط الأساس وشبكة الترابط لبيانات Sentinel-1 InSAR",
        "keywords": ["pygeofetch", "sar", "insar", "sentinel-1", "slc", "baseline", "coherence", "رادار"],
        "provider_id": "sirag_eo_pygeofetch",
        "engine_id": "python_geo",
        "transport": "local_library",
        "native_tool_name": "adapters/geospatial/pygeofetch_adapter.py",
        "semantics": {"units": "days_and_meters", "crs_constraints": ["EXPLICIT_ORBIT_FRAME"], "vertical_datum_required": False, "nodata_policy": "explicit_missing", "supported_geometry_types": ["Metadata", "Raster"]},
        "bindings": [
            {"engine_id": "python_geo", "transport": "local_library", "adapter": "adapters/geospatial/pygeofetch_adapter.py", "license_spdx": "MIT"},
        ],
        "permissions": {"read": ["workspace"], "write": ["workspace_new_copy"], "network": [], "destructive": False, "resource_budget": {"max_memory_mb": 1024, "max_runtime_s": 60}},
    },
    {
        "capability_id": "geo.eo.pipeline_export_yaml",
        "method_ids": [],
        "domain": "remote-sensing",
        "title_en": "Export Reproducible PyGeoFetch EO Pipeline YAML for Research Appendix",
        "title_ar": "تصدير خط أنابيب YAML قابل لإعادة الإنتاج لملحق البحث",
        "keywords": ["pygeofetch", "yaml", "pipeline", "reproducible", "appendix", "إعادة الإنتاج"],
        "provider_id": "sirag_eo_pygeofetch",
        "engine_id": "python_geo",
        "transport": "local_library",
        "native_tool_name": "adapters/geospatial/pygeofetch_adapter.py",
        "semantics": {"units": "provenance_yaml", "crs_constraints": ["EXPLICIT_TARGET_CRS"], "vertical_datum_required": False, "nodata_policy": "explicit_missing", "supported_geometry_types": ["Metadata"]},
        "bindings": [
            {"engine_id": "python_geo", "transport": "local_library", "adapter": "adapters/geospatial/pygeofetch_adapter.py", "license_spdx": "MIT"},
        ],
        "permissions": {"read": ["workspace"], "write": ["workspace_new_copy"], "network": [], "destructive": False, "resource_budget": {"max_memory_mb": 512, "max_runtime_s": 30}},
    },
    # -----------------------------------------------------------------------
    # Phase 17 (P17.03) — Live ArcGIS Pro MCP, MIT .pyt Bridge & Esri Official MCP
    # -----------------------------------------------------------------------
    {
        "capability_id": "geo.arcgis_pro.live.inspect",
        "method_ids": [],
        "domain": "desktop_gis",
        "title_en": "ArcGIS Pro Live Session Read-Only Inspection & Cartographic Snapshot",
        "title_ar": "فحص مشروع ArcGIS Pro المفتوح للقراءة فقط وتصدير لقطة مراجعة",
        "keywords": ["arcgis", "pro", "mcp", "live", "inspect", "layers", "arabic", "crs", "فحص", "طبقات"],
        "provider_id": "external_arcgis_pro_live_mcp",
        "engine_id": "arcgis_pro_live_mcp",
        "transport": "streamable_http_localhost",
        "native_tool_name": "adapters/geospatial/arcgis_pro_live_mcp_client.py",
        "semantics": {"units": "source_native", "crs_constraints": ["EXPLICIT_REQUIRED"], "vertical_datum_required": False, "nodata_policy": "preserve_nodata", "supported_geometry_types": ["Vector", "Raster", "Table", "Layout"]},
        "bindings": [
            {"engine_id": "arcgis_pro_live_mcp", "transport": "streamable_http_localhost", "adapter": "adapters/geospatial/arcgis_pro_live_mcp_client.py", "license_spdx": "AGPL-3.0-External-Unbundled"},
            {"engine_id": "arcgis_pro_pyt_mcp", "transport": "streamable_http_localhost", "adapter": "adapters/geospatial/sirag_pro_mcp_bridge.pyt", "license_spdx": "MIT"},
            {"engine_id": "arcgis_pro", "transport": "worker", "adapter": "adapters/geospatial/arcgis_pro_adapter.py", "license_spdx": "Commercial-Host"},
        ],
        "permissions": {"read": ["active_arcgis_pro_project"], "write": [], "network": [], "destructive": False, "resource_budget": {"max_memory_mb": 2048, "max_runtime_s": 60}},
    },
    {
        "capability_id": "geo.arcgis_pro.live.style_and_layout",
        "method_ids": [],
        "domain": "cartography",
        "title_en": "ArcGIS Pro Live Governed Symbology & Arabic Cartographic Layout (Dual-Key + E12)",
        "title_ar": "ضبط الرموز العلمية وتخطيط الخرائط العربية في ArcGIS Pro الحي",
        "keywords": ["arcgis", "pro", "mcp", "symbology", "layout", "cartography", "arabic", "رموز", "تخطيط", "خريطة"],
        "provider_id": "external_arcgis_pro_live_mcp",
        "engine_id": "arcgis_pro_live_mcp",
        "transport": "streamable_http_localhost",
        "native_tool_name": "adapters/geospatial/arcgis_pro_live_mcp_client.py",
        "semantics": {"units": "normalized_rate_or_metric", "crs_constraints": ["PROJECTED_METRIC_FOR_DENSITY"], "vertical_datum_required": False, "nodata_policy": "explicit_nodata_legend", "supported_geometry_types": ["Vector", "Raster", "Layout"]},
        "bindings": [
            {"engine_id": "arcgis_pro_live_mcp", "transport": "streamable_http_localhost", "adapter": "adapters/geospatial/arcgis_pro_live_mcp_client.py", "license_spdx": "AGPL-3.0-External-Unbundled"},
            {"engine_id": "arcgis_pro", "transport": "worker", "adapter": "adapters/geospatial/arcgis_pro_adapter.py", "license_spdx": "Commercial-Host"},
        ],
        "permissions": {"read": ["active_arcgis_pro_project"], "write": ["active_arcgis_pro_layout_dual_key"], "network": [], "destructive": False, "resource_budget": {"max_memory_mb": 2048, "max_runtime_s": 120}},
    },
    {
        "capability_id": "geo.arcgis_pro.live.gp_run",
        "method_ids": [],
        "domain": "desktop_gis",
        "title_en": "ArcGIS Pro Live Governed Geoprocessing Tool Run (working.gdb Isolated)",
        "title_ar": "تشغيل أدوات المعالجة الجغرافية داخل ArcGIS Pro الحي على قاعدة عمل معزولة",
        "keywords": ["arcgis", "pro", "mcp", "geoprocessing", "gp", "working.gdb", "معالجة جغرافية"],
        "provider_id": "external_arcgis_pro_live_mcp",
        "engine_id": "arcgis_pro_live_mcp",
        "transport": "streamable_http_localhost",
        "native_tool_name": "adapters/geospatial/arcgis_pro_live_mcp_client.py",
        "semantics": {"units": "metric_or_source_explicit", "crs_constraints": ["EXPLICIT_REQUIRED"], "vertical_datum_required": False, "nodata_policy": "preserve_nodata", "supported_geometry_types": ["Vector", "Raster", "Table"]},
        "bindings": [
            {"engine_id": "arcgis_pro_live_mcp", "transport": "streamable_http_localhost", "adapter": "adapters/geospatial/arcgis_pro_live_mcp_client.py", "license_spdx": "AGPL-3.0-External-Unbundled"},
            {"engine_id": "arcgis_pro", "transport": "worker", "adapter": "adapters/geospatial/arcgis_pro_adapter.py", "license_spdx": "Commercial-Host"},
        ],
        "permissions": {"read": ["active_arcgis_pro_project"], "write": ["working_gdb_only_dual_key"], "network": [], "destructive": False, "resource_budget": {"max_memory_mb": 4096, "max_runtime_s": 180}},
    },
    {
        "capability_id": "geo.arcgis_pro.pyt.bridge",
        "method_ids": [],
        "domain": "desktop_gis",
        "title_en": "SIRAG Native MIT ArcGIS Pro .pyt MCP Bridge (Pro 3.0-3.8, Dual-Key Safety Gate)",
        "title_ar": "جسر سِراج الأصيل .pyt لربط ArcGIS Pro 3.0-3.8 عبر MCP ببوابة أمان مزدوجة",
        "keywords": ["arcgis", "pro", "pyt", "toolbox", "mcp", "wells", "stations", "dual-key", "صندوق أدوات"],
        "provider_id": "sirag_arcgis_pro_pyt_mcp",
        "engine_id": "arcgis_pro_pyt_mcp",
        "transport": "streamable_http_localhost",
        "native_tool_name": "adapters/geospatial/sirag_pro_mcp_bridge.pyt",
        "semantics": {"units": "explicit_vertical_datum_and_units", "crs_constraints": ["EXPLICIT_EPSG"], "vertical_datum_required": False, "nodata_policy": "preserve_nodata", "supported_geometry_types": ["Vector", "Table"]},
        "bindings": [
            {"engine_id": "arcgis_pro_pyt_mcp", "transport": "streamable_http_localhost", "adapter": "adapters/geospatial/sirag_pro_mcp_bridge.pyt", "license_spdx": "MIT"},
        ],
        "permissions": {"read": ["active_arcgis_pro_project"], "write": ["working_gdb_only_dual_key"], "network": [], "destructive": False, "resource_budget": {"max_memory_mb": 2048, "max_runtime_s": 120}},
    },
    {
        "capability_id": "geo.esri.location_platform",
        "method_ids": [],
        "domain": "storage_services",
        "title_en": "Esri Official ArcGIS Location Platform MCP (Opt-In, Credits Disclosed)",
        "title_ar": "خدمات الموقع الرسمية من Esri عبر MCP (اختياري مع إفصاح الاعتماد)",
        "keywords": ["esri", "arcgis", "location", "geocoding", "routing", "geoenrichment", "elevation", "mcp"],
        "provider_id": "esri_location_platform_mcp",
        "engine_id": "esri_official_mcp",
        "transport": "streamable_http_opt_in",
        "native_tool_name": "adapters/geospatial/esri_official_mcp_client.py",
        "semantics": {"units": "service_explicit", "crs_constraints": ["EXPLICIT_WGS84_OR_TARGET"], "vertical_datum_required": False, "nodata_policy": "explicit_service_limits", "supported_geometry_types": ["Point", "LineString", "Polygon", "Raster"]},
        "bindings": [
            {"engine_id": "esri_official_mcp", "transport": "streamable_http_opt_in", "adapter": "adapters/geospatial/esri_official_mcp_client.py", "license_spdx": "Commercial-Opt-In"},
        ],
        "permissions": {"read": ["esri_location_services_opt_in"], "write": [], "network": ["esri_location_platform_https"], "destructive": False, "resource_budget": {"max_memory_mb": 512, "max_runtime_s": 60}},
    },
    {
        "capability_id": "geo.esri.enterprise_mcp",
        "method_ids": [],
        "domain": "storage_services",
        "title_en": "Esri Official ArcGIS Enterprise MCP (Opt-In RBAC Institutional Portal)",
        "title_ar": "خادم ArcGIS Enterprise MCP المؤسسي الرسمي (اختياري تحت RBAC)",
        "keywords": ["esri", "arcgis", "enterprise", "portal", "rbac", "mcp", "مؤسسي"],
        "provider_id": "esri_enterprise_mcp",
        "engine_id": "esri_official_mcp",
        "transport": "streamable_http_opt_in",
        "native_tool_name": "adapters/geospatial/esri_official_mcp_client.py",
        "semantics": {"units": "portal_layer_native", "crs_constraints": ["EXPLICIT_REQUIRED"], "vertical_datum_required": False, "nodata_policy": "preserve_nodata", "supported_geometry_types": ["Vector", "Raster", "Table"]},
        "bindings": [
            {"engine_id": "esri_official_mcp", "transport": "streamable_http_opt_in", "adapter": "adapters/geospatial/esri_official_mcp_client.py", "license_spdx": "Commercial-Enterprise-RBAC"},
        ],
        "permissions": {"read": ["esri_enterprise_rbac_opt_in"], "write": ["esri_enterprise_rbac_confirmed"], "network": ["esri_enterprise_https_only"], "destructive": False, "resource_budget": {"max_memory_mb": 1024, "max_runtime_s": 90}},
    },
    # -----------------------------------------------------------------------
    # Phase 17 (P17.04) — Post-Run Spatial Validation & Data Smells Gate
    # -----------------------------------------------------------------------
    {
        "capability_id": "geo.qa.post_run_validate",
        "method_ids": [],
        "domain": "security-provenance",
        "title_en": "5-Axis Quantitative Post-Run Spatial Validation & Data Smells Gate",
        "title_ar": "بوابة التحقق الكمي بعد التشغيل وكشف روائح البيانات المكانية",
        "keywords": ["validation", "post-run", "data smells", "slivers", "crs drift", "null spike", "dc-xxx", "تحقق بعد التشغيل", "روائح البيانات"],
        "provider_id": "sirag_local_python",
        "engine_id": "python_geo",
        "transport": "local_library",
        "native_tool_name": "scripts/geospatial_post_run_validator.py",
        "semantics": {"units": "verdict_and_confidence_0_100", "crs_constraints": ["CRS_CONSISTENCY_CHECK"], "vertical_datum_required": False, "nodata_policy": "null_spike_audited", "supported_geometry_types": ["Vector", "Raster", "Table"]},
        "bindings": [
            {"engine_id": "python_geo", "transport": "local_library", "adapter": "scripts/geospatial_post_run_validator.py", "license_spdx": "MIT"},
            {"engine_id": "sirag_node_equations", "transport": "local_library", "adapter": "core/geospatial/geospatial-governance-v10.mjs", "license_spdx": "MIT"},
        ],
        "permissions": {"read": ["workspace"], "write": [], "network": [], "destructive": False, "resource_budget": {"max_memory_mb": 512, "max_runtime_s": 30}},
    },
    {
        "capability_id": "geo.global_mapper.gms_workflow",
        "method_ids": [],
        "domain": "desktop_gis",
        "title_en": "Global Mapper Script (.gms) Generation & Licensed Batch Execution (Optional)",
        "title_ar": "توليد وتشغيل سكريبتات Global Mapper (.gms) بترخيص محلي (اختياري)",
        "keywords": ["global mapper", "gms", "lidar", "dem", "contours", "raster", "vector", "جلوبال مابر"],
        "provider_id": "sirag_desktop_isolated",
        "engine_id": "global_mapper",
        "transport": "worker",
        "native_tool_name": "adapters/geospatial/global_mapper_adapter.py",
        "semantics": {"units": "metric_explicit", "crs_constraints": ["EXPLICIT_EPSG"], "vertical_datum_required": False, "nodata_policy": "preserve_nodata", "supported_geometry_types": ["Raster", "Vector", "PointCloud"]},
        "bindings": [
            {"engine_id": "global_mapper", "transport": "worker", "adapter": "adapters/geospatial/global_mapper_adapter.py", "license_spdx": "Commercial-Host"},
        ],
        "permissions": {"read": ["workspace"], "write": ["workspace_new_copy"], "network": [], "destructive": False, "resource_budget": {"max_memory_mb": 2048, "max_runtime_s": 120}},
    },
]


def build_registry() -> dict:
    m1 = json.loads((ROOT / "reports" / "METHOD_ACCEPTANCE_MATRIX.json").read_text(encoding="utf-8"))
    m2 = json.loads((ROOT / "reports" / "V2_METHOD_ACCEPTANCE_MATRIX.json").read_text(encoding="utf-8"))
    cards = {c["method_id"]: c for c in json.loads((ROOT / "knowledge" / "methodologies" / "plan-method-index.json").read_text(encoding="utf-8"))}

    engines = {
        "python_geo": {"engine_id": "python_geo", "kind": "LIBRARY", "runtime": "Python 3.11+ (GeoPandas/Rasterio/PyProj/Shapely/SciPy)", "license_spdx": "BSD-3-Clause/MIT", "offline_capable": True},
        "sirag_node_equations": {"engine_id": "sirag_node_equations", "kind": "LIBRARY", "runtime": "Node.js >= 22", "license_spdx": "MIT", "offline_capable": True},
        "arcgis_pro": {"engine_id": "arcgis_pro", "kind": "DESKTOP", "runtime": "ArcGIS Pro Python 3 (arcpy.mp)", "license_spdx": "Commercial-Host", "offline_capable": True},
        "arcmap_10x": {"engine_id": "arcmap_10x", "kind": "DESKTOP", "runtime": "ArcMap Python 2.7 (arcpy.mapping)", "license_spdx": "Commercial-Host", "offline_capable": True},
        "qgis": {"engine_id": "qgis", "kind": "DESKTOP", "runtime": "QGIS Headless python-qgis", "license_spdx": "GPL-2.0-Host-External", "offline_capable": True},
        "global_mapper": {"engine_id": "global_mapper", "kind": "DESKTOP", "runtime": "Blue Marble Global Mapper (.gms Script / Licensed Batch)", "license_spdx": "Commercial-Host", "offline_capable": True},
        "modflow6": {"engine_id": "modflow6", "kind": "HYDRO_CLI", "runtime": "USGS MODFLOW 6 + FloPy", "license_spdx": "CC0-1.0", "offline_capable": True},
        "phreeqc": {"engine_id": "phreeqc", "kind": "HYDRO_LIB", "runtime": "USGS PHREEQC / phreeqpython", "license_spdx": "Public-Domain", "offline_capable": True},
        "swmm": {"engine_id": "swmm", "kind": "HYDRO_LIB", "runtime": "EPA SWMM / PySWMM", "license_spdx": "Public-Domain/BSD", "offline_capable": True},
        "spatialite_sqlite": {"engine_id": "spatialite_sqlite", "kind": "DATABASE", "runtime": "SQLite3 / GeoPackage / SpatiaLite", "license_spdx": "Public-Domain/MPL", "offline_capable": True},
        "postgis_readonly": {"engine_id": "postgis_readonly", "kind": "DATABASE", "runtime": "PostGIS Read-Only Parameterized SQL", "license_spdx": "GPL-2.0-External", "offline_capable": False},
        "owner_mirsad": {"engine_id": "owner_mirsad", "kind": "OWNER_ADAPTER", "runtime": "MIRSAD climate_quality/et", "license_spdx": "MIT", "offline_capable": True},
        "owner_atiaf": {"engine_id": "owner_atiaf", "kind": "OWNER_ADAPTER", "runtime": "ATIAF atiaf_core", "license_spdx": "MIT", "offline_capable": True},
        "owner_mdar": {"engine_id": "owner_mdar", "kind": "OWNER_ADAPTER", "runtime": "MDAR PROJ9/formulas", "license_spdx": "UNDECLARED_LOCAL", "offline_capable": True},
        "owner_cross_section": {"engine_id": "owner_cross_section", "kind": "OWNER_ADAPTER", "runtime": "GeologicalCrossSectionToolbox", "license_spdx": "MIT", "offline_capable": True},
        "owner_flow_arrow": {"engine_id": "owner_flow_arrow", "kind": "OWNER_ADAPTER", "runtime": "CreateFlowArrow", "license_spdx": "MIT", "offline_capable": True},
        "arcgis_pro_live_mcp": {"engine_id": "arcgis_pro_live_mcp", "kind": "DESKTOP_MCP_EXTERNAL", "runtime": "User-Hosted ArcGIS Pro 3.7+ Local Streamable HTTP MCP (127.0.0.1:6520)", "license_spdx": "AGPL-3.0-External-Unbundled", "offline_capable": True},
        "arcgis_pro_pyt_mcp": {"engine_id": "arcgis_pro_pyt_mcp", "kind": "DESKTOP_MCP_NATIVE", "runtime": "SIRAG Native MIT .pyt Bridge for ArcGIS Pro 3.0-3.8 (127.0.0.1:8765)", "license_spdx": "MIT", "offline_capable": True},
        "esri_official_mcp": {"engine_id": "esri_official_mcp", "kind": "CLOUD_ENTERPRISE_MCP_OPT_IN", "runtime": "Esri Official Streamable HTTP MCP (Location Platform & ArcGIS Enterprise)", "license_spdx": "Commercial-Opt-In", "offline_capable": False},
    }

    providers = {
        "sirag_local_python": {"provider_id": "sirag_local_python", "version": "4.2.0-p16", "license_spdx": "MIT", "trust_status": "APPROVED", "transport": "local_library"},
        "sirag_hydro_local": {"provider_id": "sirag_hydro_local", "version": "4.2.0-p16", "license_spdx": "MIT", "trust_status": "APPROVED", "transport": "worker"},
        "sirag_desktop_isolated": {"provider_id": "sirag_desktop_isolated", "version": "4.2.0-p16", "license_spdx": "Host-Licensed", "trust_status": "CONDITIONAL_LOCAL", "transport": "worker"},
        "sirag_spatial_db": {"provider_id": "sirag_spatial_db", "version": "4.2.0-p16", "license_spdx": "MIT", "trust_status": "APPROVED", "transport": "local_library"},
        "sirag_stac_ogc": {"provider_id": "sirag_stac_ogc", "version": "4.2.0-p16", "license_spdx": "MIT", "trust_status": "APPROVED", "transport": "approved_http"},
        "sirag_eo_pygeofetch": {"provider_id": "sirag_eo_pygeofetch", "version": "4.8.0-p17", "license_spdx": "MIT", "trust_status": "APPROVED", "transport": "approved_http"},
        "sirag_arcgis_pro_pyt_mcp": {"provider_id": "sirag_arcgis_pro_pyt_mcp", "version": "4.8.0-p17", "license_spdx": "MIT", "trust_status": "CONDITIONAL_LOCAL", "transport": "streamable_http_localhost", "endpoint": "http://127.0.0.1:8765/mcp"},
        "external_arcgis_pro_live_mcp": {"provider_id": "external_arcgis_pro_live_mcp", "version": "external-pro-3.7+", "license_spdx": "AGPL-3.0-External-Unbundled", "trust_status": "EXTERNAL_USER_HOSTED", "transport": "streamable_http_localhost", "endpoint": "http://127.0.0.1:6520/mcp", "external_user_hosted_mcp": True, "bundle_into_mit": False},
        "esri_location_platform_mcp": {"provider_id": "esri_location_platform_mcp", "version": "esri-official-opt-in", "license_spdx": "Commercial-Opt-In", "trust_status": "EXTERNAL_OPT_IN", "transport": "streamable_http_opt_in"},
        "esri_enterprise_mcp": {"provider_id": "esri_enterprise_mcp", "version": "esri-enterprise-rbac", "license_spdx": "Commercial-Enterprise-RBAC", "trust_status": "EXTERNAL_OPT_IN", "transport": "streamable_http_opt_in"},
        "sirag_owner_adapters": {"provider_id": "sirag_owner_adapters", "version": "1.0.0", "license_spdx": "MIT/Owner", "trust_status": "CONDITIONAL_LOCAL", "transport": "local_library"},
        "external_gismcp_audited": {"provider_id": "aiHelpmate/gisMcp", "version": "0.1.0", "license_spdx": "MIT", "trust_status": "REFERENCE_ONLY", "transport": "stdio"},
        "external_qgismcp_rejected": {"provider_id": "nkarasiak/qgis-mcp", "version": "main", "license_spdx": "GPL-2.0", "trust_status": "REJECTED_FOR_MIT_BUNDLE", "transport": "stdio"},
    }

    capabilities = []
    seen_caps = set()

    for u in EXTRA_UTILITIES:
        seen_caps.add(u["capability_id"])
        capabilities.append({
            **u,
            "engine_version": "host_probed",
            "provider_version": "4.2.0-p16",
            "provider_commit": "p16",
            "input_schema_ref": "core/contracts/analysis-run.schema.json",
            "output_schema_ref": "core/contracts/step-execution-record.schema.json",
            "license_status": "VERIFIED",
            "supported_hosts": ["antigravity", "opencode", "claude-code", "codex", "cursor", "portable"],
            "probe_receipt": "execution/P16/engine_inventory.json",
            "known_answer_receipts": [],
            "scientific_limits": ["Requires explicit CRS, units, and authorized workspace paths."],
            "fallback_ids": [],
            "status": "VERIFIED",
        })

    for row in m1 + m2:
        mid = row["method_id"]
        fam = row["family"]
        cap_id = f"geo.{fam.replace('-', '_')}.{mid.replace('-', '_')}"
        if cap_id in seen_caps:
            continue
        seen_caps.add(cap_id)
        card = cards.get(mid, {})
        transport, eng, geom_types, vdatum_req, nodata_pol = FAMILY_CAPABILITY_DEFAULTS.get(
            fam, ("local_library", "python_geo", ["Vector", "Raster"], False, "preserve_nodata")
        )
        if mid in ("epa-swmm-5.2-adapter", "manning-si", "culvert-inlet-outlet"):
            eng, transport = "swmm", "local_library"
        elif fam == "groundwater":
            eng = "modflow6" if "modflow" in mid else ("phreeqc" if "cbe" in mid else "python_geo")
        prov = "sirag_hydro_local" if eng in ("modflow6", "phreeqc", "swmm") else "sirag_local_python"

        bindings = [{"engine_id": eng, "transport": transport, "adapter": (card.get("engine_mappings") or [row.get("fixture", {}).get("module") or "scripts/native_gis.py"])[0]}]
        if mid in ("buffer", "clip", "reproject", "intersect", "union", "dissolve", "overlay", "spatial-join", "zonal-stats", "horn-slope", "aspect", "curvature", "hillshade", "watershed", "flow-direction", "fill-breach", "idw", "nearest-neighbor", "viewshed", "profiles"):
            bindings.append({"engine_id": "arcgis_pro", "transport": "worker", "adapter": "adapters/geospatial/arcgis_pro_adapter.py"})
            bindings.append({"engine_id": "arcmap_10x", "transport": "worker", "adapter": "adapters/geospatial/arcmap_adapter.py"})
            bindings.append({"engine_id": "qgis", "transport": "worker", "adapter": "adapters/geospatial/qgis_adapter.py"})
        if mid in ("climate-mean", "climate-trend", "climate-extremes", "seasonal-comparison", "climate-interpolation"):
            bindings.append({"engine_id": "owner_mirsad", "transport": "local_library", "adapter": "adapters/owner_projects/owner_adapters.py"})
        if mid in ("preprocessing", "spectral-indices", "classification", "change-detection", "lst"):
            bindings.append({"engine_id": "owner_atiaf", "transport": "local_library", "adapter": "adapters/owner_projects/owner_adapters.py"})
        if mid in ("geodesic-distance", "reproject"):
            bindings.append({"engine_id": "owner_mdar", "transport": "local_library", "adapter": "adapters/owner_projects/owner_adapters.py"})
        if mid in ("profiles", "geomorphometry"):
            bindings.append({"engine_id": "owner_cross_section", "transport": "local_library", "adapter": "adapters/owner_projects/owner_adapters.py"})
        if mid in ("drainage-morphometry", "shortest-path"):
            bindings.append({"engine_id": "owner_flow_arrow", "transport": "local_library", "adapter": "adapters/owner_projects/owner_adapters.py"})

        kw = [mid, mid.replace("-", " "), fam, fam.replace("-", " "), card.get("name_en", ""), card.get("name_ar", ""), card.get("context", "")]
        capabilities.append({
            "capability_id": cap_id,
            "method_ids": [mid],
            "domain": fam,
            "title_en": card.get("name_en") or mid.replace("-", " ").title(),
            "title_ar": card.get("name_ar") or mid,
            "keywords": [k for k in kw if k],
            "provider_id": prov,
            "engine_id": eng,
            "engine_version": "probed_local",
            "provider_version": "4.2.0-p16",
            "provider_commit": "p16",
            "transport": transport,
            "native_tool_name": bindings[0]["adapter"],
            "input_schema_ref": "core/contracts/method-card.schema.json",
            "output_schema_ref": "core/contracts/step-execution-record.schema.json",
            "semantics": {
                "units": card.get("units") or "method_explicit",
                "crs_constraints": ["METRIC_PROJECTED_FOR_DISTANCE_AREA"] if fam in ("basic-operations", "proximity", "terrain", "hydrology", "density-pattern") else ["EXPLICIT_CRS"],
                "vertical_datum_required": vdatum_req and fam in ("terrain", "hydrology", "groundwater", "visibility"),
                "nodata_policy": nodata_pol,
                "supported_geometry_types": geom_types,
            },
            "permissions": {
                "read": ["workspace"],
                "write": ["workspace_new_copy"],
                "network": [],
                "destructive": False,
                "resource_budget": {"max_memory_mb": 4096, "max_runtime_s": 180},
            },
            "license_status": "VERIFIED",
            "supported_hosts": ["antigravity", "opencode", "claude-code", "codex", "cursor", "portable"],
            "probe_receipt": "execution/P16/engine_inventory.json",
            "known_answer_receipts": [row.get("fixture", {}).get("test_file")] if row.get("fixture", {}).get("test_file") else [],
            "scientific_limits": [card.get("limitations") or "Independent regional validation not claimed from synthetic fixture."],
            "fallback_ids": [],
            "bindings": bindings,
            "status": "VERIFIED" if row.get("component_status") != "PARTIAL_COMPOSITION" else "PARTIAL_PENDING_P16",
        })

    payload_bindings_total = sum(len(c.get("bindings", [])) for c in capabilities)
    payload = {
        "schema_version": "1.0.0",
        "registry_version": "2.0.0",
        "generated_by": "scripts/build_p16_capability_registry.py",
        "counts": {
            "engines": len(engines),
            "providers": len(providers),
            "capabilities": len(capabilities),
            "method_bindings": len(m1) + len(m2),
            "engine_capability_bindings": payload_bindings_total,
        },
        "engines": engines,
        "providers": providers,
        "capabilities": capabilities,
    }
    OUT_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return payload


if __name__ == "__main__":
    reg = build_registry()
    print(json.dumps(reg["counts"], indent=2))
