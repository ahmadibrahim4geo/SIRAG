/**
 * SIRAG v4.3.0 — Standalone Plan Mode Engine (Research Blueprint) & Research Mode Handoff.
 *
 * Powers both standalone `Plan` (`سراج خطة` / `SIRAG Plan`) and the mandatory first phase
 * of `Research` (`وضع الباحث` / `سراج بحث` / `SIRAG Research`):
 *   1. Identity & bounds (title, alternatives, problem, objectives, AOI, period)
 *   2. Interactive outline & page budget (versioned revisions until researcher approves)
 *   3. Objective -> Data -> Method -> Output -> Validation feasibility matrix
 *   4. Data & source strategy (local_only | online_free_authorized | hybrid | literature_only)
 *   5. Co-produced visuals matrix (researcher_owned placeholders vs SIRAG measured/licensed/conceptual vs excluded)
 *   6. Clean handoff either to standalone plan export OR directly into `Research + Mix Production`
 */
import { createHash } from "node:crypto";
import { outlineSections } from "./academic-product.mjs";
import { compileMixPlan } from "./mix-planner.mjs";
import { compileActivationLedger } from "./skill-control-plane.mjs";
import { resolveResearchStageIntegrations } from "./integration-bridge.mjs";
import { buildMethodLedgerFromAnalysisRuns, lookupLiveMethodStatus, resolveCanonicalGeolexConcept } from "./method-ledger.mjs";

export const BLUEPRINT_KINDS = Object.freeze([
  "paper",
  "thesis-proposal",
  "scientific-report",
  "chapter",
  "literature-review",
]);

export const ENTRY_STATES = Object.freeze(["idea", "proposal", "manuscript", "notes"]);

export const BLUEPRINT_DEPTHS = Object.freeze(["quick-plan", "full-blueprint"]);

export const DATA_STRATEGIES = Object.freeze([
  "local_only",
  "online_free_authorized",
  "hybrid",
  "literature_only",
]);

export const VISUAL_OWNERS = Object.freeze([
  "researcher_owned",
  "sirag_measured",
  "sirag_licensed_photo",
  "sirag_conceptual_diagram",
  "excluded",
]);

function digestObject(obj) {
  return createHash("sha256").update(JSON.stringify(obj)).digest("hex");
}

function normalizeVisualPlan(items = []) {
  if (!Array.isArray(items)) throw Error("visual_plan must be an array");
  const seen = new Set();
  return items.map((item, idx) => {
    const id = String(item?.id || `VIS-${String(idx + 1).padStart(2, "0")}`).trim();
    if (!id || seen.has(id)) throw Error(`Duplicate or invalid visual ID: ${id}`);
    seen.add(id);
    const owner = String(item?.owner || "researcher_owned");
    if (!VISUAL_OWNERS.includes(owner)) throw Error(`Unsupported visual owner: ${owner}`);
    const kind = String(item?.kind || "map").toLowerCase();
    const title = String(item?.title || "").trim();
    if (!title) throw Error(`Visual ${id} requires a title`);
    const tierMap = {
      researcher_owned: "RESEARCHER_PLACEHOLDER",
      sirag_measured: "MEASURED",
      sirag_licensed_photo: "LICENSED_PHOTO",
      sirag_conceptual_diagram: "AI_CONCEPTUAL_ILLUSTRATION",
      excluded: "EXCLUDED",
    };
    return {
      id,
      kind,
      title,
      section_id: item.section_id || null,
      objective_id: item.objective_id || null,
      owner,
      visual_tier: item.visual_tier || tierMap[owner],
      placeholder_reserved: owner === "researcher_owned",
      suggested_specs: item.suggested_specs || null,
      source_note: item.source_note || null,
      status: owner === "excluded" ? "EXCLUDED" : (owner === "researcher_owned" ? "PLACEHOLDER_RESERVED" : "PLANNED"),
    };
  });
}

