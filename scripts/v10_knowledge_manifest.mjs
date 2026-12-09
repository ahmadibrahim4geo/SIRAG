/* P05 Canonical Knowledge Manifest, Groundwater Independence Verification,
 * V5/ML/AWIB/GeoLex Non-Double-Counting Crosswalk, Rights Quarantine Ledger, and REF-004 Audit.
 * Covers P05-R04, V5-R08, ML-R04, AW-R08, AW-R09, V10-R20, A01, A17, A24, V10-T054, V10-T058..T060.
 */
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import {
  validateGeoLexV10Record,
  linkConceptAcrossLanguagesAndAwib,
  auditKnowledgeBankRightsAndCounts
} from "../core/knowledge/knowledge-governance-v10.mjs";

function readJson(root, rel) {
  return JSON.parse(readFileSync(resolve(root, rel), "utf8"));
}

function readJsonl(root, rel) {
  return readFileSync(resolve(root, rel), "utf8").split(/\r?\n/).filter(Boolean).map(l => JSON.parse(l));
}

export function buildP05KnowledgeManifest(root = ".", { writeReport = false } = {}) {
  const branchCards = readJson(root, "knowledge/quality/branch_coverage_cards.json");
  const physBranches = readJson(root, "knowledge/branches/physical_geoscience_branches.json");
  const humBranches = readJson(root, "knowledge/branches/human_geography_branches.json");
  const gwField = readJson(root, "knowledge/groundwater/research_field.json");
  const domainReg = readJson(root, "knowledge/domains/domain-registry.json");
  const geoTracks = readJson(root, "knowledge/geoscience/tracks.json");
  const geoEntitiesCount = readFileSync(resolve(root, "knowledge/geoscience/geoscience_entities.jsonl"), "utf8").split(/\r?\n/).filter(Boolean).length;
  const masterIdx = readJson(root, "knowledge/indexes/master_indexes.json");
  const hydProfiles = readJson(root, "knowledge/hydraulics/country_profiles.json");
  const iotContracts = readJson(root, "knowledge/iot/sensorthings_contracts.json");
  const eqBasic = readJson(root, "knowledge/equations/basic.json");
  const eqDomain = readJson(root, "knowledge/equations/domain-equations.json");
  const methodMatrix = readJson(root, "execution/P03/method_priority_matrix.json");
  const geolexAcronyms = readJson(root, "knowledge/geolex/acronyms.json");
  const geolexRelations = readJson(root, "knowledge/geolex/relations.json");
  const disambig = readJson(root, "knowledge/geolex/disambiguation_pairs_v10.json");
  const awibSeed = readJsonl(root, "knowledge/awib/pilot-seed.jsonl");
  const arSources = readJson(root, "knowledge/arabic-academic/sources/source-registry.json");
  const arPhraseCount = readFileSync(resolve(root, "knowledge/arabic-academic/phrasebank/arabic-phrasebank.jsonl"), "utf8").split(/\r?\n/).filter(Boolean).length;
  const geolexConceptCount = readFileSync(resolve(root, "knowledge/geolex/concepts.jsonl"), "utf8").split(/\r?\n/).filter(Boolean).length;

  // Validate all 12 curated P05 §10.1 disambiguation pairs against P05-R02 17-field contract
  const seenMap = new Map();
  const disambigValidations = disambig.pairs.map(p => {
    const res = validateGeoLexV10Record(p, { existingById: seenMap });
    if (res.status === "VALID_P05_SCHEMA") seenMap.set(p.concept_id, p);
    return res;
  });

  // Crosswalk disambiguation concepts with AWIB pilot seed (ZERO double counting!)
  const crosswalk = linkConceptAcrossLanguagesAndAwib(disambig.pairs, awibSeed);

  // Rights & Quarantine Audit across reference terminology authorities + local sources
  const referenceAuthorities = [
    { source_id: "sirag-original", license: "MIT" },
    { source_id: "macrostrat", license: "CC-BY-4.0" },
    { source_id: "openalex", license: "CC0" },
    { source_id: "wikidata", license: "CC0" },
    { source_id: "worldbank-opendata", license: "CC-BY-4.0" },
    { source_id: "unesco-thesaurus", license: "CC-BY-SA-3.0-IGO_CLEARED_DIRECT_ATTRIBUTION" },
    { source_id: "fao-agrovoc", license: "CONFLICT_QUARANTINED", conflict: true },
    { source_id: "esri-gis-dictionary", license: "REFERENCE_ONLY" },
    { source_id: "iso-tc211-mlgt", license: "REFERENCE_ONLY" },
    { source_id: "ogc-glossary", license: "REFERENCE_ONLY" },
    { source_id: "unterm", license: "REFERENCE_ONLY" },
    { source_id: "usgs-glossaries", license: "REFERENCE_ONLY" },
    { source_id: "iugs-ics", license: "REFERENCE_ONLY" },
    { source_id: "wmo-glossary", license: "REFERENCE_ONLY" },
    { source_id: "gemet", license: "REFERENCE_ONLY" },
    { source_id: "alecso-arabterm-arabic-academy", license: "REFERENCE_ONLY" },
    { source_id: "agi-glossary", license: "REFERENCE_ONLY" },
    { source_id: "iah-groundwater-glossary", license: "REFERENCE_ONLY" }
  ];
  const rightsAudit = auditKnowledgeBankRightsAndCounts({
    sources: referenceAuthorities,
    cards: awibSeed.map(c => ({ ...c, version: "6.0-pilot-draft", human_reviewed: false })),
    awibTargets: { total_target: 580000, arabic_target: 150000 }
  });

  const manifest = {
    schema_version: "1.0",
    phase: "P05",
    recorded_at: "2026-12-09",
    knowledge_is_not_scientific_evidence: true,
    zero_double_counting_enforced: true,
    preserved_inventories_a01: {
      branch_coverage_cards: branchCards.branches.length,
      physical_geoscience_branches: physBranches.branches.length,
      human_geography_branches: humBranches.branches.length,
      domain_packs_dp: domainReg.domain_packs_count,
      geology_tracks_g: geoTracks.tracks_count,
      geoscience_entities: geoEntitiesCount,
      master_index_facets: Object.keys(masterIdx.facets).length,
      equations_total: (Array.isArray(eqBasic) ? eqBasic.length : (eqBasic.equations?.length ?? Object.keys(eqBasic).length)) +
        (Array.isArray(eqDomain) ? eqDomain.length : (eqDomain.equations?.length ?? Object.keys(eqDomain).length)),
      methods_total: methodMatrix.total_methods,
      methods_baseline: methodMatrix.baseline_count,
      methods_extension: methodMatrix.extension_count,
      geolex_concepts_separate_ledger: geolexConceptCount,
      geolex_acronyms: geolexAcronyms.acronym_count,
      geolex_relations: geolexRelations.relation_count ?? geolexRelations.relations?.length ?? 0,
      arabic_phrasebank_rows: arPhraseCount,
      arabic_source_registry_entries: arSources.sources.length,
      awib_pilot_seed_cards_separate_ledger: awibSeed.length,
      middle_east_drainage_jurisdiction_profiles: Object.keys(hydProfiles.profiles || {}).length,
      middle_east_silent_default_prohibited: hydProfiles.silent_default_prohibited === true,
      iot_read_only_policy_present: Boolean(iotContracts.strict_read_only_policy)
    },
    groundwater_independent_sector_verification: {
      field_id: gwField.field_id,
      branch_ref: gwField.branch_ref,
      axis_id: gwField.axis_id,
      requires_gis: gwField.independent_research_contract?.requires_gis,
      requires_modflow: gwField.independent_research_contract?.requires_modflow,
      subfields_count: gwField.subfields?.length ?? 0,
      examiner_lenses_count: gwField.examiner_critique_lenses?.length ?? 0,
      independent_status: gwField.branch_ref === "BR-24" && gwField.axis_id === "Q15" && gwField.independent_research_contract?.requires_gis === false
        ? "VERIFIED_INDEPENDENT_PRIMARY_SECTOR"
        : "FAILED"
    },
    p05_disambiguation_pairs: {
      total_pairs: disambig.pairs.length,
      all_valid_p05_schema: disambigValidations.every(v => v.status === "VALID_P05_SCHEMA"),
      proposed_pending_human_expert: disambig.pairs.filter(p => p.review_status === "PROPOSED").length,
      expert_reviewed: disambig.pairs.filter(p => p.review_status === "EXPERT_REVIEWED").length
    },
    v5_ml_awib_geolex_crosswalk: crosswalk,
    rights_and_quarantine_ledger: rightsAudit,
    external_reference_consultation_ref004: {
      reference_id: "REF-004",
      name: "KalarisLabs/research-agent-skills",
      consultation_mode: "METHODOLOGY_COMPARISON_ONLY_NO_COPY_NO_GLOBAL_INSTALL",
      status: "RECORDED_CONSULT_ONLY",
      note: "PRISMA, bibliographic verification, paper review, and experimental design frameworks already covered natively in SIRAG P03/P05 registries; no external code imported."
    }
  };

  if (writeReport) {
    const outDir = resolve(root, "execution/P05");
    mkdirSync(outDir, { recursive: true });
    writeFileSync(resolve(outDir, "knowledge_manifest_and_crosswalk.json"), JSON.stringify(manifest, null, 2) + "\n", "utf8");
  }
  return manifest;
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const writeReport = process.argv.includes("--write-report");
  const m = buildP05KnowledgeManifest(".", { writeReport });
  console.log(JSON.stringify({
    branch_cards: m.preserved_inventories_a01.branch_coverage_cards,
    domain_packs: m.preserved_inventories_a01.domain_packs_dp,
    geology_tracks: m.preserved_inventories_a01.geology_tracks_g,
    methods_total: m.preserved_inventories_a01.methods_total,
    geolex_concepts: m.preserved_inventories_a01.geolex_concepts_separate_ledger,
    groundwater_status: m.groundwater_independent_sector_verification.independent_status,
    disambig_valid: m.p05_disambiguation_pairs.all_valid_p05_schema,
    quarantined_sources: m.rights_and_quarantine_ledger.source_rights.quarantined,
    wrote_report: writeReport
  }, null, 2));
}
