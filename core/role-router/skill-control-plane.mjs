/**
 * SIRAG v4.3.0 — Unified Skill Control Plane, Contextual Mode Launcher & Full-Activation Ledger.
 *
 * Eliminates silent partial activation by binding every interaction mode (`research`, `plan`,
 * `mix`, `quick`, `guided`, `expert`, `delegated`) to explicit mandatory stages, Always-ON core
 * capabilities, Opt-In researcher controls, and a pre-delivery completeness gate.
 */
import { createHash } from "node:crypto";

export const INTERACTION_MODES_REGISTRY = Object.freeze({
  research: {
    id: "research",
    canonical_name: "Research",
    label_ar: "وضع الباحث (إنشاء بحث/تقرير علمي متكامل)",
    label_en: "Research Mode (Full Scientific Creation)",
    aliases_ar: ["سراج بحث", "سراج باحث", "وضع الباحث", "سراج أنشئ", "سراج انشئ", "سراج إنشاء بحث", "سراج انشاء بحث", "سراج تقرير"],
    aliases_en: ["SIRAG Research", "SIRAG Author", "SIRAG Create", "SIRAG Write"],
    summary_ar: "يُفعّل التخطيط (Plan) أولًا حتى اعتماد الفهرس، ثم يفتح وضع Mix الإنتاجي تلقائيًا + البصريات التعاونية + التحكيم الذاتي (Role R + Role E) وتنظيم مجلد المشروع.",
    summary_en: "Auto-chains interactive Plan -> Mix production core -> co-produced visuals/placeholders -> Role R+E self-critique -> project delivery.",
    best_for: "new_work",
    auto_chains: ["plan", "mix_production", "self_critique_re", "assembly_qa"],
    always_on_capabilities: [
      "context_protection_lock",
      "plan_approval",
      "data_and_visuals_coproduction",
      "spelling_grammar_punctuation",
      "academic_arabic_style_alkp",
      "content_rationalization_acr",
      "scientific_hedging_and_evidence",
      "numeric_and_contradiction_check",
      "self_critique_role_r_and_e",
      "delivery_and_activation_qa",
    ],
    opt_in_capabilities: [
      "diacritization_level (D0|D1|D2|D3|D4|D5|SHADDA_ONLY)",
      "translation_scope (none|abstract_and_terms|bilingual)",
      "data_source_policy (local_only|online_free_authorized|hybrid|literature_only)",
      "visuals_ownership (researcher_placeholders|sirag_produced|text_only|mixed)",
    ],
    required_stages: [
      { stage_id: "plan_approval", title: "Interactive Plan & Approved Outline (Plan mode)" },
      { stage_id: "data_and_evidence_gate", title: "Authorized Local/Online Data & Literature Inventory" },
      { stage_id: "visuals_coproduction_gate", title: "Visuals Ownership (Researcher Placeholders / SIRAG Measured / Licensed / Conceptual)" },
      { stage_id: "evidence_bound_drafting", title: "Evidence-Bound Section Drafting (Analysis-Claim-Gate)" },
      { stage_id: "mix_language_and_rigor_core", title: "Always-ON Language (Spelling/Grammar/ALKP/ACR++) & Scientific Hedging" },
      { stage_id: "self_critique_re", title: "Dual Self-Critique Loop (Role R Multi-Layer + Role E Examiner 12 Lenses)" },
      { stage_id: "assembly_and_delivery_qa", title: "Project Folder Assembly, DOCX/PDF Readback & Activation Completeness Audit" },
    ],
    required_roles: [
      "director",
      "domain-specialist",
      "methods-specialist",
      "literature-researcher",
      "source-verifier",
      "academic-writer",
      "language-editor",
      "scientific-reviewer",
      "integrity-reviewer",
      "document-specialist",
      "quality-assurance",
    ],
    required_qa_gates: ["analysis_claim_gate", "evidence_audit", "numeric_consistency", "self_critique_re", "activation_completeness"],
  },
  plan: {
    id: "plan",
    canonical_name: "Plan",
    label_ar: "وضع التخطيط (خطة بحث / تقرير / فصل)",
    label_en: "Plan Mode (Standalone Research Blueprint)",
    aliases_ar: ["سراج خطة", "سراج خطه", "سراج بلان", "وضع الخطة", "وضع الخطه", "سراج تخطيط"],
    aliases_en: ["SIRAG Plan", "SIRAG Blueprint", "SIRAG Outline"],
    summary_ar: "وضع مستقل لبناء خطة علمية من 6 مكونات (الهوية، الفهرس وميزانية الصفحات، مصفوفة الجدوى، خطة البيانات، خطة البصريات، وبوابة الاعتماد والتسليم إلى وضع الباحث).",
    summary_en: "Standalone 6-component research blueprint with interactive outline revisions, feasibility matrix, data/visuals plan, and optional handoff to Research mode.",
    best_for: "both",
    auto_chains: [],
    always_on_capabilities: [
      "identity_and_bounds",
      "interactive_outline_and_page_budget",
      "objective_data_method_matrix",
      "data_sources_strategy",
      "visuals_ownership_matrix",
      "feasibility_and_risk_audit",
    ],
    opt_in_capabilities: [
      "blueprint_depth (quick-plan|full-blueprint)",
      "export_plan_docx",
      "handoff_to_research_mode",
    ],
    required_stages: [
      { stage_id: "scope_and_identity", title: "Research Problem, Objectives, AOI & Scope Bounds" },
      { stage_id: "interactive_outline", title: "Hierarchical Outline & Page Budget Proposal" },
      { stage_id: "feasibility_and_data_matrix", title: "Objective-Data-Method-Validation Matrix & Risk Check" },
      { stage_id: "visuals_ownership_plan", title: "Visuals Plan (Researcher Placeholders vs SIRAG Produced vs Text-Only)" },
      { stage_id: "approval_and_handoff_choice", title: "Researcher Revision/Approval & Export vs Handoff Decision" },
    ],
    required_roles: ["director", "domain-specialist", "methods-specialist", "data-collector", "quality-assurance"],
    required_qa_gates: ["outline_hierarchy_check", "feasibility_gap_disclosure", "activation_completeness"],
  },
  mix: {
    id: "mix",
    canonical_name: "Mix",
    label_ar: "الوضع المُركَّب (Mix — قائمة اختيارات مخصّصة)",
    label_en: "Mix Mode (Scope-Locked Custom Checklist)",
    aliases_ar: ["سراج ميكس", "وضع الميكس", "الميكس"],
    aliases_en: ["SIRAG Mix", "Mix Mode", "Custom Mix"],
    summary_ar: "دمج مهام متعددة (مراجعة، حشو، تشكيل، تحوّط علمي، تنسيق، أو إنتاج بحث) بضمان عدم المساس بأي بند غير مختار.",
    summary_en: "Combine multiple review/editing/diacritization/production stages in one conflict-checked, scope-locked 6-stage run.",
    best_for: "existing_work",
    auto_chains: [],
    always_on_capabilities: ["context_protection_lock", "scope_lock_and_conflict_guard", "delivery_and_activation_qa"],
    opt_in_capabilities: ["preset_or_custom_categories", "diacritization_level", "write_policy", "deliverable_profile"],
    required_stages: [
      { stage_id: "mix_selection_and_conflict_guard", title: "Preset/Category Selection, Scope Lock & Conflict Guard" },
      { stage_id: "ordered_selected_stages", title: "Deterministic Execution of Checked Stages Only" },
      { stage_id: "delivery_and_activation_qa", title: "Single-Pass Render, Hash Preservation & Completeness Check" },
    ],
    required_roles: ["director", "language-editor", "scientific-reviewer", "quality-assurance"],
    required_qa_gates: ["conflict_guard", "scope_lock", "activation_completeness"],
  },
  quick: {
    id: "quick",
    canonical_name: "Quick",
    label_ar: "الوضع السريع (Quick)",
    label_en: "Quick Mode (Direct Narrow Execution)",
    aliases_ar: ["سراج سريع", "الوضع السريع"],
    aliases_en: ["SIRAG Quick", "Quick Mode"],
    summary_ar: "تنفيذ فوري ومباشر للطلبات المحددة والضيقة (فقرة، تصحيح إملائي فقط، سؤال علمي سريع) دون أسئلة زائدة.",
    summary_en: "Execute clear, narrow requests directly without redundant scaffolding.",
    best_for: "both",
    auto_chains: [],
    always_on_capabilities: ["scope_lock", "direct_execution"],
    opt_in_capabilities: [],
    required_stages: [
      { stage_id: "scope_lock", title: "Lock Exact Narrow Scope" },
      { stage_id: "direct_execution", title: "Execute Requested Action & Report Limits" },
    ],
    required_roles: ["director", "quality-assurance"],
    required_qa_gates: ["scope_lock"],
  },
  guided: {
    id: "guided",
    canonical_name: "Guided",
    label_ar: "الوضع الموجَّه (Guided — افتراضي)",
    label_en: "Guided Mode (Default Interactive)",
    aliases_ar: ["سراج موجه", "سراج موجّه", "الوضع الموجه"],
    aliases_en: ["SIRAG Guided", "Guided Mode"],
    summary_ar: "يؤكد الفهم بإيجاز، يعرض الأوضاع الأنسب لسياقك، ويطرح 1–3 أسئلة حاسمة فقط عند الحاجة.",
    summary_en: "Brief understanding check, contextual mode options, and 1–3 high-impact questions only when needed.",
    best_for: "both",
    auto_chains: [],
    always_on_capabilities: ["context_audit", "minimal_clarification", "scoped_execution"],
    opt_in_capabilities: ["mode_upgrade_to_research_plan_or_mix"],
    required_stages: [
      { stage_id: "understand_and_clarify", title: "Inspect Context & Ask 1–3 High-Impact Questions" },
      { stage_id: "scoped_execution", title: "Execute Approved Scope & Verify Output" },
    ],
    required_roles: ["director", "quality-assurance"],
    required_qa_gates: ["scope_lock", "activation_completeness"],
  },
  expert: {
    id: "expert",
    canonical_name: "Expert",
    label_ar: "وضع الخبير والتحكيم الصارم (Expert)",
    label_en: "Expert Mode (Institutional & Examiner Rigor)",
    aliases_ar: ["سراج خبير", "وضع الخبير", "سراج تحكيم"],
    aliases_en: ["SIRAG Expert", "Expert Mode"],
    summary_ar: "صرامة رسائل جامعية ونشر دولي مع تتبّع أدلة كامل وتحكيم نقدي مزدوج (Role R + Role E) ومراجعة فهارس ومراجع.",
    summary_en: "Full institutional/thesis rigor with claim-evidence traceability, dual R+E critique, and strict delivery QA.",
    best_for: "existing_work",
    auto_chains: ["self_critique_re"],
    always_on_capabilities: ["evidence_traceability", "numeric_consistency", "self_critique_role_r_and_e", "strict_delivery_qa"],
    opt_in_capabilities: ["mock_viva", "publication_formatting"],
    required_stages: [
      { stage_id: "full_evidence_and_method_audit", title: "Deep Method, Claims, Numeric & Citation Audit" },
      { stage_id: "self_critique_re", title: "Dual Role R + Role E Examiner Critique & Reconciliation" },
      { stage_id: "strict_delivery_qa", title: "Readback Verification & Disclosure Ledger" },
    ],
    required_roles: ["director", "domain-specialist", "scientific-reviewer", "integrity-reviewer", "quality-assurance"],
    required_qa_gates: ["evidence_audit", "numeric_consistency", "self_critique_re", "activation_completeness"],
  },
  delegated: {
    id: "delegated",
    canonical_name: "Delegated",
    label_ar: "الوضع المفوَّض (Delegated)",
    label_en: "Delegated Mode (Autonomous Within Safe Bounds)",
    aliases_ar: ["سراج مفوض", "سراج مفوّض", "الوضع المفوض"],
    aliases_en: ["SIRAG Delegated", "Delegated Mode"],
    summary_ar: "يمضي سراج باستقلالية عالية بافتراضات مسجَّلة، ويتوقف فقط عند تعارض المصادر أو ترخيص غامض أو توسيع الصلاحيات.",
    summary_en: "Proceeds autonomously with logged provisional assumptions; stops only at explicit safety/policy stop-gates.",
    best_for: "both",
    auto_chains: [],
    always_on_capabilities: ["logged_assumptions", "safety_stop_gates", "delivery_and_activation_qa"],
    opt_in_capabilities: ["network_approval", "write_approval"],
    required_stages: [
      { stage_id: "record_provisional_assumptions", title: "Log Provisional Assumptions & Scope Bounds" },
      { stage_id: "autonomous_execution_with_stop_gates", title: "Execute Within Bounds, Stopping on Policy/Evidence Conflicts" },
      { stage_id: "delivery_and_activation_qa", title: "Verify Outputs, Disclose Assumptions & Audit Completeness" },
    ],
    required_roles: ["director", "scientific-reviewer", "quality-assurance"],
    required_qa_gates: ["scope_lock", "activation_completeness"],
  },
});

