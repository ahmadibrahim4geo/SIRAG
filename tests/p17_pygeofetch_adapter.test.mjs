import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { validateSpatialPreflightAndDmcDqr } from "../core/geospatial/geospatial-governance-v10.mjs";
import { authorizeGeoExecution, discoverCapabilities } from "../core/geospatial/broker.mjs";
import { getCapability, validateGeospatialRegistry } from "../core/geospatial/registry.mjs";

const PY = process.env.SIRAG_PYTHON || "python";

function runPyGeoFetch(payload) {
  const res = spawnSync(PY, ["adapters/geospatial/pygeofetch_adapter.py", "--stdin-json"], {
    input: JSON.stringify(payload),
    encoding: "utf8",
    timeout: 20000,
  });
  assert.equal(res.status, 0, `pygeofetch_adapter failed: ${res.stderr}`);
  return JSON.parse(res.stdout);
}

test("P17.02: Capability registry exposes all 5 PyGeoFetch EO capabilities cleanly", () => {
  const regVal = validateGeospatialRegistry();
  assert.equal(regVal.valid, true, JSON.stringify(regVal.errors));
  for (const cid of [
    "geo.eo.federated_search",
    "geo.eo.preflight_screen",
    "geo.eo.stream_cog_aoi",
    "geo.eo.insar_baseline_prepare",
    "geo.eo.pipeline_export_yaml",
  ]) {
    const cap = getCapability(cid);
    assert.ok(cap, `Missing capability ${cid}`);
    assert.equal(cap.provider_id, "sirag_eo_pygeofetch");
  }
  const found = discoverCapabilities("pygeofetch cog scenes.geojson", { allow_network: true, limit: 5 });
  assert.equal(found.status, "CAPABILITIES_SELECTED");
  assert.ok(found.capabilities.some(c => c.capability_id === "geo.eo.stream_cog_aoi"));
});

test("P17.02: Provider allowlist/blocklist blocks retired/unimplemented & unauthorized commercial providers", () => {
  const scihub = runPyGeoFetch({ action: "check_provider", provider: "esa_scihub" });
  assert.equal(scihub.allowed, false);
  assert.equal(scihub.code, "PROVIDER_RETIRED_OR_UNIMPLEMENTED");

  const gee = runPyGeoFetch({ action: "check_provider", provider: "google_earth_engine" });
  assert.equal(gee.allowed, false);
  assert.equal(gee.code, "PROVIDER_RETIRED_OR_UNIMPLEMENTED");

  const planetDenied = runPyGeoFetch({ action: "check_provider", provider: "planet" });
  assert.equal(planetDenied.allowed, false);
  assert.equal(planetDenied.code, "COMMERCIAL_PROVIDER_BLOCKED");

  const maxarNoBudget = runPyGeoFetch({ action: "check_provider", provider: "maxar_gbdx", commercial_authorized: true });
  assert.equal(maxarNoBudget.allowed, false);
  assert.equal(maxarNoBudget.code, "COMMERCIAL_PROVIDER_BLOCKED");

  const planetOk = runPyGeoFetch({ action: "check_provider", provider: "planet", commercial_authorized: true, cost_ceiling_usd: 50 });
  assert.equal(planetOk.allowed, true);
  assert.equal(planetOk.tier, "COMMERCIAL_AUTHORIZED");

  const pcOpen = runPyGeoFetch({ action: "check_provider", provider: "planetary_computer" });
  assert.equal(pcOpen.allowed, true);
  assert.equal(pcOpen.tier, "KEY_FREE_OPEN");
});

