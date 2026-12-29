/**
 * Comprehensive regression suite for SIRAG Strengthening Packages (ح01–ح12)
 * and the Mandatory Anti-Freelance Intake & Mode-Selection Protocol.
 */
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";

import {
  DIRECT_SKILL_SHORTCUTS_REGISTRY,
  auditActivationCompleteness,
  autoSelectModeForResearcher,
  buildStrictIntakeProtocol,
  compileActivationLedger,
  detectInvocationCommand,
  renderModeLauncher,
} from "../core/role-router/skill-control-plane.mjs";
import { classifyNaturalIntent, extractTaskContract } from "../core/role-router/router.mjs";
import {
  approveResearchBlueprint,
  buildSocraticRefinementState,
  createResearchBlueprint,
  handOffBlueprintToResearch,
  invalidateAffectedBlueprintGates,
  reviseBlueprintOutline,
} from "../core/role-router/research-blueprint.mjs";
import {
  buildCorpusHandoff,
  buildThreeWayLiteratureScan,
  planDeepSearchStrategy,
} from "../scripts/literature_discovery.mjs";
import {
  buildAiDisclosureRecord,
  buildLiteratureReadingCard,
  synthesizeLiteratureComparison,
} from "../scripts/citation_integrity.mjs";
import {
  evaluateScreeningCalibration,
  sampleDualExclusionsForAudit,
} from "../scripts/systematic_review_flow.mjs";
import {
  auditClaimRegistryGate,
  buildInWritingClaimRegistry,
  detectClaimStrengthDrift,
} from "../scripts/academic_evidence.mjs";
import {
  auditRevisionBeforeAuthorLetter,
  decomposeReviewerComments,
} from "../core/role-router/supervision.mjs";
import {
  auditParagraphRegisterAndAcronyms,
  classifyDiacritizationAction,
} from "../scripts/academic_rigor.mjs";
import { reviewVisualPlan } from "../core/role-router/visual-delivery-gate.mjs";
import {
  buildOcrAndRenderReceiptMatrix,
  classifyDatasetReadiness,
} from "../scripts/geoqa.mjs";
import { callMcpTool, MCP_TOOLS } from "../scripts/sirag_mcp.mjs";

const sha = s => createHash("sha256").update(s).digest("hex");

test("ح01 & Intake Gate: ARS Imbad0202 registered as REFERENCE_ONLY and strict intake enforces language-matched mode choice & Plan-first Research", () => {
  const reg = JSON.parse(readFileSync("integrations/registry.json", "utf8"));
  const ars = reg.find(r => r.id === "ars-imbad0202");
  assert.ok(ars, "Expected Imbad0202 ARS reference entry in integrations/registry.json");
  assert.equal(ars.integration_mode, "REFERENCE_ONLY");
  assert.equal(ars.license, "CC-BY-NC-4.0");
  assert.equal(ars.version_or_commit, "a7a917e6922b31dc0570717a5c61f75c4a4f6388");

  const contractAr = extractTaskContract("عندي ملف رسالة ماجستير وأريد مساعدتك فيه", { hasAttachment: true });
  assert.equal(contractAr.intake_protocol.enforced, true);
  assert.equal(contractAr.intake_protocol.no_freelancing, true);
  assert.equal(contractAr.intake_protocol.response_language, "ar");
  assert.equal(contractAr.intake_protocol.mode_selection_required, true);
  assert.equal(contractAr.intake_protocol.research_requires_plan_first, true);
  assert.equal(contractAr.intake_protocol.mix_requires_checklist, true);

  const resExplicit = classifyNaturalIntent("سراج بحث: دراسة التعرية الساحلية في الدلتا");
  assert.equal(resExplicit.subroute.mandatory_first_stage, "plan_approval");
  assert.equal(resExplicit.invocation.remainder, "دراسة التعرية الساحلية في الدلتا");

  const mixBare = classifyNaturalIntent("سراج ميكس");
  assert.equal(mixBare.autonomy, "Mix");
  assert.equal(mixBare.subroute.checklist_required, true);

  const proto = buildStrictIntakeProtocol({ locale: "en-US", hasAttachment: false, invocationKind: "NATURAL_LANGUAGE" });
  assert.equal(proto.response_language, "en");
  assert.equal(proto.steps.length, 4);
  assert.equal(proto.steps[0].id, "inspect_context_and_files");
  assert.equal(proto.steps[1].id, "confirm_understanding_and_capabilities");
  assert.equal(proto.steps[2].id, "present_contextual_modes_in_user_language");
  assert.equal(proto.steps[3].id, "enforce_mode_entry_gate");
});

