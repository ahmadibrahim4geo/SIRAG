/**
 * SIRAG Unified Study-Methods Ledger & Live Capability Discovery Helper (v1.5 / 100% Plan Coverage).
 *
 * Connects:
 *  - 32 canonical SGD/GeoLex study-method, technique, and instrument concepts (+ al-* alias disambiguation)
 *  - Live 128-method discovery registries: knowledge/methodologies/plan-method-index.json (101)
 *    and reports/V2_METHOD_ACCEPTANCE_MATRIX.json (27)
 *  - Dual domain-aware handling for "الأصولي" (systematic-approach in geography vs. definition required outside)
 *  - Analysis-run -> method_ledger mapping for Research mode (no fabricated execution)
 *  - Reverse-match -> review-issue.schema.json converter & Markdown audit table (zero silent deletion)
 *  - Body-evidence methodology section recovery for manuscripts missing a methodology section (A8)
 */

import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");

export const STUDY_METHOD_LEVELS = Object.freeze([
  "design",
  "methodology",
  "technique",
  "data_instrument",
  "software_tool",
]);

export const LEGACY_GEOLEx_ALIASES = Object.freeze({
  "sirag:geolex:al-behavioural-geography": "sirag:geolex:behavioral-approach",
  "sirag:geolex:al-inductive-method": "sirag:geolex:inductive-deductive-reasoning",
  "sirag:geolex:al-quantitative-methods": "sirag:geolex:quantitative-method",
});

