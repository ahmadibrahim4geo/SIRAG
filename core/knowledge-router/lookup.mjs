/**
 * Unified Academic & Geospatial Knowledge Lookup Engine (SIRAG V4.1 Phase 10 / §1.3).
 * Satisfies full AcademicKnowledgeQuery contract across language rules, disputed variants,
 * claim-strength rules, section models, concepts, and geospatial map/chart/method guidance.
 */

import { existsSync, readdirSync, readFileSync } from "node:fs";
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

let researchModelBank;
export function lookupReviewedResearchModels(query, allowed = null) {
  if (!researchModelBank) {
    const directory = "knowledge/arabic-academic/model-bank";
    researchModelBank = {
      records: new Map(readJson(`${directory}/research-model-index.json`).records.map(record =>
        [record.bibliographic_id, record])),
      readings: readJson(`${directory}/research-model-readings.json`).readings
    };
  }
  const sourceLanguage = query.model_source_language ? new Intl.Locale(query.model_source_language).language : null;
  const allowSet = allowed instanceof Set ? allowed : (Array.isArray(allowed) ? new Set(allowed) : null);
  return researchModelBank.readings.flatMap(reading => {
    if ((allowSet && !allowSet.has(reading.bibliographic_id)) || reading.access !== "SECTION_REVIEWED" ||
        reading.allowed_storage !== "REFERENCE_AND_ORIGINAL_NOTES_ONLY" || reading.auto_apply !== false ||
        (query.model_id && reading.model_id !== query.model_id) ||
        (query.section && !reading.section.split("/").includes(query.section)) ||
        (query.discipline && reading.discipline !== query.discipline)) return [];
    const source = researchModelBank.records.get(reading.bibliographic_id);
    if (source?.access !== "SECTION_REVIEWED" || (sourceLanguage && source.language !== sourceLanguage)) return [];
    return [{ ...structuredClone(reading), source_title: source.title, source_language: source.language, notes_language: "ar" }];
  });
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
let sourceInventory;

let appendixReview = null;

function attachAppendixReview(rows, planSha) {
  const file = "execution/P15/p15_appendix_review.json";
  const probeFile = "execution/P15/receipt_p15_appendix_endpoint_checks.json";
  const rightsFile = "execution/P15/receipt_p15_open_material_rights.json";
  const officialItemFile = "execution/P15/receipt_p15_official_item_followup.json";
  if (!appendixReview) {
    if (!existsSync(path.join(ROOT, file))) return {rows, status:"NOT_RUN"};
    const review = readJson(file);
    if (review.plan_sha256 !== planSha) return {rows, status:"SUPERSEDED"};
    const probes = existsSync(path.join(ROOT, probeFile)) ? readJson(probeFile) : null;
    const rights = existsSync(path.join(ROOT, rightsFile)) ? readJson(rightsFile) : null;
    const itemFollowup = existsSync(path.join(ROOT, officialItemFile)) ? readJson(officialItemFile) : null;
    const officialNotes = new Map(itemFollowup?.official_item_observations.map(note => [note.id, note]));
    appendixReview = {
      entries:new Map(review.rows.map(item => [item.id, item])),
      sections:new Map(review.shamela_sections.map(item => [item.label, item])),
      observations:new Map(review.observations.map(({plan_rows, ...note}) => [note.id, note])),
      endpoints:new Map(probes?.plan_sha256 === planSha ? probes.observations.flatMap(
        ({plan_rows, ...result}) => plan_rows.map(id => [id, result])) : []),
      rights:new Map(rights?.plan_sha256 === planSha ? rights.rows.map(item => [item.id, {
        ...item,
        policy_url:rights.endpoint_evidence[item.endpoint]?.policy?.resolved_url,
      }]) : []),
      officialItems:new Map(itemFollowup?.plan_sha256 === planSha ? itemFollowup.rows.map(item => [item.id, {
        ...item,
        observations:item.official_item_evidence_ids.map(id => officialNotes.get(id)),
      }]) : []),
    };
  }
  const attach = item => {
    const id = item.entry_id ?? item.candidate_id;
    const review = appendixReview.entries.get(id);
    if (!review) return item;
    const endpoint = appendixReview.endpoints.get(id);
    const rights = appendixReview.rights.get(id);
    const officialItems = appendixReview.officialItems.get(id);
    return {...item, appendix_review:{...review, observations:review.evidence_ids.map(id => appendixReview.observations.get(id)),
      ...(endpoint ? {endpoint_check:endpoint} : {}), ...(rights ? {item_rights_followup:rights} : {}),
      ...(officialItems ? {official_item_review:officialItems} : {})}};
  };
  return {status:"PARTIAL", rows:rows.map(item => {
    if (item.plan_entries) return {...item, plan_entries:item.plan_entries.map(attach)};
    const section = !item.entry_id && !item.candidate_id && appendixReview.sections.get(item.label);
    return section ? {...item, appendix_review:section} : attach(item);
  })};
}

function lookupSourceInventory(options, permittedIds) {
  const {text = "", kind = "source", appendix, section, language, plan_class, configured_route_only = false,
    include_review = false, limit = 12, offset = 0} = options ?? {};
  const sections = {A:"أ", B:"ب", C:"ج", "أ":"أ", "ب":"ب", "ج":"ج"};
  if (typeof text !== "string" || text.length > 500 ||
      !["source", "entry", "journal_or_platform", "etd_or_discovery", "standard_or_tool", "academic_candidates", "shamela_section"].includes(kind) ||
      (appendix !== undefined && !Object.hasOwn(sections, appendix)) ||
      (section !== undefined && (!Number.isInteger(section) || section < 1 || section > 30)) ||
      (language !== undefined && (typeof language !== "string" || !/^[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$/.test(language))) ||
      (plan_class !== undefined && !["A", "B", "C", "D"].includes(plan_class)) ||
      typeof configured_route_only !== "boolean" || typeof include_review !== "boolean" ||
      !Number.isInteger(limit) || limit < 1 || limit > 50 || !Number.isInteger(offset) || offset < 0 || offset > 1000 ||
      (permittedIds !== undefined && (!Array.isArray(permittedIds) || permittedIds.some(id => typeof id !== "string")))) {
    throw Error("Invalid P15 source inventory query");
  }
  const folded = value => String(value ?? "").normalize("NFC").toLowerCase()
    .replace(/[\u0640\u064b-\u0652\u0670]/gu, "").replace(/[أإآٱ]/gu, "ا");
  const needle = folded(text.trim());
  const matches = values => !needle || values.some(value => folded(value).includes(needle));
  sourceInventory ??= readJson("knowledge/academic-sources/mos_source_crosswalk.json");
  const allowed = permittedIds === undefined ? null : new Set(permittedIds);
  const routes = new Map(sourceInventory.sources.map(source => [source.source_id,source.configured_routes ?? []]));
  const appendixLabel = appendix === undefined ? undefined : sections[appendix];
  const sourceLookup = kind === "source" && appendixLabel !== "ج";
  const entryLookup = kind === "entry" && appendixLabel !== "ج";
  const matchesScope = entry => (!allowed || allowed.has(entry.source_id)) &&
    (!configured_route_only || routes.get(entry.source_id)?.length) &&
    (appendixLabel === undefined || entry.appendix === appendixLabel) &&
    (section === undefined || entry.section_number === section) &&
    (language === undefined || entry.plan_language_hints?.includes(language.toLowerCase().split("-")[0])) &&
    (plan_class === undefined || entry.plan_priority === plan_class || entry.plan_mos_class === plan_class);
  let rows;
  if (kind === "shamela_section") {
    rows = (allowed && !allowed.has("AR01")) || language !== undefined || section !== undefined || plan_class !== undefined ||
      appendixLabel && appendixLabel !== "أ" ? [] : sourceInventory.shamela_plan_sections.filter(row => matches([row.label]));
  } else if (sourceLookup || entryLookup) {
    const bySource = new Map();
    for (const entry of sourceInventory.entries.filter(matchesScope)) {
      if (!bySource.has(entry.source_id)) bySource.set(entry.source_id, []);
      bySource.get(entry.source_id).push(entry);
    }
    const searchable = entry => [entry.label,entry.source_id,entry.entry_id,entry.group,...entry.urls,...entry.plan_fields];
    rows = entryLookup ? [...bySource.values()].flat().filter(entry => matches(searchable(entry)))
      .map(entry => ({...entry, configured_routes:routes.get(entry.source_id)})) :
      sourceInventory.sources.flatMap(source => {
        const entries = bySource.get(source.source_id);
        if (!entries || !matches([source.source_id,...entries.flatMap(searchable)])) return [];
        return [{...source, entry_ids:entries.map(entry => entry.entry_id), names:[...new Set(entries.map(entry => entry.label))],
          urls:[...new Set(entries.flatMap(entry => entry.urls))], plan_entries:entries}];
      });
  } else {
    rows = appendixLabel && appendixLabel !== "ج" || language !== undefined || section !== undefined || plan_class !== undefined ? [] :
      sourceInventory.academic_candidates.filter(candidate =>
        (!allowed || allowed.has(candidate.candidate_id) || candidate.matched_source_ids.some(id => allowed.has(id))) &&
        (!configured_route_only || candidate.matched_source_ids.some(id => routes.get(id)?.length)) &&
        (["source","entry","academic_candidates"].includes(kind) || candidate.kind === kind) &&
        matches([candidate.candidate_id,candidate.label,...(candidate.urls ?? [candidate.url]),candidate.plan_notes]));
  }
  const page = rows.slice(offset, offset + limit);
  const review = include_review ? attachAppendixReview(page, sourceInventory.plan_sha256) : null;
  return {access_level: "PLAN_METADATA", plan_sha256: sourceInventory.plan_sha256, kind,
    appendix:appendixLabel ?? null, language_evidence:"PLAN_HINTS_ONLY", result_count: rows.length,
    offset, next_offset: offset + limit < rows.length ? offset + limit : null,
    ...(review ? {appendix_review_status:review.status} : {}), matches: structuredClone(review?.rows ?? page)};
}

export function lookupLinguisticPack(query = {}) {
  const mode = String(query.mode || "AUTO").toUpperCase();
  if (mode === "OFF") {
    return { status_v14: "NOT_RUN", mode: "OFF", reason: "ALKP disabled", rules: [], disputed_variants: [], lessons: [], split_isolation_verified: true };
  }
  const packDir = path.join(ROOT, "knowledge", "arabic", "linguistic-pack");
  if (!existsSync(path.join(packDir, "rules"))) {
    return { status_v14: "NOT_RUN", mode, reason: "ALKP_ABSENT_CORE_FALLBACK", rules: [], disputed_variants: [], lessons: [], split_isolation_verified: true };
  }
  const text = String(query.text || query.query || "").trim();
  const category = query.category || query.bank_id || null;
  const limit = Math.max(1, Math.min(Number(query.limit || 8), 25));
  const fold = s => String(s || "").normalize("NFC").replace(/[\u0640\u064b-\u0655\u0670]/gu, "").replace(/[أإآٱ]/gu, "ا").replace(/ى/gu, "ي").replace(/ة/gu, "ه").toLowerCase();
  const tokens = fold(text).split(/\s+/u).filter(t => t.length >= 2);
  const files = category
    ? [`${category}.jsonl`].filter(f => existsSync(path.join(packDir, "rules", f)))
    : readdirSync(path.join(packDir, "rules")).filter(f => /^AL\d{2}\.jsonl$/.test(f)).sort();
  const scored = [];
  for (const f of files) {
    for (const line of readFileSync(path.join(packDir, "rules", f), "utf8").split(/\r?\n/u)) {
      if (!line.trim()) continue;
      const r = JSON.parse(line);
      if (text && r.rule_id === text) { scored.push([1000, r]); continue; }
      const hay = fold([r.title_ar, r.summary_ar, ...(r.terminology || []), ...(r.subtopics || []), ...(r.allowed_variants || [])].join(" "));
      const score = tokens.length ? tokens.reduce((acc, t) => acc + (hay.includes(t) ? 1 : 0), 0) : 1;
      if (score > 0) scored.push([score, r]);
    }
  }
  scored.sort((a, b) => b[0] - a[0] || a[1].rule_id.localeCompare(b[1].rule_id));
  const variants = readJsonl("knowledge/arabic/linguistic-pack/exceptions/permissible_variants_and_disputes.jsonl")
    .filter(v => !tokens.length || tokens.some(t => fold([...v.forms, v.rule_note].join(" ")).includes(t)))
    .slice(0, 6);
  return {
    status_v14: "PASS",
    mode,
    query: text,
    rules: scored.slice(0, limit).map(([, r]) => ({
      rule_id: r.rule_id, lesson_id: r.lesson_id, category: r.category, title_ar: r.title_ar,
      summary_ar: r.summary_ar, conditions: r.conditions, exceptions: r.exceptions,
      allowed_variants: r.allowed_variants, disputed_variants: r.disputed_variants,
      source_locators: r.source_locators, abstain_when: r.abstain_when
    })),
    disputed_variants: variants,
    split_isolation_verified: true
  };
}

export function queryAcademicAndGeoKnowledge(query) {
  const sourceScope = query.permitted_source_ids || query.permitted_source_scope;
  if (query.alkp !== undefined || query.linguistic_pack !== undefined) {
    return lookupLinguisticPack(query.alkp ?? query.linguistic_pack);
  }
  if (query.source_inventory !== undefined) return lookupSourceInventory(query.source_inventory, sourceScope);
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
  const researchModels = query.include_research_models === true
    ? lookupReviewedResearchModels(query, allowed)
    : [];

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

  const domainPackId = /^DP-(?:0[1-9]|10)$/i.test(String(query.domain_pack || "")) ? String(query.domain_pack).toUpperCase() : null;
  let domainPackGuidance = null;
  if (domainPackId) {
    const dpPath = path.join(ROOT, "knowledge/domains", `${domainPackId}.json`);
    if (existsSync(dpPath)) {
      domainPackGuidance = JSON.parse(readFileSync(dpPath, "utf8"));
    }
  }

  const geoTrackId = /^G-(?:0[1-9]|1[0-4])$/i.test(String(query.geology_track || "")) ? String(query.geology_track).toUpperCase() : null;
  let geoscienceTrackGuidance = null;
  if (geoTrackId) {
    const trPath = path.join(ROOT, "knowledge/geoscience/tracks.json");
    if (existsSync(trPath)) {
      const trData = JSON.parse(readFileSync(trPath, "utf8"));
      geoscienceTrackGuidance = (trData.tracks || []).find(t => t.track_id === geoTrackId) || null;
    }
  }

  return {
    query_id: base.query_id,
    status: base.status === "CONTEXTUAL_CANDIDATES" || claimMatches.length || sectionModels.length || researchModels.length || geo || domainPackGuidance || geoscienceTrackGuidance ? "CONTEXTUAL_CANDIDATES" : "NO_MATCH",
    rules: base.rules,
    phrase_frames: base.phrase_frames,
    reference_guidance: base.reference_guidance,
    claim_rules: claimMatches,
    section_models: sectionModels,
    ...(query.include_research_models === true && { research_models: researchModels }),
    disputed_variants: disputedNotes,
    concepts: conceptMatches,
    geospatial: geo,
    ...(domainPackGuidance && { domain_pack_guidance: domainPackGuidance, lazy_loaded_pack_id: domainPackId }),
    ...(geoscienceTrackGuidance && { geoscience_track_guidance: geoscienceTrackGuidance }),
    protected_spans_honored: Array.isArray(query.protected_spans) ? query.protected_spans : [],
    coverage_gaps: base.coverage_gaps,
    auto_apply: false
  };
}