function normText(value) {
  return String(value || "")
    .replace(/[\u064b-\u065f\u0670]/gu, "")
    .replace(/[أإآ]/gu, "ا")
    .replace(/ة/gu, "ه")
    .replace(/\s+/gu, " ")
    .trim()
    .toLowerCase();
}

/**
 * Detect bare SIRAG launcher calls ("سراج" / "SIRAG") or explicit mode invocations ("سراج بحث", "سراج خطة", ...).
 */
export function detectInvocationCommand(prompt) {
  const raw = String(prompt || "").trim();
  const norm = normText(raw);
  if (!norm) {
    return { kind: "LAUNCHER_MENU", mode: null, matched_alias: null, remainder: "" };
  }

  // Bare invocation: "سراج" / "يا سراج" / "SIRAG" / "شغل سراج" / "افتح سراج" / "تفعيل سراج"
  if (/^(?:يا\s+|شغل\s+|افتح\s+|فعل\s+|تفعيل\s+)?(?:سراج|sirag|\/sirag)(?:\s*[؟?!.:،]*)?$/iu.test(norm)) {
    return { kind: "LAUNCHER_MENU", mode: null, matched_alias: raw, remainder: "" };
  }

  // Explicit direct mode invocations via "سراج <alias>" or "SIRAG <alias>" or canonical Arabic mode names
  const explicitMatchers = [
    ["research", /^(?:\/?sirag\s+(?:research|author|create|write)|سراج\s+(?:بحث|باحث|انشئ|انشاء\s+بحث|تقرير)|وضع\s+الباحث)\b/iu],
    ["plan", /^(?:\/?sirag\s+(?:plan|blueprint|outline)|سراج\s+(?:خطه|بلان|تخطيط)|وضع\s+(?:الخطه|التخطيط|البلان))\b/iu],
    ["mix", /^(?:\/?sirag\s+mix|سراج\s+ميكس|وضع\s+الميكس)\b/iu],
    ["quick", /^(?:\/?sirag\s+quick|سراج\s+سريع|الوضع\s+السريع)\b/iu],
    ["guided", /^(?:\/?sirag\s+guided|سراج\s+موجه|الوضع\s+الموجه)\b/iu],
    ["expert", /^(?:\/?sirag\s+expert|سراج\s+(?:خبير|تحكيم)|وضع\s+الخبير)\b/iu],
    ["delegated", /^(?:\/?sirag\s+delegated|سراج\s+مفوض|الوضع\s+المفوض)\b/iu],
  ];
  for (const [modeId, rx] of explicitMatchers) {
    const m = rx.exec(norm);
    if (m) {
      const remainder = norm.slice(m[0].length).replace(/^[:：\-\s،]+/u, "").trim();
      return { kind: "EXPLICIT_MODE", mode: modeId, matched_alias: m[0], remainder };
    }
  }

  // Inline explicit mention of "وضع الباحث" / "وضع التخطيط" / "سراج بحث" / "سراج خطة" inside a sentence
  if (/(?:وضع\s+الباحث|سراج\s+(?:بحث|باحث|انشئ)|sirag\s+(?:research|author|create))/iu.test(norm)) {
    return { kind: "EXPLICIT_MODE", mode: "research", matched_alias: "inline_research", remainder: raw };
  }
  if (/(?:وضع\s+(?:الخطه|التخطيط|البلان)|سراج\s+(?:خطه|بلان|تخطيط)|sirag\s+(?:plan|blueprint))/iu.test(norm)) {
    return { kind: "EXPLICIT_MODE", mode: "plan", matched_alias: "inline_plan", remainder: raw };
  }

  return { kind: "NATURAL_LANGUAGE", mode: null, matched_alias: null, remainder: raw };
}

