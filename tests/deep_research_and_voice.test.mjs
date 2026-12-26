import assert from "node:assert/strict";
import test from "node:test";
import {
  CLEAN_RESEARCHER_LANGUAGE_POLICY,
  DEEP_RESEARCH_DEPTH_PROFILES,
  NATURAL_HUMAN_WRITING_MANDATE,
  formatResearchProgressForResearcher,
} from "../core/role-router/skill-control-plane.mjs";
import { preparePreDraftAuthenticityContext } from "../scripts/academic_writing_authenticity.mjs";
import { buildThreeWayLiteratureScan } from "../scripts/literature_discovery.mjs";

test("DR-Voice: NATURAL_HUMAN_WRITING_MANDATE separates researcher voice preservation on edits from natural human prose on new drafts", () => {
  assert.equal(NATURAL_HUMAN_WRITING_MANDATE.enforced_across_all_modes, true);
  assert.equal(NATURAL_HUMAN_WRITING_MANDATE.applies_to_modes.length, 9);
  assert.equal(NATURAL_HUMAN_WRITING_MANDATE.writing_modes_policy.edit_existing.preserve_researcher_voice, true);
  assert.equal(NATURAL_HUMAN_WRITING_MANDATE.writing_modes_policy.edit_existing.surgical_refinement_only, true);
  assert.equal(NATURAL_HUMAN_WRITING_MANDATE.writing_modes_policy.edit_existing.never_flatten_into_ai_prose, true);
  assert.equal(NATURAL_HUMAN_WRITING_MANDATE.writing_modes_policy.draft_new.natural_human_academic_prose, true);
  assert.equal(NATURAL_HUMAN_WRITING_MANDATE.honesty_invariants.ai_probability, null);
  assert.equal(NATURAL_HUMAN_WRITING_MANDATE.honesty_invariants.evasion_supported, false);
});

test("DR-Voice: AWT-PRE enforces preserve_researcher_voice on edit_existing and natural human prose on draft_new, with consented style_profile", () => {
  const editCtx = preparePreDraftAuthenticityContext({
    section_role: "discussion",
    research_question: "Impact of urban expansion on LST in East Cairo",
    available_sources: [{ id: "s1" }],
    available_results: [{ id: "r1" }],
    writing_task_mode: "edit_existing",
    style_profile: { consent: { approved: true } },
  });
  assert.equal(editCtx.writing_task_mode, "edit_existing");
  assert.equal(editCtx.preserve_researcher_voice, true);
  assert.equal(editCtx.voice_preservation_policy, "PRESERVE_RESEARCHER_VOICE_SURGICAL_SCIENTIFIC_REFINEMENT");
  assert.equal(editCtx.style_profile_active, true);
  assert.equal(editCtx.ai_probability, null);
  assert.equal(editCtx.evasion_supported, false);
  assert.ok(editCtx.guardrails_ar.some(line => line.includes("روح الباحث")));

  const draftCtx = preparePreDraftAuthenticityContext({
    section_role: "introduction",
    research_question: "Impact of urban expansion on LST in East Cairo",
    available_sources: [{ id: "s1" }],
    writing_task_mode: "draft_new",
  });
  assert.equal(draftCtx.writing_task_mode, "draft_new");
  assert.equal(draftCtx.preserve_researcher_voice, false);
  assert.equal(draftCtx.voice_preservation_policy, "NATURAL_HUMAN_ACADEMIC_PROSE_NEW_DRAFT");
  assert.ok(draftCtx.guardrails_ar.some(line => line.includes("الأسلوب الأكاديمي البشري")));
});

test("DR-T22 Clean Language: formatResearchProgressForResearcher emits zero internal engineering codes in Arabic and English", () => {
  const forbidden = CLEAN_RESEARCHER_LANGUAGE_POLICY.internal_codes_to_hide_in_chat;
  const metrics = {
    unique_works: 18,
    independent_clusters: 12,
    full_text_read: 9,
    abstracts_only: 6,
    metadata_only: 3,
    contradictions_found: 2,
    open_gaps: 3,
    counter_evidence_checked: true,
    human_reviewed: false,
  };
  for (const locale of ["ar", "en"]) {
    const text = formatResearchProgressForResearcher(metrics, locale);
    for (const code of forbidden) {
      assert.equal(text.includes(code), false, `Internal code '${code}' leaked into ${locale} researcher progress`);
    }
    assert.match(text, /18/);
    assert.match(text, /12/);
  }
  assert.equal(DEEP_RESEARCH_DEPTH_PROFILES.focused.max_works, 10);
  assert.equal(DEEP_RESEARCH_DEPTH_PROFILES.extended.allow_early_stop_non_systematic, false);
});

test("DR-P3: buildThreeWayLiteratureScan tracks independent_cluster_count, counter_evidence_checked, and contradiction_pairs", () => {
  const scan = buildThreeWayLiteratureScan(
    [
      { id: "p1", title: "Primary East Cairo Study", access_level: "FULL_TEXT", derived_from_study_id: "cluster-1", why: "Assess LST", how: { method: "Landsat 8", aoi: "East Cairo", scale: "30m", crs: "EPSG:32636", period: "2015-2025" }, what: { finding: "+1.8 C", locator: "p.5" } },
      { id: "p2", title: "Secondary Brief of Primary Study", access_level: "ABSTRACT_AVAILABLE", derived_from_study_id: "cluster-1", why: "Summarize LST", how: { method: "Secondary" }, what: { finding: "+1.8 C" } },
      { id: "p3", title: "Independent MODIS Study", access_level: "FULL_TEXT", why: "Nighttime UHI", how: { method: "MODIS", aoi: "East Cairo", scale: "1km", crs: "EPSG:4326", period: "2015-2025" }, what: { finding: "+1.1 C", locator: "p.8" } },
    ],
    {
      topic: "East Cairo UHI",
      search_coverage: "OpenAlex + Crossref 2015-2025",
      counter_evidence_checked: true,
      contradiction_pairs: [{ study_a_id: "p1", study_b_id: "p3", classification: "NON_COMPARABLE" }],
    },
  );
  assert.equal(scan.total_papers, 3);
  assert.equal(scan.independent_cluster_count, 2);
  assert.equal(scan.cross_paper_synthesis.independent_cluster_count, 2);
  assert.equal(scan.cross_paper_synthesis.counter_evidence_checked, true);
  assert.equal(scan.cross_paper_synthesis.contradiction_pairs.length, 1);
});