function normalizeObjectiveMatrix(objectives = [], dataStrategy = "local_only") {
  if (!Array.isArray(objectives)) throw Error("objectives must be an array");
  const risks = [];
  const matrix = objectives.map((obj, idx) => {
    const id = String(obj?.id || `OBJ-${String(idx + 1).padStart(2, "0")}`).trim();
    const text = String(obj?.text || "").trim();
    if (!text) throw Error(`Objective ${id} requires text`);
    const dataNeed = obj?.data_source || null;
    const method = obj?.method || null;
    const output = obj?.expected_output || null;
    const validation = obj?.validation || null;
    const missing = [];
    if (!dataNeed && dataStrategy !== "literature_only") missing.push("data_source");
    if (!method) missing.push("method");
    if (!output) missing.push("expected_output");
    if (missing.length) {
      risks.push({
        objective_id: id,
        severity: "WARNING",
        code: "INCOMPLETE_OBJECTIVE_CHAIN",
        missing,
        remedy: "Specify missing data source, method, or validation before empirical drafting.",
      });
    }
    const asList = (v) => (Array.isArray(v) ? v.map(x => String(x).trim()).filter(Boolean) : (v ? [String(v).trim()].filter(Boolean) : []));
    return {
      objective_id: id,
      text,
      question: obj?.question || null,
      indicator: obj?.indicator || null,
      unit: obj?.unit || null,
      denominator: obj?.denominator || null,
      period: obj?.period || null,
      aoi: obj?.aoi || null,
      crs: obj?.crs || null,
      resolution_or_scale: obj?.resolution_or_scale || null,
      data_source: dataNeed,
      method,
      study_design: obj?.study_design ? String(obj.study_design).trim() : null,
      methodology: obj?.methodology ? String(obj.methodology).trim() : null,
      techniques: asList(obj?.techniques),
      data_instruments: asList(obj?.data_instruments),
      software_tools: asList(obj?.software_tools),
      method_alternatives: Array.isArray(obj?.method_alternatives) ? obj.method_alternatives : [],
      missing_data_fallback: obj?.missing_data_fallback || null,
      expected_output: output,
      validation,
      readiness: missing.length === 0 ? "FEASIBLE_SPECIFIED" : "NEEDS_PREREQUISITE",
    };
  });
  return { matrix, risks };
}

function defaultOutlineForKind(kind, locale) {
  const isAr = String(locale || "ar").toLowerCase().startsWith("ar");
  if (kind === "literature-review") {
    return isAr
      ? [
          { id: "sec-1", title: "المقدمة وإشكالية المراجعة", level: 1 },
          { id: "sec-2", title: "استراتيجية البحث ومعايير الإدراج والاستبعاد", level: 1 },
          { id: "sec-3", title: "التركيب المقارن للدراسات السابقة", level: 1 },
          { id: "sec-4", title: "الفجوات البحثية والاتجاهات المستقبلية", level: 1 },
          { id: "sec-5", title: "المراجع", level: 1 },
        ]
      : [
          { id: "sec-1", title: "Introduction & Review Scope", level: 1 },
          { id: "sec-2", title: "Search Strategy & Eligibility Criteria", level: 1 },
          { id: "sec-3", title: "Comparative Thematic Synthesis", level: 1 },
          { id: "sec-4", title: "Research Gaps & Future Directions", level: 1 },
          { id: "sec-5", title: "References", level: 1 },
        ];
  }
  if (kind === "chapter") {
    return isAr
      ? [
          { id: "sec-1", title: "تمهيد الفصل وصلته بهيكل الرسالة", level: 1 },
          { id: "sec-2", title: "الإطار المنهجي والبيانات", level: 1 },
          { id: "sec-3", title: "التحليل والنتائج", level: 1 },
          { id: "sec-4", title: "خلاصة الفصل", level: 1 },
        ]
      : [
          { id: "sec-1", title: "Chapter Introduction & Thesis Alignment", level: 1 },
          { id: "sec-2", title: "Methods & Data", level: 1 },
          { id: "sec-3", title: "Analysis & Findings", level: 1 },
          { id: "sec-4", title: "Chapter Summary", level: 1 },
        ];
  }
  return isAr
    ? [
        { id: "sec-1", title: "المقدمة والإشكالية والأهداف", level: 1 },
        { id: "sec-2", title: "الدراسات السابقة والفجوة البحثية", level: 1 },
        { id: "sec-3", title: "منطقة الدراسة والبيانات والمنهجية", level: 1 },
        { id: "sec-4", title: "النتائج والتحليل", level: 1 },
        { id: "sec-5", title: "المناقشة والقيود العلمية", level: 1 },
        { id: "sec-6", title: "الخاتمة والتوصيات", level: 1 },
        { id: "sec-7", title: "المراجع", level: 1 },
      ]
    : [
        { id: "sec-1", title: "Introduction, Problem & Objectives", level: 1 },
        { id: "sec-2", title: "Literature Review & Research Gap", level: 1 },
        { id: "sec-3", title: "Study Area, Data & Methodology", level: 1 },
        { id: "sec-4", title: "Results & Analysis", level: 1 },
        { id: "sec-5", title: "Discussion & Limitations", level: 1 },
        { id: "sec-6", title: "Conclusion & Recommendations", level: 1 },
        { id: "sec-7", title: "References", level: 1 },
      ];
}

function finalizeBlueprintHash(bp) {
  const { blueprint_sha256: _ignored, approved_blueprint_sha256: _app, ...hashable } = bp;
  return digestObject(hashable);
}