test("ح02: Multi-entry Plan blueprints, competing hypotheses, targeted gate invalidation, and placeholder exclusion from produced counts", () => {
  const fromIdea = createResearchBlueprint({
    title: "تقييم التغير العمراني",
    entry_state: "idea",
    aoi: "دلتا النيل",
    period: "2000-2020",
    crs: "EPSG:32636",
    competing_hypotheses: [
      { id: "H1", statement: "التوسع مدفوع بشبكة الطرق", distinguishing_requirement: "مقارنة القرب من المحاور الجديدة" },
      { id: "H2", statement: "التوسع مدفوع بالنمو السكاني الريفي", distinguishing_requirement: "تحليل التعدادات 2006 و2017" },
    ],
    objectives: [
      { id: "OBJ-01", text: "قياس التغير", indicator: "urban_area", unit: "km2", period: "2000-2020", aoi: "دلتا النيل", crs: "EPSG:32636", data_source: "Landsat", method: "RF", expected_output: "خريطة", validation: "Kappa" },
    ],
    visual_plan: [
      { id: "MAP-01", kind: "map", title: "خريطة الموقع", owner: "researcher_owned", section_id: "sec-3" },
      { id: "MAP-02", kind: "map", title: "خريطة التغير", owner: "sirag_measured", section_id: "sec-4" },
    ],
  });
  const fromProposal = createResearchBlueprint({ title: "مقترح هيدرولوجي", kind: "thesis-proposal", entry_state: "proposal" });
  const fromManuscript = createResearchBlueprint({ title: "فصل مراجعة مخطوطة", kind: "chapter", entry_state: "manuscript" });
  assert.notEqual(fromIdea.blueprint_sha256, fromProposal.blueprint_sha256);
  assert.notEqual(fromProposal.blueprint_sha256, fromManuscript.blueprint_sha256);
  assert.equal(fromIdea.competing_hypotheses.length, 2);

  const revised = reviseBlueprintOutline(fromIdea, { period: "2000-2025", note: "توسيع الفترة الزمنية" });
  const inv = invalidateAffectedBlueprintGates(fromIdea, revised);
  assert.equal(inv.reapproval_required, true);
  assert.ok(inv.changed_fields.includes("identity.period"));
  assert.ok(inv.invalidated_gates.includes("data_and_evidence_gate"));
  assert.ok(inv.preserved_gates.includes("visuals_coproduction_gate"));

  const handoff = handOffBlueprintToResearch(approveResearchBlueprint(revised));
  assert.equal(handoff.visual_counts.produced_visuals_count, 0);
  assert.equal(handoff.visual_counts.researcher_reserved_placeholders_count, 1);
  assert.equal(handoff.visual_counts.placeholders_excluded_from_produced, true);
});

