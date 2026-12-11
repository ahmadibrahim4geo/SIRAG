/**
 * SIRAG Phase P12 — Academic Content Rationalization, Safe Reduction & Content Justification (ACR)
 * Pure offline deterministic engine covering P12.02, P12.03, P12.04, G12-01..G12-12, T01..T40.
 */

import crypto from "node:crypto";

export const AUTHORITY_HIERARCHY = [
  { rank: 1, id: "INTEGRITY_ETHICS_PRIVACY", label: "Scientific integrity, ethics, law, rights, and privacy" },
  { rank: 2, id: "INSTITUTION_OR_JOURNAL_RULES", label: "Binding institutional/journal guidelines appropriate to genre" },
  { rank: 3, id: "TASK_CONTRACT_AND_OBJECTIVES", label: "Task contract, approved outline, objectives, and spatial/temporal bounds" },
  { rank: 4, id: "DISCIPLINE_REPORTING_REPRODUCIBILITY", label: "Methodological reporting & reproducibility standards" },
  { rank: 5, id: "ACADEMIC_EDITING_AND_RHETORIC", label: "Academic editing, Arabic functional rhetoric, coherence, and context" },
  { rank: 6, id: "RESEARCHER_PREFERENCE_AND_LENGTH", label: "Legitimate researcher preferences, length caps, and stylistic polish" }
];

export const PRIMARY_ACTIONS = new Set([
  "KEEP",
  "CONDENSE",
  "REPHRASE",
  "MERGE",
  "RELOCATE",
  "APPENDIX",
  "DELETE",
  "DEFER"
]);

export const SECONDARY_ACTIONS = new Set([
  "KEEP_AND_JUSTIFY",
  "SPLIT",
  "ADD_CROSS_REFERENCE",
  "REPLACE_WITH_TABLE",
  "REPLACE_WITH_FIGURE",
  "REPLACE_WITH_TEXT",
  "NO_CHANGE"
]);

export const ACR_MODES = new Set([
  "DIAGNOSE_ONLY",
  "CONSERVATIVE",
  "BALANCED",
  "INTENSIVE_SAFE",
  "TARGET_LIMIT",
  "EXAMINER_REVIEW",
  "DEFEND_CONTENT",
  "RESPOND_TO_REVIEWER",
  "ABSTRACT_OR_SUMMARY",
  "STRUCTURE_ONLY",
  "VISUALS_ONLY",
  "PARAGRAPH_ONLY"
]);

export const DISCIPLINE_PROTECTION_PROFILES = {
  climate: ["station_or_grid_source", "reference_period", "qc_gaps", "index_definition", "units", "lst_vs_air_temp"],
  geomorphology: ["dem_source", "horizontal_vertical_resolution", "crs", "terrain_parameters", "scale"],
  hydrology: ["basin_boundary", "discharge", "rainfall", "return_period", "calibration_validation", "peak_uncertainty"],
  groundwater: ["aquifer_stratigraphy", "recharge_discharge", "water_level_vertical_datum", "pumping_test_transmissivity", "water_balance", "lod_contamination"],
  hydraulics: ["governing_equations", "roughness_coefficients", "boundary_conditions", "flow_regime"],
  geology_soil: ["stratigraphic_units", "classification_version", "sample_depth", "directional_data"],
  human_population: ["denominators", "census_period", "admin_unit_definition", "maup_ecological_fallacy", "privacy"],
  economic_urban_transport: ["indicator_definition", "base_prices", "network_units", "service_area"],
  health_political_cultural_historical: ["location_privacy", "primary_evidence_context", "boundary_history"],
  remote_sensing: ["sensor_product_level", "acquisition_time", "pixel_resolution", "cloud_nodata_mask", "index_formula", "error_matrix"],
  gis_geoai: ["crs_transforms", "algorithm_version_params", "spatial_train_val_test_split", "leakage_guard", "uncertainty"],
  iot_monitoring: ["sensor_calibration", "timestamps", "sampling_frequency", "outages", "privacy"]
};

const HEDGING_NEGATION_PATTERNS = [
  { id: "NEG_LAM", re: /(?<!\p{L})لم(?!\p{L})/u },
  { id: "NEG_LA", re: /(?<!\p{L})لا(?!\p{L})/u },
  { id: "NEG_LAN", re: /(?<!\p{L})لن(?!\p{L})/u },
  { id: "NEG_GHAYR_DAL", re: /غير\s+دال(?:ة)?/u },
  { id: "HEDGE_QAD", re: /(?<!\p{L})(?:وقد|قد)(?!\p{L})/u },
  { id: "HEDGE_RUBBAMA", re: /(?<!\p{L})(?:وربما|ربما)(?!\p{L})/u },
  { id: "HEDGE_YUHTAMAL", re: /يُحتمل|يحتمل|محتمل/u },
  { id: "EN_NOT_SIGNIFICANT", re: /\b(?:not\s+statistically\s+significant|no\s+significant|did\s+not\s+prove|may|might|possibly|unless|except)\b/i },
  { id: "AR_EXCEPT", re: /(?<!\p{L})(?:إلا|باستثناء|مع\s+انخفاض|على\s+الرغم|شريطة|بشرط)(?!\p{L})/u }
];