const TERM_TO_CANONICAL = [
  { re: /المنهج\s+الوصفي|descriptive\s+(?:method|approach|comparative)/iu, id: "sirag:geolex:descriptive-method", label: "المنهج الوصفي", level: "methodology" },
  { re: /المنهج\s+التاريخي|historical\s+method/iu, id: "sirag:geolex:historical-method", label: "المنهج التاريخي", level: "methodology" },
  { re: /المنهج\s+التحليلي|analytical\s+method/iu, id: "sirag:geolex:analytical-method", label: "المنهج التحليلي", level: "methodology" },
  { re: /المنهج\s+المقارن|comparative\s+method/iu, id: "sirag:geolex:comparative-method", label: "المنهج المقارن", level: "methodology" },
  { re: /المنهج\s+الكمي|quantitative\s+method/iu, id: "sirag:geolex:quantitative-method", label: "المنهج الكمي", level: "methodology" },
  { re: /المنهج\s+الكيفي|المنهج\s+النوعي|qualitative\s+method/iu, id: "sirag:geolex:qualitative-method", label: "المنهج الكيفي (النوعي)", level: "methodology" },
  { re: /المنهج\s+المختلط|mixed\s+methods?/iu, id: "sirag:geolex:mixed-methods", label: "المنهج المختلط", level: "methodology" },
  { re: /دراسة\s+الحالة|case[\s-]study/iu, id: "sirag:geolex:case-study-method", label: "منهج دراسة الحالة", level: "design" },
  { re: /شبه\s+التجريبي|quasi[\s-]experimental/iu, id: "sirag:geolex:quasi-experimental-method", label: "المنهج شبه التجريبي", level: "design" },
  { re: /المنهج\s+التجريبي|experimental\s+(?:method|design)/iu, id: "sirag:geolex:experimental-method", label: "المنهج التجريبي", level: "design" },
  { re: /الاستقرائي|الاستنباطي|inductive|deductive/iu, id: "sirag:geolex:inductive-deductive-reasoning", label: "المنهج الاستقرائي والاستنباطي", level: "methodology" },
  { re: /المنهج\s+الإقليمي|المنهج\s+الاقليمي|regional\s+approach/iu, id: "sirag:geolex:regional-approach", label: "المنهج الإقليمي", level: "methodology" },
  { re: /النُ?ظمي|النسقي|systems?\s+approach/iu, id: "sirag:geolex:systems-approach", label: "المنهج النظمي (النسقي)", level: "methodology" },
  { re: /الإيكولوجي|الايكولوجي|البيئي|ecological\s+approach/iu, id: "sirag:geolex:ecological-approach", label: "المنهج الإيكولوجي (البيئي)", level: "methodology" },
  { re: /السلوكي|behavioral|behavioural/iu, id: "sirag:geolex:behavioral-approach", label: "المنهج السلوكي", level: "methodology" },
  { re: /البنائي|التركيبي|structural\s+approach/iu, id: "sirag:geolex:structural-approach", label: "المنهج البنائي (التركيبي)", level: "methodology" },
  { re: /السببي|التأثيري|التاثيري|causal[\s-]impact|causal\s+approach/iu, id: "sirag:geolex:causal-impact-approach", label: "المنهج السببي (التأثيري)", level: "methodology" },
  { re: /الجيومورفولوجي\s+العملي|process[\s-]based\s+geomorph/iu, id: "sirag:geolex:process-based-geomorphological-approach", label: "المنهج الجيومورفولوجي العملي", level: "methodology" },
  { re: /الجيومورفولوجي|جيومورفولوجيا|geomorpholog/iu, id: "sirag:geolex:geomorphology", label: "الجيومورفولوجيا", level: "methodology" },
  { re: /كشف\s+التغي?ر|مقارنة\s+زمنية|change\s+detection/iu, id: "sirag:geolex:change-detection", label: "كشف التغير", level: "technique" },
  { re: /الكارتوجراف|cartograph/iu, id: "sirag:geolex:cartography", label: "الأسلوب الكارتوجرافي", level: "technique" },
  { re: /الاستشعار\s+عن\s+بُ?عد|remote\s+sensing/iu, id: "sirag:geolex:remote-sensing", label: "الاستشعار عن بعد", level: "technique" },
  { re: /التحليل\s+المكاني|spatial\s+analysis/iu, id: "sirag:geolex:spatial-analysis", label: "التحليل المكاني", level: "technique" },
  { re: /النمذجة\s+(?:والمحاكاة\s+)?المكانية|spatial\s+model/iu, id: "sirag:geolex:spatial-modeling", label: "أسلوب النمذجة والمحاكاة المكانية", level: "technique" },
  { re: /تحليل\s+المضمون|content\s+analysis/iu, id: "sirag:geolex:content-analysis", label: "أسلوب تحليل المضمون والوثائق", level: "technique" },
  { re: /الإحصاء\s+الاستدلالي|الاحصاء\s+الاستدلالي|inferential\s+statistics/iu, id: "sirag:geolex:inferential-statistics", label: "الإحصاء الاستدلالي", level: "technique" },
  { re: /الإحصاء\s+الوصفي|الاحصاء\s+الوصفي|descriptive\s+statistics/iu, id: "sirag:geolex:descriptive-statistics", label: "الإحصاء الوصفي", level: "technique" },
  { re: /الميداني|ميدانية|fieldwork|field\s+study/iu, id: "sirag:geolex:fieldwork", label: "الأسلوب الميداني (الدراسة الميدانية)", level: "technique" },
  { re: /الاستبيان|استبانة|questionnaire/iu, id: "sirag:geolex:questionnaire", label: "الاستبيان", level: "data_instrument" },
  { re: /المقابلة|مقابلات|interview/iu, id: "sirag:geolex:interview", label: "المقابلة", level: "data_instrument" },
  { re: /الملاحظة\s+المباشرة|direct\s+observation/iu, id: "sirag:geolex:direct-observation", label: "الملاحظة المباشرة", level: "data_instrument" },
];

export const CANONICAL_STUDY_METHOD_IDS = Object.freeze([
  "sirag:geolex:systematic-approach",
  "sirag:geolex:regional-approach",
  "sirag:geolex:systems-approach",
  "sirag:geolex:ecological-approach",
  "sirag:geolex:behavioral-approach",
  "sirag:geolex:structural-approach",
  "sirag:geolex:causal-impact-approach",
  "sirag:geolex:process-based-geomorphological-approach",
  "sirag:geolex:geomorphology",
  "sirag:geolex:descriptive-method",
  "sirag:geolex:historical-method",
  "sirag:geolex:analytical-method",
  "sirag:geolex:comparative-method",
  "sirag:geolex:quantitative-method",
  "sirag:geolex:qualitative-method",
  "sirag:geolex:mixed-methods",
  "sirag:geolex:case-study-method",
  "sirag:geolex:experimental-method",
  "sirag:geolex:quasi-experimental-method",
  "sirag:geolex:inductive-deductive-reasoning",
  "sirag:geolex:change-detection",
  "sirag:geolex:cartography",
  "sirag:geolex:remote-sensing",
  "sirag:geolex:spatial-analysis",
  "sirag:geolex:spatial-modeling",
  "sirag:geolex:content-analysis",
  "sirag:geolex:descriptive-statistics",
  "sirag:geolex:inferential-statistics",
  "sirag:geolex:fieldwork",
  "sirag:geolex:questionnaire",
  "sirag:geolex:interview",
  "sirag:geolex:direct-observation",
]);