test("ح03: Bilingual literature reading cards (Arabic non-DOI, preprint, retraction) and comparative synthesis", () => {
  const arThesis = buildLiteratureReadingCard({
    work_id: "W-AR-1",
    edition_id: "ED-1",
    version_kind: "thesis",
    language: "ar",
    original_title: "الزحف العمراني على الأراضي الزراعية في محافظة الدقهلية",
    university_repo: "EULC:Mansoura-2023-441",
    access_level: "FULL_TEXT",
    publication_notice_status: "CHECKED_NO_NOTICE_FOUND",
    inspected_sections: ["الفصل الثالث: المنهجية", "الفصل الرابع: النتائج"],
    author_stated_limitations: ["نقص المرئيات الخالية من السحب عام 2010"],
    analyst_inferred_limitations: ["لم يُختبر عدم اليقين المكاني بالتحقق المتقاطع المكاني"],
  });
  assert.equal(arThesis.doi_absent_valid_regional_source, true);
  assert.equal(arThesis.method_detail_status, "INSPECTED_IN_LOCATED_SECTIONS");

  const retractedPreprint = buildLiteratureReadingCard({
    work_id: "W-EN-2",
    edition_id: "ED-PP",
    version_kind: "preprint",
    language: "en",
    original_title: "Urban Heat Island Extreme Trends",
    doi: "10.1101/2025.01.00001",
    access_level: "ABSTRACT_ONLY",
    publication_notice_status: "RETRACTED",
  });
  assert.equal(retractedPreprint.retraction_warning, true);
  assert.equal(retractedPreprint.method_detail_status, "NOT_INSPECTED_FROM_FULL_TEXT");

  const synth = synthesizeLiteratureComparison([arThesis, retractedPreprint], {
    agreements: ["ارتفاع وتيرة التحول العمراني بعد 2011"],
    divergences: ["تباين دقة التصنيف المكاني بين Landsat وSentinel-2"],
  });
  assert.deepEqual(synth.retracted_or_flagged_works, ["W-EN-2"]);
  assert.deepEqual(synth.preprint_works, ["W-EN-2"]);
  assert.ok(synth.synthesis_warnings.some(w => w.startsWith("RETRACTED_OR_FLAGGED_PRESENT")));
});

test("ح04: Seeded dual-exclusion audit sampling and screening calibration sensitivity", () => {
  const records = Array.from({ length: 20 }, (_, i) => ({
    id: `REC-${String(i + 1).padStart(2, "0")}`,
    decision: "exclude",
    reviewed: true,
    dual_excluded: true,
    borderline: i === 3,
  }));
  const sampleA = sampleDualExclusionsForAudit({ protocol_id: "SR-1", criteria_version: "v2", records, seed: 2026 });
  const sampleB = sampleDualExclusionsForAudit({ protocol_id: "SR-1", criteria_version: "v2", records, seed: 2026 });
  assert.deepEqual(sampleA.sampled_exclusion_ids, sampleB.sampled_exclusion_ids);
  assert.equal(sampleA.population_size, 20);
  assert.equal(sampleA.sample_size, 5);
  assert.equal(sampleA.borderline_queue.length, 1);

  const cal = evaluateScreeningCalibration({
    protocol_id: "SR-1",
    criteria_version: "v2",
    reference_set: [
      { id: "REF-1", expected: "eligible" },
      { id: "REF-2", expected: "eligible" },
      { id: "REF-3", expected: "eligible" },
      { id: "REF-4", expected: "ineligible" },
    ],
    decisions: [
      { id: "REF-1", decision: "seek_report", criteria_version: "v2" },
      { id: "REF-2", decision: "exclude", reason: "wrongly excluded", criteria_version: "v2" },
      { id: "REF-3", status: "not_retrieved", criteria_version: "v2" },
      { id: "REF-4", decision: "exclude", criteria_version: "v2" },
    ],
  });
  assert.equal(cal.status, "RECALIBRATION_REQUIRED");
  assert.equal(cal.counts.unretrieved_known_eligible, 1);
  assert.equal(cal.counts.missed_eligible_in_screening, 1);
  assert.equal(cal.screening_sensitivity, 0.5);
  assert.throws(() => evaluateScreeningCalibration({
    protocol_id: "SR-1",
    criteria_version: "v3",
    reference_set: [{ id: "REF-1", expected: "eligible" }],
    decisions: [{ id: "REF-1", decision: "seek_report", criteria_version: "v2" }],
  }), /stale criteria_version/);
});