test("P17.02: Federated search -> scenes.geojson -> PreflightGate -> COG AOI stream emits valid DMC/DQR v3.0", () => {
  const ws = mkdtempSync(join(tmpdir(), "sirag-p17-pygeofetch-"));
  try {
    const aoi = [31.1, 29.9, 31.4, 30.2];
    const scenesPath = join(ws, "scenes.geojson");
    const searchRes = runPyGeoFetch({
      action: "federated_search",
      aoi_bbox: aoi,
      date_range: "2026-01-01/2026-03-31",
      collection: "sentinel-2-l2a",
      providers: ["copernicus", "planetary_computer", "element84"],
      output_geojson_path: scenesPath,
      mock_scenes: [
        {
          scene_id: "S2A_CAIRO_CLEAN",
          provider: "planetary_computer",
          datetime: "2026-02-14",
          cloud_cover: 4.5,
          bbox: [31.0, 29.8, 31.5, 30.3],
          crs: "EPSG:32636",
          resolution_m: 10,
          estimated_size_mb: 18.5,
          assets: ["B04", "B08", "SCL"],
        },
        {
          scene_id: "S2A_CAIRO_CLOUDY",
          provider: "element84",
          datetime: "2026-02-19",
          cloud_cover: 62.0,
          bbox: [31.0, 29.8, 31.5, 30.3],
          crs: "EPSG:32636",
          resolution_m: 10,
          estimated_size_mb: 18.5,
          assets: ["B04", "B08", "SCL"],
        },
        {
          scene_id: "S2A_MISSING_CREDS",
          provider: "copernicus",
          datetime: "2026-02-22",
          cloud_cover: 3.0,
          bbox: [31.0, 29.8, 31.5, 30.3],
          crs: "EPSG:32636",
          resolution_m: 10,
          estimated_size_mb: 18.5,
          assets: ["B04", "B08"],
        },
      ],
    });
    assert.equal(searchRes.status, "PASS");
    // Open key-free providers ordered before auth-required providers
    assert.deepEqual(searchRes.providers_ordered, ["planetary_computer", "element84", "copernicus"]);
    assert.ok(existsSync(scenesPath));

    const preflight = runPyGeoFetch({
      action: "preflight_screen",
      scenes_geojson: scenesPath,
      aoi_bbox: aoi,
      required_bands: ["B04", "B08", "SCL"],
      max_cloud_cover: 20,
      min_aoi_overlap: 0.9,
      max_download_mb: 100,
      available_env_vars: [],
    });
    assert.equal(preflight.status, "PREFLIGHT_PASS");
    assert.equal(preflight.passed_count, 1);
    assert.equal(preflight.rejected_count, 2);
    assert.equal(preflight.passed_scenes[0].scene_id, "S2A_CAIRO_CLEAN");

    // Stream AOI COG (mocked bytes) and validate generated DMC/DQR v3.0 through SIRAG core validator
    const cogOut = join(ws, "cairo_s2_aoi.tif");
    const streamRes = runPyGeoFetch({
      action: "stream_cog_aoi",
      scene: searchRes.scenes_geojson.features[0],
      aoi_bbox: aoi,
      bands: ["B04", "B08", "SCL"],
      output_path: cogOut,
      max_download_mb: 100,
      mock_content: "MOCK_GEOTIFF_COG_WINDOW_BYTES",
    });
    assert.equal(streamRes.status, "PASS");
    assert.match(streamRes.output_sha256, /^[a-f0-9]{64}$/);
    const dmcCheck = validateSpatialPreflightAndDmcDqr(streamRes.dmc_dqr_v3, { operation_requires_meters: true });
    assert.equal(dmcCheck.status, "PREFLIGHT_PASS", JSON.stringify(dmcCheck.errors));

    // Download budget enforcement in both adapter and broker
    const overBudget = runPyGeoFetch({
      action: "stream_cog_aoi",
      scene: { ...searchRes.scenes_geojson.features[0].properties, estimated_size_mb: 400 },
      aoi_bbox: aoi,
      bands: ["B04"],
      output_path: join(ws, "over.tif"),
      max_download_mb: 250,
    });
    assert.equal(overBudget.status, "BLOCKED");
    assert.equal(overBudget.code, "RESOURCE_BUDGET_DOWNLOAD_EXCEEDED");

    const brokerOver = authorizeGeoExecution({
      required_capability_id: "geo.eo.stream_cog_aoi",
      network_policy: "ALLOW",
      resource_limits: { max_download_mb: 600 },
    });
    assert.equal(brokerOver.authorized, false);
    assert.ok(brokerOver.blockers.some(b => b.includes("RESOURCE_BUDGET_DOWNLOAD_EXCEEDED")));

    // InSAR baseline preparation & YAML pipeline export
    const insar = runPyGeoFetch({
      action: "insar_baseline_prepare",
      slc_scenes: [
        { scene_id: "S1_01", datetime: "2026-01-01T00:00:00Z", orbit_direction: "ASCENDING", relative_orbit: 116, polarization: "VV", perp_baseline_m: 0 },
        { scene_id: "S1_02", datetime: "2026-01-13T00:00:00Z", orbit_direction: "ASCENDING", relative_orbit: 116, polarization: "VV", perp_baseline_m: 42 },
        { scene_id: "S1_03", datetime: "2026-01-25T00:00:00Z", orbit_direction: "DESCENDING", relative_orbit: 45, polarization: "VV", perp_baseline_m: 15 },
      ],
    });
    assert.equal(insar.status, "PASS");
    assert.equal(insar.valid_pair_count, 1);
    assert.equal(insar.rejected_pair_count, 2);

    const yamlPath = join(ws, "eo_pipeline.yaml");
    const yamlRes = runPyGeoFetch({
      action: "pipeline_export_yaml",
      pipeline_name: "cairo_ndvi_2026",
      provider: "planetary_computer",
      collection: "sentinel-2-l2a",
      aoi_bbox: aoi,
      date_range: "2026-01-01/2026-03-31",
      bands: ["B04", "B08", "SCL"],
      output_yaml_path: yamlPath,
    });
    assert.equal(yamlRes.status, "PASS");
    assert.ok(readFileSync(yamlPath, "utf8").includes("require_dmc_dqr_v3: true"));
  } finally {
    rmSync(ws, { recursive: true, force: true });
  }
});
