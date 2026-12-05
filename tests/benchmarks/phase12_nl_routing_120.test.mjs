import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { classifyNaturalIntent } from "../../core/role-router/router.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");

test("routine Arabic GIS requests use libraries and preserve the requested delivery scope", () => {
  const map = classifyNaturalIntent("اعمل خريطة للمنطقة من البيانات المحلية من غير برامج سطح المكتب");
  assert.equal(map.gri_intent, "MAP_ONLY");
  assert.deepEqual(map.execution, { strategy: "LIBRARY_FIRST", desktop_backend: null });
  const analysis = classifyNaturalIntent("حلل بياناتي المكانية وطلع جدول للنتائج");
  assert.equal(analysis.gri_intent, "ANALYSIS_ONLY");
  assert.equal(analysis.execution.strategy, "LIBRARY_FIRST");
  const project = classifyNaturalIntent("اعمل خريطة موقع بصيغة QGZ", { desktopBackend: "qgis" });
  assert.deepEqual(project.execution, { strategy: "DESKTOP_REQUESTED", desktop_backend: "qgis" });
  const guide = classifyNaturalIntent("اشرح لي خطوات تنفيذ التحليل في QGIS دون تشغيل", { desktopBackend: "qgis" });
  assert.equal(guide.execution.strategy, "PLAN_ONLY");
});

test("Phase 12 T5.1 / T9.2: natural-language router achieves >= 90% accuracy across 120 ar/ar-EG/en/ar-en prompts (vs 0/120 baseline)", () => {
  const fixture = JSON.parse(readFileSync(path.join(ROOT, "tests/fixtures/routing-baseline-120.json"), "utf8"));
  assert.equal(fixture.cases.length, 120);

  let modeCorrect = 0;
  let primaryRoleCorrect = 0;
  let griTotal = 0;
  let griCorrect = 0;
  const misses = [];

  for (const c of fixture.cases) {
    const out = classifyNaturalIntent(c.prompt, { locale: c.locale });
    const roleMatch = out.primary_role === c.expected_roles[0] || c.expected_roles.some(r => out.roles.includes(r));
    const modeMatch = out.mode === c.expected_mode;
    if (["RB-019", "RB-049", "RB-093", "RB-106"].includes(c.id)) {
      assert.equal(out.mode, c.expected_mode, c.id);
      assert.equal(out.gri_intent, c.expected_gri_intent, c.id);
    }
    if (roleMatch) primaryRoleCorrect++;
    if (modeMatch) modeCorrect++;
    if (c.expected_gri_intent !== null) {
      griTotal++;
      if (out.gri_intent === c.expected_gri_intent) griCorrect++;
    }
    if (!roleMatch || !modeMatch || (c.expected_gri_intent && out.gri_intent !== c.expected_gri_intent)) {
      misses.push({ id: c.id, locale: c.locale, expected: { r: c.expected_roles, m: c.expected_mode, g: c.expected_gri_intent }, got: { r: out.roles, m: out.mode, g: out.gri_intent } });
    }
  }

  const roleAcc = primaryRoleCorrect / 120;
  const modeAcc = modeCorrect / 120;
  const griAcc = griTotal > 0 ? griCorrect / griTotal : 1;

  console.log(JSON.stringify({
    nl_routing_total: 120,
    role_match_count: primaryRoleCorrect,
    role_accuracy: Number(roleAcc.toFixed(4)),
    mode_match_count: modeCorrect,
    mode_accuracy: Number(modeAcc.toFixed(4)),
    gri_intent_total: griTotal,
    gri_intent_match: griCorrect,
    gri_accuracy: Number(griAcc.toFixed(4)),
    misses_sample: misses.slice(0, 8)
  }));

  assert.ok(roleAcc >= 0.90, `Role routing accuracy ${roleAcc} below 0.90 threshold`);
  assert.ok(modeAcc >= 0.90, `Mode routing accuracy ${modeAcc} below 0.90 threshold`);
  assert.ok(griAcc >= 0.90, `GRI intent accuracy ${griAcc} below 0.90 threshold`);
});
