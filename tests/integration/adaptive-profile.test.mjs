import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, mkdtempSync, rmSync } from "node:fs";
import os from "node:os";
import path from "node:path";

import {
  createProfile,
  saveProfile,
  loadProfile,
  rollbackProfile,
  deleteProfile,
  resetProfile,
  exportProfile,
  recordFeedback,
  detectPreferenceConflict,
  detectRepetitionAndCliches
} from "../../core/knowledge-router/adaptive-profile.mjs";

test("Phase 09: adaptive profile enforces opt-in consent, strict cross-user isolation, rollback, export, and delete", () => {
  const storeDir = mkdtempSync(path.join(os.tmpdir(), "sirag-prof-"));
  try {
    // 1. Default consent=false blocks persistence (silence != consent)
    const noConsent = createProfile({ profile_id: "user_alpha", language: "ar" });
    assert.equal(noConsent.consent.persist_preferences, false);
    assert.throws(() => saveProfile(storeDir, noConsent), /Consent required/);

    // 2. Opted-in save for user_alpha vs user_beta stays strictly isolated
    const alpha = createProfile({
      profile_id: "user_alpha",
      language: "ar",
      discipline: "hydrology",
      consent: { persist_preferences: true, store_raw_text: false, share: false },
      map_layout_preferences: { default_page_size: "A4_landscape", preferred_palette_sequential: "viridis" }
    });
    const saved1 = saveProfile(storeDir, alpha);
    assert.equal(saved1.status, "SAVED");

    const fbRes = recordFeedback(loadProfile(storeDir, "user_alpha"), {
      feedback_id: "FB-101",
      decision: "accepted",
      kind: "terminology_preference",
      preference_key: "preferred_terms.Spatial resolution",
      preference_value: "التمييز المكاني",
      persist_authorized: true
    });
    assert.equal(fbRes.feedback.promotion_status, "not_a_general_rule");
    assert.equal(fbRes.feedback.raw_text_stored, false);

    const saved2 = saveProfile(storeDir, fbRes.profile);
    assert.equal(saved2.revision, 2);

    const beta = createProfile({
      profile_id: "user_beta",
      language: "en",
      consent: { persist_preferences: true, store_raw_text: false, share: false }
    });
    saveProfile(storeDir, beta);
    const loadedBeta = loadProfile(storeDir, "user_beta");
    assert.deepEqual(loadedBeta.preferred_terms, {});
    assert.equal(loadProfile(storeDir, "user_alpha").preferred_terms["Spatial resolution"], "التمييز المكاني");

    // 3. Rollback to rev-1 cleanly removes preferred_terms addition
    const rolled = rollbackProfile(storeDir, "user_alpha", 1);
    assert.deepEqual(rolled.preferred_terms, {});
    assert.equal(exportProfile(rolled).export_note.includes("no raw manuscript"), true);

    // 4. Institutional / Cartographic precedence conflicts
    const conflictCheck = detectPreferenceConflict(
      { voice: "plural_first", map_layout_preferences: { preferred_palette_sequential: "jet" }, preferred_terms: { "Spatial resolution": "التمييز المكاني" } },
      { voice: "third_person", mandatory_terms: { "Spatial resolution": "الاستبانة المكانية" } }
    );
    assert.equal(conflictCheck.status, "CONFLICT_DETECTED");
    assert.equal(conflictCheck.conflicts.length, 3);

    // 5. Reset & delete completely remove user artifacts
    const resetted = resetProfile(rolled);
    assert.deepEqual(resetted.preferred_terms, {});
    const del = deleteProfile(storeDir, "user_alpha");
    assert.equal(del.status, "DELETED");
    assert.equal(existsSync(path.join(storeDir, "user_alpha")), false);
  } finally {
    rmSync(storeDir, { recursive: true, force: true });
  }
});

test("Phase 09: repetition & anti-cliche engine (§15.3) flags repeated openers while ignoring protected quotes and rejecting AI detectors", () => {
  const paragraphs = [
    "وفي ضوء ما سبق، سجلت المحطة الشمالية متوسطًا قدره 29.1°م.",
    "توزعت الفئات العمرانية بصورة مركزة قرب المحاور المائية.",
    "وفي ضوء ما سبق، يتبين انخفاض الغطاء النباتي في القطاع الجنوبي.",
    "عالج النظام البيانات باستخدام إسقاط متري موثق EPSG:32636.",
    "وفي ضوء ما سبق، نلاحظ استقرار القيم حول المتوسط المرجعي.",
    "ورد في الاقتباس المحمي: «وفي ضوء ما سبق تكررت هذه الصياغة»."
  ];
  const rep = detectRepetitionAndCliches(paragraphs);
  assert.equal(rep.status, "REPETITION_REVIEW_SUGGESTED");
  assert.equal(rep.ai_detector_claim, false);
  const hit = rep.alerts.find(a => a.code === "STYLE_REPEATED_OPENER");
  assert.ok(hit);
  assert.equal(hit.opener, "وفي ضوء ما سبق");
  assert.deepEqual(hit.paragraph_indices, [0, 2, 4]);
});
