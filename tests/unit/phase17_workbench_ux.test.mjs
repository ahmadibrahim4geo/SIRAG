import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

test("Phase 17 §8.5: index.html includes V2 Wizard, Read-Only Telemetry Viewer, 30 Branches Browser & A11y", () => {
  const html = readFileSync(new URL("../../index.html", import.meta.url), "utf8");
  assert.match(html, /id="tab-v2"[^>]*role="tab"/);
  assert.match(html, /id="panel-v2"[^>]*role="tabpanel"/);
  assert.match(html, /id="v2WizardPrompt"[^>]*readonly/);
  assert.match(html, /id="v2SensorFile"[^>]*accept="\.csv,\.json"/);
  assert.match(html, /function updateV2Wizard\(\)/);
  assert.match(html, /function loadSyntheticSensorDemo\(\)/);
  assert.match(html, /function renderV2Branches\(\)/);
  assert.match(html, /<strong>39<\/strong>/);
});
