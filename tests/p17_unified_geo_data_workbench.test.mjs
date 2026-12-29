import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { classifyNaturalIntent } from "../core/role-router/router.mjs";
import {
  DIRECT_SKILL_SHORTCUTS_REGISTRY,
  SKILL_MENU_GROUPS,
  UNIFIED_GEO_DATA_WORKBENCH,
  detectInvocationCommand,
  renderSkillMenu,
  resolveUnifiedGeoDataWorkbench,
} from "../core/role-router/skill-control-plane.mjs";
import { callMcpTool } from "../scripts/sirag_mcp.mjs";

const PY = process.env.SIRAG_PYTHON || "python";

test("Unified Geo-Data Workbench consolidates data/stats/maps/GeoAI into 4 skill groups and 8 shortcuts with 100% backward aliases", () => {
  assert.equal(SKILL_MENU_GROUPS.length, 4);
  assert.equal(Object.keys(DIRECT_SKILL_SHORTCUTS_REGISTRY).length, 8);
  const menu = renderSkillMenu({ locale: "ar" });
  assert.equal(menu.groups.length, 4);
  const geoGroup = menu.groups.find(g => g.id === "geo_data_workbench");
  assert.ok(geoGroup);
  assert.equal(geoGroup.shortcuts.length, 1);
  assert.equal(geoGroup.shortcuts[0].id, "data");
  assert.equal(UNIFIED_GEO_DATA_WORKBENCH.skills.length, 30);

  // All legacy & unified aliases resolve cleanly into the unified `data` workbench
  for (const [cmd, expectedFocus] of [
    ["/سراج بيانات افحص ملفات الآبار واعمل نموذج GeoAI وخريطة", "auto"],
    ["/سراج جيو اعمل تحليل مكاني على ArcGIS Pro", "auto"],
    ["/SIRAG geo run MGWR and export choropleth map", "auto"],
    ["/سراج خرائط صمم خريطة كثافة سكانية", "maps"],
    ["/سراج إحصاء احسب انحدار MGWR وموران", "stats"],
    ["/سراج geoai صنّف مرئية Sentinel-2", "geoai"],
  ]) {
    const det = detectInvocationCommand(cmd);
    assert.equal(det.kind, "EXPLICIT_SKILL", `Expected EXPLICIT_SKILL for: ${cmd}`);
    assert.equal(det.skill_shortcut, "data", `Expected unified 'data' shortcut for: ${cmd}`);
    assert.equal(det.focus_hint, expectedFocus, `Expected focus_hint=${expectedFocus} for: ${cmd}`);
    assert.ok(det.geo_data_workbench, `Expected attached workbench plan for: ${cmd}`);
  }
});

test("Unified Geo-Data Workbench auto-detects GeoAI, stats, ETL, maps, post-run QA, and multi-engine routing (ArcGIS Pro / QGIS / Global Mapper / PyGeoFetch)", () => {
  const wb = resolveUnifiedGeoDataWorkbench(
    "معايا مرئيات Sentinel-2 وجدول آبار Excel، نظّمهم واعمل تصنيف GeoAI وتحليل إحصائي MGWR وخريطة عبر ArcGIS Pro وGlobal Mapper وتحقّق بعد التشغيل",
    { persona: "skill", files: ["wells.xlsx", "sentinel2.tif", "study.aprx", "terrain.las"] }
  );
  assert.equal(wb.calling_persona, "skill");
  assert.equal(wb.persona_policy.requires_research_plan, false);
  assert.equal(wb.persona_policy.write_allowed, true);
  assert.equal(wb.silent_engine_substitution_allowed, false);
  for (const p of [
    "inspect_and_audit",
    "etl_and_derive",
    "statistics_and_equations",
    "geoai_and_remote_sensing",
    "cartography_and_visuals",
    "review_and_post_run_qa",
  ]) {
    assert.ok(wb.activated_pipelines.includes(p), `Missing expected pipeline: ${p}`);
  }
  assert.ok(wb.recommended_engines.includes("arcgis_pro_live_mcp"));
  assert.ok(wb.recommended_engines.includes("global_mapper"));
  assert.ok(wb.recommended_engines.includes("sirag_eo_pygeofetch"));
  assert.ok(wb.mandatory_gates.includes("geoai_spatial_temporal_holdout"));
  assert.ok(wb.mandatory_gates.includes("post_run_5_axis_validation"));
  assert.ok(wb.mandatory_gates.includes("no_raw_count_choropleth_e12"));

  // Persona policies differ properly when invoked inside Examiner (read-only) vs Researcher (plan-bound)
  const examinerWb = resolveUnifiedGeoDataWorkbench("افحص خرائط ونموذج GeoAI في الرسالة", { persona: "examiner" });
  assert.equal(examinerWb.persona_policy.role_mode, "COMMITTEE_READ_ONLY_CRITIQUE");
  assert.equal(examinerWb.persona_policy.write_allowed, false);

  const researcherWb = resolveUnifiedGeoDataWorkbench("حلل التضاريس وانتج خريطة", { persona: "researcher" });
  assert.equal(researcherWb.persona_policy.role_mode, "RESEARCH_INTEGRATED_PRODUCTION");
  assert.equal(researcherWb.persona_policy.requires_research_plan, true);
});