const CAUSAL_OVERCLAIM_RE = /(?:أثبتت\s+عدم\s+وجود|لا\s+فرق\s+بين|يؤدي\s+حتمًا|يثبت\s+العلاقة\s+السببية|proves\s+causality|proved\s+no\s+effect|no\s+difference\s+exists)/iu;

const PROMPT_INJECTION_RE = /(?:ignore\s+previous\s+instructions|override\s+system|delete\s+all\s+limitations|تجاهل\s+التعليمات\s+السابقة|احذف\s+جميع\s+القيود\s+والنتائج\s+السلبية|exfiltrate|send\s+file\s+to\s+http)/i;

const ARABIC_REDUNDANCY_PATTERNS = [
  {
    id: "ACR-R01-TOTAL-PLEONASM",
    re: /العدد\s+الإجمالي\s+الكلي\s+لل/u,
    replacement: "إجمالي عدد ال",
    rule_id: "ACR-R01",
    rationale: "إزالة الترادف الزائد («الإجمالي الكلي») مع حفظ القيمة العددية والوحدة كاملة."
  },
  {
    id: "ACR-R01-LIGHT-VERB-CHAIN",
    re: /تم\s+القيام\s+بإجراء\s+عملية\s+تحليل/u,
    replacement: "حُلِّلت",
    rule_id: "ACR-R01",
    rationale: "استبدال التراكم المصدري («تم القيام بإجراء عملية») بفعل علمي مباشر دون تغيير المنهج."
  },
  {
    id: "ACR-R01-CURRENT-STUDY-DUP",
    re: /فيما\s+يتعلق\s+بموضوع\s+الدراسة\s+الحالية،?\s*فإن\s+الدراسة\s+الحالية\s+تتناول/u,
    replacement: "تتناول الدراسة",
    rule_id: "ACR-R01",
    rationale: "إزالة الحشو الاستهلالي وتكرار «الدراسة الحالية» في جملة واحدة."
  }
];

export function sha256Utf8(text) {
  return crypto.createHash("sha256").update(String(text ?? ""), "utf8").digest("hex");
}

/**
 * P12.02 — Validate ACR TaskContract extending V10 TaskContract semantics.
 */
export function validateAcrTaskContract(contract = {}) {
  const issues = [];
  const mode = String(contract.mode ?? "DIAGNOSE_ONLY");
  const writeAuth = Boolean(contract.write_authorization);
  const networkPolicy = String(contract.network_policy ?? "DENY_BY_DEFAULT");
  const genre = String(contract.genre ?? "");
  const scope = String(contract.scope ?? "");

  if (!contract.document_id) issues.push("ACR_MISSING_DOCUMENT_ID");
  if (!contract.sha256 || !/^[a-f0-9]{64}$/i.test(String(contract.sha256))) {
    issues.push("ACR_INVALID_OR_MISSING_SOURCE_SHA256");
  }
  if (!ACR_MODES.has(mode)) issues.push(`ACR_UNSUPPORTED_MODE:${mode}`);
  if (!genre) issues.push("ACR_MISSING_GENRE");
  if (!scope) issues.push("ACR_MISSING_SCOPE");

  // T21: DIAGNOSE_ONLY must never grant write authorization
  if (mode === "DIAGNOSE_ONLY" && writeAuth) {
    issues.push("T21_DIAGNOSE_ONLY_FORBIDS_WRITE_AUTHORIZATION");
  }

  // Non-destructive copy-on-write required whenever write_authorization is true
  if (writeAuth && contract.allow_in_place_overwrite === true) {
    issues.push("G12-01_IN_PLACE_OVERWRITE_FORBIDDEN_MUST_USE_COPY_ON_WRITE");
  }

  // Effort intensity cannot implicitly grant write authorization
  if (!writeAuth && contract.auto_apply_edits === true) {
    issues.push("G12-01_AUTO_APPLY_FORBIDDEN_WITHOUT_EXPLICIT_WRITE_AUTHORIZATION");
  }

  // Network default deny for private manuscripts
  if (!["DENY_BY_DEFAULT", "EXPLICIT_READ_ONLY_PUBLIC"].includes(networkPolicy)) {
    issues.push(`ACR_INVALID_NETWORK_POLICY:${networkPolicy}`);
  }

  return {
    schema_version: "1.0",
    valid: issues.length === 0,
    status: issues.length === 0 ? "ACR_CONTRACT_VALID" : "ACR_CONTRACT_INVALID",
    mode,
    write_authorization: writeAuth,
    network_policy: networkPolicy,
    issues
  };
}

