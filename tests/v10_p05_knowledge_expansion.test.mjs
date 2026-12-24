import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import {
  validateGeoLexV10Record,
  linkConceptAcrossLanguagesAndAwib,
  resolveEntitySafe,
  auditKnowledgeBankRightsAndCounts,
  buildRetrievalReceiptAndContextManifest
} from "../core/knowledge/knowledge-governance-v10.mjs";
import { buildP05KnowledgeManifest } from "../scripts/v10_knowledge_manifest.mjs";

const ROOT = resolve(".");

test("P05-R02, P05-R03 & AW-T025: 17-field GeoLex v10 schema, disambiguation pairs, anti-auto-promotion, and sense-collision guard", () => {
  const disambig = JSON.parse(readFileSync(resolve(ROOT, "knowledge/geolex/disambiguation_pairs_v10.json"), "utf8"));
  assert.equal(disambig.pairs.length, 12);

  const byId = new Map();
  for (const p of disambig.pairs) {
    const res = validateGeoLexV10Record(p, { existingById: byId });
    assert.equal(res.status, "VALID_P05_SCHEMA", `Failed for ${p.concept_id}: ${res.errors.join("; ")}`);
    assert.equal(p.review_status, "PROPOSED");
    byId.set(p.concept_id, p);
  }

  // AW-T025: hydraulic head strictly distinguishes depth-to-water and water-level
  const head = byId.get("sirag:geolex:hydraulic-head");
  assert.ok(head.ambiguity.distinguish_from.includes("sirag:geolex:depth-to-water"));
  assert.ok(head.ambiguity.distinguish_from.includes("sirag:geolex:water-level"));

  // Block merging two distinct senses under same concept_id
  const senseCollision = validateGeoLexV10Record(
    { ...head, sense_id: "SENSE-SURFACE-WATER-LEVEL" },
    { existingById: byId }
  );
  assert.equal(senseCollision.status, "INVALID");
  assert.ok(senseCollision.errors.some(e => /Sense collision/i.test(e)));

  // Block automated promotion to EXPERT_REVIEWED without human_reviewer_id
  const fakePromote = validateGeoLexV10Record(
    { ...head, review_status: "EXPERT_REVIEWED" },
    { autoPromoteAttempt: true }
  );
  assert.equal(fakePromote.status, "INVALID");
  assert.ok(fakePromote.errors.some(e => /human_reviewer_id/i.test(e)));
});

test("AW-T026, V5-R08, ML-R04 & AW-R09: multilingual GeoLex concept collapse & AWIB crosswalk enforce zero count inflation", () => {
  const triLingualRows = [
    { concept_id: "sirag:geolex:groundwater-recharge", sense_id: "SENSE-GW-RECHARGE", primary_domain: "hydrology_water_resources", locale: "ar" },
    { concept_id: "sirag:geolex:groundwater-recharge", sense_id: "SENSE-GW-RECHARGE", primary_domain: "hydrology_water_resources", locale: "en" },
    { concept_id: "sirag:geolex:groundwater-recharge", sense_id: "SENSE-GW-RECHARGE", primary_domain: "hydrology_water_resources", locale: "fr" }
  ];
  const awibSeed = readFileSync(resolve(ROOT, "knowledge/awib/pilot-seed.jsonl"), "utf8").split(/\r?\n/).filter(Boolean).map(l => JSON.parse(l));

  const linked = linkConceptAcrossLanguagesAndAwib(triLingualRows, awibSeed);
  assert.equal(linked.unique_geolex_concepts_count, 1);
  assert.equal(linked.duplicate_language_rows_collapsed, 2);
  assert.equal(linked.awib_cards_total_separate_ledger, 21);
  assert.equal(linked.awib_cards_linked_to_geolex_senses, 1);
  assert.equal(linked.combined_inflated_sum_forbidden, true);
  assert.equal(linked.knowledge_is_not_scientific_evidence, true);
  assert.deepEqual(linked.links[0].locales, ["ar", "en", "fr"]);
  assert.deepEqual(linked.links[0].awib_card_ids, ["AWIB-AR-LEX-001"]);
});

