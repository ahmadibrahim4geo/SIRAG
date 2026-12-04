/**
 * Unified Academic & Geospatial Knowledge Lookup Engine (SIRAG V4.1 Phase 10 / §1.3).
 * Satisfies full AcademicKnowledgeQuery contract across language rules, disputed variants,
 * claim-strength rules, section models, concepts, and geospatial map/chart/method guidance.
 */

import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { lookupAcademicKnowledge } from "../../scripts/academic_rigor.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");

function readJson(rel) {
  return JSON.parse(readFileSync(path.join(ROOT, rel), "utf8"));
}
function readJsonl(rel) {
  return readFileSync(path.join(ROOT, rel), "utf8")
    .split(/\r?\n/u)
    .filter(l => l.trim())
    .map(l => JSON.parse(l));
}

let CACHE = null;
function getBanks() {
  if (!CACHE) {
    CACHE = {
      disputed: readJson("knowledge/arabic-academic/grammar/disputed-variants.json").variants,
      claimRules: readJsonl("knowledge/arabic-academic/rhetoric/claim-strength-rules.jsonl"),
      models: readJson("knowledge/arabic-academic/model-bank/sections-and-paragraphs.json").models,
      concepts: readJsonl("knowledge/arabic-academic/terminology/concepts.jsonl"),
      mapTypes: readJson("knowledge/geospatial-research/map-type-bank.json").visual_types,
      palettes: readJson("knowledge/geospatial-research/palette-bank.json").palettes,
      clsGuide: readJson("knowledge/geospatial-research/classification-projection-guide.json"),
      methodGuidance: readJson("knowledge/geospatial-research/method-cards-guidance.json").selection_rules
    };
  }
  return CACHE;
}

/**
 * Select recommended map/chart spec, colorblind-safe palette, classification, CRS & method caution.
 */
export function lookupGeospatialVisualAndMethodGuidance({ visual_data_type, task, method_id, preferred_palette }) {
  const banks = getBanks();
  const dataKey = String(visual_data_type || "").toLowerCase();
  const taskKey = String(task || "").toLowerCase();

  const matchingVisuals = banks.mapTypes.filter(m => {
    const hay = `${m.type_id} ${m.required_data_type} ${m.when_to_use} ${m.name_en}`.toLowerCase();
    return (dataKey && hay.includes(dataKey)) || (taskKey && hay.includes(taskKey));
  });

  const safePalettes = banks.palettes.filter(p => p.colorblind_safe === true && p.kind !== "anti_pattern");
  const chosenPalette = (preferred_palette && safePalettes.find(p => p.name.toLowerCase() === String(preferred_palette).toLowerCase())) ||
    (taskKey.includes("diverg") || taskKey.includes("anomaly") || taskKey.includes("hotspot")
      ? safePalettes.find(p => p.kind === "diverging")
      : taskKey.includes("land") || taskKey.includes("categor")
        ? safePalettes.find(p => p.kind === "categorical")
        : safePalettes.find(p => p.kind === "sequential"));

  const crsGuidance = banks.clsGuide.projection_rules.filter(r =>
    (taskKey && r.task.toLowerCase().includes(taskKey)) ||
    (dataKey.includes("polygon") && r.task.includes("area_density"))
  );

  const methodGuide = method_id ? banks.methodGuidance[method_id] || null : null;

  return {
    visual_candidates: matchingVisuals.slice(0, 5),
    recommended_palette: chosenPalette || safePalettes[0],
    crs_guidance: crsGuidance.length ? crsGuidance : banks.clsGuide.projection_rules,
    method_guidance: methodGuide
  };
}

/**
 * Full AcademicKnowledgeQuery implementation wrapping core rule lookup + Phase 03-09 banks.
 */
export function queryAcademicAndGeoKnowledge(query) {
  const sourceScope = query.permitted_source_ids || query.permitted_source_scope;
  const baseQuery = {
    query_id: query.query_id || "knowledge-query",
    language: query.language || "ar",
    rhetorical_function: query.rhetorical_function || "frame-problem",
    section: query.section || "introduction",
    claim_form: query.claim_form || query.claim_kind || "sample-result",
    evidence_state: query.evidence_state || "reviewed",
    research_design: query.research_design,
    permitted_source_ids: sourceScope,
    institutional_profile_id: query.institutional_profile_id,
    researcher_profile_ref: query.researcher_profile_ref
  };

  const base = lookupAcademicKnowledge(baseQuery);
  const banks = getBanks();
  const allowed = new Set(sourceScope);

  const claimMatches = banks.claimRules.filter(c =>
    (!query.claim_kind || c.claim_kind === query.claim_kind) &&
    c.source_ids.some(s => allowed.has(s))
  );

  const sectionModels = banks.models.filter(m =>
    (!query.section || m.section === query.section || m.rhetorical_function === query.rhetorical_function) &&
    m.source_ids.some(s => allowed.has(s))
  );

  const disputedNotes = banks.disputed.filter(d => d.source_ids.some(s => allowed.has(s)));

  const conceptMatches = query.discipline
    ? banks.concepts.filter(c => c.discipline === query.discipline).slice(0, 12)
    : [];

  const geo = (query.geospatial_task || query.visual_data_type || query.method_id)
    ? lookupGeospatialVisualAndMethodGuidance({
        visual_data_type: query.visual_data_type,
        task: query.geospatial_task,
        method_id: query.method_id,
        preferred_palette: query.researcher_profile?.map_layout_preferences?.preferred_palette_sequential
      })
    : null;

  return {
    query_id: base.query_id,
    status: base.status === "CONTEXTUAL_CANDIDATES" || claimMatches.length || sectionModels.length || geo ? "CONTEXTUAL_CANDIDATES" : "NO_MATCH",
    rules: base.rules,
    phrase_frames: base.phrase_frames,
    reference_guidance: base.reference_guidance,
    claim_rules: claimMatches,
    section_models: sectionModels,
    disputed_variants: disputedNotes,
    concepts: conceptMatches,
    geospatial: geo,
    protected_spans_honored: Array.isArray(query.protected_spans) ? query.protected_spans : [],
    coverage_gaps: base.coverage_gaps,
    auto_apply: false
  };
}