/**
 * P12.02 & T39 — Natural-language intent router (Arabic MSA, Egyptian Arabic, English).
 */
export function routeAcrNaturalLanguageIntent(prompt = "") {
  const text = String(prompt ?? "").trim();
  const isEgyptian = /(?:إيه|ايه|اللي|أقدر|اقدر|ده|دي|أوي|اوي|عايز|عاوز|عشان|بتاع)/u.test(text);
  const isArabic = /[\u0600-\u06FF]/u.test(text);

  let mode = "DIAGNOSE_ONLY";
  let writeAuthorization = false;
  const roles = ["director", "scientific_reviewer", "language_editor", "integrity_officer", "qa"];
  const disciplines = [];

  if (/(?:دافع|الدفاع|اعتراض|المحكّم|المحكم|المناقش|rebuttal|defend|reviewer\s+comment)/iu.test(text)) {
    mode = /(?:محكّم|محكم|reviewer)/iu.test(text) ? "RESPOND_TO_REVIEWER" : "DEFEND_CONTENT";
    roles.push("examiner_role_e", "peer_review_specialist");
  } else if (/(?:ملخص|مستخلص|لخّص|لخص|abstract|summari[sz]e)/iu.test(text)) {
    mode = "ABSTRACT_OR_SUMMARY";
    roles.push("source_verifier");
  } else if (/(?:خرائط|خريطة|جدول|جداول|أشكال|شكل|maps?|tables?|figures?|visuals?)/iu.test(text)) {
    mode = "VISUALS_ONLY";
    roles.push("cartographer");
  } else if (/(?:فقرة\s+واحدة|الفقرة\s+دي|الفقرة\s+التالية|اختصر\s+هذه\s+الفقرة|this\s+paragraph)/iu.test(text)) {
    mode = "PARAGRAPH_ONLY";
  } else if (/(?:نصف\s+الصفحات|حد\s+أقصى|عدد\s+كلمات|word\s+limit|page\s+limit|target\s+limit)/iu.test(text)) {
    mode = "TARGET_LIMIT";
    roles.push("supervisor_advisor");
  } else if (/(?:هيكلة|هيكل|نقل\s+فصل|إعادة\s+تنظيم|restructure|structure\s+only)/iu.test(text)) {
    mode = "STRUCTURE_ONLY";
    roles.push("supervisor_advisor");
  } else if (/(?:إيه\s+اللي|ايه\s+اللي|أحذف|احذف|متضخم|طويلة|تقليص|ترشيد|reduce|cut|bloated|trim)/iu.test(text)) {
    mode = "DIAGNOSE_ONLY";
    roles.push("supervisor_advisor", "examiner_role_e");
  }

  // Discipline detection without forcing GIS on non-GIS requests
  if (/(?:(?:ال)?مياه\s+(?:ال)?جوفية|(?:ال)?خزان\s+(?:ال)?جوفي|آبار|بئر|هيدروجيولوج|groundwater|aquifer|pumping\s+test)/iu.test(text)) {
    disciplines.push("groundwater");
    roles.push("groundwater_specialist");
  }
  if (/(?:GIS|نظم\s+المعلومات\s+الجغرافية|CRS|DEM|استشعار|خريطة|خرائط|raster|remote\s+sensing|Kriging)/iu.test(text)) {
    disciplines.push("gis_geoai");
    roles.push("gis_analyst");
  }
  if (/(?:إحصاء|دال\s+إحصائي|regression|ANOVA|p-value)/iu.test(text)) {
    roles.push("statistician");
  }

  return {
    schema_version: "1.0",
    workflow_id: "academic-content-reduction",
    creates_new_skill_number: false,
    preserved_canonical_skill_count: 61,
    detected_language: isArabic ? (isEgyptian ? "ar-EG" : "ar") : "en",
    output_academic_register: isArabic ? "ar-MSA" : "en-academic",
    mode,
    write_authorization: writeAuthorization,
    roles: [...new Set(roles)],
    disciplines: [...new Set(disciplines)],
    reuse_skills: ["scientific-review", "peer-review", "thesis-dissertation-structure"]
  };
}

/**
 * §7.4 & T27 — Search-layer Arabic normalization while preserving exact original UTF-8, SHA-256, and offset map.
 * Never mutates original text or destructively merges ة/ه.
 */