/**
 * Create a structured 6-component Research Blueprint for standalone `Plan` mode or `Research` phase 1.
 */
export function createResearchBlueprint(spec = {}) {
  const title = String(spec.title || "").trim();
  if (!title) throw Error("Research blueprint title is required");
  const kind = String(spec.kind || "paper");
  if (!BLUEPRINT_KINDS.includes(kind)) throw Error(`Unsupported blueprint kind: ${kind}`);
  const depth = String(spec.depth || "full-blueprint");
  if (!BLUEPRINT_DEPTHS.includes(depth)) throw Error(`Unsupported blueprint depth: ${depth}`);
  const locale = String(spec.locale || "ar");
  const dataStrategy = String(spec.data_strategy || "local_only");
  if (!DATA_STRATEGIES.includes(dataStrategy)) throw Error(`Unsupported data_strategy: ${dataStrategy}`);

  const sections = outlineSections(spec.sections?.length ? spec.sections : defaultOutlineForKind(kind, locale));
  const { matrix, risks } = normalizeObjectiveMatrix(spec.objectives || [], dataStrategy);
  const visualPlan = normalizeVisualPlan(spec.visual_plan || []);

  const entryState = spec.entry_state || "idea";
  if (!ENTRY_STATES.includes(entryState)) throw Error(`Unsupported entry_state: ${entryState}`);
  const argumentMap = Array.isArray(spec.argument_map)
    ? spec.argument_map.map((row, idx) => ({
        section_id: row?.section_id || `sec-${idx + 1}`,
        claim_goal: String(row?.claim_goal || "").trim(),
        available_evidence: Array.isArray(row?.available_evidence) ? row.available_evidence : [],
        missing_evidence: Array.isArray(row?.missing_evidence) ? row.missing_evidence : [],
      }))
    : [];
  const competingHypotheses = Array.isArray(spec.competing_hypotheses)
    ? spec.competing_hypotheses.map((h, idx) => ({
        id: String(h?.id || `HYP-${idx + 1}`).trim(),
        statement: String(h?.statement || "").trim(),
        distinguishing_requirement: h?.distinguishing_requirement || null,
        status: h?.status || "OPEN",
      }))
    : [];

  const bp = {
    schema_version: "1.0",
    mode: "plan",
    kind,
    depth,
    entry_state: entryState,
    locale,
    revision: 1,
    status: "DRAFT_PENDING_APPROVAL",
    identity: {
      title,
      title_alternatives: Array.isArray(spec.title_alternatives) ? spec.title_alternatives.slice(0, 3) : [],
      problem: String(spec.problem || "").trim() || null,
      questions: Array.isArray(spec.questions) ? spec.questions : [],
      aoi: spec.aoi || null,
      period: spec.period || null,
      crs: spec.crs || null,
      methodology_summary: spec.methodology_summary || null,
    },
    outline: sections,
    page_budget: spec.page_budget || {
      target_pages: spec.target_pages || null,
      distribution_status: spec.target_pages ? "TARGET_DECLARED" : "UNSPECIFIED",
    },
    objective_matrix: matrix,
    argument_map: argumentMap,
    competing_hypotheses: competingHypotheses,
    data_strategy: {
      policy: dataStrategy,
      source_folder: spec.source_folder || null,
      network_required: dataStrategy === "online_free_authorized" || dataStrategy === "hybrid",
      network_approved: spec.network_approved === true,
    },
    visual_plan: visualPlan,
    risks_and_feasibility: risks,
    revision_history: [{ revision: 1, action: "created", note: spec.note || "Initial blueprint draft" }],
    approved_at: null,
    approved_blueprint_sha256: null,
    next_actions: [
      "revise_outline_or_visuals",
      "approve_and_export_plan_only",
      "approve_and_handoff_to_research_mode",
    ],
  };
  bp.blueprint_sha256 = finalizeBlueprintHash(bp);
  return bp;
}

/**
 * Revise an existing blueprint; automatically increments revision and invalidates any prior approval.
 */
