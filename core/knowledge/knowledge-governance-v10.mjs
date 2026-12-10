/* P05 Knowledge Expansion Governance, GeoLex v10 Schema Validation, Entity Resolution & Masking,
 * Rights Quarantine, Non-Double-Counting Crosswalk, and Retrieval Receipts.
 * Covers P05-R02, P05-R03, P05-R05, V5-R08, ML-R04, AW-R08, AW-R09, V10-R18, V10-R20,
 * AW-T025, AW-T026, V10-T052..T060, E27, E29, E30.
 */
import { createHash } from "node:crypto";

const nonblank = v => typeof v === "string" && v.trim().length > 0;

export const GEOLEX_V10_REQUIRED_FIELDS = Object.freeze([
  "concept_id", "primary_domain", "domain_tags", "definitions_by_locale", "labels",
  "synonyms", "acronyms", "ambiguity", "source_ids", "locators", "source_version",
  "review_status", "translation_status", "license", "examples", "related_ids", "deprecated_aliases"
]);

export const ALLOWED_GEOLEX_V10_STATUSES = new Set([
  "SOURCE_IMPORTED", "PROPOSED", "SOURCE_ATTESTED", "SOURCE_CORROBORATED",
  "EDITOR_REVIEWED", "EXPERT_REVIEWED", "CONFLICTED", "MISSING"
]);

const SENSITIVE_ENTITY_TYPES = new Set([
  "heritage_archaeological", "medical_patient", "residential_private", "endangered_species"
]);

/**
 * Validate a P05-R02 / §10.1 GeoLex concept record and block illegal auto-promotion or sense collision.
 */
export function validateGeoLexV10Record(rec, { existingById = new Map(), autoPromoteAttempt = false } = {}) {
  const errors = [];
  if (!rec || typeof rec !== "object") return { status: "INVALID", errors: ["Record object required"] };

  for (const f of GEOLEX_V10_REQUIRED_FIELDS) {
    if (!Object.hasOwn(rec, f)) errors.push(`Missing mandatory §10.1 field: ${f}`);
  }
  if (!nonblank(rec.concept_id) || !/^sirag:geolex:[a-z0-9][a-z0-9._:-]{1,120}$/.test(rec.concept_id)) {
    errors.push("Invalid canonical concept_id");
  }
  if (!ALLOWED_GEOLEX_V10_STATUSES.has(rec.review_status)) {
    errors.push(`Invalid review_status: ${rec.review_status}`);
  }
  if (!ALLOWED_GEOLEX_V10_STATUSES.has(rec.translation_status)) {
    errors.push(`Invalid translation_status: ${rec.translation_status}`);
  }
  if (!Array.isArray(rec.source_ids) || !rec.source_ids.length || !Array.isArray(rec.locators) || rec.locators.length !== rec.source_ids.length) {
    errors.push("source_ids and matching locators required");
  }
  if (!nonblank(rec.license)) errors.push("Explicit license required");
  if (!rec.definitions_by_locale || typeof rec.definitions_by_locale !== "object" || Object.keys(rec.definitions_by_locale).length === 0) {
    errors.push("At least one original definition in definitions_by_locale required");
  }

  // Block automated promotion of SOURCE_IMPORTED / PROPOSED to EXPERT_REVIEWED (P05-R02 / V10-T059)
  if (autoPromoteAttempt === true && rec.review_status === "EXPERT_REVIEWED" && rec.human_reviewer_id == null) {
    errors.push("Automated promotion to EXPERT_REVIEWED without qualified human_reviewer_id is forbidden");
  }
  if (rec.review_status === "EXPERT_REVIEWED" && !nonblank(rec.human_reviewer_id)) {
    errors.push("EXPERT_REVIEWED requires explicit human_reviewer_id");
  }

  // Prevent merging two distinct senses into one concept_id (AW-T025 / P05-R02)
  if (existingById.has(rec.concept_id)) {
    const prior = existingById.get(rec.concept_id);
    if (prior.sense_id && rec.sense_id && prior.sense_id !== rec.sense_id) {
      errors.push(`Sense collision: cannot merge distinct senses '${prior.sense_id}' and '${rec.sense_id}' under ${rec.concept_id}`);
    }
  }

  return {
    status: errors.length ? "INVALID" : "VALID_P05_SCHEMA",
    concept_id: rec.concept_id ?? null,
    errors
  };
}