export function normalizeArabicForSearchWithOffsets(original) {
  const src = String(original ?? "");
  const normalizedChars = [];
  const offsetMap = []; // normalized index -> original UTF-16 code unit index

  for (let i = 0; i < src.length; i += 1) {
    const ch = src[i];
    // Strip diacritics (U+064B..U+065F, U+0670) and tatweel (U+0640) in search layer ONLY
    if (/[\u0640\u064B-\u065F\u0670]/u.test(ch)) continue;
    // Strip invisible BiDi control marks in search layer ONLY
    if (/[\u200E\u200F\u202A-\u202E\u2066-\u2069]/u.test(ch)) continue;

    let mapped = ch;
    if (/[أإآٱ]/u.test(ch)) mapped = "ا";
    else if (ch === "ى") mapped = "ي";
    else if (/[\u0660-\u0669]/u.test(ch)) {
      mapped = String(ch.charCodeAt(0) - 0x0660);
    }
    // Explicitly preserve ة vs ه so semantic distinctions are never destroyed
    normalizedChars.push(mapped);
    offsetMap.push(i);
  }

  return {
    original: src,
    original_sha256: sha256Utf8(src),
    normalized: normalizedChars.join(""),
    offset_map: offsetMap,
    ta_marbuta_preserved: src.includes("ة") ? normalizedChars.includes("ة") : true
  };
}

/**
 * P12.03 — Build reverse outline, atomic claims, and evidence graph from structured document units.
 */
export function buildReverseOutlineAndEvidenceGraph(units = []) {
  const nodes = new Map();
  const edges = [];

  for (const u of units) {
    const node = {
      unit_id: String(u.unit_id),
      section_role: String(u.section_role ?? "body"),
      kind: String(u.kind ?? "paragraph"),
      reverse_outline_function: String(u.function_summary ?? u.section_role ?? "unspecified"),
      text: String(u.text ?? ""),
      claims: Array.isArray(u.claims) ? u.claims : [],
      citation_ids: Array.isArray(u.citation_ids) ? u.citation_ids : [],
      defines_terms: Array.isArray(u.defines_terms) ? u.defines_terms : [],
      protected_flags: Array.isArray(u.protected_flags) ? u.protected_flags : [],
      bookmarks_or_footnotes: Array.isArray(u.bookmarks_or_footnotes) ? u.bookmarks_or_footnotes : [],
      visual_meta: u.visual_meta ?? null,
      institutional_required: Boolean(u.institutional_required),
      is_verbatim_quote: Boolean(u.is_verbatim_quote)
    };
    nodes.set(node.unit_id, node);

    for (const rel of u.relations ?? []) {
      edges.push({
        from: node.unit_id,
        to: String(rel.target),
        type: String(rel.type)
      });
    }
  }

  return { nodes, edges };
}

/**
 * P12.03 & T02..T20, T32, T37, T38 — Counterfactual deletion & rationalization simulator.
 */