export function reviseBlueprintOutline(blueprint, updates = {}) {
  if (!blueprint || blueprint.schema_version !== "1.0") throw Error("Valid research blueprint required");
  const next = structuredClone(blueprint);
  next.revision = (next.revision || 1) + 1;
  next.status = "DRAFT_PENDING_APPROVAL";
  next.approved_at = null;
  next.approved_blueprint_sha256 = null;

  if (updates.title) next.identity.title = String(updates.title).trim();
  if (updates.aoi !== undefined) next.identity.aoi = updates.aoi;
  if (updates.period !== undefined) next.identity.period = updates.period;
  if (updates.crs !== undefined) next.identity.crs = updates.crs;
  if (updates.sections) next.outline = outlineSections(updates.sections);
  if (updates.argument_map) next.argument_map = updates.argument_map;
  if (updates.competing_hypotheses) next.competing_hypotheses = updates.competing_hypotheses;
  if (updates.data_strategy) {
    if (!DATA_STRATEGIES.includes(updates.data_strategy)) throw Error(`Unsupported data_strategy: ${updates.data_strategy}`);
    next.data_strategy.policy = updates.data_strategy;
    next.data_strategy.network_required = updates.data_strategy === "online_free_authorized" || updates.data_strategy === "hybrid";
  }
  if (updates.source_folder !== undefined) next.data_strategy.source_folder = updates.source_folder;
  if (updates.network_approved !== undefined) next.data_strategy.network_approved = Boolean(updates.network_approved);
  if (updates.visual_plan) next.visual_plan = normalizeVisualPlan(updates.visual_plan);
  if (updates.objectives) {
    const { matrix, risks } = normalizeObjectiveMatrix(updates.objectives, next.data_strategy.policy);
    next.objective_matrix = matrix;
    next.risks_and_feasibility = risks;
  }
  next.revision_history.push({
    revision: next.revision,
    action: "revised",
    note: String(updates.note || "Researcher requested blueprint revision"),
  });
  next.blueprint_sha256 = finalizeBlueprintHash(next);
  return next;
}

/**
 * Explicitly approve a research blueprint version, binding approval to its exact SHA-256 digest.
 */
export function approveResearchBlueprint(blueprint, { approver = "researcher", decision_note = "" } = {}) {
  if (!blueprint || blueprint.schema_version !== "1.0") throw Error("Valid research blueprint required");
  const expected = finalizeBlueprintHash(blueprint);
  if (blueprint.blueprint_sha256 !== expected) {
    throw Error("Blueprint digest mismatch; re-validate before approving");
  }
  const next = structuredClone(blueprint);
  next.status = "APPROVED";
  next.approved_at = new Date().toISOString();
  next.revision_history.push({
    revision: next.revision,
    action: "approved",
    approver,
    note: decision_note || "Blueprint approved by researcher",
  });
  next.blueprint_sha256 = finalizeBlueprintHash(next);
  next.approved_blueprint_sha256 = next.blueprint_sha256;
  return next;
}

/**
 * Hand off an approved `Plan` blueprint directly into `Research` mode + auto-compiled `Mix` production plan.
 * Fails closed if the blueprint has not been approved or was modified after approval.
 */