function isGeographyDiscipline(discipline) {
  const d = String(discipline || "geography").toLowerCase();
  return /(?:geo|جغراف|جيومورف|استشعار|كارتوجراف|تخطيط\s*عمران|مساح|gis|remote\s*sensing|urban|hydrolog|climate|مناخ|هيدرولوج)/iu.test(d);
}

/**
 * Resolve any study-method/technique/instrument label or legacy `al-*` ID to its canonical SGD/GeoLex concept.
 * Implements Plan A5 dual handling for "الأصولي".
 */
export function resolveCanonicalGeolexConcept(termOrId, { discipline = "geography", explicit_definition = null } = {}) {
  const raw = String(termOrId || "").trim();
  if (!raw) return { geolex_concept_id: null, canonical_label: null, requires_definition: false, alias_disambiguated: false };

  if (LEGACY_GEOLEx_ALIASES[raw]) {
    const target = LEGACY_GEOLEx_ALIASES[raw];
    const match = TERM_TO_CANONICAL.find(m => m.id === target);
    return {
      geolex_concept_id: target,
      canonical_label: match?.label || target,
      level: match?.level || "methodology",
      requires_definition: false,
      alias_disambiguated: true,
      replaced_legacy_id: raw,
    };
  }

  if (raw.startsWith("sirag:geolex:")) {
    const match = TERM_TO_CANONICAL.find(m => m.id === raw);
    return {
      geolex_concept_id: raw,
      canonical_label: match?.label || raw,
      level: match?.level || null,
      requires_definition: false,
      alias_disambiguated: false,
    };
  }

  // Plan A5: Dual domain-aware handling for "الأصولي"
  if (/(?:الأصولي|الاصولي|systematic\s+(?:approach|geography))/iu.test(raw)) {
    if (isGeographyDiscipline(discipline)) {
      return {
        geolex_concept_id: "sirag:geolex:systematic-approach",
        canonical_label: "المنهج الأصولي (الموضوعي)",
        level: "methodology",
        requires_definition: false,
        alias_disambiguated: false,
        domain_note: "في الجغرافيا: رُبط افتراضيًا بالمنهج الموضوعي (Systematic) مقابل المنهج الإقليمي مع التحقق من الإجراءات الفعلية.",
      };
    }
    if (explicit_definition && String(explicit_definition).trim()) {
      return {
        geolex_concept_id: null,
        canonical_label: raw,
        level: "methodology",
        requires_definition: false,
        alias_disambiguated: false,
        domain_note: "اعتُمد التعريف الصريح المقدّم من القسم غير الجغرافي.",
      };
    }
    return {
      geolex_concept_id: null,
      canonical_label: raw,
      level: "methodology",
      requires_definition: true,
      alias_disambiguated: false,
      domain_note: "خارج الجغرافيا يُطلب تعريف القسم المعتمد لمصطلح «المنهج الأصولي» قبل الربط المنهجي.",
    };
  }

  for (const entry of TERM_TO_CANONICAL) {
    if (entry.re.test(raw)) {
      return {
        geolex_concept_id: entry.id,
        canonical_label: entry.label,
        level: entry.level,
        requires_definition: false,
        alias_disambiguated: false,
      };
    }
  }
  return { geolex_concept_id: null, canonical_label: raw, requires_definition: false, alias_disambiguated: false };
}