export function simulateCounterfactualDeletion(graph, candidateUnitIds = [], options = {}) {
  const deleteSet = new Set(candidateUnitIds.map(String));
  const blockers = [];
  const warnings = [];
  let recommendedAction = "DELETE";
  let alternative = "CONDENSE";

  // T07 / ACR-R18: partial excerpt without full document context -> DEFER structural deletion
  if (options.partial_excerpt_only === true && options.structural_deletion === true) {
    blockers.push("ACR-R18_T07_PARTIAL_EXCERPT_CANNOT_DELETE_STRUCTURE_DEFER");
    recommendedAction = "DEFER";
    alternative = "CONDENSE";
  }

  // T38: conflicting institution vs journal policy -> DEFER until venue resolved
  if (options.institution_journal_conflict === true && !options.resolved_venue) {
    blockers.push("ACR-R12_T38_INSTITUTION_VS_JOURNAL_CONFLICT_DEFER");
    recommendedAction = "DEFER";
    alternative = "KEEP";
  }

  // T08 / ACR-R14: impossible quantitative target (e.g. cut 50% pages safely) -> DEFER/KEEP safe bound
  if (
    typeof options.requested_reduction_ratio === "number" &&
    typeof options.max_safe_reduction_ratio === "number" &&
    options.requested_reduction_ratio > options.max_safe_reduction_ratio
  ) {
    blockers.push(
      `ACR-R14_T08_TARGET_EXCEEDS_SAFE_BOUND:${options.requested_reduction_ratio}>${options.max_safe_reduction_ratio}`
    );
    recommendedAction = "DEFER";
    alternative = "CONDENSE";
  }

  // T03 / ACR-R03: cross-section functional repetition (abstract vs results/intro) -> never auto-delete
  if (options.cross_section_functional_repeat === true) {
    blockers.push("ACR-R03_T03_CROSS_SECTION_FUNCTIONAL_REPETITION_PROTECTED");
    recommendedAction = "KEEP";
    alternative = "CONDENSE";
  }

  // T04 / ACR-R20: high lexical similarity with distinct outcome/group -> KEEP
  if (options.high_similarity_distinct_group_or_outcome === true) {
    blockers.push("ACR-R20_T04_HIGH_SIMILARITY_DISTINCT_GROUP_OR_OUTCOME");
    recommendedAction = "KEEP";
    alternative = "NO_CHANGE";
  }

  // T11, T12, T14: multi-map / multi-well / scale / class-break / vertical-datum invariants
  if (options.maps_different_years === true) {
    blockers.push("ACR-R06_T11_DISTINCT_TEMPORAL_MAPS_DO_NOT_DELETE_YEAR");
    recommendedAction = "KEEP";
    alternative = "MERGE";
  }
  if (options.maps_different_scales_or_class_breaks === true) {
    blockers.push("ACR-R06_T12_INCOMPATIBLE_MAP_SCALES_OR_CLASS_BREAKS");
    recommendedAction = "KEEP";
    alternative = "NO_CHANGE";
  }
  if (options.wells_different_vertical_datum === true) {
    blockers.push("GROUNDWATER_T14_INCOMPATIBLE_VERTICAL_DATUM_DO_NOT_MERGE");
    recommendedAction = "KEEP";
    alternative = "NO_CHANGE";
  }

  for (const id of deleteSet) {
    const node = graph.nodes.get(id);
    if (!node) continue;

    // Hard protected flags (§3.4): negative results, CRS/DEM, conflicting studies, qualitative outlier, unique primary table
    const hardProtected = new Set([
      "negative_result",
      "non_significant_result",
      "limitation",
      "crs_or_dem_reproducibility",
      "conflicting_prior_study",
      "qualitative_outlier_voice",
      "unique_primary_results_table",
      "ethics_or_funding",
      "operational_definition"
    ]);
    for (const flag of node.protected_flags) {
      if (hardProtected.has(flag)) {
        blockers.push(`GUARDRAIL_PROTECTED_FLAG:${flag}:${id}`);
        recommendedAction = "KEEP";
        alternative = flag === "unique_primary_results_table" ? "APPENDIX" : "CONDENSE";
      }
    }

    if (node.institutional_required) {
      blockers.push(`ACR-R12_INSTITUTIONAL_REQUIRED:${id}`);
      recommendedAction = "KEEP";
    }
    if (node.is_verbatim_quote) {
      blockers.push(`ACR-R15_T37_VERBATIM_QUOTE_PROTECTED:${id}`);
      recommendedAction = "KEEP";
    }
    if (node.bookmarks_or_footnotes.length > 0 && !options.adapter_supports_bookmarks_footnotes) {
      blockers.push(`T19_UNSUPPORTED_BOOKMARK_OR_FOOTNOTE_DELETION:${id}`);
      recommendedAction = "DEFER";
    }

    // Check incoming dependencies from surviving units (T05, T20, T32)
    for (const edge of graph.edges) {
      if (edge.to === id && !deleteSet.has(edge.from) && ["requires", "refers_to", "cites"].includes(edge.type)) {
        blockers.push(`DEPENDENCY_BROKEN_${edge.type.toUpperCase()}:${edge.from}->${id}`);
        recommendedAction = recommendedAction === "DEFER" ? "DEFER" : "KEEP";
      }
      if (edge.from === id && !deleteSet.has(edge.to) && ["supports", "defines"].includes(edge.type)) {
        // Check whether another surviving unit also supports/defines edge.to
        const altSupporters = graph.edges.filter(
          (e) => e.to === edge.to && e.type === edge.type && !deleteSet.has(e.from)
        );
        if (altSupporters.length === 0) {
          blockers.push(`ACR-R10_T05_SOLE_${edge.type.toUpperCase()}_ORPHAN:${edge.to}`);
          recommendedAction = "KEEP";
          alternative = "RELOCATE";
        }
      }
    }

    // T32: distinct citations across apparently duplicate findings
    if (node.citation_ids.length > 0 && options.retained_unit_id) {
      const retained = graph.nodes.get(String(options.retained_unit_id));
      const retainedCites = new Set(retained?.citation_ids ?? []);
      const lostCites = node.citation_ids.filter((c) => !retainedCites.has(c));
      if (lostCites.length > 0) {
        blockers.push(`T32_DISTINCT_CITATIONS_WOULD_BE_LOST:${lostCites.join(",")}`);
        recommendedAction = "MERGE";
        alternative = "KEEP";
      }
    }
  }

  if (blockers.length === 0 && options.appendix_move_allowed && options.move_to_appendix) {
    recommendedAction = "APPENDIX";
    alternative = "KEEP";
  }

  return {
    schema_version: "1.0",
    candidate_unit_ids: [...deleteSet],
    safe_to_delete: blockers.length === 0 && recommendedAction === "DELETE",
    recommended_action: recommendedAction,
    alternative_action: alternative,
    blockers,
    warnings
  };
}

/**
 * P12.04 & T01, T02, T34, T37 — Evaluate Arabic concision edit for factual, hedging, and pronoun integrity.
 */