test("P05-R04, A01 & V10-T054: all 30 branches, 10 DP, 14 G tracks, 128 methods, 23261 SGD/GeoLex & independent Groundwater preserved", () => {
  const m = buildP05KnowledgeManifest(ROOT, { writeReport: false });
  assert.equal(m.knowledge_is_not_scientific_evidence, true);
  assert.equal(m.zero_double_counting_enforced, true);
  assert.equal(m.preserved_inventories_a01.branch_coverage_cards, 30);
  assert.equal(m.preserved_inventories_a01.domain_packs_dp, 10);
  assert.equal(m.preserved_inventories_a01.geology_tracks_g, 14);
  assert.equal(m.preserved_inventories_a01.methods_total, 128);
  assert.equal(m.preserved_inventories_a01.methods_baseline, 101);
  assert.equal(m.preserved_inventories_a01.methods_extension, 27);
  assert.equal(m.preserved_inventories_a01.equations_total, 45);
  assert.equal(m.preserved_inventories_a01.geolex_concepts_separate_ledger, 23261);
  assert.equal(m.preserved_inventories_a01.geoscience_entities, 4741);
  assert.equal(m.preserved_inventories_a01.middle_east_silent_default_prohibited, true);
  assert.equal(m.preserved_inventories_a01.iot_read_only_policy_present, true);

  // Independent Groundwater sector verification
  assert.equal(m.groundwater_independent_sector_verification.branch_ref, "BR-24");
  assert.equal(m.groundwater_independent_sector_verification.axis_id, "Q15");
  assert.equal(m.groundwater_independent_sector_verification.requires_gis, false);
  assert.equal(m.groundwater_independent_sector_verification.requires_modflow, false);
  assert.equal(m.groundwater_independent_sector_verification.subfields_count, 10);
  assert.equal(m.groundwater_independent_sector_verification.independent_status, "VERIFIED_INDEPENDENT_PRIMARY_SECTOR");
});

test("P05-R05, V10-T053 & E30: ambiguous place vs geologic formation abstains; sensitive heritage/medical coordinates are masked", () => {
  const gazetteer = [
    { id: "GAZ-NUBIA", name: "Nubia", entity_type: "gazetteer_place", time_validity: { start_year: -3000, end_year: 2026 } },
    { id: "GAZ-OLD", name: "Constantinople", entity_type: "historical_place", time_validity: { start_year: 330, end_year: 1930 } }
  ];
  const geoscienceEntities = [
    { unit_id: "sirag:geoentity:nubia-sandstone", name_original: "Nubia Sandstone", entity_type: "lithostratigraphic_unit" }
  ];
  const sensitiveSites = [
    { id: "SITE-HER-01", name: "Valley Tomb 99", entity_type: "heritage_archaeological", lat: 25.74021, lon: 32.60143 },
    { id: "SITE-MED-01", name: "Patient Cluster Alpha", entity_type: "medical_patient", lat: 30.04442, lon: 31.23571 }
  ];

  // V10-T053: Ambiguous place vs geologic formation triggers abstention/disambiguation
  const ambig = resolveEntitySafe("Nubia", { gazetteer, geoscienceEntities });
  assert.equal(ambig.status, "AMBIGUOUS_DISAMBIGUATION_REQUIRED");
  assert.deepEqual(ambig.ambiguous_categories, ["gazetteer_place", "lithostratigraphic_unit"]);

  // Specifying expected_entity_type resolves cleanly
  const formation = resolveEntitySafe("Nubia", { gazetteer, geoscienceEntities, expected_entity_type: "lithostratigraphic_unit" });
  assert.equal(formation.status, "RESOLVED_SINGLE_CATEGORY");
  assert.equal(formation.entity_category, "lithostratigraphic_unit");

  // Historical time_validity filter
  const anachronistic = resolveEntitySafe("Constantinople", { gazetteer, reference_year: 2020 });
  assert.equal(anachronistic.status, "NOT_FOUND_ABSTAIN");

  // E30 / P05-R05: Heritage & medical coordinates masked without legal/ethical clearance
  const heritage = resolveEntitySafe("Valley Tomb 99", { sensitiveSites });
  assert.equal(heritage.status, "RESOLVED_SINGLE_CATEGORY");
  assert.equal(heritage.candidates[0].coordinate_masking_applied, true);
  assert.equal(heritage.candidates[0].lat, undefined);
  assert.equal(heritage.candidates[0].lon, undefined);

  const medical = resolveEntitySafe("Patient Cluster Alpha", { sensitiveSites });
  assert.equal(medical.candidates[0].coordinate_masking_applied, true);
  assert.equal(medical.candidates[0].lat, undefined);
});

