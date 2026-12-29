/**
 * SIRAG Unified Geo-Data, Spatial Analytics, Statistics, GeoAI & Cartography Workbench (P17).
 * Extracted from skill-control-plane.mjs for clean modularity and zero circular dependencies.
 */

function normGeoText(value) {
  return String(value || "")
    .normalize("NFKC")
    .toLowerCase()
    .replace(/[أإآٱ]/g, "ا")
    .replace(/ى/g, "ي")
    .replace(/ة/g, "ه")
    .replace(/[\u064b-\u065f\u0670\u0640]/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

export const GEO_DATA_WORKBENCH_RESEARCH_BOARD = Object.freeze({
  executor: ["data-collector", "gis-analyst", "statistician", "cartographer"],
  independent_reviewer: ["domain-specialist", "scientific-reviewer"],
  qa: ["quality-assurance"],
  role_note_ar: "محلل البيانات وGIS والإحصاء والكارتوجرافيا والـ GeoAI ينفّذون، ومراجع التحليل المكاني والعلمي يدقّق الـ CRS والافتراضات والمفتاح وتسرب النماذج، وضبط الجودة يطبّق التحقق بعد التشغيل وبطاقة DC-xxx.",
  role_note_en: "Data/GIS/Stats/Cartography/GeoAI specialists execute, independent spatial & scientific reviewers audit CRS/assumptions/legend/leakage, QA enforces post-run validation & DC-xxx.",
  internal_roles_disclosure: "Internal functionally separated SIRAG roles; not independent human peer review.",
});

export const UNIFIED_GEO_DATA_WORKBENCH = Object.freeze({
  id: "geo_data_workbench",
  shortcut_id: "data",
  command_ar: "/سراج بيانات",
  command_en: "/SIRAG data",
  secondary_commands: Object.freeze(["/سراج جيو", "/SIRAG geo", "/سراج خرائط", "/SIRAG maps", "/سراج إحصاء", "/SIRAG stats", "/سراج geoai", "/SIRAG gis"]),
  title_ar: "بوابة البيانات والتحليل الجغرافي والإحصائي وGeoAI والخرائط الموحّدة",
  title_en: "Unified Geospatial Data, Analytics, Statistics, GeoAI & Cartography Workbench",
  skills: Object.freeze([
    "data-source-discovery",
    "local-geospatial-data-discovery",
    "geospatial-data-inspection",
    "scientific-data-quality",
    "data-preparation",
    "field-research",
    "spatial-methodology-discovery",
    "geographic-analysis",
    "spatial-analysis",
    "spatial-statistics",
    "statistical-analysis",
    "equation-validation",
    "network-analysis",
    "terrain-analysis",
    "hydrological-analysis",
    "multicriteria-analysis",
    "remote-sensing-analysis",
    "scientific-cartography",
    "cartographic-color-science",
    "cartographic-symbolization",
    "scientific-map-production",
    "cartographic-quality-assurance",
    "map-analysis",
    "table-analysis",
    "chart-analysis",
    "scientific-visualization",
    "geospatial-engine-selection",
    "geospatial-analysis-review",
    "research-tool-generation",
    "research-reproducibility",
  ]),
  pipelines: Object.freeze({
    inspect_and_audit: Object.freeze({
      id: "inspect_and_audit",
      title_ar: "فحص البنية والجودة وروائح البيانات والـ CRS",
      title_en: "Schema Inspection, CRS & Spatial Data Smells Preflight",
      skills: Object.freeze(["local-geospatial-data-discovery", "geospatial-data-inspection", "scientific-data-quality"]),
      tools: Object.freeze(["sirag_geo_post_run_validate", "sirag_geo_capabilities"]),
      mandatory_gates: Object.freeze(["unknown_crs_block", "dry_run_preflight_receipt", "no_missing_as_zero_e11"]),
    }),
    discover_and_ingest: Object.freeze({
      id: "discover_and_ingest",
      title_ar: "اكتشاف وجلب البيانات (محلي + STAC/OGC/PyGeoFetch المفتوحة بتفويض)",
      title_en: "Authorized Data & EO Discovery (Local-First + STAC/OGC/PyGeoFetch)",
      skills: Object.freeze(["data-source-discovery", "local-geospatial-data-discovery", "field-research"]),
      tools: Object.freeze(["sirag_discover_geodata", "sirag_discover_data_sources", "adapters/geospatial/pygeofetch_adapter.py"]),
      mandatory_gates: Object.freeze(["network_opt_in_required", "license_and_cost_gate", "dmc_dqr_v3_emission"]),
    }),
    etl_and_derive: Object.freeze({
      id: "etl_and_derive",
      title_ar: "تنظيم البيانات ومعالجتها وإنشاء طبقات ومؤشرات جديدة",
      title_en: "Data Organization, ETL, Reprojection, Geometry Repair & Derived Layers",
      skills: Object.freeze(["data-preparation", "geospatial-data-inspection", "research-tool-generation"]),
      tools: Object.freeze(["scripts/geodesy_precision.py", "scripts/geometry_repair.py", "adapters/geospatial/sirag_pro_mcp_bridge.pyt"]),
      mandatory_gates: Object.freeze(["preserve_raw_inputs_sha256", "working_gdb_or_new_copy_only"]),
    }),
    statistics_and_equations: Object.freeze({
      id: "statistics_and_equations",
      title_ar: "التحليل الإحصائي والمكاني وفحص المعادلات والوحدات والجداول",
      title_en: "Statistical Analysis, Spatial Statistics (MGWR/Moran/LISA), Equations & Tables",
      skills: Object.freeze(["statistical-analysis", "spatial-statistics", "equation-validation", "table-analysis"]),
      tools: Object.freeze(["sirag_compute_equation", "sirag_numeric_consistency", "scripts/mgwr_engine.py"]),
      mandatory_gates: Object.freeze(["assumptions_and_units_check", "no_causality_from_proximity"]),
    }),
    spatial_domain_modeling: Object.freeze({
      id: "spatial_domain_modeling",
      title_ar: "التحليل المكاني والتضاريس والهيدرولوجيا والمياه الجوفية والمناخ وIoT",
      title_en: "Spatial, Network, Terrain, Hydrology, Groundwater, Multicriteria, Climate & Read-Only IoT",
      skills: Object.freeze(["spatial-methodology-discovery", "geographic-analysis", "spatial-analysis", "network-analysis", "terrain-analysis", "hydrological-analysis", "multicriteria-analysis"]),
      tools: Object.freeze(["sirag_geo_plan", "sirag_geo_execute", "scripts/hydrology_pipeline.py", "scripts/groundwater_pipeline.py", "scripts/ecmwf_climate_adapter.py", "scripts/iot_aiot_pipeline.py"]),
      mandatory_gates: Object.freeze(["metric_projected_crs_check", "vertical_datum_and_units_required", "iot_read_only_guard"]),
    }),
    geoai_and_remote_sensing: Object.freeze({
      id: "geoai_and_remote_sensing",
      title_ar: "الاستشعار عن بُعد وGeoAI وبث COG وInSAR وفحص تسرب النماذج",
      title_en: "Remote Sensing, GeoAI Foundation Models, COG Streaming, Calibration & Leakage QA",
      skills: Object.freeze(["remote-sensing-analysis", "spatial-methodology-discovery", "geospatial-analysis-review"]),
      tools: Object.freeze(["scripts/geoai_eo_pipeline.py", "scripts/eo_calibration_and_detection.py", "adapters/geospatial/pygeofetch_adapter.py"]),
      mandatory_gates: Object.freeze(["geoai_spatial_temporal_holdout", "geoai_simpler_baseline_comparison", "no_lst_as_air_temp_aw_t027", "no_embeddings_as_ground_truth"]),
    }),
    cartography_and_visuals: Object.freeze({
      id: "cartography_and_visuals",
      title_ar: "إنتاج ومراجعة الخرائط العلمية والألوان والرموز والأشكال البصرية",
      title_en: "Scientific Cartography, Map Production, Color Science, Charts & Visual QA",
      skills: Object.freeze(["scientific-cartography", "cartographic-color-science", "cartographic-symbolization", "scientific-map-production", "cartographic-quality-assurance", "map-analysis", "chart-analysis", "scientific-visualization"]),
      tools: Object.freeze(["scripts/map_native.py", "scripts/map_series.py", "adapters/geospatial/arcgis_pro_live_mcp_client.py", "adapters/geospatial/qgis_adapter.py"]),
      mandatory_gates: Object.freeze(["no_raw_count_choropleth_e12", "legend_matches_underlying_data", "schematic_distinct_from_measured_map"]),
    }),
    review_and_post_run_qa: Object.freeze({
      id: "review_and_post_run_qa",
      title_ar: "المراجعة والتدقيق المكاني والتحقق الكمي بعد التشغيل وبطاقة DC-xxx",
      title_en: "Independent Spatial Review, 5-Axis Post-Run Validation & DC-xxx Reproducibility Receipt",
      skills: Object.freeze(["geospatial-analysis-review", "geospatial-engine-selection", "research-reproducibility"]),
      tools: Object.freeze(["sirag_geo_post_run_validate", "sirag_domain_qa", "sirag_export_provenance"]),
      mandatory_gates: Object.freeze(["post_run_5_axis_validation", "artifact_readback_required", "dc_citation_card_blocks_on_fail"]),
    }),
  }),
  execution_engines: Object.freeze([
    { id: "python_geo", label: "Python Open Geo/Stats Libraries (GeoPandas/Rasterio/PyProj/SciPy/MGWR)", mode: "local_library", default_first: true },
    { id: "sirag_eo_pygeofetch", label: "PyGeoFetch Unified EO & COG Streamer (MIT Optional)", mode: "approved_http", opt_in_network: true },
    { id: "arcgis_pro_live_mcp", label: "ArcGIS Pro 3.7+ Live MCP (127.0.0.1:6520, External Unbundled AGPL)", mode: "streamable_http_localhost", dual_key_write: true, blocks_execute_arcpy_code: true },
    { id: "arcgis_pro_pyt_mcp", label: "ArcGIS Pro 3.0-3.8 SIRAG Native MIT .pyt MCP Bridge (127.0.0.1:8765)", mode: "streamable_http_localhost", dual_key_write: true },
    { id: "arcgis_pro", label: "ArcGIS Pro Isolated Python 3 Subprocess (arcpy.mp)", mode: "worker" },
    { id: "arcmap_10x", label: "ArcMap 10.x Isolated Python 2.7 Subprocess (arcpy.mapping)", mode: "worker", no_silent_substitution: true },
    { id: "qgis", label: "QGIS Headless python-qgis Worker", mode: "worker", no_silent_substitution: true },
    { id: "global_mapper", label: "Global Mapper (.gms Script & Licensed Batch Adapter)", mode: "worker", no_silent_substitution: true },
    { id: "esri_official_mcp", label: "Esri Official MCP (Location Platform & Enterprise RBAC — Opt-In)", mode: "streamable_http_opt_in", opt_in_network: true },
    { id: "spatialite_sqlite", label: "SpatiaLite / GeoPackage / PostGIS Read-Only SQL", mode: "local_library" },
    { id: "hydro_models", label: "Hydrology/Groundwater/Climate Engines (MODFLOW 6 / PHREEQC / SWMM / MIRSAD / ATIAF / MDAR)", mode: "worker" },
  ]),
  persona_policies: Object.freeze({
    skill: Object.freeze({
      role_mode: "STANDALONE_FULL_WORKBENCH",
      write_allowed: true,
      requires_research_plan: false,
      uses_three_file_pipeline: false,
      summary_ar: "تنفيذ مباشر وشامل على بيانات الباحث (فحص، تنظيم، معالجة، إحصاء، GeoAI، خرائط، تحكم بالبرامج، وتحقق بعد التشغيل) دون إلزام بخطة بحث أو ملفات Word.",
      summary_en: "Direct full execution on researcher data (inspect, ETL, stats, spatial/GeoAI, maps, desktop/MCP engines, post-run QA) without forcing a research blueprint or DOCX pipeline.",
    }),
    researcher: Object.freeze({
      role_mode: "RESEARCH_INTEGRATED_PRODUCTION",
      write_allowed: true,
      requires_research_plan: true,
      uses_three_file_pipeline: false,
      summary_ar: "يتكامل تلقائيًا داخل وضع الباحث لإنتاج التحليلات والخرائط والنتائج المربوطة بمصفوفة الخطة وبطاقة DC-xxx لتغذية النص العلمي.",
      summary_en: "Auto-integrated inside Researcher mode to produce plan-bound analyses, maps, and DC-xxx receipts feeding evidence-bound prose.",
    }),
    reviewer: Object.freeze({
      role_mode: "MANUSCRIPT_DATA_AND_MAP_AUDIT",
      write_allowed: false,
      requires_research_plan: false,
      uses_three_file_pipeline: true,
      summary_ar: "يعمل بوضع التدقيق والمراجعة داخل سِراج المراجع لفحص الجداول والأرقام والـ CRS والوحدات والخرائط ونتائج GeoAI دون تعديل البيانات الخام.",
      summary_en: "Runs in audit mode inside Reviewer to verify manuscript tables, numbers, CRS, units, maps, and GeoAI claims without mutating raw data.",
    }),
    examiner: Object.freeze({
      role_mode: "COMMITTEE_READ_ONLY_CRITIQUE",
      write_allowed: false,
      requires_research_plan: false,
      uses_three_file_pipeline: false,
      summary_ar: "يعمل بوضع القراءة والنقد فقط داخل سِراج المحكّم (صفر تعديل) لكشف فجوات الـ CRS والافتراضات الإحصائية والـ MAUP وتسرب GeoAI وتوليد أسئلة المناقشة.",
      summary_en: "Strict read-only committee critique inside Examiner (zero edits): flags CRS/MAUP/statistical/GeoAI leakage flaws and generates defense questions.",
    }),
    mentor_writer: Object.freeze({
      role_mode: "COACHING_AND_RESULT_DRAFTING",
      write_allowed: false,
      requires_research_plan: false,
      uses_three_file_pipeline: false,
      summary_ar: "يدرّب الباحث خطوة بخطوة على بياناته الحقيقية أو يساعده في صياغة وتفسير نتائج التحليلات والخرائط بلغة أكاديمية طبيعية منضبطة.",
      summary_en: "Coaches the researcher step by step on real data or helps co-draft calibrated scientific interpretation of analytical & map outputs.",
    }),
  }),
});

export function resolveUnifiedGeoDataWorkbench(prompt = "", options = {}) {
  const raw = String(prompt || "");
  const norm = normGeoText(raw);
  const files = Array.isArray(options.files) ? options.files.map(String) : [];
  const fileText = files.join(" ").toLowerCase();
  const focusHint = options.focus_hint ? String(options.focus_hint).toLowerCase() : null;
  const personaId = Object.hasOwn(UNIFIED_GEO_DATA_WORKBENCH.persona_policies, String(options.persona || "skill"))
    ? String(options.persona || "skill")
    : "skill";
  const personaPolicy = UNIFIED_GEO_DATA_WORKBENCH.persona_policies[personaId];
  const isAr = String(options.locale || (/[\u0600-\u06FF]/u.test(raw) ? "ar" : "en")).toLowerCase().startsWith("ar");

  const detectedDataTypes = new Set();
  if (/\.(?:shp|gpkg|geojson|gdb|kml|kmz|dxf)\b/i.test(fileText) || /(?:شيب\s*فايل|طبقات|متجه|مضلعات|نقاط|خطوط|shapefile|vector|geopackage|gdb|feature\s*class)/iu.test(norm)) {
    detectedDataTypes.add("vector");
  }
  if (/\.(?:tif|tiff|img|jp2|nc|hdf|asc)\b/i.test(fileText) || /(?:راستر|مرئيات|صور\s*فضائية|sentinel|landsat|dem|ndvi|lst|raster|cog|geotiff|netcdf|sar|insar)/iu.test(norm)) {
    detectedDataTypes.add("raster_eo");
  }
  if (/\.(?:csv|xlsx|xls|tsv|sav|dta)\b/i.test(fileText) || /(?:جدول|جداول|اكسيل|احصاء|معادل|بيانات\s*احصائية|محطات|ابار|آبار|excel|csv|table|statist|regression|mgwr|moran)/iu.test(norm)) {
    detectedDataTypes.add("tabular_stats");
  }
  if (/\.(?:las|laz|e57)\b/i.test(fileText) || /(?:ليدار|lidar|point\s*cloud|نقط\s*سحابية|كنتور|contour)/iu.test(norm)) {
    detectedDataTypes.add("lidar_terrain");
  }
  if (/\.(?:aprx|mxd|qgz|qgs|gms|gmw)\b/i.test(fileText) || /(?:arcgis|arcmap|qgis|global\s*mapper|pyt|mcp)/iu.test(norm)) {
    detectedDataTypes.add("desktop_gis_project");
  }
  if (detectedDataTypes.size === 0) detectedDataTypes.add("general_geographic_data");

  const activatedPipelines = new Set(["inspect_and_audit"]);
  if (/(?:جلب|تنزيل|تحميل|مصادر|بث|ابحث\s+عن\s+بيانات|stac|pygeofetch|cog|discover|download|fetch|sentinel|landsat)/iu.test(norm)) {
    activatedPipelines.add("discover_and_ingest");
  }
  if (/(?:نظم|تنظيم|رتب|ترتيب|نظف|تنظيف|عالج|معالج|انشئ|انشاء|إنشاء|استخرج|استخراج|تحويل\s*اسقاط|ربط|دمج|جهز|تجهيز|اصلح|اصلاح|clean|prepare|etl|reproject|clip|buffer|intersect|dissolve|join|derive|organize|create\s+layer)/iu.test(norm)) {
    activatedPipelines.add("etl_and_derive");
  }
  if (focusHint === "stats" || /(?:احصا|إحصا|معادل|انحدار|ارتباط|تباين|جدول|جداول|mgwr|gwr|moran|lisa|statist|equation|regression|anova|kriging|idw|p-value)/iu.test(norm)) {
    activatedPipelines.add("statistics_and_equations");
  }
  if (/(?:تحليل\s*مكاني|تضاريس|انحدار|حوض|تصريف|هيدرولوج|مياه\s*جوفية|خزان|ملاءم|شبك|مناخ|سيول|فيضان|مخاطر|iot|sensor|spatial\s*analysis|watershed|hydrology|groundwater|modflow|phreeqc|swmm|ahp|topsis|suitability|network|climate|ecmwf|terrain|slope)/iu.test(norm)) {
    activatedPipelines.add("spatial_domain_modeling");
  }
  if (focusHint === "geoai" || /(?:geoai|ذكاء\s*مكاني|تعلم\s*الي|تعلم\s*عميق|تصنيف\s*مرئيات|استشعار|طيف|مؤشر|ndvi|ndwi|lst|insar|sar|embedding|foundation\s*model|deep\s*learning|random\s*forest|segment|object\s*detection|remote\s*sensing)/iu.test(norm)) {
    activatedPipelines.add("geoai_and_remote_sensing");
  }
  if (focusHint === "maps" || /(?:خريط|خرائط|اطلس|أطلس|كارتوجراف|كارتوغراف|رمز|رموز|الوان|ألوان|مفتاح\s*الخريطة|تخطيط|layout|symbology|choropleth|map|cartograph|chart|رسم\s*بياني|بصري)/iu.test(norm)) {
    activatedPipelines.add("cartography_and_visuals");
  }
  if (/(?:مراجع|تدقيق|فحص|تحقق|تقييم|نقد|بعد\s*التشغيل|روائح|audit|review|validate|check|post-run|smells|qa|dc-)/iu.test(norm) || activatedPipelines.size > 1) {
    activatedPipelines.add("review_and_post_run_qa");
  }
  if (activatedPipelines.size === 1 && !norm.trim()) {
    for (const pid of Object.keys(UNIFIED_GEO_DATA_WORKBENCH.pipelines)) {
      activatedPipelines.add(pid);
    }
  }

  const requestedEngines = [];
  const explicitlyRequested = options.requested_engine ? String(options.requested_engine).toLowerCase() : null;
  if (explicitlyRequested) requestedEngines.push(explicitlyRequested);
  if (/arcgis\s*pro|\bpro\b.*(?:mcp|pyt|aprx)|\.aprx/iu.test(norm + " " + fileText)) {
    requestedEngines.push("arcgis_pro_live_mcp", "arcgis_pro_pyt_mcp", "arcgis_pro");
  }
  if (/arcmap|arcgis\s*desktop|\.mxd\b/iu.test(norm + " " + fileText)) {
    requestedEngines.push("arcmap_10x");
  }
  if (/qgis|\.qg[sz]\b/iu.test(norm + " " + fileText)) {
    requestedEngines.push("qgis");
  }
  if (/global\s*mapper|\.gm[sw]\b/iu.test(norm + " " + fileText)) {
    requestedEngines.push("global_mapper");
  }
  if (/esri\s*(?:official|location|enterprise)\s*mcp/iu.test(norm)) {
    requestedEngines.push("esri_official_mcp");
  }
  if (/pygeofetch|stac|cog|sentinel|landsat/iu.test(norm)) {
    requestedEngines.push("sirag_eo_pygeofetch");
  }
  if (/postgis|spatialite|geopackage|\.gpkg\b|sql/iu.test(norm + " " + fileText)) {
    requestedEngines.push("spatialite_sqlite");
  }
  if (/modflow|phreeqc|swmm|مياه\s*جوفية|تصريف\s*امطار/iu.test(norm)) {
    requestedEngines.push("hydro_models");
  }
  if (requestedEngines.length === 0) {
    requestedEngines.push("python_geo");
  }
  const uniqueEngines = [...new Set(requestedEngines)];

  const activatedSkills = [...new Set(
    [...activatedPipelines].flatMap(pid => UNIFIED_GEO_DATA_WORKBENCH.pipelines[pid]?.skills || [])
  )];
  const mandatoryGates = [...new Set(
    [...activatedPipelines].flatMap(pid => UNIFIED_GEO_DATA_WORKBENCH.pipelines[pid]?.mandatory_gates || [])
  )];

  return {
    schema_version: "1.0.0",
    workbench_id: UNIFIED_GEO_DATA_WORKBENCH.id,
    command_ar: UNIFIED_GEO_DATA_WORKBENCH.command_ar,
    command_en: UNIFIED_GEO_DATA_WORKBENCH.command_en,
    calling_persona: personaId,
    persona_policy: personaPolicy,
    focus_hint: focusHint || "auto",
    detected_data_types: [...detectedDataTypes],
    activated_pipelines: [...activatedPipelines],
    activated_skills: activatedSkills,
    recommended_engines: uniqueEngines,
    silent_engine_substitution_allowed: false,
    mandatory_gates: mandatoryGates,
    research_board: GEO_DATA_WORKBENCH_RESEARCH_BOARD,
    summary: isAr ? personaPolicy.summary_ar : personaPolicy.summary_en,
  };
}