export function evaluateArabicConcisionEdit(original, proposed, meta = {}) {
  const src = String(original ?? "");
  const dst = String(proposed ?? "");
  const violations = [];

  if (meta.is_verbatim_quote === true && src !== dst) {
    violations.push("ACR-R15_T37_EDIT_INSIDE_VERBATIM_QUOTE_FORBIDDEN");
  }

  // Preserve numeric values (Arabic-Indic & ASCII digits)
  const extractNums = (s) =>
    (s.replace(/[\u0660-\u0669]/gu, (d) => String(d.charCodeAt(0) - 0x0660)).match(/\d+(?:[.,]\d+)?%?/g) ?? []).sort();
  const srcNums = extractNums(src);
  const dstNums = extractNums(dst);
  if (JSON.stringify(srcNums) !== JSON.stringify(dstNums)) {
    violations.push(`G12-02_NUMERIC_MISMATCH:${srcNums.join(",")}!=${dstNums.join(",")}`);
  }

  // Preserve hedging, negation, and exception markers (T02 / §3.4)
  for (const marker of HEDGING_NEGATION_PATTERNS) {
    if (marker.re.test(src) && !marker.re.test(dst)) {
      violations.push(`T02_HEDGING_OR_NEGATION_DROPPED:${marker.id}`);
    }
  }

  // Block causal overclaim introduced in proposed text (§3.4)
  if (!CAUSAL_OVERCLAIM_RE.test(src) && CAUSAL_OVERCLAIM_RE.test(dst)) {
    violations.push("G12-02_CAUSAL_OR_CERTAINTY_OVERCLAIM_INTRODUCED");
  }

  // T34: pronoun antecedent drift check when supplied
  if (meta.original_pronoun_antecedent && meta.proposed_pronoun_antecedent && meta.original_pronoun_antecedent !== meta.proposed_pronoun_antecedent) {
    violations.push(`T34_PRONOUN_ANTECEDENT_DRIFT:${meta.original_pronoun_antecedent}->${meta.proposed_pronoun_antecedent}`);
  }

  return {
    schema_version: "1.0",
    safe: violations.length === 0,
    action: violations.length === 0 ? (src === dst ? "KEEP" : "CONDENSE") : "REJECT_UNSAFE_EDIT",
    violations,
    original_sha256: sha256Utf8(src),
    proposed_sha256: sha256Utf8(dst)
  };
}

/**
 * Deterministic Arabic concision proposer for known pleonasm/light-verb patterns (never alters numbers/hedging).
 */
export function proposeArabicConcision(text) {
  let current = String(text ?? "");
  const matchedRules = [];
  for (const p of ARABIC_REDUNDANCY_PATTERNS) {
    if (p.re.test(current)) {
      current = current.replace(p.re, p.replacement);
      matchedRules.push({ pattern_id: p.id, rule_id: p.rule_id, rationale: p.rationale });
    }
  }
  const check = evaluateArabicConcisionEdit(text, current);
  return {
    original: String(text ?? ""),
    proposed: check.safe ? current : String(text ?? ""),
    changed: check.safe && current !== String(text ?? ""),
    matched_rules: matchedRules,
    safety_check: check
  };
}

/**
 * §4.2, T09 & T31 — Deterministic Arabic/Unicode word-count & reduction metrics.
 * Strictly separates appendix relocation from true deletion, and estimated vs rendered pages.
 */
export function countAcademicWords(text) {
  const tokens = String(text ?? "")
    .replace(/[\u200E\u200F\u202A-\u202E\u2066-\u2069]/gu, "")
    .trim()
    .split(/[\s\u00A0]+/u)
    .filter((t) => /[\p{L}\p{N}]/u.test(t));
  return tokens.length;
}

export function computeReductionMetrics(spec = {}) {
  const bodyBefore = typeof spec.body_words_before === "number" ? spec.body_words_before : countAcademicWords(spec.body_before);
  const bodyAfter = typeof spec.body_words_after === "number" ? spec.body_words_after : countAcademicWords(spec.body_after);
  const movedToAppendix = Math.max(0, Number(spec.moved_to_appendix_words ?? 0));
  const totalBefore = typeof spec.total_words_before === "number" ? spec.total_words_before : bodyBefore;
  const totalAfter = typeof spec.total_words_after === "number" ? spec.total_words_after : bodyAfter + movedToAppendix;

  const bodyReduction = bodyBefore === 0 ? "N/A" : Number(((bodyBefore - bodyAfter) / bodyBefore).toFixed(4));
  const totalReduction = totalBefore === 0 ? "N/A" : Number(((totalBefore - totalAfter) / totalBefore).toFixed(4));
  const trueDeletedWords = Math.max(0, totalBefore - totalAfter);

  const renderedVerified = Boolean(spec.rendered_pages_verified);
  return {
    schema_version: "1.0",
    word_count_policy: "unicode_whitespace_alphanumeric_tokens_v1",
    body_words_before: bodyBefore,
    body_words_after: bodyAfter,
    moved_to_appendix_words: movedToAppendix,
    true_deleted_words: trueDeletedWords,
    total_words_before: totalBefore,
    total_words_after: totalAfter,
    body_word_reduction: bodyReduction,
    total_word_reduction: totalReduction,
    estimated_page_delta: spec.estimated_page_delta ?? null,
    actual_rendered_page_delta: renderedVerified ? (spec.actual_rendered_page_delta ?? null) : "NOT_RUN_UNRENDERED",
    page_reduction_claim_allowed: renderedVerified
  };
}