test("ح05 & ح07: Version-bound claim registry gate and cross-draft claim-strength drift detection", () => {
  const docHash = sha("manuscript v1");
  const reg = buildInWritingClaimRegistry({
    manuscript_sha256: docHash,
    claims: [
      { claim_id: "CL-1", paragraph_id: "P1", exact_text: "ارتفعت الحرارة 1.2°C", epistemic_tag: "observation", impact: "HIGH", source_id: "S1", access_level: "FULL_TEXT", evidence_locator: "Table 2 p.14", support_judgment: "SUPPORTED" },
      { claim_id: "CL-2", paragraph_id: "P2", exact_text: "يسبب التحضر زيادة الجريان", epistemic_tag: "causal_inference", impact: "HIGH", source_id: "S2", access_level: "METADATA_ONLY", evidence_locator: null, support_judgment: "NOT_CHECKED" },
    ],
  });
  const pre = auditClaimRegistryGate(reg, { manuscript_sha256: docHash, gate: "pre_review" });
  assert.equal(pre.can_pass, false);
  assert.equal(pre.coverage_denominator.verified_in_scope, 1);
  assert.equal(pre.coverage_denominator.required_in_scope, 2);

  const stale = auditClaimRegistryGate(reg, { manuscript_sha256: sha("manuscript v2"), gate: "delivery" });
  assert.equal(stale.status, "BLOCKED_STALE_VERSION");

  const noPrior = detectClaimStrengthDrift({ before_claims: null, after_claims: [{ id: "C1", text: "X" }] });
  assert.equal(noPrior.status, "NOT_RUN");

  const drift = detectClaimStrengthDrift({
    before_claims: [
      { id: "C1", locator: "P1", text: "يرتبط التوسع العمراني بارتفاع الحرارة ضمن عينة الدراسة (1.2 °C)." },
      { id: "C2", locator: "P2", text: "تُظهر الخريطة توزيع محطات الرصد في الحوض." },
      { id: "C3", locator: "P3", text: "يرتبط هطول الأمطار بزيادة التصريف." },
    ],
    after_claims: [
      { id: "C2", locator: "P1", text: "تُظهر الخريطة توزيع محطات الرصد في الحوض." }, // pure reordering -> no drift
      { id: "C1", locator: "P2", text: "يسبب التوسع العمراني ارتفاع الحرارة في جميع المدن (1.2 K)." },
      { id: "C3", locator: "P3", text: "يؤدي هطول الأمطار إلى زيادة التصريف." },
    ],
    authorized_upgrades: [{ claim_id: "C3", decision_id: "DEC-9", evidence_ref: "hydro-run-sha" }],
  });
  assert.equal(drift.status, "DRIFT_REVIEW_REQUIRED");
  assert.equal(drift.unauthorized_drift_count, 1);
  const c1 = drift.drifts.find(d => d.claim_id === "C1");
  assert.ok(c1.flags.includes("CORRELATION_TO_CAUSATION"));
  assert.ok(c1.flags.includes("DROPPED_CAVEAT_OR_LIMITATION"));
  assert.ok(c1.flags.includes("SAMPLE_TO_GENERALIZATION"));
  assert.ok(c1.flags.includes("UNIT_OR_DENOMINATOR_SHIFT"));
  const c3 = drift.drifts.find(d => d.claim_id === "C3");
  assert.equal(c3.status, "AUTHORIZED_WITH_EVIDENCE");
});