/**
 * Link GeoLex concepts across multiple languages and AWIB cards with ZERO count inflation
 * (AW-T026, V5-R08, ML-R04, AW-R09).
 */
export function linkConceptAcrossLanguagesAndAwib(geolexConcepts = [], awibCards = []) {
  const uniqueConcepts = new Map();
  let duplicateLanguageMentions = 0;

  for (const c of geolexConcepts) {
    if (!c || !nonblank(c.concept_id)) continue;
    const key = c.concept_id.trim();
    if (!uniqueConcepts.has(key)) {
      uniqueConcepts.set(key, {
        concept_id: key,
        sense_id: c.sense_id || null,
        primary_domain: c.primary_domain || "UNKNOWN",
        locales: new Set(),
        awib_card_ids: new Set()
      });
    } else {
      duplicateLanguageMentions += 1;
    }
    const entry = uniqueConcepts.get(key);
    if (c.locale) entry.locales.add(c.locale);
    if (c.labels && typeof c.labels === "object") {
      for (const loc of Object.keys(c.labels)) entry.locales.add(loc);
    }
    if (c.terms && typeof c.terms === "object") {
      for (const loc of Object.keys(c.terms)) entry.locales.add(loc);
    }
  }

  const bySense = new Map();
  for (const entry of uniqueConcepts.values()) {
    if (entry.sense_id) bySense.set(entry.sense_id, entry);
  }

  let linkedAwibCards = 0;
  for (const card of awibCards) {
    if (!card || !nonblank(card.id)) continue;
    if (card.sense_id && bySense.has(card.sense_id)) {
      bySense.get(card.sense_id).awib_card_ids.add(card.id);
      linkedAwibCards += 1;
    }
  }

  return {
    schema_version: "1.0",
    unique_geolex_concepts_count: uniqueConcepts.size,
    duplicate_language_rows_collapsed: duplicateLanguageMentions,
    awib_cards_total_separate_ledger: awibCards.length,
    awib_cards_linked_to_geolex_senses: linkedAwibCards,
    combined_inflated_sum_forbidden: true,
    knowledge_is_not_scientific_evidence: true,
    links: [...uniqueConcepts.values()].map(v => ({
      concept_id: v.concept_id,
      sense_id: v.sense_id,
      primary_domain: v.primary_domain,
      locales: [...v.locales].sort(),
      awib_card_ids: [...v.awib_card_ids].sort()
    }))
  };
}

/**
 * Entity resolution separating gazetteer places, geologic formations, chronostratigraphy,
 * historical periods, and sensitive sites with mandatory coordinate masking (P05-R05, V10-T053, E30).
 */