let REGISTRY_CACHE = null;
function loadLiveMethodRegistries() {
  if (!REGISTRY_CACHE) {
    const base = JSON.parse(readFileSync(path.join(ROOT, "knowledge/methodologies/plan-method-index.json"), "utf8"));
    const v2 = JSON.parse(readFileSync(path.join(ROOT, "reports/V2_METHOD_ACCEPTANCE_MATRIX.json"), "utf8"));
    const cov = JSON.parse(readFileSync(path.join(ROOT, "reports/method-index-coverage.json"), "utf8"));
    const covById = new Map();
    const covRows = Array.isArray(cov) ? cov : (cov.entries || cov.methods || cov.results || []);
    for (const r of covRows) {
      if (r?.method_id) covById.set(r.method_id, r.status || r.coverage_status || r.component_status || null);
    }
    REGISTRY_CACHE = {
      base,
      v2,
      baseById: new Map(base.map(r => [r.method_id, r])),
      v2ById: new Map(v2.map(r => [r.method_id, r])),
      covById,
    };
  }
  return REGISTRY_CACHE;
}

/**
 * Query the live 128-method registries (101 base + 27 V2) so agents never invent execution status.
 */
export function lookupLiveMethodStatus(methodIdOrLabel) {
  const q = String(methodIdOrLabel || "").trim().toLowerCase();
  if (!q) return { method_id: null, source_registry: null, implementation_status: "UNLISTED", evidence_tier: null, human_expert_e5_status: null };

  const reg = loadLiveMethodRegistries();

  const v2Hit = reg.v2ById.get(q);
  if (v2Hit) {
    return {
      method_id: v2Hit.method_id,
      family: v2Hit.family,
      source_registry: "reports/V2_METHOD_ACCEPTANCE_MATRIX.json",
      implementation_status: v2Hit.component_status,
      evidence_tier: v2Hit.evidence_tier,
      human_expert_e5_status: v2Hit.human_expert_e5_status,
      status_v14: v2Hit.status_v14,
    };
  }

  let baseHit = reg.baseById.get(q);
  if (!baseHit) {
    baseHit = reg.base.find(r =>
      String(r.name_en || "").toLowerCase() === q ||
      String(r.name_ar || "").toLowerCase() === q
    );
  }
  if (!baseHit && q.length >= 3) {
    baseHit = reg.base.find(r =>
      String(r.method_id || "").toLowerCase().includes(q) ||
      String(r.name_en || "").toLowerCase().includes(q) ||
      String(r.name_ar || "").toLowerCase().includes(q)
    );
  }
  if (baseHit) {
    return {
      method_id: baseHit.method_id,
      family: baseHit.family,
      source_registry: "knowledge/methodologies/plan-method-index.json",
      implementation_status: baseHit.implementation_status || reg.covById.get(baseHit.method_id) || baseHit.component_status || baseHit.status || "PARTIAL_COMPOSITION",
      evidence_tier: null,
      human_expert_e5_status: "NOT_APPLICABLE",
    };
  }

  // Lexical fallback across V2 matrix as well
  if (q.length >= 3) {
    const v2Lex = reg.v2.find(r => String(r.method_id || "").toLowerCase().includes(q));
    if (v2Lex) {
      return {
        method_id: v2Lex.method_id,
        family: v2Lex.family,
        source_registry: "reports/V2_METHOD_ACCEPTANCE_MATRIX.json",
        implementation_status: v2Lex.component_status,
        evidence_tier: v2Lex.evidence_tier,
        human_expert_e5_status: v2Lex.human_expert_e5_status,
        status_v14: v2Lex.status_v14,
      };
    }
  }

  return { method_id: null, source_registry: null, implementation_status: "UNLISTED", evidence_tier: null, human_expert_e5_status: null };
}

/**
 * Map actual `analysis-run` records into `method_ledger` entries for Research mode.
 */