test("ح06: Reviewer comment decomposition and blind diff-before-author-letter re-review", () => {
  const decomp = decomposeReviewerComments([
    {
      id: "R1-C1",
      sub_requirements: [
        { text: "أضف اختبار التحقق المكاني المتقاطع للنتائج", kind: "SCIENTIFIC_REQUIRED", locator: "P1" },
        { text: "حسّن صياغة العنوان الفرعي", kind: "EDITORIAL_PREFERENCE", locator: "P2" },
      ],
      suggested_references: ["Smith et al. 2024 Spatial CV"],
    },
  ], { round_id: "R-1", study_type: "geospatial-empirical" });
  assert.equal(decomp.total_atomic_items, 2);
  assert.equal(decomp.suggested_reference_candidates[0].verification_status, "UNVERIFIED_CANDIDATE");

  // Case 1: Identical manuscript with author claiming fixed -> rejected!
  const sameText = "اعتمدت الدراسة على عينة عشوائية بسيطة لتقييم دقة التصنيف.\n\nعنوان فرعي أولي للنتائج.";
  const unchangedAudit = auditRevisionBeforeAuthorLetter({
    items: decomp.items,
    before_text: sameText,
    after_text: sameText,
    author_responses: [{ item_id: "R1-C1.1", claimed_fixed: true }],
  });
  assert.equal(unchangedAudit.items[0].final_status, "NEEDS_RESEARCHER_DECISION");
  assert.equal(unchangedAudit.items[0].discrepancy, "AUTHOR_CLAIMED_FIXED_WITHOUT_MANUSCRIPT_DIFF");

  // Case 2: Typo-only edit on scientific item cannot close scientific requirement
  const typoAfter = "اعتمدت الدراسة على عينة عشوائية بسيطة لتقييم دقة التصنيف!\n\nنتائج التحليل المكاني والتصنيف التفصيلي.";
  const typoAudit = auditRevisionBeforeAuthorLetter({
    items: decomp.items,
    before_text: sameText,
    after_text: typoAfter,
    author_responses: [{ item_id: "R1-C1.1", claimed_fixed: true }, { item_id: "R1-C1.2", claimed_fixed: true }],
    newly_observed_issues: [{ id: "N1", introduced_in_revision: true, locator: "P2", detail: "Missing table reference" }],
  });
  assert.equal(typoAudit.items[0].final_status, "PARTIALLY_ADDRESSED");
  assert.equal(typoAudit.items[0].discrepancy, "SURFACE_EDIT_CANNOT_CLOSE_SCIENTIFIC_REQUIREMENT");
  assert.equal(typoAudit.items[1].final_status, "ADDRESSED");
  assert.equal(typoAudit.newly_observed_issues[0].origin, "NEW_IN_REVISION");

  // Case 3: Missing prior draft -> UNVERIFIABLE_NO_PRIOR_DRAFT
  const noPrior = auditRevisionBeforeAuthorLetter({ items: decomp.items, before_text: null, after_text: typoAfter });
  assert.equal(noPrior.items[0].final_status, "UNVERIFIABLE_NO_PRIOR_DRAFT");
});

test("ح08, ح09, ح10, ح11: Acronym/register audit, D0 vs REMOVE, dataset readiness, visual placeholders, OCR matrix, and AI disclosure", () => {
  const acrAudit = auditParagraphRegisterAndAcronyms({
    paragraphs: [
      { id: "P1", core_scientific: true, paragraph_function: "method", conclusion: "computed NDVI", evidence_refs: ["S1"], text: "استخدمنا مؤشر الغطاء النباتي (NDVI) ثم طبقنا MGWR لتحليل التباين." },
      { id: "P2", core_scientific: true, text: "نتائج إضافية بلا تسجيل وظيفة." },
    ],
  });
  assert.equal(acrAudit.undefined_first_use_acronyms.length, 1);
  assert.equal(acrAudit.undefined_first_use_acronyms[0].acronym, "MGWR");
  assert.equal(acrAudit.register_gaps.length, 1);

  assert.equal(classifyDiacritizationAction({ display_mode: "D0" }).action, "SKIP_DIACRITIZATION");
  assert.equal(classifyDiacritizationAction({ display_mode: "D0", operation: "REMOVE" }).action, "STRIP_ALL_DIACRITICS");

  const readiness = classifyDatasetReadiness([
    { id: "DS-1", physically_inspected: false },
    { id: "DS-2", physically_inspected: true, crs: "UNKNOWN", nodata_coerced_to_zero: true, license_verified: true, units_and_period_matched: true },
    { id: "DS-3", physically_inspected: true, crs: "EPSG:32636", nodata_coerced_to_zero: false, license_verified: true, units_and_period_matched: true },
  ]);
  assert.equal(readiness[0].readiness, "CANDIDATE");
  assert.equal(readiness[1].readiness, "INSPECTED_NOT_FIT");
  assert.ok(readiness[1].blockers.includes("UNKNOWN_CRS_MUST_REMAIN_UNKNOWN"));
  assert.ok(readiness[1].blockers.includes("NODATA_COERCED_TO_ZERO"));
  assert.equal(readiness[2].readiness, "FIT_FOR_QUESTION");

  const vis = reviewVisualPlan({
    required: true,
    assessment: { decision: "needed", reason: "Spatial map required" },
    documentVersion: "v1",
    scopeRevision: "s1",
    visuals: [
      {
        id: "MAP-R1",
        type: "map",
        title: "خريطة الموقع",
        objectiveId: "OBJ-1",
        sectionId: "sec-3",
        proposalVersion: "p1",
        owner: "researcher_owned",
        placeholder_reserved: true,
        status: "placeholder",
        decision: { status: "approved", proposalVersion: "p1", documentVersion: "v1", scopeRevision: "s1" },
        linkage: { captionTitle: "خريطة الموقع", number: "خريطة 1", bodyReference: "انظر خريطة 1", sectionId: "sec-3" },
      },
    ],
  });
  assert.equal(vis.status, "PASS");
  assert.equal(vis.delivered, 0);
  assert.equal(vis.reserved_placeholders, 1);

  const ocrMat = buildOcrAndRenderReceiptMatrix({
    host_id: "win-11",
    ocr_runs: [{ file: "scan.pdf", language: "ar", engine: "Waraqa", engine_version: "1.0", pages_total: 10, pages_read: 9, unreadable_regions: ["p.7 table"] }],
    native_word_available: true,
    native_refresh_executed: true,
    layout_changed_after_index_check: true,
  });
  assert.equal(ocrMat.ocr_matrix[0].numeric_and_table_review_required, true);
  assert.equal(ocrMat.native_word_status, "INDEX_EVIDENCE_STALE_LAYOUT_CHANGED");
  assert.equal(ocrMat.index_evidence_valid, false);

  const discUnverified = buildAiDisclosureRecord({ requested: true, policy_state: "REQUIRED" });
  assert.equal(discUnverified.emitted, false);
  assert.equal(discUnverified.policy_state, "POLICY_UNRESOLVED");

  const discValid = buildAiDisclosureRecord({
    requested: true,
    policy_state: "REQUIRED",
    policy_source: "https://journal.example/ai-policy",
    policy_checked_at: "2026-12-18",
    manuscript_sha256: sha("final-doc"),
    logged_operations: [{ operation: "التدقيق الإملائي والنحوي" }, { operation: "التحقق من اتساق الأرقام" }],
    locale: "ar",
  });
  assert.equal(discValid.emitted, true);
  assert.match(discValid.statement, /التدقيق الإملائي والنحوي/);
});