export function handOffBlueprintToResearch(blueprint, options = {}) {
  if (!blueprint || blueprint.status !== "APPROVED" || !blueprint.approved_blueprint_sha256) {
    throw Error("Blueprint must be explicitly APPROVED before handing off to Research execution");
  }
  const currentHash = finalizeBlueprintHash(blueprint);
  if (currentHash !== blueprint.approved_blueprint_sha256) {
    throw Error("Blueprint changed after approval; re-approval required before execution");
  }

  const diaMode = options.diacritization_mode || "D0";
  const includeTranslation = options.translation_mode && options.translation_mode !== "none";
  const alwaysOnMixCats = [
    "spelling",
    "grammar",
    "punctuation",
    "style",
    "redundancy",
    "scientific_hedging",
    "contradiction",
    "sources",
    "science",
    "self_critique_re",
    "structure",
    "numbering",
    "formatting",
  ];
  const selectedCats = [
    ...alwaysOnMixCats,
    ...(diaMode !== "D0" ? ["diacritization"] : []),
    ...(includeTranslation ? ["translation"] : []),
    ...(blueprint.visual_plan.some(v => v.kind === "map" && v.owner !== "excluded") ? ["maps"] : []),
    ...(blueprint.visual_plan.some(v => ["table", "chart"].includes(v.kind) && v.owner !== "excluded") ? ["statistics"] : []),
  ];

  const networkPolicy = blueprint.data_strategy.network_approved ? "ALLOW" : "DENY";
  const mixPlan = compileMixPlan(
    {
      preset: "research-creation-full",
      selected_categories: selectedCats,
      single_select: {
        diacritization_mode: diaMode,
        alkp_mode: options.alkp_mode || "STANDARD",
        write_mode: "apply",
        deliverable_profile: options.deliverable_profile || "clean-revised-copy",
      },
      source_sha256: blueprint.approved_blueprint_sha256,
    },
    { network_policy: networkPolicy }
  );

  if (!mixPlan.valid) {
    throw Error(`Compiled Research Mix plan failed conflict guard: ${JSON.stringify(mixPlan.conflicts)}`);
  }

  const activationLedger = compileActivationLedger("research", {
    opt_in_selections: {
      diacritization_mode: diaMode,
      translation_mode: options.translation_mode || "none",
      data_strategy: blueprint.data_strategy.policy,
      deliverable_profile: options.deliverable_profile || "clean-revised-copy",
    },
  });

  const stageIntegrations = resolveResearchStageIntegrations(blueprint, options);
  activationLedger.stage_integrations = stageIntegrations;

  // Record the completed Plan phase receipt directly into the Research handoff
  const initialReceipts = [
    {
      stage_id: "plan_approval",
      ledger_sha256: activationLedger.ledger_sha256,
      mode_id: "research",
      status: "EXECUTED_PASS",
      evidence_ref: `blueprint:${blueprint.approved_blueprint_sha256}`,
    },
  ];

  const researcherPlaceholders = blueprint.visual_plan.filter(v => v.owner === "researcher_owned");
  const siragVisuals = blueprint.visual_plan.filter(v => v.owner.startsWith("sirag_"));

  const plannedMethodology = draftPlannedMethodologySection(
    { locale: blueprint.locale, identity: blueprint.identity, objective_matrix: blueprint.objective_matrix, data_strategy: blueprint.data_strategy },
    { locale: blueprint.locale },
  );
  return {
    schema_version: "1.0",
    status: "HANDOFF_READY",
    target_mode: "research",
    approved_blueprint_sha256: blueprint.approved_blueprint_sha256,
    blueprint_revision: blueprint.revision,
    outline: structuredClone(blueprint.outline),
    objective_matrix: structuredClone(blueprint.objective_matrix),
    planned_method_ledger: plannedMethodology.method_ledger,
    data_strategy: structuredClone(blueprint.data_strategy),
    researcher_placeholders: researcherPlaceholders,
    sirag_visuals: siragVisuals,
    visual_counts: {
      produced_visuals_count: 0,
      planned_sirag_visuals_count: siragVisuals.length,
      researcher_reserved_placeholders_count: researcherPlaceholders.length,
      placeholders_excluded_from_produced: true,
    },
    mix_plan: mixPlan,
    activation_ledger: activationLedger,
    stage_integrations: stageIntegrations,
    initial_receipts: initialReceipts,
    project_folder_layout: [
      "Raw_Data",
      "Sources",
      "Analysis",
      "Visuals",
      "Drafts",
      "Final_Deliverables",
      "QA_Reports",
    ],
  };
}

/**
 * Targeted gate invalidation (ح02): computes which downstream checks must be re-run
 * when a blueprint's period, unit, AOI, CRS, outline, objectives, data strategy, or visuals change.
 */
export function invalidateAffectedBlueprintGates(previousBlueprint, revisedBlueprint) {
  if (!previousBlueprint || !revisedBlueprint) throw Error("Both previous and revised blueprints required");
  const changedFields = [];
  const invalidatedGates = new Set();
  const preservedGates = new Set(["plan_approval", "data_and_evidence_gate", "visuals_coproduction_gate", "evidence_bound_drafting", "assembly_and_delivery_qa"]);

  const mark = (field, gates) => {
    changedFields.push(field);
    for (const g of gates) {
      invalidatedGates.add(g);
      preservedGates.delete(g);
    }
  };

  if (previousBlueprint.identity?.period !== revisedBlueprint.identity?.period) {
    mark("identity.period", ["plan_approval", "data_and_evidence_gate", "evidence_bound_drafting"]);
  }
  if (previousBlueprint.identity?.aoi !== revisedBlueprint.identity?.aoi || previousBlueprint.identity?.crs !== revisedBlueprint.identity?.crs) {
    mark("identity.aoi_or_crs", ["plan_approval", "data_and_evidence_gate", "visuals_coproduction_gate"]);
  }
  if (JSON.stringify(previousBlueprint.outline) !== JSON.stringify(revisedBlueprint.outline)) {
    mark("outline", ["plan_approval", "evidence_bound_drafting", "assembly_and_delivery_qa"]);
  }
  if (JSON.stringify(previousBlueprint.objective_matrix) !== JSON.stringify(revisedBlueprint.objective_matrix)) {
    mark("objective_matrix", ["plan_approval", "data_and_evidence_gate", "evidence_bound_drafting"]);
  }
  if (JSON.stringify(previousBlueprint.data_strategy) !== JSON.stringify(revisedBlueprint.data_strategy)) {
    mark("data_strategy", ["plan_approval", "data_and_evidence_gate"]);
  }
  if (JSON.stringify(previousBlueprint.visual_plan) !== JSON.stringify(revisedBlueprint.visual_plan)) {
    mark("visual_plan", ["plan_approval", "visuals_coproduction_gate", "assembly_and_delivery_qa"]);
  }

  return {
    previous_sha256: previousBlueprint.blueprint_sha256 ?? null,
    revised_sha256: revisedBlueprint.blueprint_sha256 ?? null,
    reapproval_required: changedFields.length > 0,
    changed_fields: changedFields,
    invalidated_gates: [...invalidatedGates],
    preserved_gates: [...preservedGates],
  };
}