export function resolveEntitySafe(query, {
  gazetteer = [],
  geoscienceEntities = [],
  sensitiveSites = [],
  expected_entity_type = null,
  reference_year = null,
  legal_ethical_clearance = false
} = {}) {
  if (!nonblank(query)) throw Error("Non-empty entity query required");
  const q = query.trim().toLowerCase();
  const candidates = [];

  for (const g of gazetteer) {
    const names = [g.name, ...(g.aliases || [])].filter(Boolean).map(x => String(x).toLowerCase());
    if (names.some(n => n === q || n.includes(q))) {
      // Historical time_validity check
      if (reference_year != null && g.time_validity) {
        const { start_year = -Infinity, end_year = Infinity } = g.time_validity;
        if (reference_year < start_year || reference_year > end_year) continue;
      }
      candidates.push({ ...g, entity_category: g.entity_type || "gazetteer_place" });
    }
  }
  for (const ge of geoscienceEntities) {
    const names = [ge.name_original, ge.names_by_language?.en, ge.names_by_language?.ar].filter(Boolean).map(x => String(x).toLowerCase());
    if (names.some(n => n === q || n.includes(q))) {
      candidates.push({ ...ge, entity_category: ge.entity_type || "lithostratigraphic_unit" });
    }
  }
  for (const s of sensitiveSites) {
    const names = [s.name, ...(s.aliases || [])].filter(Boolean).map(x => String(x).toLowerCase());
    if (names.some(n => n === q || n.includes(q))) {
      candidates.push({ ...s, entity_category: s.entity_type || "heritage_archaeological" });
    }
  }

  const filtered = expected_entity_type
    ? candidates.filter(c => c.entity_category === expected_entity_type)
    : candidates;

  if (filtered.length === 0) {
    return { status: "NOT_FOUND_ABSTAIN", query, candidates: [] };
  }

  const categories = new Set(filtered.map(c => c.entity_category));
  if (categories.size > 1 && !expected_entity_type) {
    return {
      status: "AMBIGUOUS_DISAMBIGUATION_REQUIRED",
      query,
      ambiguous_categories: [...categories].sort(),
      candidates: filtered.map(c => ({
        id: c.id || c.unit_id,
        name: c.name || c.name_original,
        entity_category: c.entity_category
      })),
      action_required: "Specify expected_entity_type (e.g., gazetteer_place vs lithostratigraphic_unit) before spatial binding."
    };
  }

  const sanitized = filtered.map(c => {
    const isSensitive = SENSITIVE_ENTITY_TYPES.has(c.entity_category) || c.sensitive === true;
    if (isSensitive && legal_ethical_clearance !== true) {
      const out = { ...c };
      delete out.lat;
      delete out.lon;
      delete out.exact_coordinates;
      out.coordinate_masking_applied = true;
      out.coordinates_redacted_reason = "Sensitive heritage/medical/residential coordinates masked without legal & ethical clearance (P05-R05 / E30)";
      if (typeof c.lat === "number" && typeof c.lon === "number") {
        out.masked_grid_cell = `${Math.round(c.lat * 10) / 10},${Math.round(c.lon * 10) / 10} (~10km coarse grid)`;
      }
      return out;
    }
    return { ...c, coordinate_masking_applied: false };
  });

  return {
    status: "RESOLVED_SINGLE_CATEGORY",
    query,
    entity_category: [...categories][0],
    candidates: sanitized
  };
}

/**
 * Audit knowledge rights, quarantine NC/unknown/conflicted sources (incl. FAO AGROVOC),
 * detect E29 period/unit merge conflicts, block unreviewed/unlicensed cards from APPROVED surfacing,
 * and report strict non-overlapping batch counts (V10-R20, E27, E29, V10-T058..T060).
 */