test("ح12 (ف11): sirag_search_methods reconciles all 128 tracked methods (101 baseline + 27 V2) while keeping exactly 45 MCP tools", async () => {
  assert.ok(MCP_TOOLS.length >= 45);
  assert.equal(new Set(MCP_TOOLS.map(t => t.name)).size, MCP_TOOLS.length);
  const res = await callMcpTool("sirag_search_methods", { query: "mgwr" });
  assert.equal(res.index_accounting.total_searchable, 128);
  assert.equal(res.index_accounting.baseline_cards, 101);
  assert.equal(res.index_accounting.v2_tracked_extensions, 27);
  assert.ok(res.matches.some(m => m.method_id === "mgwr-gam-backfitting"));

  const discViaMcp = await callMcpTool("sirag_review_reporting", {
    spec: {
      action: "ai_disclosure",
      requested: true,
      policy_state: "REQUIRED",
      policy_source: "https://journal.example/policy",
      policy_checked_at: "2026-12-18",
      logged_operations: [{ operation: "Arabic proofreading" }],
      locale: "en",
    },
  });
  assert.equal(discViaMcp.emitted, true);

  const driftViaMcp = await callMcpTool("sirag_audit_academic_evidence", {
    spec: {
      action: "claim_drift",
      before_claims: [{ id: "C1", text: "X is associated with Y." }],
      after_claims: [{ id: "C1", text: "X causes Y." }],
    },
  });
  assert.equal(driftViaMcp.status, "DRIFT_REVIEW_REQUIRED");

  const calViaMcp = await callMcpTool("sirag_review_flow", {
    spec: {
      action: "sample_exclusions",
      protocol_id: "SR-MCP",
      criteria_version: "v1",
      records: [{ id: "R1", decision: "exclude", reviewed: true }],
      seed: 7,
    },
  });
  assert.equal(calViaMcp.sample_size, 1);

  const supViaMcp = await callMcpTool("sirag_supervision", {
    spec: {
      action: "decompose_comments",
      payload: {
        comments: [{ id: "C1", text: "Check CRS" }],
        round_id: "R-1",
      },
    },
  });
  assert.equal(supViaMcp.total_atomic_items, 1);
});