/**
 * Render the contextual 7-mode SIRAG Launcher Menu.
 * Adapts order automatically depending on whether the researcher attached an existing draft/file or brought a fresh idea.
 */
export function renderModeLauncher({ hasAttachment = false, hasGisData = false, locale = "ar" } = {}) {
  const isAr = String(locale || "ar").toLowerCase().startsWith("ar");
  const orderedIds = hasAttachment
    ? ["mix", "quick", "expert", "guided", "plan", "delegated", "research"]
    : ["research", "plan", "guided", "mix", "quick", "expert", "delegated"];

  const modes = orderedIds.map((id, idx) => {
    const entry = INTERACTION_MODES_REGISTRY[id];
    const contextNote =
      hasAttachment && id === "research"
        ? (isAr ? "لإنشاء عمل جديد من الصفر فقط (لديك ملف مرفق حاليًا)" : "For creating a brand-new work only (attachment detected)")
        : (!hasAttachment && id === "research"
          ? (isAr ? "مُوصى به لبدء بحث أو تقرير جديد متكامل" : "Recommended for creating a new research paper or report")
          : null);
    return {
      number: idx + 1,
      id: entry.id,
      canonical_name: entry.canonical_name,
      label: isAr ? entry.label_ar : entry.label_en,
      aliases: isAr ? [...entry.aliases_ar, ...entry.aliases_en.slice(0, 2)] : [...entry.aliases_en, ...entry.aliases_ar.slice(0, 2)],
      summary: isAr ? entry.summary_ar : entry.summary_en,
      recommended_first: idx === 0,
      context_note: contextNote,
    };
  });

  const header = isAr
    ? "## مرحبًا بك في سِرَاج (SIRAG) — اختر الوضع المناسب لبدء العمل"
    : "## Welcome to SIRAG — Choose Your Working Mode";
  const subtitle = hasAttachment
    ? (isAr
      ? "تم رصد ملف/مخطوطة مرفقة، لذلك رُتّبت أوضاع المراجعة والتحرير أولًا (اختر بالرقم أو بالاسم):"
      : "An attached manuscript/file was detected, so review and editing modes appear first (pick by number or name):")
    : (isAr
      ? "اختر الوضع المناسب بالرقم أو اكتب `سراج` متبوعًا باسم الوضع لتفعيله بكامل إمكانياته:"
      : "Pick a mode by number or type `SIRAG <mode>` to activate its full capability set:");

  const lines = [
    header,
    subtitle,
    ...modes.map(m => {
      const aliasPreview = m.aliases.slice(0, 3).map(a => `\`${a}\``).join(" · ");
      const note = m.context_note ? ` — *(${m.context_note})*` : "";
      return `${m.number}. **${m.label}** (${aliasPreview}): ${m.summary}${note}`;
    }),
    ...(hasGisData ? [isAr ? "- *تم رصد بيانات مكانية/GIS: ستُفعَّل فحوصات CRS والخرائط ضمن الوضع المختار.*" : "- *Geospatial data detected: CRS and cartographic gates will activate within your chosen mode.*"] : []),
  ];

  return {
    schema_version: "1.0",
    launcher: "sirag_contextual_mode_launcher",
    locale: isAr ? "ar" : "en",
    context: { has_attachment: Boolean(hasAttachment), has_gis_data: Boolean(hasGisData) },
    recommended_mode: modes[0].id,
    modes,
    text_menu: lines.join("\n"),
  };
}