export function auditKnowledgeBankRightsAndCounts({
  sources = [],
  cards = [],
  mergePairs = [],
  awibTargets = { total_target: 580000, arabic_target: 150000 }
} = {}) {
  const clearedSources = [];
  const referenceOnlySources = [];
  const quarantinedSources = [];

  for (const s of sources) {
    const id = s?.source_id || "UNKNOWN";
    const lic = String(s?.license || s?.license_status || "UNKNOWN").toLowerCase();
    const conflict = s?.conflict === true || (/agrovoc/i.test(id) && lic.includes("conflict"));
    const isNonCommercial = lic.includes("noncommercial") || /(?:^|[-_\s])nc(?:$|[-_\s0-9])/i.test(lic);
    if (conflict || isNonCommercial || lic === "unknown" || lic.includes("restricted") || lic.includes("quarantine")) {
      quarantinedSources.push({ source_id: id, license: lic, action: "QUARANTINED_BLOCKED_FROM_BUNDLE" });
    } else if (lic.includes("reference_only") || lic.includes("copyright")) {
      referenceOnlySources.push({ source_id: id, license: lic, action: "REFERENCE_ONLY_NO_DISTRIBUTION" });
    } else if (["mit", "cc0", "cc-by-4.0", "redistributable", "cleared", "public_domain", "apache-2.0"].some(ok => lic.includes(ok))) {
      clearedSources.push({ source_id: id, license: lic, action: "CLEARED_WITH_ATTRIBUTION" });
    } else {
      quarantinedSources.push({ source_id: id, license: lic, action: "QUARANTINED_UNVERIFIED_LICENSE" });
    }
  }

  // E29: Block silent merge of conflicting time period or unit
  const mergeConflicts = [];
  for (const pair of mergePairs) {
    if (!pair?.left || !pair?.right) continue;
    const periodMismatch = pair.left.period && pair.right.period && pair.left.period !== pair.right.period;
    const unitMismatch = pair.left.unit && pair.right.unit && pair.left.unit !== pair.right.unit;
    if (periodMismatch || unitMismatch) {
      mergeConflicts.push({
        pair_id: pair.pair_id || "MERGE-CONFLICT",
        status: "BLOCKED_HARMONIZATION_REQUIRED",
        period_mismatch: Boolean(periodMismatch),
        unit_mismatch: Boolean(unitMismatch),
        left: { period: pair.left.period, unit: pair.left.unit },
        right: { period: pair.right.period, unit: pair.right.unit }
      });
    }
  }

  // V10-T058 & V10-T059: Separate approved+licensed+versioned cards from draft/generated/unlicensed
  const approvedSurfaceable = [];
  const blockedFromApprovedSurface = [];
  const counts = {
    planned: awibTargets.total_target,
    generated: 0,
    validated: 0,
    unique: 0,
    approved: 0,
    human_reviewed: 0,
    rejected: 0,
    executed: cards.length,
    blocked: 0
  };
  const seenIds = new Set();

  for (const c of cards) {
    if (!c || !nonblank(c.id)) {
      counts.rejected += 1;
      continue;
    }
    if (!seenIds.has(c.id)) {
      seenIds.add(c.id);
      counts.unique += 1;
    }
    if (c.origin && /generated|synthetic|draft/i.test(c.origin)) counts.generated += 1;
    if (c.schema_validated !== false) counts.validated += 1;

    const licensed = ["CLEARED", "MIT", "CC0", "CC-BY-4.0", "REDISTRIBUTABLE"].includes(String(c.license_status || "").toUpperCase());
    const humanApproved = c.review_status === "APPROVED" && c.human_reviewed === true && nonblank(c.version);
    const sourceAttestedApproved = c.review_status === "APPROVED_SOURCE_ATTESTED" && c.human_reviewed === false && nonblank(c.version) && Array.isArray(c.source_ids) && c.source_ids.length > 0;
    if (humanApproved && licensed && c.private_content !== true) {
      counts.approved += 1;
      counts.human_reviewed += 1;
      approvedSurfaceable.push({ id: c.id, version: c.version, license_status: c.license_status, review_status: "APPROVED" });
    } else if (sourceAttestedApproved && licensed && c.private_content !== true) {
      counts.source_attested = (counts.source_attested || 0) + 1;
      approvedSurfaceable.push({ id: c.id, version: c.version, license_status: c.license_status, review_status: "APPROVED_SOURCE_ATTESTED", human_reviewed: false });
    } else {
      counts.blocked += 1;
      blockedFromApprovedSurface.push({
        id: c.id,
        reason: !licensed ? "UNLICENSED_OR_RESTRICTED" : !humanApproved ? "NOT_HUMAN_APPROVED_OR_MISSING_VERSION" : "PRIVATE_CONTENT"
      });
    }
  }

  return {
    schema_version: "1.0",
    knowledge_is_not_scientific_evidence: true,
    awib_targets_preserved: {
      total_target: awibTargets.total_target,
      arabic_target: awibTargets.arabic_target,
      zero_double_counting: true
    },
    source_rights: {
      total: sources.length,
      cleared: clearedSources.length,
      reference_only: referenceOnlySources.length,
      quarantined: quarantinedSources.length,
      quarantined_items: quarantinedSources
    },
    merge_conflicts_e29: mergeConflicts,
    batch_counts: counts,
    approved_surfaceable_cards: approvedSurfaceable,
    blocked_from_approved_surface: blockedFromApprovedSurface
  };
}

/**
 * Emit canonical V10-R18 / V10-G05 / V10-G10 retrieval receipt and context manifest.
 */
export function buildRetrievalReceiptAndContextManifest(query, hits = [], {
  engine = "sqlite_fts5_local",
  loaded_modules = [],
  total_installed_modules = 61,
  fallback_used = false
} = {}) {
  const digest = createHash("sha256").update(JSON.stringify({ query, ids: hits.map(h => h.concept_id || h.id) })).digest("hex");
  return {
    retrieval_receipt: {
      schema_version: "1.0",
      query,
      engine,
      fallback_used,
      hit_count: hits.length,
      hits_with_provenance: hits.every(h => Boolean(h.source_ids || h.sources || h.source_locator)),
      hits_with_rights: hits.every(h => Boolean(h.license || h.license_status)),
      knowledge_is_not_scientific_evidence: true,
      receipt_sha256: digest
    },
    context_manifest: {
      schema_version: "1.0",
      full_install_preserved: true,
      progressive_on_demand_loading: loaded_modules.length <= total_installed_modules,
      total_installed_modules,
      loaded_modules_count: loaded_modules.length,
      loaded_modules
    }
  };
}