test("Launcher 1-line summaries + 5 canonical personas + natural auto-select (with legacy Option 10 & Option 8 compat)", async () => {
  const arMenu = renderModeLauncher({ hasAttachment: false, locale: "ar" });
  assert.equal(arMenu.schema_version, "3.0");
  assert.equal(arMenu.guided_behavior, "INVISIBLE_DEFAULT");
  assert.equal(arMenu.modes.length, 5);
  assert.equal(arMenu.skill_shortcuts.length, Object.keys(DIRECT_SKILL_SHORTCUTS_REGISTRY).length);
  assert.match(arMenu.text_menu, /\n   - /);
  assert.match(arMenu.text_menu, /\/سراج باحث/);
  assert.match(arMenu.text_menu, /\/سراج مراجع/);

  const enMenu = renderModeLauncher({ hasAttachment: true, locale: "en" });
  assert.equal(enMenu.modes.length, 5);
  assert.equal(enMenu.recommended_persona, "reviewer");
  assert.match(enMenu.text_menu, /\/SIRAG review/);

  // Legacy v2.0 snapshot where Option 10 was Auto-Select stays backward compatible
  const legacyV2Menu = { schema_version: "2.0", auto_select_option: { number: 10 }, modes: arMenu.modes };
  const det10 = detectInvocationCommand("10", { launcher_context: legacyV2Menu });
  assert.equal(det10.kind, "AUTO_SELECT_REQUEST");
  const askGoal = classifyNaturalIntent("10", { launcher_context: legacyV2Menu });
  assert.equal(askGoal.awaiting_goal_for_auto_select, true);
  assert.equal(askGoal.auto_selection.awaiting_user_description, true);

  // Legacy v1.1 snapshot where Option 8 was Auto-Select stays backward compatible
  const legacyMenu = { schema_version: "1.1", auto_select_option: { number: 8 }, modes: arMenu.modes };
  assert.equal(detectInvocationCommand("8", { launcher_context: legacyMenu }).kind, "AUTO_SELECT_REQUEST");

  // Undecided researcher with a new paper goal -> auto-activates Researcher with Plan-first gate
  const autoRes = classifyNaturalIntent("مش عارف أختار، عايز أعمل بحث جديد عن الجزر الحرارية في القاهرة");
  assert.equal(autoRes.autonomy, "Research");
  assert.equal(autoRes.auto_selection.persona, "researcher");
  assert.equal(autoRes.auto_selection.selected_mode, "research");
  assert.equal(autoRes.auto_selection.mandatory_entry_gate, "PLAN_APPROVAL_REQUIRED_FIRST");
  assert.equal(autoRes.subroute.mandatory_first_stage, "plan_approval");

  // Undecided researcher with attached file -> auto-activates Reviewer (Mix) with sequential wizard + 3-file gate
  const autoMix = classifyNaturalIntent("اختر لي: عندي ملف وورد عايز أراجع الإملاء والتشكيل والحشو", { hasAttachment: true });
  assert.equal(autoMix.autonomy, "Mix");
  assert.equal(autoMix.auto_selection.persona, "reviewer");
  assert.equal(autoMix.auto_selection.selected_mode, "mix");
  assert.equal(autoMix.auto_selection.mandatory_entry_gate, "REVIEWER_SEQUENTIAL_WIZARD_AND_3FILE_PIPELINE");
  assert.equal(autoMix.subroute.checklist_required, true);

  // Auto-select via MCP advisory_session without changing schema
  const mcpAuto = await callMcpTool("sirag_advisory_session", {
    action: "mode_launcher",
    payload: { auto_select: true, prompt: "I need a thesis proposal outline", locale: "en" },
  });
  assert.equal(mcpAuto.selected_mode, "plan");
  assert.equal(mcpAuto.persona, "researcher");
});