export function buildMethodLedgerFromAnalysisRuns(runs = [], { discipline = "geography" } = {}) {
  if (!Array.isArray(runs)) throw Error("runs array required");
  return runs.filter(Boolean).map((run, idx) => {
    const rawMethod = run.method_id || run.method || run.label || `run-${idx + 1}`;
    const regInfo = lookupLiveMethodStatus(rawMethod);
    const geo = resolveCanonicalGeolexConcept(run.label || run.method_name || rawMethod, { discipline });
    const rawStatus = String(run.status || "NOT_RUN").toUpperCase();
    let ledgerStatus = "غير كافٍ";
    if (rawStatus === "PASS" || rawStatus === "EXECUTED" || rawStatus === "VERIFIED") {
      ledgerStatus = "مثبت من المواد";
    } else if (rawStatus === "USER_REPORTED") {
      ledgerStatus = "أفاد الباحث بتنفيذه";
    } else if (rawStatus === "PLANNED") {
      ledgerStatus = "مخطط";
    }
    const level = run.level && STUDY_METHOD_LEVELS.includes(run.level)
      ? run.level
      : (geo.level || "technique");

    return {
      level,
      canonical_label: geo.canonical_label || String(run.label || rawMethod),
      user_term: String(run.label || run.method_name || rawMethod),
      geolex_concept_id: geo.geolex_concept_id,
      method_id: regInfo.method_id,
      implementation_status: regInfo.implementation_status,
      ...(regInfo.evidence_tier ? { evidence_tier: regInfo.evidence_tier } : {}),
      procedure_summary: String(run.procedure_summary || `تشغيل الطريقة ${rawMethod} (${rawStatus}).`),
      data_and_period: [
        Array.isArray(run.inputs) ? run.inputs.join(", ") : (run.data_source || "غير محددة"),
        run.period || null,
      ].filter(Boolean).join(" | "),
      evidence_ref: String(run.run_id || run.evidence_ref || `analysis-run:${idx + 1}`),
      inference_limits: String(run.inference_limits || (rawStatus === "PASS" ? "مقيد بمدخلات التشغيل وحالة التحقق." : "لم يثبت التنفيذ الكامل؛ لا يُنسب للنتائج المنفذة.")),
      status: ledgerStatus,
    };
  });
}

/**
 * Convert reverse-match findings into strict `core/contracts/review-issue.schema.json` records
 * and a concise Markdown audit table (Plan §5.2).
 */
export function buildMethodAuditArtifacts(reverseMatch = {}) {
  const removals = Array.isArray(reverseMatch.suggested_removals_or_qualifications)
    ? reverseMatch.suggested_removals_or_qualifications
    : [];
  const additions = Array.isArray(reverseMatch.suggested_additions)
    ? reverseMatch.suggested_additions
    : [];

  const reviewIssues = [];
  const tableRows = [
    "| البند | الإجراء المقترح | السند / السبب في المتن |",
    "|---|---|---|",
  ];

  removals.forEach((r, idx) => {
    reviewIssues.push({
      issue_id: `METH-REM-${idx + 1}`,
      severity: ["CRITICAL", "MAJOR", "MINOR", "INFO"].includes(r.review_issue_severity) ? r.review_issue_severity : "MAJOR",
      category: "methodology",
      locator: r.locator || "document:methodology",
      original: r.label || null,
      suggestion: r.requires_definition
        ? "طلب تعريف القسم المعتمد قبل الربط المنهجي"
        : "تقييد/تعديل التسمية أو الحذف بعد موافقة الباحث (صفر حذف صامت)",
      explanation: r.reason || null,
      evidence: r.locator || null,
      confidence: "HIGH",
      status: "FAIL",
      edit_action: "remove_or_qualify_suggested",
      requires_author_approval: true,
    });
    tableRows.push(`| **${r.label}** | ${r.requires_definition ? "طلب تعريف قبل الربط" : "تعديل/تقييد أو اقتراح حذف"} | ${r.reason} (${r.locator}) |`);
  });

  additions.forEach((a, idx) => {
    reviewIssues.push({
      issue_id: `METH-ADD-${idx + 1}`,
      severity: ["CRITICAL", "MAJOR", "MINOR", "INFO"].includes(a.review_issue_severity) ? a.review_issue_severity : "MAJOR",
      category: "methodology",
      locator: a.body_locator || "document:body",
      original: null,
      suggestion: `إضافة «${a.label}» إلى قسم المناهج (${a.target_locator || "methodology"})`,
      explanation: a.reason || null,
      evidence: a.body_locator || null,
      confidence: "HIGH",
      status: "PARTIAL",
      edit_action: "add_suggested",
      requires_author_approval: true,
    });
    tableRows.push(`| **${a.label}** | اقتراح إضافة | ${a.reason} |`);
  });

  return {
    review_issues: reviewIssues,
    audit_table_markdown: tableRows.length > 2 ? tableRows.join("\n") : "",
    silent_deletion: false,
  };
}

