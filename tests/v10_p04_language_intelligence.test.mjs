import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import {
  planLanguageRoles,
  applyVerifiedExactSpanEdit,
  retrieveLanguageBank,
  auditLanguageCorpusRights
} from "../core/language/language-orchestrator-v10.mjs";
import {
  createTermStore,
  lockProjectTerm,
  checkTranslationTermsAndParity
} from "../core/language/terminology-memory-v10.mjs";
import {
  buildAndAuditAwibPilot,
  buildLocaleProfiles,
  buildTranslationDirectionRegistry
} from "../scripts/v10_awib_pilot_index.mjs";

const ROOT = resolve(".");

test("V10-T043: exact-span verb accusative correction preserves rest of paragraph and protected spans", () => {
  const before = "لن يذهبون إلى الموقع 42 وفق 10.1000/test-123 في الصباح.";
  const idx = before.indexOf("يذهبون");
  const numIdx = before.indexOf("42");
  const doiIdx = before.indexOf("10.1000/test-123");
  const res = applyVerifiedExactSpanEdit(
    before,
    { start: idx, end: idx + "يذهبون".length, expected_original: "يذهبون", replacement: "يذهبوا" },
    [
      { start: numIdx, end: numIdx + 2, kind: "NUMBER" },
      { start: doiIdx, end: doiIdx + "10.1000/test-123".length, kind: "CITATION" }
    ]
  );
  assert.equal(res.status, "EXACT_SPAN_EDIT_VERIFIED");
  assert.equal(res.text, "لن يذهبوا إلى الموقع 42 وفق 10.1000/test-123 في الصباح.");
  assert.equal(res.protected_spans_checked, 2);
});

test("V10-T044: spelling-only scope blocks methodology/results/style/diacritization expansion", () => {
  const plan = planLanguageRoles({ scope: "spelling", output_language: "ar" });
  assert.deepEqual(plan.roles, ["orthography"]);
  assert.equal(plan.hidden_english_pivot_allowed, false);
  assert.throws(
    () => planLanguageRoles({ scope: "spelling", output_language: "ar", requested_actions: ["methodology_rewrite"] }),
    /forbids requested expansion/i
  );
  assert.throws(
    () => planLanguageRoles({ scope: "spelling", output_language: "ar", requested_actions: ["results_rewrite"] }),
    /forbids requested expansion/i
  );
});

test("V10-T045 & ML-R02/ML-R05: 15 priority locales and 210 ordered translation directions stay explicit and isolated", () => {
  const profiles = buildLocaleProfiles();
  assert.equal(profiles.priority_locale_count, 15);
  assert.equal(profiles.universal_bcp47_fallback.enabled, true);
  assert.equal(profiles.locales.find(l => l.locale === "fa").arabic_rules_allowed, false);
  assert.equal(profiles.locales.find(l => l.locale === "ur").arabic_rules_allowed, false);

  const registry = buildTranslationDirectionRegistry();
  assert.equal(registry.total_directions, 210);
  assert.equal(registry.human_reviewed_directions, 0);
  assert.equal(registry.independently_accepted_directions, 0);
  assert.ok(registry.directions.every(d => d.hidden_pivot_allowed === false));
  assert.ok(registry.directions.some(d => d.execution_status === "NOT_RUN"));

  // Non-Arabic RTL languages forbid Arabic diacritization/grammar rules
  assert.throws(
    () => planLanguageRoles({ scope: "diacritization", output_language: "fa" }),
    /forbidden for non-Arabic RTL/i
  );
  assert.throws(
    () => planLanguageRoles({ scope: "grammar", output_language: "ur", apply_arabic_rules: true }),
    /forbidden for non-Arabic RTL/i
  );
});

test("V10-T046 & V10-T047: selective retrieval cites documented rule, rejects classical/sacred forced modern edit and unreviewed mandatory rules", () => {
  const rules = [
    {
      rule_id: "AR-SYN-01",
      locale: "ar",
      category: "syntax",
      register: "MODERN_ACADEMIC",
      review_status: "APPROVED",
      explanation: "حذف النون من الأفعال الخمسة بعد أداة النصب (لن).",
      source_locator: "AR01:syntax-nasb"
    },
    {
      rule_id: "AR-CLS-99",
      locale: "ar",
      category: "syntax",
      register: "CLASSICAL_LANGUAGE",
      review_status: "APPROVED",
      force_modern_correction: true,
      explanation: "أسلوب تراثي خاص لا يُلزم النثر الأكاديمي الحديث."
    },
    {
      rule_id: "AR-DRF-02",
      locale: "ar",
      category: "syntax",
      register: "MODERN_ACADEMIC",
      review_status: "DRAFT",
      explanation: "مسودة غير معتمدة بشريًا."
    }
  ];

  const out = retrieveLanguageBank(
    { locale: "ar", register: "MODERN_ACADEMIC", category: "syntax" },
    { rules, approvedOnly: true, maxResults: 5 }
  );
  assert.equal(out.full_bank_loaded, false);
  assert.equal(out.arabic_direct_no_english_pivot, true);
  assert.equal(out.style_is_not_scientific_evidence, true);
  assert.equal(out.rules.length, 1);
  assert.equal(out.rules[0].rule_id, "AR-SYN-01");
  assert.equal(out.rules[0].mandatory_correction, true);
  assert.ok(out.rejected.some(r => r.id === "AR-CLS-99" && r.reason.includes("REGISTER_MISMATCH")));
  assert.ok(out.rejected.some(r => r.id === "AR-DRF-02" && r.reason.includes("UNREVIEWED")));
});

