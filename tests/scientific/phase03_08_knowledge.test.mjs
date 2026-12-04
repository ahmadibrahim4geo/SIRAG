import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { detectRhetoricAndSyntaxAlerts, lookupAcademicKnowledge } from "../../scripts/academic_rigor.mjs";
import { operations } from "../../scripts/operation_registry.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const readJson = rel => JSON.parse(readFileSync(path.join(ROOT, rel), "utf8"));
const readJsonl = rel =>
  readFileSync(path.join(ROOT, rel), "utf8")
    .split(/\r?\n/u)
    .filter(l => l.trim())
    .map(l => JSON.parse(l));

test("Phase 03: disputed-variants catalog protects permissible/disputed variants and protected spans", () => {
  const disputed = readJson("knowledge/arabic-academic/grammar/disputed-variants.json");
  assert.ok(disputed.variants.length >= 10);
  assert.ok(disputed.variants.every(v => ["PERMISSIBLE_VARIANT", "GRAMMARIAN_DISPUTE"].includes(v.status)));
  assert.ok(disputed.variants.every(v => v.auto_replace === false));

  // Ensure protected Quranic, quote, code, EPSG, math, URL, DOI spans produce ZERO grammar/spelling edits
  const protectedSample =
    "﴿وَجَعَلْنَا مِنَ الْمَاءِ كُلَّ شَيْءٍ حَيٍّ﴾ «لن يدرسون» `land_use_cls` EPSG:32636 $x = y^2$ https://example.org/إستخدام 10.1000/test";
  const alerts = detectRhetoricAndSyntaxAlerts(protectedSample);
  assert.deepEqual(alerts, []);

  // Permissible variants like مسئول/مسؤول and تم جمع البيانات should NOT trigger grammar errors
  const permissibleSample = "تم جمع البيانات الميدانية بمعرفة مسئول الوحدة وبإشراف مسؤول الجودة.";
  const grammarHits = detectRhetoricAndSyntaxAlerts(permissibleSample).filter(a => a.category === "grammar" || a.category === "spelling");
  assert.deepEqual(grammarHits, []);
});

test("Phase 04: claim-strength rules cover CLM-01..CLM-12 with explicit evidence gates", () => {
  const rules = readJsonl("knowledge/arabic-academic/rhetoric/claim-strength-rules.jsonl");
  assert.equal(rules.length, 12);
  assert.ok(rules.every(r => r.review_state === "VERIFIED_RULE" && Array.isArray(r.source_ids) && r.source_ids.length >= 1));
  const ids = rules.map(r => r.claim_rule_id);
  for (let i = 1; i <= 12; i++) {
    assert.ok(ids.includes(`CLM-${String(i).padStart(2, "0")}`));
  }
});

test("Phase 05: communicative functions (>=75) and original Arabic phrasebank (>=300) resolve locally", () => {
  const comm = readJson("knowledge/arabic-academic/rhetoric/communicative-functions.json");
  const bank = readJsonl("knowledge/arabic-academic/phrasebank/arabic-phrasebank.jsonl");
  const frames = readJson("knowledge/disciplinary-guides/arabic-academic-phrase-frames.json");
  assert.ok(comm.functions.length >= 76);
  assert.ok(bank.length >= 300);
  const uniqueArabic = new Set(bank.map(r => r.arabic));
  assert.equal(uniqueArabic.size, bank.length, "All Arabic phrasebank entries must be unique without fake duplicates");
  assert.ok(frames.frames.length >= 80);

  const res = lookupAcademicKnowledge({
    query_id: "p05-test",
    language: "ar",
    section: "results",
    rhetorical_function: "distinguish-relative-absolute",
    claim_form: "quantitative-precision",
    evidence_state: "reviewed",
    permitted_source_ids: ["WR15"]
  });
  assert.equal(res.status, "CONTEXTUAL_CANDIDATES");
  assert.equal(res.auto_apply, false);
  assert.equal(res.phrase_frames[0].frame_id, "P32");
  assert.ok(res.phrase_frames[0].variants.length >= 3);
});