/**
 * Compile a Full-Activation Ledger for a selected mode.
 * Prevents partial/incomplete activation by explicitly enumerating every mandatory stage, role, and QA gate.
 */
export function compileActivationLedger(modeId, options = {}) {
  const key = String(modeId || "").toLowerCase();
  if (!Object.hasOwn(INTERACTION_MODES_REGISTRY, key)) {
    throw Error(`Unknown SIRAG interaction mode: ${modeId}`);
  }
  const spec = INTERACTION_MODES_REGISTRY[key];
  const optInSelections = options.opt_in_selections && typeof options.opt_in_selections === "object"
    ? { ...options.opt_in_selections }
    : {};

  const requiredStages = spec.required_stages.map((st, idx) => ({
    order: idx + 1,
    stage_id: st.stage_id,
    title: st.title,
    mandatory: true,
    status: "PENDING",
    receipt: null,
  }));

  const ledgerCore = {
    mode_id: spec.id,
    canonical_name: spec.canonical_name,
    auto_chains: [...spec.auto_chains],
    always_on_capabilities: [...spec.always_on_capabilities],
    opt_in_selections: optInSelections,
    required_stage_ids: requiredStages.map(s => s.stage_id),
    required_roles: [...spec.required_roles],
    required_qa_gates: [...spec.required_qa_gates],
  };

  const ledgerSha256 = createHash("sha256").update(JSON.stringify(ledgerCore)).digest("hex");

  return {
    schema_version: "1.0",
    ledger_sha256: ledgerSha256,
    mode_id: spec.id,
    canonical_name: spec.canonical_name,
    auto_chains: [...spec.auto_chains],
    always_on_capabilities: [...spec.always_on_capabilities],
    opt_in_capabilities: [...spec.opt_in_capabilities],
    opt_in_selections: optInSelections,
    required_stages: requiredStages,
    required_roles: [...spec.required_roles],
    required_qa_gates: [...spec.required_qa_gates],
    no_silent_partial_activation: true,
  };
}