test("V10-T048 & AW-T013: protected Quranic/numeric spans and placeholder outputs are strictly blocked", () => {
  const text = "قال تعالى: «وَجَعَلْنَا مِنَ الْمَاءِ كُلَّ شَيْءٍ حَيٍّ» وبلغت النسبة 12.5%.";
  const qStart = text.indexOf("«");
  const qEnd = text.indexOf("»") + 1;
  const blockedQuote = applyVerifiedExactSpanEdit(
    text,
    { start: qStart + 1, end: qStart + 5, replacement: "تبديل" },
    [{ start: qStart, end: qEnd, kind: "SACRED_TEXT" }]
  );
  assert.equal(blockedQuote.status, "BLOCKED");
  assert.equal(blockedQuote.reason, "EDIT_OVERLAPS_PROTECTED_SPAN");

  const blockedPlaceholder = applyVerifiedExactSpanEdit(
    text,
    { start: 0, end: 3, replacement: "[PLACEHOLDER_VERB]" },
    [{ start: qStart, end: qEnd, kind: "SACRED_TEXT" }]
  );
  assert.equal(blockedPlaceholder.status, "BLOCKED");
  assert.equal(blockedPlaceholder.reason, "PLACEHOLDER_FORBIDDEN_IN_OUTPUT");
});

test("V10-T049, V10-T050, V10-T051 & E08: project-isolated term lock, conflict rejection, parity & negation fidelity", () => {
  let store = createTermStore({ project_id: "PROJ-GW-01", consent: true });
  // Silent write without researcher_approved=true rejected
  assert.throws(
    () => lockProjectTerm(store, "PROJ-GW-01", {
      term_id: "T-01",
      source_lang: "en",
      target_lang: "ar",
      source_term: "groundwater recharge",
      approved_target: "التغذية الجوفية",
      decision_id: "DEC-001",
      source_locator: "glossary:gw-01",
      researcher_approved: false
    }),
    /researcher_approved=true required/i
  );

  store = lockProjectTerm(store, "PROJ-GW-01", {
    term_id: "T-01",
    source_lang: "en",
    target_lang: "ar",
    source_term: "groundwater recharge",
    approved_target: "التغذية الجوفية",
    forbidden_targets: ["إعادة شحن المياه"],
    decision_id: "DEC-001",
    source_locator: "glossary:gw-01",
    researcher_approved: true
  });
  assert.equal(store.version, 1);

  // V10-T050: foreign project override & conflicting silent overwrite both blocked
  assert.throws(
    () => lockProjectTerm(store, "PROJ-GW-01", {
      term_id: "T-01",
      source_lang: "en",
      target_lang: "ar",
      source_term: "groundwater recharge",
      approved_target: "تغذية مائية عامة",
      decision_id: "DEC-002",
      source_locator: "glossary:other",
      origin_project_id: "PROJ-OTHER-99",
      expected_prior_version: 1,
      researcher_approved: true
    }),
    /Foreign-project term cannot override/i
  );
  assert.throws(
    () => lockProjectTerm(store, "PROJ-GW-01", {
      term_id: "T-01",
      source_lang: "en",
      target_lang: "ar",
      source_term: "groundwater recharge",
      approved_target: "تغذية مائية عامة",
      decision_id: "DEC-002",
      source_locator: "glossary:gw-02",
      researcher_approved: true
    }),
    /expected_prior_version/i
  );

  // V10-T049: valid translation honors locked term, negation, numbers, DOI, and hedged claim strength
  const passAudit = checkTranslationTermsAndParity(store, "PROJ-GW-01", {
    direction: "en-ar",
    source_text: "Groundwater recharge did not increase by 12.5% (10.1000/gw-2026).",
    target_text: "لم تزد التغذية الجوفية بنسبة 12.5% (10.1000/gw-2026).",
    claim_strength_source: "hedged",
    claim_strength_target: "hedged"
  });
  assert.equal(passAudit.status, "TRANSLATION_AUDIT_PASS_AUTOMATED");
  assert.equal(passAudit.matched_locked_terms.length, 1);
  assert.equal(passAudit.human_review, "NOT_RUN");

  // V10-T051: catches missing locked term, flipped negation, inflated claim strength, and hidden English pivot
  const failAudit = checkTranslationTermsAndParity(store, "PROJ-GW-01", {
    direction: "en-ar",
    source_text: "Groundwater recharge did not increase by 12.5% (10.1000/gw-2026).",
    target_text: "زادت إعادة شحن المياه بنسبة 12.5% (10.1000/gw-2026).",
    claim_strength_source: "hedged",
    claim_strength_target: "absolute"
  });
  assert.equal(failAudit.status, "TRANSLATION_AUDIT_FAILED");
  const codes = new Set(failAudit.issues.map(i => i.code));
  assert.ok(codes.has("LOCKED_TERM_MISSING_OR_REPLACED"));
  assert.ok(codes.has("NEGATION_POLARITY_MISMATCH"));
  assert.ok(codes.has("CLAIM_STRENGTH_INFLATED"));

  assert.throws(
    () => checkTranslationTermsAndParity(store, "PROJ-GW-01", {
      direction: "fr-ar",
      source_text: "La recharge n'a pas augmenté de 12.5%.",
      target_text: "لم تزد التغذية بنسبة 12.5%.",
      used_hidden_pivot: true
    }),
    /Hidden English pivot is forbidden/i
  );
});