/**
 * Deep Research — Socratic Question Refinement & INSIGHT collection for `Guided` / `Plan` / `Research`.
 * Asks 1–3 high-impact clarifying questions ONLY for missing scientific/geographic dimensions;
 * returns QUESTION_READY_FOR_PLAN immediately when the researcher's question is already mature.
 */
export function buildSocraticRefinementState({
  raw_idea,
  locale = "ar",
  existing_insights = [],
  aoi = null,
  period = null,
  variable = null,
  method_hint = null,
  data_hint = null,
} = {}) {
  const idea = String(raw_idea || "").trim();
  if (!idea) throw Error("raw_idea required for Socratic refinement");
  const isAr = String(locale || "ar").toLowerCase().startsWith("ar");
  const checks = [
    {
      dim: "variable_and_outcome",
      present: Boolean(variable && String(variable).trim()),
      q_ar: "ما المتغير الأساسي أو الظاهرة المراد قياسها بدقة (مع الوحدة أو المقام إن وجد)؟",
      q_en: "What exact primary variable or phenomenon are you measuring (including units/denominator if applicable)?",
    },
    {
      dim: "aoi_and_scale",
      present: Boolean(aoi && String(aoi).trim()),
      q_ar: "ما الحدود المكانية الدقيقة لمنطقة الدراسة (AOI) والمقياس المكاني المستهدف؟",
      q_en: "What is the exact Area of Interest (AOI) and spatial scale?",
    },
    {
      dim: "temporal_period",
      present: Boolean(period && String(period).trim()),
      q_ar: "ما الفترة الزمنية المستهدفة للتحليل أو المقارنة؟",
      q_en: "What temporal period or comparison window does the study cover?",
    },
    {
      dim: "data_and_corpus",
      present: Boolean(data_hint && String(data_hint).trim()),
      q_ar: "هل تتوفر لديك بيانات محلية أو مراجع في مجلد المشروع أم نعتمد خطة اكتشاف مصادر مفتوحة مأذونة؟",
      q_en: "Do you already have local data/references in your project folder, or should we plan authorized open-source discovery?",
    },
    {
      dim: "method_and_validation",
      present: Boolean(method_hint && String(method_hint).trim()),
      q_ar: "هل تفضّل منهجية تحليل محددة أم نعرض بديلين منهجيين مع معيار التحقق لكل منهما؟",
      q_en: "Do you have a preferred analytical method, or should we compare two candidate methods with validation criteria?",
    },
  ];

  const missing = checks.filter(c => !c.present);
  const insights = (Array.isArray(existing_insights) ? existing_insights : [])
    .filter(x => x && String(x.statement || x).trim())
    .map((x, idx) => ({
      id: x.id || `INSIGHT-${String(idx + 1).padStart(2, "0")}`,
      statement: String(x.statement || x).trim(),
      source: x.source || "researcher_dialogue",
    }));

  const nextQuestions = missing.slice(0, 3).map((m, idx) => ({
    order: idx + 1,
    dimension: m.dim,
    question: isAr ? m.q_ar : m.q_en,
  }));

  return {
    schema_version: "1.0",
    raw_idea: idea,
    locale: isAr ? "ar" : "en",
    status: missing.length === 0 ? "QUESTION_READY_FOR_PLAN" : "REFINEMENT_IN_PROGRESS",
    missing_dimensions: missing.map(m => m.dim),
    next_questions: nextQuestions,
    insights,
    ready_for_plan_blueprint: missing.length === 0,
  };
}

/**
 * Draft a planned-only (future-tense) Study Methods section from a Research Blueprint.
 * Separates the five tiers (study_design, methodology, techniques, data_instruments, software_tools),
 * never claims past execution, and emits a compatible `method_ledger` with status "مخطط".
 */