test("Phase 06: curated error-correction bank (E01-E80, X01-X40, G01-G40) and frozen unique 300-item holdout match SHA-256", () => {
  const errs = readJsonl("knowledge/arabic-academic/examples/error-correction.jsonl");
  const valids = readJsonl("knowledge/arabic-academic/examples/valid-counterexamples.jsonl");
  const rewrites = readJsonl("knowledge/arabic-academic/examples/paragraph-rewrites.jsonl");
  assert.equal(errs.length, 160);
  assert.equal(valids.length, 160);
  assert.ok(rewrites.length >= 6);
  const ids = new Set(errs.map(r => r.id));
  assert.ok(ids.has("E01") && ids.has("E80") && ids.has("X01") && ids.has("X40") && ids.has("G01") && ids.has("G40"));

  const holdoutRaw = readFileSync(path.join(ROOT, "knowledge/arabic-academic/evaluation/holdout-corpus.jsonl"), "utf8").replaceAll("\r\n", "\n");
  const holdoutSha = createHash("sha256").update(holdoutRaw, "utf8").digest("hex");
  const manifest = readJson("knowledge/arabic-academic/evaluation/holdout-manifest.json");
  assert.equal(manifest.status, "FROZEN_HELD_OUT");
  assert.equal(manifest.total_items, 300);
  assert.equal(manifest.sha256, holdoutSha, "Frozen holdout corpus SHA-256 must match holdout-manifest.json");

  const holdoutRows = holdoutRaw.split(/\r?\n/u).filter(l => l.trim()).map(l => JSON.parse(l));
  assert.equal(holdoutRows.length, 300);
  assert.equal(new Set(holdoutRows.map(h => h.text)).size, 300, "Every holdout sentence must be distinct");
});

test("Phase 07: Academic Model Bank (M01-M28, DOC01-DOC12) and Geospatial Cartographic/Palette/Layout Banks", () => {
  const models = readJson("knowledge/arabic-academic/model-bank/sections-and-paragraphs.json");
  const docs = readJson("knowledge/arabic-academic/model-bank/documents.json");
  assert.equal(models.models.length, 28);
  assert.ok(models.models.every(m => Array.isArray(m.acceptable_variants) && m.acceptable_variants.length >= 2 && m.negative_cases.length >= 1));
  assert.equal(docs.templates.length, 12);

  const mapTypes = readJson("knowledge/geospatial-research/map-type-bank.json");
  const palettes = readJson("knowledge/geospatial-research/palette-bank.json");
  const cartErrs = readJsonl("knowledge/geospatial-research/cartographic-error-bank.jsonl");
  const layouts = readJson("knowledge/geospatial-research/layout-templates-index.json");
  const mGuide = readJson("knowledge/geospatial-research/method-cards-guidance.json");
  assert.equal(mapTypes.visual_types.length, 30);
  assert.equal(palettes.palettes.length, 20);
  assert.equal(cartErrs.length, 60);
  assert.equal(layouts.layouts.length, 30);
  assert.equal(mGuide.total_indexed_methods, 101);
});

test("Phase 08: >=260 bilingual geospatial concepts and N14 term-consistency checker respecting protected spans", () => {
  const concepts = readJsonl("knowledge/arabic-academic/terminology/concepts.jsonl");
  const csvLines = readFileSync(path.join(ROOT, "knowledge/terminology/geographic-ar-en.csv"), "utf8").split(/\r?\n/u).filter(Boolean);
  assert.ok(concepts.length >= 260, `Expected >=260 concepts, got ${concepts.length}`);
  assert.ok(csvLines.length >= 261);

  // Detect mixed resolution term usage while ignoring protected spans
  const mixedText = "بلغ التمييز المكاني 10م، وفي الفقرة التالية كانت الاستبانة المكانية للخلية مماثلة مع حقل `الاستبانة المكانية`.";
  const check = operations.termConsistency({ text: mixedText, preferred_terms: { "Spatial resolution": "التمييز المكاني" } });
  assert.equal(check.status, "TERM_CONSISTENCY_REVIEW");
  assert.ok(check.issues.some(i => i.issue_id === "TERM-DRIFT-SPATIAL-RESOLUTION"));

  // Inside backticks/quotes, no false alarm should trigger
  const cleanText = "بلغ التمييز المكاني 10م وفق وصف الحقل «الاستبانة المكانية» وفي الجدول `الاستبانة المكانية`.";
  const cleanCheck = operations.termConsistency({ text: cleanText, preferred_terms: { "Spatial resolution": "التمييز المكاني" } });
  assert.equal(cleanCheck.status, "TERM_CONSISTENCY_OK");
});