test("E27 & P04-R01: noncommercial/unknown/copyrighted language corpora blocked from bundle text import", () => {
  const realRegistry = JSON.parse(readFileSync(resolve(ROOT, "knowledge/arabic-academic/sources/source-registry.json"), "utf8"));
  const realAudit = auditLanguageCorpusRights(realRegistry);
  assert.equal(realAudit.total_sources, 196);
  assert.equal(realAudit.cleared_for_bundle_count, 0);
  assert.equal(realAudit.metadata_reference_only_count, 196);

  const mixedAudit = auditLanguageCorpusRights([
    { source_id: "EXT-NC", license_state: "CC-BY-NC-4.0" },
    { source_id: "EXT-UNK", license_state: "UNKNOWN" },
    { source_id: "EXT-MIT", license_state: "MIT" }
  ]);
  assert.equal(mixedAudit.blocked_from_import_count, 2);
  assert.equal(mixedAudit.cleared_for_bundle_count, 1);
});

test("AW-T012/T020/T022/T023/T024: AWIB v6 pilot seed validates 21 cards, 15 locales, 6 types, 90 cells, 0 fake APPROVED, fallback receipt", () => {
  const report = buildAndAuditAwibPilot(ROOT, { writeSeed: false });
  assert.equal(report.validation.status, "STRUCTURAL_VALIDATION_ONLY");
  assert.equal(report.totals.validated_seed_cards, 21);
  assert.equal(report.totals.languages_covered_in_seed, 15);
  assert.equal(report.totals.card_types_covered_in_seed, 6);
  assert.equal(report.totals.approved_cards, 0);
  assert.equal(report.totals.human_reviewed_cards, 0);
  assert.equal(report.cells.length, 90);
  assert.ok(report.cells.every(c => Number.isInteger(c.remaining) && c.actual_approved === 0));

  // Fallback receipt when no approved AWIB cards match (AW-T012)
  const seedLines = readFileSync(resolve(ROOT, "knowledge/awib/pilot-seed.jsonl"), "utf8").split(/\r?\n/).filter(Boolean).map(l => JSON.parse(l));
  const fallback = retrieveLanguageBank(
    { locale: "ar", domain_id: "GROUNDWATER", function_id: "limitation.scope" },
    { awibCards: seedLines, approvedOnly: true, maxResults: 5 }
  );
  assert.equal(fallback.status, "FALLBACK_ORIGINAL_FORMULATION_REQUIRED");
  assert.equal(fallback.cards.length, 0);
  assert.ok(fallback.rejected.some(r => r.reason === "DRAFT_CARD_NOT_APPROVED"));

  // Selective draft retrieval deduplicates by family_id and preserves independent GROUNDWATER domain
  const draftRetrieval = retrieveLanguageBank(
    { locale: "ar", domain_id: "GROUNDWATER" },
    { awibCards: seedLines, approvedOnly: false, maxResults: 5 }
  );
  assert.equal(draftRetrieval.status, "SELECTIVE_CANDIDATES_RETRIEVED");
  assert.ok(draftRetrieval.cards.length >= 1 && draftRetrieval.cards.length <= 5);
  assert.equal(new Set(draftRetrieval.cards.map(c => c.family_id)).size, draftRetrieval.cards.length);
});