export function draftPlannedMethodologySection(blueprint, { locale = null, institutional_heading = null, discipline = "geography" } = {}) {
  if (!blueprint || !Array.isArray(blueprint.objective_matrix)) {
    throw Error("Valid research blueprint with objective_matrix required");
  }
  const isAr = String(locale || blueprint.locale || blueprint.identity?.locale || "ar").toLowerCase().startsWith("ar");
  const uniq = (arr) => [...new Set(arr.map(x => String(x || "").trim()).filter(Boolean))];

  const designs = uniq(blueprint.objective_matrix.map(o => o.study_design));
  const methodologies = uniq(blueprint.objective_matrix.map(o => o.methodology || (!o.study_design && !(o.techniques?.length) ? o.method : null)));
  const techniques = uniq(blueprint.objective_matrix.flatMap(o => o.techniques || []));
  const instruments = uniq(blueprint.objective_matrix.flatMap(o => o.data_instruments || []));
  const software = uniq(blueprint.objective_matrix.flatMap(o => o.software_tools || []));
  const missingData = blueprint.objective_matrix
    .filter(o => !o.data_source && blueprint.data_strategy?.policy !== "literature_only")
    .map(o => ({ objective_id: o.objective_id, fallback: o.missing_data_fallback || null }));
  const alternatives = uniq(blueprint.objective_matrix.flatMap(o => Array.isArray(o.method_alternatives) ? o.method_alternatives : []));

  const hasInstruments = instruments.length > 0;
  const heading = institutional_heading
    ? String(institutional_heading).trim()
    : (isAr
        ? (hasInstruments ? "مناهج وأساليب وأدوات الدراسة" : "مناهج وأساليب الدراسة")
        : (hasInstruments ? "Research Methodology, Techniques, and Instruments" : "Research Methodology and Techniques"));

  const sentences = [];
  if (isAr) {
    if (designs.length) sentences.push(`ستعتمد الدراسة في تصميمها على ${designs.join("، و")}.`);
    if (methodologies.length) sentences.push(`ومن المتوقع أن تُوظّف الدراسة ${methodologies.join("، و")} لتحقيق الأهداف المحددة.`);
    if (techniques.length) sentences.push(`وستُطبَّق الأساليب التحليلية والتمثيلية الآتية: ${techniques.join("، و")}.`);
    if (instruments.length) sentences.push(`وستعتمد الدراسة على أدوات ومصادر جمع البيانات الآتية: ${instruments.join("، و")}.`);
    if (software.length) sentences.push(`ومن المقرر تنفيذ عمليات المعالجة والتحليل باستخدام الأدوات البرمجية: ${software.join("، و")} (بوصفها أدوات تنفيذ لا مناهج).`);
    if (missingData.length) {
      const fb = missingData.filter(m => m.fallback).map(m => `${m.objective_id}: ${m.fallback}`);
      sentences.push(`وتبقى البيانات اللازمة للأهداف (${missingData.map(m => m.objective_id).join("، ")}) غير متاحة حاليًا ولن تُنسب أي نتائج للتنفيذ قبل توفيرها والتحقق منها${fb.length ? ` (البدائل المقترحة: ${fb.join("؛ ")})` : ""}.`);
    }
    if (alternatives.length) {
      sentences.push(`وتُدرَج البدائل المنهجية المرشّحة للمقارنة عند التحقق: ${alternatives.join("، و")}.`);
    }
    if (!sentences.length) {
      sentences.push("سيُستكمل تحديد مناهج وأساليب وأدوات الدراسة بعد حسم البيانات المتاحة وسؤال البحث لكل هدف.");
    }
  } else {
    if (designs.length) sentences.push(`The study will adopt a ${designs.join(" and ")} research design.`);
    if (methodologies.length) sentences.push(`It is planned to employ ${methodologies.join(" and ")} to address the stated objectives.`);
    if (techniques.length) sentences.push(`The following analytical and representational techniques will be applied: ${techniques.join(", ")}.`);
    if (instruments.length) sentences.push(`Data collection will rely on the following instruments and sources: ${instruments.join(", ")}.`);
    if (software.length) sentences.push(`Processing will be carried out using the software tools: ${software.join(", ")} (as execution tools, not methodologies).`);
    if (missingData.length) {
      sentences.push(`Data required for objectives (${missingData.map(m => m.objective_id).join(", ")}) remain unavailable; no results will be claimed as executed prior to acquisition and verification.`);
    }
    if (!sentences.length) {
      sentences.push("Study methodologies, techniques, and instruments will be finalized once available data and validation criteria are specified for each objective.");
    }
  }

  const ledger = [];
  const pushLedger = (level, label, obj) => {
    const geo = resolveCanonicalGeolexConcept(label, { discipline });
    const reg = lookupLiveMethodStatus(label);
    ledger.push({
      level,
      canonical_label: geo.canonical_label || label,
      user_term: label,
      geolex_concept_id: geo.geolex_concept_id,
      method_id: reg.method_id,
      implementation_status: reg.implementation_status,
      ...(reg.evidence_tier ? { evidence_tier: reg.evidence_tier } : {}),
      ...(geo.requires_definition ? { requires_definition: true } : {}),
      procedure_summary: obj.text,
      data_and_period: [obj.data_source || "غير متاحة/مطلوبة", obj.period || null, obj.aoi || null].filter(Boolean).join(" | "),
      evidence_ref: obj.objective_id,
      inference_limits: geo.domain_note || obj.validation || "مخطط مسبقًا — يتطلب التحقق بعد توافر البيانات والتنفيذ.",
      status: "مخطط",
    });
  };
  for (const obj of blueprint.objective_matrix) {
    if (obj.study_design) pushLedger("design", obj.study_design, obj);
    if (obj.methodology) pushLedger("methodology", obj.methodology, obj);
    else if (!obj.study_design && obj.method && !(obj.techniques?.length)) pushLedger("methodology", obj.method, obj);
    for (const t of obj.techniques || []) pushLedger("technique", t, obj);
    for (const inst of obj.data_instruments || []) pushLedger("data_instrument", inst, obj);
    for (const sw of obj.software_tools || []) pushLedger("software_tool", sw, obj);
  }

  return {
    heading,
    tense: "FUTURE_PLANNED",
    executed_claimed: false,
    text: sentences.join(" "),
    missing_data_sources: missingData,
    method_alternatives: alternatives,
    method_ledger: ledger,
  };
}