const ALLOWED_CLOSING_STATUSES = new Set(["EXECUTED_PASS", "SKIPPED_BY_USER", "BLOCKED_EXTERNAL"]);

/**
 * Audit whether every mandatory stage in a compiled Activation Ledger was genuinely completed,
 * explicitly skipped by researcher decision, or honestly blocked with a concrete reason & remedy.
 * Never allows silent partial activation to pass as COMPLETE.
 */
export function auditActivationCompleteness(ledger, receipts = []) {
  if (!ledger || !Array.isArray(ledger.required_stages)) {
    throw Error("Valid compiled activation ledger required");
  }
  if (!Array.isArray(receipts)) {
    throw Error("Receipts must be an array");
  }
  const byStage = new Map();
  for (const r of receipts) {
    if (r && typeof r.stage_id === "string" && r.stage_id.trim()) {
      byStage.set(r.stage_id.trim(), r);
    }
  }

  const missingMandatory = [];
  const invalidReceipts = [];
  let executedCount = 0;
  let skippedByUserCount = 0;
  let blockedExternalCount = 0;

  const stageReport = ledger.required_stages.map(st => {
    const rec = byStage.get(st.stage_id);
    if (!rec) {
      missingMandatory.push(st.stage_id);
      return { stage_id: st.stage_id, status: "MISSING_NOT_EXECUTED", ok: false };
    }
    const status = String(rec.status || "");
    if (!ALLOWED_CLOSING_STATUSES.has(status)) {
      invalidReceipts.push({ stage_id: st.stage_id, reason: `Unsupported closing status '${status}'` });
      return { stage_id: st.stage_id, status, ok: false };
    }
    if (status === "SKIPPED_BY_USER") {
      if (!String(rec.decision_id || rec.reason || "").trim()) {
        invalidReceipts.push({ stage_id: st.stage_id, reason: "SKIPPED_BY_USER requires explicit decision_id or reason" });
        return { stage_id: st.stage_id, status, ok: false };
      }
      skippedByUserCount += 1;
      return { stage_id: st.stage_id, status, decision_id: rec.decision_id ?? null, reason: rec.reason ?? null, ok: true };
    }
    if (status === "BLOCKED_EXTERNAL") {
      if (!String(rec.reason || "").trim() || !String(rec.remedy || "").trim()) {
        invalidReceipts.push({ stage_id: st.stage_id, reason: "BLOCKED_EXTERNAL requires both reason and remedy" });
        return { stage_id: st.stage_id, status, ok: false };
      }
      blockedExternalCount += 1;
      return { stage_id: st.stage_id, status, reason: rec.reason, remedy: rec.remedy, ok: true };
    }
    executedCount += 1;
    return { stage_id: st.stage_id, status: "EXECUTED_PASS", evidence_ref: rec.evidence_ref ?? null, ok: true };
  });

  const complete = missingMandatory.length === 0 && invalidReceipts.length === 0;
  return {
    schema_version: "1.0",
    mode_id: ledger.mode_id,
    ledger_sha256: ledger.ledger_sha256,
    complete,
    can_declare_complete: complete,
    status: complete
      ? (blockedExternalCount > 0 ? "COMPLETE_WITH_DISCLOSED_BLOCKERS" : "FULL_ACTIVATION_VERIFIED")
      : "PARTIAL_ACTIVATION_DETECTED",
    total_mandatory_stages: ledger.required_stages.length,
    executed_count: executedCount,
    skipped_by_user_count: skippedByUserCount,
    blocked_external_count: blockedExternalCount,
    missing_mandatory: missingMandatory,
    invalid_receipts: invalidReceipts,
    stages: stageReport,
  };
}