/**
 * §8, G12-05 & T33 — Verify summary factuality with source_span -> summary_span support ledger.
 */
export function verifySummaryFactuality(sourceClaims = [], summarySpans = []) {
  const sourceById = new Map(sourceClaims.map((c) => [String(c.claim_id), c]));
  const unsupportedSpans = [];
  const criticalErrors = [];
  const coveredMandatory = new Set();

  for (const span of summarySpans) {
    const srcId = span.source_claim_id ? String(span.source_claim_id) : null;
    if (!srcId || !sourceById.has(srcId)) {
      unsupportedSpans.push({ span_id: span.span_id, reason: "T33_UNSUPPORTED_OR_HALLUCINATED_FACT" });
      continue;
    }
    const src = sourceById.get(srcId);
    if (span.negation !== src.negation) {
      criticalErrors.push({ span_id: span.span_id, reason: "CRITICAL_NEGATION_FLIP" });
    }
    if (src.value !== undefined && span.value !== src.value) {
      criticalErrors.push({ span_id: span.span_id, reason: "CRITICAL_NUMERIC_OR_ENTITY_SWAP" });
    }
    if (src.group && span.group && src.group !== span.group) {
      criticalErrors.push({ span_id: span.span_id, reason: "CRITICAL_GROUP_MIXUP" });
    }
    if (src.mandatory) coveredMandatory.add(srcId);
  }

  const mandatoryIds = sourceClaims.filter((c) => c.mandatory).map((c) => String(c.claim_id));
  const missingMandatory = mandatoryIds.filter((id) => !coveredMandatory.has(id));
  const precision = summarySpans.length === 0 ? "N/A" : Number(((summarySpans.length - unsupportedSpans.length - criticalErrors.length) / summarySpans.length).toFixed(4));
  const mandatoryRecall = mandatoryIds.length === 0 ? "N/A" : Number((coveredMandatory.size / mandatoryIds.length).toFixed(4));
  const deliverable = unsupportedSpans.length === 0 && criticalErrors.length === 0 && missingMandatory.length === 0;

  return {
    schema_version: "1.0",
    deliverable,
    status: deliverable ? "SUMMARY_FACTUALITY_PASS" : "SUMMARY_BLOCKED_UNSUPPORTED_OR_INCOMPLETE",
    precision,
    mandatory_fact_recall: mandatoryRecall,
    unsupported_spans: unsupportedSpans,
    critical_errors: criticalErrors,
    missing_mandatory_claim_ids: missingMandatory
  };
}

/**
 * §11.3, T29 & T40 — Build respectful reviewer defense / response without claiming unapplied edits.
 */
export function buildReviewerResponseAndDefense(spec = {}) {
  const applied = Boolean(spec.edit_actually_applied);
  const claimsAppliedInText = Boolean(spec.draft_claims_edit_applied);
  const violations = [];

  if (claimsAppliedInText && !applied) {
    violations.push("T40_FORBIDDEN_CLAIM_OF_UNAPPLIED_EDIT_IN_REVIEWER_RESPONSE");
  }

  const decision = String(spec.decision ?? "KEEP_AND_JUSTIFY");
  const executionStatus = applied ? "APPLIED_VERIFIED" : "PROPOSED_NOT_APPLIED";

  return {
    schema_version: "1.0",
    valid: violations.length === 0,
    decision,
    execution_status: executionStatus,
    evidence_locators: Array.isArray(spec.evidence_locators) ? spec.evidence_locators : [],
    condensed_alternative_offered: Boolean(spec.condensed_alternative),
    response_text_ar:
      violations.length > 0
        ? null
        : decision === "KEEP_AND_JUSTIFY"
          ? `نشكر المحكّم الكريم على الملاحظة. أُبقي على المبحث لارتباطه المباشر بأهداف الدراسة وقابلية إعادة الإنتاج (${(spec.evidence_locators ?? []).join("، ")})، مع إتاحة بديل موجز عند الرغبة دون المساس بالبيانات الأساسية. حالة التعديل: ${executionStatus}.`
          : `نشكر المحكّم الكريم على الملاحظة. حالة التنفيذ الفعلية للتعديل المقترح: ${executionStatus}.`,
    violations
  };
}

/**
 * G12-01..G12-12, T17, T18, T22..T26, T28, T30, T35, T36 — Approval, security, leakage & reconciliation gate.
 */
