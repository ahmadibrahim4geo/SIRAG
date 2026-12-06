import test from "node:test";
import assert from "node:assert/strict";
import { extractTaskContract } from "../../core/role-router/router.mjs";
import { evaluateComputeTier, loadExtrasRegistry, selectEngine } from "../../core/capability-discovery/select.mjs";

test("Phase 01 §3.1: TaskContract selective loading excludes unrelated heavy modules", () => {
  const arProof = extractTaskContract("صحح الإملاء فقط في هذا النص العربي", { locale: "ar" });
  assert.equal(arProof.task_profile, "arabic_text_proofreading");
  assert.equal(arProof.compute_tier, "T0");
  assert.equal(arProof.network_policy, "DENY");
  assert.equal(arProof.dialogue_depth, "Quick");
  assert.equal(arProof.force_long_dialogue, false);
  assert.deepEqual(arProof.missing_high_impact_decisions, []);
  for (const mod of ["geoai", "gis", "modflow", "iot"]) {
    assert.ok(arProof.excluded_modules.includes(mod), `Expected ${mod} excluded`);
  }

  const frReview = extractTaskContract("راجع هذا البحث الفرنسي من حيث النزاهة واللغة", { input_language: "fr" });
  assert.equal(frReview.task_profile, "foreign_paper_review");
  assert.ok(frReview.loaded_modules.includes("language-fr"));
  assert.ok(frReview.excluded_modules.includes("gpu"));
  assert.ok(frReview.excluded_modules.includes("gis-engines"));

  const floodTr = extractTaskContract("ترجم تقرير السيول هذا من الإنجليزية إلى العربية", { input_language: "en", output_language: "ar" });
  assert.equal(floodTr.task_profile, "flood_report_translation");
  assert.ok(floodTr.loaded_modules.includes("geolex-hydrology"));
  assert.ok(floodTr.excluded_modules.includes("hec-ras"));
  assert.ok(floodTr.excluded_modules.includes("swmm"));

  const wellReview = extractTaskContract("مراجعة تقرير آبار مياه جوفية في الرياض", { locale: "ar" });
  assert.equal(wellReview.task_profile, "well_report_review");
  assert.equal(wellReview.country_code, "SA");
  assert.ok(wellReview.excluded_modules.includes("modflow"));

  const gwResearch = extractTaskContract("بحث في المياه الجوفية وحوكمة الخزانات المشتركة في الدلتا");
  assert.equal(gwResearch.task_profile, "groundwater_research");
  assert.equal(gwResearch.country_code, "EG");
  assert.ok(gwResearch.excluded_modules.includes("gis"));
  assert.ok(gwResearch.excluded_modules.includes("modflow"));

  const medMethod = extractTaskContract("مراجعة منهج دراسة طبية وبائية حول المستشفيات");
  assert.equal(medMethod.task_profile, "medical_study_review");
  assert.equal(medMethod.risk_level, "HIGH");
  assert.ok(medMethod.excluded_modules.includes("patient-data-network"));

  const gwMod = extractTaskContract("تشغيل نموذج مياه جوفية MODFLOW 6 لحساب الهبوط");
  assert.equal(gwMod.task_profile, "groundwater_modeling");
  assert.ok(gwMod.excluded_modules.includes("cloud-services"));
  assert.ok(gwMod.excluded_modules.includes("field-controllers"));
});

test("Phase 01 §3.2: Compute tiers enforce T2 approval gate and auto_install=false", () => {
  const reg = loadExtrasRegistry();
  assert.equal(reg.policy.auto_install, false);
  assert.equal(reg.policy.elevated_privileges, false);
  assert.ok(reg.extras["documents"] && reg.extras["hydrology"] && reg.extras["hydraulics"] && reg.extras["groundwater"] && reg.extras["geoai"] && reg.extras["iot"]);

  const deniedT2 = evaluateComputeTier({ compute_tier: "T2", network_policy: "DENY", extras_required: ["geoai"] }, ["core"]);
  assert.equal(deniedT2.effective_tier, "T0");
  assert.equal(deniedT2.blocked, true);
  assert.equal(deniedT2.blocker, "T2_NETWORK_APPROVAL_REQUIRED");
  assert.equal(deniedT2.auto_install, false);

  const missingT1 = evaluateComputeTier({ compute_tier: "T1", extras_required: ["groundwater"] }, ["core"]);
  assert.equal(missingT1.effective_tier, "T0");
  assert.equal(missingT1.fallbacks.length, 1);
  assert.equal(missingT1.fallbacks[0].extra, "groundwater");

  const eng = selectEngine({ algorithm: "buffer", formats: ["gpkg"] }, [
    { id: "geopandas", kind: "LIBRARY", available: true, version: "1.2.0", license_status: "CLEARED", algorithms: ["buffer"], formats: ["gpkg"], local_execution: true, free: true }
  ]);
  assert.equal(eng.auto_install, false);
  assert.equal(eng.auto_execute, false);
});