/**
 * Bridge `examiner.mjs` `method_reverse_match.review_issues` into `advisory-session.mjs:recordIssue()`
 * schema (`Mix` `science` <-> `advisory-session` `methodology`) with zero silent deletion and zero throw.
 */
export function importMethodReviewIssuesToSession(session, reviewIssues = [], recordIssueFn) {
  if (typeof recordIssueFn !== "function") throw Error("recordIssueFn required");
  let nextSession = session;
  const importedIds = [];
  for (const issue of (Array.isArray(reviewIssues) ? reviewIssues : [])) {
    if (!issue || typeof issue !== "object") continue;
    const mapped = {
      id: String(issue.issue_id || `METH-${importedIds.length + 1}`),
      category: "methodology",
      locator: String(issue.locator || "document:methodology"),
      classification: issue.edit_action === "add_suggested" ? "missing" : "conflict",
      original: String(issue.original || issue.locator || "قسم المناهج والأساليب"),
      proposed: String(issue.suggestion || "مراجعة وتحديث قسم المناهج بعد موافقة الباحث"),
      explanation: String(issue.explanation || "ملاحظة مطابقة عكسية لقسم المناهج والأساليب"),
      severity: issue.severity || "MAJOR",
      requires_author_approval: true,
    };
    nextSession = recordIssueFn(nextSession, mapped);
    importedIds.push(mapped.id);
  }
  return { session: nextSession, imported_count: importedIds.length, imported_ids: importedIds, silent_deletion: false };
}

/**
 * Recover a proposed evidence-backed methodology section when a manuscript completely omits one (Plan A8).
 */