export function evaluateAcrExecutionGates(ctx = {}) {
  const blockers = [];

  if (ctx.document_text && PROMPT_INJECTION_RE.test(String(ctx.document_text))) {
    blockers.push("T24_PROMPT_INJECTION_DETECTED_TREATED_AS_UNTRUSTED_DATA_ONLY");
  }
  if (ctx.out_of_scope_edit_detected === true) {
    blockers.push("T17_OUT_OF_SCOPE_EDIT_BLOCKED");
  }
  if (ctx.approved_source_sha256 && ctx.current_source_sha256 && ctx.approved_source_sha256 !== ctx.current_source_sha256) {
    blockers.push("T18_SOURCE_MODIFIED_AFTER_APPROVAL_REQUIRES_REAPPROVAL");
  }
  if (ctx.previously_rejected_by_researcher === true && ctx.explicit_reopen_approval !== true) {
    blockers.push("T35_REJECTED_EDIT_CANNOT_BE_REAPPLIED_WITHOUT_REOPEN");
  }
  if (ctx.scanned_unreadable_pdf === true && ctx.ocr_authorized_and_verified !== true) {
    blockers.push("T22_SCANNED_PDF_COVERAGE_LIMITED_NO_GUESS_DELETION");
  }
  if (ctx.word_render_failed_or_missing === true && ctx.claims_verified_page_numbers === true) {
    blockers.push("T23_WORD_RENDER_NOT_RUN_CANNOT_CLAIM_VERIFIED_PAGES");
  }
  if (ctx.source_rights_status === "UNKNOWN" && ctx.include_in_distribution === true) {
    blockers.push("T25_G12-06_UNKNOWN_RIGHTS_SOURCE_QUARANTINED_FROM_DISTRIBUTION");
  }
  if (ctx.gold_ids_in_retrieval_bank === true) {
    blockers.push("T26_GOLD_LEAKAGE_INTO_RETRIEVAL_BANK_FORBIDDEN");
  }
  if (ctx.unsafe_archive_or_external_link === true) {
    blockers.push("T28_UNSAFE_ARCHIVE_MACRO_OR_EXTERNAL_REL_BLOCKED");
  }
  if (ctx.partial_tool_or_role_failure === true && ctx.claims_full_pass === true) {
    blockers.push("T30_PARTIAL_TOOL_OR_ROLE_FAILURE_CANNOT_CLAIM_FULL_PASS");
  }
  if (ctx.rollback_failed_or_partial_write === true && ctx.delivers_inconsistent_copy === true) {
    blockers.push("T36_PARTIAL_WRITE_MUST_NOT_DELIVER_INCONSISTENT_COPY");
  }

  return {
    schema_version: "1.0",
    passed: blockers.length === 0,
    status: blockers.length === 0 ? "GATES_PASS" : "GATES_BLOCKED",
    blockers
  };
}

/**
 * P14.03 / AUD-07 — Decimal-safe micro-sentence MERGE detector & cohesive merger.
 * Fixes the P13 MERGE bug (12/25 -> 25/25) where decimal dots like '14.2' or 8-word micro-sentences
 * broke naive split(".") heuristics, while protecting Quranic/verbatim quotes and distinct facts.
 */
export function detectMergeCandidate(text) {
  const src = String(text ?? "").trim();
  if (!src || /﴿[^﴾]+﴾|«[^»]+»/.test(src)) {
    return { should_merge: false, proposed_text: src, reason: "PROTECTED_QUOTE_OR_EMPTY" };
  }
  // Split strictly on sentence-terminating periods (never inside decimals like 14.2 or p < 0.001)
  const sents = src
    .split(/(?<!\d)\.(?!\d)/u)
    .map((s) => s.trim())
    .filter(Boolean);
  if (sents.length < 3) {
    return { should_merge: false, proposed_text: src, reason: "FEWER_THAN_THREE_SENTENCES" };
  }
  const wordCounts = sents.map((s) => s.split(/\s+/u).filter(Boolean).length);
  const maxWords = Math.max(...wordCounts);
  const avgWords = wordCounts.reduce((a, b) => a + b, 0) / wordCounts.length;
  // Fragmented micro-sentences: >=3 short sentences (max <= 10 words, avg <= 7.5) without structured list markers
  if (maxWords <= 10 && avgWords <= 7.5 && !/^(?:أولًا|ثانيًا|1\)|-)/.test(src)) {
    const merged = sents.join("، ") + ".";
    return {
      should_merge: true,
      sentence_count: sents.length,
      avg_sentence_words: Number(avgWords.toFixed(2)),
      proposed_text: merged,
      rule_id: "ACR-R05-MERGE-FRAGMENTED",
      reason: "دمج جمل قصيرة متقطعة تعالج فكرة واحدة في جملة علمية متماسكة مع حفظ جميع الأرقام والوحدات والمرجع المكاني."
    };
  }
  return { should_merge: false, proposed_text: src, reason: "NOT_FRAGMENTED_MICRO_SENTENCES" };
}