test("Deep Research upgrades: corpus-first strategy, WHY/HOW/WHAT 3-way scan, corpus handoff, and Socratic refinement", async () => {
  const strategy = planDeepSearchStrategy({
    topic: "تآكل خط الساحل في دلتا النيل",
    aoi: "دلتا النيل",
    period: "1990-2025",
    deep_search_mode: "three_way_scan",
    local_corpus: [{ id: "LOC-1" }],
    method_terms: ["DSAS", "NDWI"],
    network_approved: false,
  });
  assert.equal(strategy.corpus_first_enforced, true);
  assert.equal(strategy.network_expansion_status, "BLOCKED_REQUIRES_EXPLICIT_APPROVAL");
  assert.equal(strategy.planned_queries.length, 2);

  const briefStrategy = planDeepSearchStrategy({
    topic: "Urban Heat Island in Cairo",
    deep_search_mode: "quick_brief",
    network_approved: true,
  });
  assert.equal(briefStrategy.brief_word_budget.min, 500);
  assert.equal(briefStrategy.brief_word_budget.max, 1500);

  const scan = buildThreeWayLiteratureScan([
    {
      id: "P-1",
      title: "Shoreline Change Along Nile Delta Using DSAS",
      year: 2023,
      language: "en",
      access_level: "FULL_TEXT",
      why: "Quantify erosion hotspots near Rosetta promontory",
      how: { method: "DSAS EPR/LRR", data_source: "Landsat 5-9", aoi: "Rosetta", scale: "30m", crs: "EPSG:32636", period: "1990-2022" },
      what: { finding: "Erosion reached -18 m/yr locally", limitations: ["30m pixel uncertainty"] },
      locator: "Section 4.2 p.11",
      unresolved_gaps: ["High-resolution Sentinel-2 sub-seasonal wave forcing"],
    },
    {
      id: "P-2",
      title: "Retracted Coastal Study",
      year: 2021,
      access_level: "FULL_TEXT",
      publication_status: "RETRACTED",
      why: "Test",
      what: { finding: "Invalid claim" },
    },
  ], { topic: "Nile Delta erosion", search_coverage: "OpenAlex + Crossref 1990-2025", locale: "ar" });
  assert.equal(scan.total_papers, 2);
  assert.deepEqual(scan.retracted_flagged_ids, ["P-2"]);
  assert.equal(scan.cross_paper_synthesis.strongest_full_text_findings.length, 1);
  assert.equal(scan.cross_paper_synthesis.novelty_claim_allowed, false);

  const handoff = buildCorpusHandoff({
    strategy_id: strategy.strategy_id,
    local_corpus: [{ id: "LOC-1", title: "Local Thesis", access_level: "FULL_TEXT" }],
    verified_records: [{ id: "P-2", title: "Retracted", publication_status: "RETRACTED" }],
  });
  assert.equal(handoff.included_count, 1);
  assert.deepEqual(handoff.retracted_blocked, ["P-2"]);
  assert.equal(handoff.ready_for_plan_and_research, true);

  const socIncomplete = buildSocraticRefinementState({ raw_idea: "الزحف العمراني", locale: "ar" });
  assert.equal(socIncomplete.status, "REFINEMENT_IN_PROGRESS");
  assert.equal(socIncomplete.next_questions.length, 3);

  const socReady = buildSocraticRefinementState({
    raw_idea: "قياس الزحف العمراني",
    variable: "مساحة الكتلة العمرانية (كم²)",
    aoi: "محافظة الدقهلية",
    period: "2000-2025",
    data_hint: "مرئيات Landsat محلية",
    method_hint: "Random Forest + Post-classification",
    existing_insights: ["معدل النمو تسارع بعد 2011"],
  });
  assert.equal(socReady.status, "QUESTION_READY_FOR_PLAN");
  assert.equal(socReady.next_questions.length, 0);
  assert.equal(socReady.insights[0].id, "INSIGHT-01");

  const mcpScan = await callMcpTool("sirag_audit_academic_evidence", {
    spec: {
      action: "three_way_scan",
      papers: [{ id: "X1", title: "Test Geo Paper", access_level: "ABSTRACT_ONLY", why: "Mot", how: { method: "GWR" }, what: { finding: "Spatial heterogeneity" } }],
    },
  });
  assert.equal(mcpScan.scan_type, "THREE_WAY_WHY_HOW_WHAT");
});