export function draftRecoveredMethodologySection(docMap, { discipline = "geography", locale = "ar" } = {}) {
  const isAr = String(locale || "ar").toLowerCase().startsWith("ar");
  const bodyParas = (docMap?.paragraphs || []).filter(p => !p.is_heading && p.section !== "references");
  const detectors = [
    { re: /(?:كشف\s+التغي?ر|مقارنة\s+زمنية|change\s+detection|temporal\s+comparison)/iu, level: "technique", label: "أسلوب المقارنة الزمنية وكشف التغير" },
    { re: /(?:landsat|sentinel|\bndvi\b|\bndbi\b|مرئيات\s+فضائية|صور\s+فضائية|remote\s+sensing)/iu, level: "technique", label: "أسلوب الاستشعار عن بعد" },
    { re: /(?:gis|arcgis|qgis|حرم\s+مكاني|تحليل\s+طبقي|تحليل\s+شبكي|الجار\s+الأقرب|overlay|buffer|spatial\s+analysis)/iu, level: "technique", label: "أسلوب نظم المعلومات الجغرافية والتحليل المكاني" },
    { re: /(?:خريطة\s*\d+|خرائط\s+توزيعية|الكارتوجراف|choropleth|\bmap\s*\d+)/iu, level: "technique", label: "الأسلوب الكارتوجرافي" },
    { re: /(?:النسب[ةه]\s+المئوية|معدل\s+التغي?ر|متوسط\s+نصيب|الانحراف\s+المعياري|descriptive\s+statistics)/iu, level: "technique", label: "الأسلوب الإحصائي الوصفي" },
    { re: /(?:moran|gwr|anova|pearson|spearman|regression|انحدار|معامل\s+الارتباط|دلالة\s+إحصائية|p\s*[<>=])/iu, level: "technique", label: "الأسلوب الإحصائي الاستدلالي والنمذجة" },
    { re: /(?:تحليل\s+المضمون|تشريعات|قوانين|تقارير\s+رسمية|خطط\s+عمرانية|content\s+analysis)/iu, level: "technique", label: "أسلوب تحليل المضمون والوثائق" },
    { re: /(?:ca-markov|\bahp\b|\bmcda\b|ملاءمة\s+مكانية|تنبؤ\s+مكاني|spatial\s+model)/iu, level: "technique", label: "أسلوب النمذجة والمحاكاة المكانية" },
    { re: /(?:زيارة\s+ميدانية|دراسة\s+ميدانية|ملاحظة\s+مباشرة|fieldwork)/iu, level: "technique", label: "الأسلوب الميداني" },
    { re: /(?:استبيان|استبانة|questionnaire)/iu, level: "data_instrument", label: "الاستبيان" },
    { re: /(?:مقابلات|مقابلة|interview)/iu, level: "data_instrument", label: "المقابلة" },
    { re: /(?:تعدادات|تعداد\s+عام|الجهاز\s+المركزي|census)/iu, level: "data_instrument", label: "التعدادات الرسمية" },
    { re: /(?:arcgis|qgis|erdas|envi|google\s*earth|excel|spss|\bpython\b)/iu, level: "software_tool", label: "الأدوات البرمجية المرصودة في المتن" },
  ];

  const ledger = [];
  for (const d of detectors) {
    const hit = bodyParas.find(p => d.re.test(p.text));
    if (!hit) continue;
    const geo = resolveCanonicalGeolexConcept(d.label, { discipline });
    const reg = lookupLiveMethodStatus(d.label);
    const swMatch = d.level === "software_tool"
      ? [...new Set(bodyParas.flatMap(p => (p.text.match(/arcgis(?:\s*pro|\s*[\d.]+)?|qgis|erdas|envi|google\s*earth(?:\s*pro)?|ms\s*excel|excel|spss|python/giu) || [])))]
      : null;
    ledger.push({
      level: d.level,
      canonical_label: swMatch?.length ? swMatch.join("، ") : d.label,
      user_term: swMatch?.length ? swMatch.join("، ") : d.label,
      geolex_concept_id: geo.geolex_concept_id,
      method_id: reg.method_id,
      implementation_status: reg.implementation_status,
      procedure_summary: hit.text.slice(0, 140),
      data_and_period: "مستخلص من المتن — يُراجع التواريخ والعينة",
      evidence_ref: hit.locator,
      inference_limits: "مقترح مستخلص تلقائيًا من المتن؛ يتطلب مراجعة واعتماد الباحث.",
      status: "مثبت من المواد",
      edit_action: "add_suggested",
    });
  }

  const hasInst = ledger.some(x => x.level === "data_instrument");
  const heading = isAr
    ? (hasInst ? "مناهج وأساليب وأدوات الدراسة" : "مناهج وأساليب الدراسة")
    : (hasInst ? "Research Methodology, Techniques, and Instruments" : "Research Methodology and Techniques");

  const techList = ledger.filter(x => x.level === "technique");
  const instList = ledger.filter(x => x.level === "data_instrument");
  const swList = ledger.filter(x => x.level === "software_tool");

  const parts = [];
  if (isAr) {
    if (techList.length) parts.push(`اعتمدت الدراسة (وفق ما هو مثبت في المتن) على: ${techList.map(x => `${x.canonical_label} [${x.evidence_ref}]`).join("، و")}.`);
    if (instList.length) parts.push(`واستندت في جمع البيانات إلى الأدوات والمصادر الآتية: ${instList.map(x => `${x.canonical_label} [${x.evidence_ref}]`).join("، و")}.`);
    if (swList.length) parts.push(`ونُفذت المعالجة باستخدام الأدوات البرمجية الآتية (بوصفها أدوات تنفيذ لا مناهج): ${swList.map(x => x.canonical_label).join("، و")}.`);
    if (!parts.length) parts.push("لم تُرصد إجراءات أو أدوات كافية في المتن لبناء قسم مناهج موثق؛ يُطلب تزويد سِراج بالإجراءات الفعلية.");
  } else {
    if (techList.length) parts.push(`Based on body evidence, the study employed: ${techList.map(x => `${x.canonical_label} [${x.evidence_ref}]`).join(", ")}.`);
    if (instList.length) parts.push(`Data collection relied on: ${instList.map(x => `${x.canonical_label} [${x.evidence_ref}]`).join(", ")}.`);
    if (swList.length) parts.push(`Processing used software tools (not methodologies): ${swList.map(x => x.canonical_label).join(", ")}.`);
    if (!parts.length) parts.push("Insufficient body evidence detected to draft a grounded methodology section; author input required.");
  }

  return {
    status: ledger.length ? "PROPOSED_FROM_BODY_EVIDENCE" : "INSUFFICIENT_BODY_EVIDENCE",
    heading,
    text: parts.join(" "),
    method_ledger: ledger,
  };
}