test("V10-R20, E27, E29 & V10-T058..T060: rights quarantine, E29 merge block, versioned approved cards vs blocked drafts, 580k/150k targets", () => {
  const audit = auditKnowledgeBankRightsAndCounts({
    sources: [
      { source_id: "sirag-original", license: "MIT" },
      { source_id: "fao-agrovoc", license: "CONFLICT_QUARANTINED", conflict: true },
      { source_id: "ext-nc", license: "CC-BY-NC-4.0" },
      { source_id: "ext-unk", license: "UNKNOWN" },
      { source_id: "esri-dict", license: "REFERENCE_ONLY" }
    ],
    cards: [
      { id: "CARD-APPROVED-01", version: "1.0.0", license_status: "CLEARED", review_status: "APPROVED", human_reviewed: true },
      { id: "CARD-DRAFT-02", version: "0.1.0", license_status: "CLEARED", review_status: "DRAFT", human_reviewed: false, origin: "generated_draft" },
      { id: "CARD-UNLIC-03", version: "1.0.0", license_status: "RESTRICTED", review_status: "APPROVED", human_reviewed: true }
    ],
    mergePairs: [
      { pair_id: "P1", left: { period: "2000-2010", unit: "mm/yr" }, right: { period: "2015-2025", unit: "m/day" } }
    ]
  });

  // E27: NC, UNKNOWN, and FAO AGROVOC quarantined
  assert.equal(audit.source_rights.cleared, 1);
  assert.equal(audit.source_rights.reference_only, 1);
  assert.equal(audit.source_rights.quarantined, 3);

  // E29: conflicting period & unit merge blocked
  assert.equal(audit.merge_conflicts_e29.length, 1);
  assert.equal(audit.merge_conflicts_e29[0].status, "BLOCKED_HARMONIZATION_REQUIRED");

  // V10-T058: reviewed, licensed card surfaces with version
  assert.equal(audit.approved_surfaceable_cards.length, 1);
  assert.equal(audit.approved_surfaceable_cards[0].id, "CARD-APPROVED-01");
  assert.equal(audit.approved_surfaceable_cards[0].version, "1.0.0");

  // V10-T059: generated/draft and unlicensed cards NEVER surface as approved
  assert.equal(audit.blocked_from_approved_surface.length, 2);

  // V10-T060: 580k/150k targets & independent batch counts preserved
  assert.equal(audit.awib_targets_preserved.total_target, 580000);
  assert.equal(audit.awib_targets_preserved.arabic_target, 150000);
  assert.equal(audit.batch_counts.approved, 1);
  assert.equal(audit.batch_counts.blocked, 2);
});

test("V10-R18 & V10-G05/G10: retrieval receipt and context manifest verify progressive on-demand loading", () => {
  const { retrieval_receipt, context_manifest } = buildRetrievalReceiptAndContextManifest(
    "Hydraulic head",
    [{ concept_id: "sirag:geolex:hydraulic-head", source_ids: ["sirag-original"], license: "MIT" }],
    { loaded_modules: ["groundwater", "geolex"], total_installed_modules: 61 }
  );
  assert.equal(retrieval_receipt.hits_with_provenance, true);
  assert.equal(retrieval_receipt.hits_with_rights, true);
  assert.equal(retrieval_receipt.knowledge_is_not_scientific_evidence, true);
  assert.equal(context_manifest.full_install_preserved, true);
  assert.equal(context_manifest.progressive_on_demand_loading, true);
  assert.equal(context_manifest.loaded_modules_count, 2);
});