test("Router & MCP sirag_advisory_session expose unified geo_data_workbench end-to-end", async () => {
  const cls = classifyNaturalIntent("/سراج بيانات نظم طبقات الآبار واعمل تحليل GeoAI وخريطة بدون شغل رسالة");
  assert.equal(cls.subroute?.intent, "unified_geo_data_workbench");
  assert.ok(cls.subroute?.workbench?.activated_pipelines.includes("geoai_and_remote_sensing"));
  assert.ok(cls.subroute?.workbench?.activated_pipelines.includes("cartography_and_visuals"));

  const mcpWb = await callMcpTool("sirag_advisory_session", {
    action: "geo_data_workbench",
    payload: {
      prompt: "اعمل تحليل مكاني وخريطة من بيانات محطات عبر QGIS مع التحقق بعد التشغيل",
      persona: "skill",
      files: ["stations.csv", "basin.gpkg"],
    },
  });
  assert.equal(mcpWb.workbench_id, "geo_data_workbench");
  assert.ok(mcpWb.recommended_engines.includes("qgis"));
  assert.ok(mcpWb.activated_pipelines.includes("review_and_post_run_qa"));
});

test("Optional Global Mapper adapter generates non-destructive .gms scripts and blocks overwrite / unknown CRS", () => {
  const ws = mkdtempSync(join(tmpdir(), "sirag-gm-"));
  try {
    const gmsOut = join(ws, "reproject.gms");
    const ok = spawnSync(PY, ["adapters/geospatial/global_mapper_adapter.py", "--stdin-json"], {
      input: JSON.stringify({
        action: "generate_gms",
        input_path: "D:/data/raw_dem.tif",
        output_path: "D:/data/working/dem_utm36n.tif",
        target_epsg: 32636,
        export_format: "GEOTIFF",
        operation: "generate_contours",
        contour_interval_m: 10,
        output_gms_path: gmsOut,
      }),
      encoding: "utf8",
      timeout: 15000,
    });
    assert.equal(ok.status, 0, ok.stderr);
    const parsed = JSON.parse(ok.stdout);
    assert.equal(parsed.status, "PASS");
    assert.ok(existsSync(gmsOut));
    const txt = readFileSync(gmsOut, "utf8");
    assert.match(txt, /PROJECTION=EPSG:32636/);
    assert.match(txt, /GENERATE_CONTOURS INTERVAL="10.0"/);

    // Overwriting input must be blocked
    const bad = spawnSync(PY, ["adapters/geospatial/global_mapper_adapter.py", "--stdin-json"], {
      input: JSON.stringify({
        action: "generate_gms",
        input_path: "D:/data/raw_dem.tif",
        output_path: "D:/data/raw_dem.tif",
        target_epsg: 32636,
      }),
      encoding: "utf8",
      timeout: 15000,
    });
    assert.equal(JSON.parse(bad.stdout).code, "RAW_DATA_OVERWRITE_FORBIDDEN");
  } finally {
    rmSync(ws, { recursive: true, force: true });
  }
});