/**
 * Research-mode executed methodology drafter (Plan A2/A3/A4):
 * Updates `method_ledger` strictly from actual `analysis-run` records, writes past-tense
 * executed prose ONLY for verified executed steps (`مثبت من المواد`), and discloses any
 * blocked/not-run steps separately as limitations without claiming execution.
 */
export function draftExecutedMethodologySection(blueprint, analysisRuns = [], { locale = null, institutional_heading = null, discipline = "geography" } = {}) {
  const isAr = String(locale || blueprint?.locale || blueprint?.identity?.locale || "ar").toLowerCase().startsWith("ar");
  const ledger = buildMethodLedgerFromAnalysisRuns(analysisRuns, { discipline });
  const verified = ledger.filter(x => x.status === "مثبت من المواد");
  const userReported = ledger.filter(x => x.status === "أفاد الباحث بتنفيذه");
  const unexecuted = ledger.filter(x => x.status !== "مثبت من المواد" && x.status !== "أفاد الباحث بتنفيذه");

  const hasInst = verified.some(x => x.level === "data_instrument");
  const heading = institutional_heading
    ? String(institutional_heading).trim()
    : (isAr
        ? (hasInst ? "مناهج وأساليب وأدوات الدراسة" : "مناهج وأساليب الدراسة")
        : (hasInst ? "Executed Study Methodology, Techniques, and Instruments" : "Executed Study Methodology and Techniques"));

  const sentences = [];
  if (isAr) {
    if (verified.length) {
      sentences.push(`اعتمدت الدراسة فعليًا (وفق سجلات التنفيذ المثبتة) على: ${verified.map(x => `${x.canonical_label} [${x.evidence_ref}]`).join("، و")}.`);
    }
    if (userReported.length) {
      sentences.push(`كما أفاد الباحث بتنفيذ الإجراءات الآتية (دون تحقق برمجي مستقل): ${userReported.map(x => `${x.canonical_label} [${x.evidence_ref}]`).join("، و")}.`);
    }
    if (unexecuted.length) {
      sentences.push(`ولم يثبت تنفيذ الخطوات الآتية لذا تبقى خارج المنهج المنفَّذ وتُعدّ من حدود الدراسة الحالية: ${unexecuted.map(x => `${x.canonical_label} (${x.status})`).join("، و")}.`);
    }
    if (!sentences.length) {
      sentences.push("لم تُسجَّل أي إجراءات منفَّذة وموثقة بعد؛ تبقى فقرة المنهجية بصيغة المخطط فقط.");
    }
  } else {
    if (verified.length) {
      sentences.push(`Based on verified execution records, the study applied: ${verified.map(x => `${x.canonical_label} [${x.evidence_ref}]`).join(", ")}.`);
    }
    if (userReported.length) {
      sentences.push(`The researcher additionally reported executing (without independent verification): ${userReported.map(x => `${x.canonical_label} [${x.evidence_ref}]`).join(", ")}.`);
    }
    if (unexecuted.length) {
      sentences.push(`The following steps were not executed and remain outside executed claims as study limitations: ${unexecuted.map(x => `${x.canonical_label} (${x.status})`).join(", ")}.`);
    }
    if (!sentences.length) {
      sentences.push("No verified execution records are available yet; methodology remains planned only.");
    }
  }

  return {
    heading,
    tense: verified.length ? "PAST_EXECUTED_VERIFIED" : "NO_EXECUTED_EVIDENCE",
    executed_claimed: verified.length > 0,
    verified_count: verified.length,
    unexecuted_count: unexecuted.length,
    text: sentences.join(" "),
    method_ledger: ledger,
  };
}
