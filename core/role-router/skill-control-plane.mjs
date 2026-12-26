/**
 * SIRAG v4.8.0 — Unified Skill Control Plane, Contextual Mode Launcher & Full-Activation Ledger.
 *
 * Eliminates silent partial activation by binding every interaction mode (`research`, `plan`,
 * `mix`, `quick`, `guided`, `expert`, `delegated`, `tutor`, `writing_coach`) to explicit mandatory
 * stages, Always-ON core capabilities (including natural human academic writing craft), Opt-In
 * researcher controls, and a pre-delivery completeness gate.
 */
import { createHash } from "node:crypto";

/**
 * Always-ON Natural Human Academic Writing Mandate enforced across ALL 9 SIRAG interaction modes
 * (including `tutor` and `writing_coach`, plus `research`, `plan`, `mix`, `quick`, `guided`,
 * `expert`, and `delegated`). Governs genuine scholarly writing craft via AWT-PRE / AWT-REV
 * without ever claiming AI-detector evasion or authorship scoring.
 */
export const NATURAL_HUMAN_WRITING_MANDATE = Object.freeze({
  schema_version: "1.0.0",
  enforced_across_all_modes: true,
  always_on_in_every_reply_and_draft: true,
  applies_to_modes: Object.freeze([
    "research",
    "plan",
    "mix",
    "quick",
    "guided",
    "expert",
    "delegated",
    "tutor",
    "writing_coach",
  ]),
  principle_ar: "تلتزم جميع أوضاع سِراج التسعة (بما فيها المُعلِّم والكاتب) بالكتابة بأسلوب بشري أكاديمي طبيعي رصين، مع تفريق صارم بين حالتين: (1) عند تعديل أو مراجعة نصّ للباحث: الحفاظ على روح الباحث وطريقته وأسلوبه الشخصي في الكتابة وتنقيح النص موضعيًا نحو أقرب صياغة علمية سليمة دون طمس شخصيته أو تحويل النص إلى صياغة آلية؛ (2) عند كتابة بحث جديد أو أقسام جديدة: صياغة أكاديمية بشرية طبيعية مباشرة ومسندة بالدليل ومتنوعة الإيقاع وخالية تمامًا من قوالب الذكاء الاصطناعي النمطية أو الحشو الإنشائي.",
  principle_en: "All 9 SIRAG modes (including Tutor and Writing Coach) enforce authentic human scholarly prose under a strict dual policy: (1) when editing or revising a researcher's own manuscript, preserve the researcher's personal voice, phrasing spirit, and scholarly cadence—refining surgically toward rigorous academic expression without flattening the text into generic AI prose; (2) when authoring new research or sections, write in natural, direct, evidence-anchored human academic prose with varied rhythm and zero AI clichés or template padding.",
  writing_modes_policy: Object.freeze({
    edit_existing: Object.freeze({
      preserve_researcher_voice: true,
      surgical_refinement_only: true,
      never_flatten_into_ai_prose: true,
      rule_ar: "عند تعديل بحث قائم للباحث: حافظ على روح الباحث وطريقته في العرض وبنية جمله السليمة؛ عدّل موضعيًا فقط ما يلزم لرفع الدقة العلمية واللغة إلى أقرب أسلوب أكاديمي رصين، ولا تُعِد صياغة فقرات الباحث السليمة بقوالب الذكاء الاصطناعي النمطية.",
      rule_en: "When editing a researcher's existing manuscript: preserve the author's voice, phrasing spirit, and sound sentence structures; refine surgically only where needed to elevate clarity and scholarly rigor, never rewriting sound paragraphs into formulaic AI prose.",
    }),
    draft_new: Object.freeze({
      natural_human_academic_prose: true,
      varied_rhythm_and_direct_openings: true,
      zero_ai_cliche_templates: true,
      rule_ar: "عند إنشاء بحث جديد أو مسودة قسم جديد: اكتب بأسلوب أكاديمي بشري طبيعي رصين يبدأ مباشرةً بالظاهرة والنطاق والدليل، متنوع الإيقاع والتركيب، خالٍ من الافتتاحيات الكونية والروابط الآلية المكدسة والحشو الإنشائي.",
      rule_en: "When drafting new research or new sections: write in natural, authentic human scholarly prose that opens directly with the phenomenon, scope, and evidence, varies sentence rhythm naturally, and avoids grandiose openings, stacked mechanical transitions, and filler hype.",
    }),
  }),
  forbidden_ai_tells_ar: Object.freeze([
    "الافتتاحيات الكونية الفضفاضة مثل «في عالم يتسارع فيه…» أو «تُعدّ … من أهم الظواهر في العصر الحديث» (AWT-01).",
    "تكديس الروابط الآلية المتكررة مثل «علاوة على ذلك… بالإضافة إلى ذلك… فضلاً عن ذلك… ومن الجدير بالذكر…» (AWT-03/AWT-08).",
    "النعوت التضخيمية الجوفاء والمترادفات المتراكمة مثل «محوري/جوهري/حاسم/بالغ الأهمية/لا غنى عنه» (AWT-04/AWT-09/AWT-12).",
    "التقديمات الآلية والختامات المعلّبة مثل «في هذا القسم سنناقش…» أو «وفي الختام يتضح جليًا أن…» (AWT-07/AWT-10/AWT-23).",
    "الإيقاع الرتيب المتماثل (فقرات أو نقاط متطابقة الطول والبدء، ثلاثيات إنشائية متكررة، أو قوالب جاهزة) (AWT-14/AWT-15/AWT-24/AWT-27).",
    "الإسناد المجهول («تشير الدراسات» بلا مرجع) أو القفز من الارتباط إلى السببية (AWT-02/AWT-05/AWT-06).",
  ]),
  forbidden_ai_tells_en: Object.freeze([
    "Cosmic/grandiose openings ('In today's rapidly evolving world…', 'Throughout history…') (AWT-01).",
    "Stacked mechanical transitions ('Moreover… Furthermore… Additionally… It is worth noting…') (AWT-03/AWT-08).",
    "Empty hype/filler vocabulary ('delve', 'tapestry', 'pivotal', 'crucial', 'comprehensive landscape') (AWT-04/AWT-09/AWT-12).",
    "Robotic meta-signposting and cliché closings ('In this section we will explore…', 'In conclusion, it is evident that…') (AWT-07/AWT-10/AWT-23).",
    "Uniform symmetric sentence/bullet cadence and repetitive rhetorical triplets (AWT-14/AWT-15/AWT-24/AWT-27).",
    "Unattributed vagueness ('Studies show…' without a citation) or correlation-to-causation leaps (AWT-02/AWT-05/AWT-06).",
  ]),
  required_human_craft_ar: Object.freeze([
    "البدء المباشر بالموضوع أو الظاهرة والنطاق المكاني والزمني أو الدليل المقاس.",
    "تنويع طول الجمل ومطالعها طبيعيًا والربط بالتسلسل المنطقي للأفكار بدل حشو أدوات الربط.",
    "استخدام المصطلح التخصصي الدقيق والتحوّط العلمي الصادق بقدر الدليل المتاح.",
    "تطبيق فحص AWT-PRE قبل الصياغة ومراجعة ذاتية AWT-REV قبل تسليم أي نص أو نموذج تعليمي أو مسودة قسم.",
  ]),
  required_human_craft_en: Object.freeze([
    "Lead directly with the concrete subject, geography, period, method, or measured evidence.",
    "Vary sentence length and openings naturally; connect ideas by analytical progression rather than canned transitions.",
    "Use precise disciplinary terminology and calibrated scientific hedging matched to actual evidence.",
    "Apply AWT-PRE before drafting and AWT-REV self-audit before emitting any academic prose, teaching example, or section draft.",
  ]),
  pre_draft_hook: "preparePreDraftAuthenticityContext",
  self_audit_hook: "reviewAcademicWritingAuthenticity",
  edit_verify_hook: "verifyAuthenticityEdit",
  honesty_invariants: Object.freeze({
    ai_probability: null,
    human_score: null,
    authorship: "NOT_DETERMINED",
    evasion_supported: false,
    note: "Enforces genuine human scholarly prose quality and evidence precision; never claims AI-detector evasion or conceals AI assistance.",
  }),
});

/**
 * Clean Researcher-Facing Language Layer enforced across ALL 9 SIRAG interaction modes.
 * Keeps internal engineering/audit codes inside machine artifacts (JSON manifests, MCP receipts,
 * and explicitly requested technical audit reports) while translating them into plain, natural
 * academic Arabic/English during direct conversation with the researcher.
 * Always preserves genuine scientific/disciplinary standards (EPSG, DOI, CRS, NDVI, PRISMA, etc.).
 */
export const CLEAN_RESEARCHER_LANGUAGE_POLICY = Object.freeze({
  schema_version: "1.0.0",
  enforced_across_all_modes: true,
  keep_internal_codes_in_audit_only: true,
  audit_artifacts_retain_codes: true,
  principle_ar: "تُحفظ الرموز والاختصارات الهندسية الداخلية في التقارير الفنية وملفات JSON وسجلات التدقيق فقط؛ أما في الحوار المباشر مع الباحث فيخاطبه سِراج بلغة أكاديمية طبيعية واضحة ومباشرة خالية من المصطلحات البرمجية الداخلية، مع الإبقاء التام على الرموز العلمية التخصصية الحقيقية (مثل EPSG وDOI وCRS وNDVI وPRISMA).",
  principle_en: "Keep internal engineering and governance codes inside machine artifacts, JSON manifests, and explicitly requested technical audit reports. In direct chat with the researcher, translate them into plain, natural academic prose while always preserving genuine scientific standards (e.g., EPSG, DOI, CRS, NDVI, PRISMA).",
  internal_codes_to_hide_in_chat: Object.freeze([
    "ALKP",
    "ACR++",
    "AWT",
    "AWT-PRE",
    "AWT-REV",
    "E-T0..E-T5",
    "H01..H08",
    "Role R + Role E",
    "DEFERRED_ROADMAP",
    "EXECUTED_PASS",
    "PARTIAL_ACTIVATION_DETECTED",
    "ledger_sha256",
    "status_v14",
  ]),
  scientific_standards_always_preserved: Object.freeze([
    "EPSG",
    "DOI",
    "CRS",
    "NDVI",
    "NDWI",
    "NBR",
    "PRISMA",
    "MODFLOW",
    "PHREEQC",
    "SWMM",
    "QGIS",
    "GIS",
    "DEM",
  ]),
  plain_language_equivalents_ar: Object.freeze({
    ALKP: "قواعد اللغة والأسلوب العربي الأكاديمي",
    "ACR++": "ترشيد النص وتقليل الحشو والتكرار",
    AWT: "فحص أصالة وسلاسة الصياغة الأكاديمية",
    "Role R + Role E": "فصل دور الكتابة عن دور التحكيم النقدي",
    "E-T0..E-T5": "درجة التحقق (آلي/مرجعي مقابل تحكيم بشري متخصص)",
    DEFERRED_ROADMAP: "غير مشمول بتحكيم بشري مستقل بعد",
    EXECUTED_PASS: "تم التنفيذ والتحقق بنجاح",
    NOT_RUN: "لم يُنفّذ في هذه الجلسة",
    BLOCKED_EXTERNAL: "متعذّر لعدم توفر أداة أو صلاحية خارجية",
  }),
  plain_language_equivalents_en: Object.freeze({
    ALKP: "Arabic academic language and style rules",
    "ACR++": "reducing repetition and padding",
    AWT: "academic prose naturalness and authenticity review",
    "Role R + Role E": "separate drafting and critical examiner review",
    "E-T0..E-T5": "verification level (automated/reference check vs. independent human peer review)",
    DEFERRED_ROADMAP: "not independently peer-reviewed by human experts",
    EXECUTED_PASS: "completed and verified",
    NOT_RUN: "not executed in this session",
    BLOCKED_EXTERNAL: "blocked by missing external tool or permission",
  }),
});

export const INTERACTION_MODES_REGISTRY = Object.freeze({
  research: {
    id: "research",
    canonical_name: "Research",
    label_ar: "وضع الباحث (إنشاء بحث/تقرير علمي متكامل)",
    label_en: "Research Mode (Full Scientific Creation)",
    aliases_ar: ["سراج بحث", "سراج باحث", "وضع الباحث", "سراج أنشئ", "سراج انشئ", "سراج إنشاء بحث", "سراج انشاء بحث", "سراج تقرير"],
    aliases_en: ["SIRAG Research", "SIRAG Author", "SIRAG Create", "SIRAG Write"],
    summary_ar: "يُفعّل التخطيط (Plan) أولًا حتى اعتماد الفهرس، ثم ينتج البحث مع البصريات التعاونية ومراجعة تحكيمية منفصلة وتنظيم مجلد المشروع.",
    summary_en: "Auto-chains interactive Plan -> full production -> co-produced visuals/placeholders -> separate critical examiner review -> project delivery.",
    best_for: "new_work",
    auto_chains: ["plan", "mix_production", "self_critique_re", "assembly_qa"],
    always_on_capabilities: [
      "natural_human_academic_writing",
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
      "natural_human_academic_writing",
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
    always_on_capabilities: ["natural_human_academic_writing", "context_protection_lock", "scope_lock_and_conflict_guard", "delivery_and_activation_qa"],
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
    always_on_capabilities: ["natural_human_academic_writing", "scope_lock", "direct_execution"],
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
    always_on_capabilities: ["natural_human_academic_writing", "context_audit", "minimal_clarification", "scoped_execution"],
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
    summary_ar: "صرامة رسائل جامعية ونشر دولي مع تتبّع أدلة كامل وتحكيم نقدي مزدوج (فصل الكاتب عن المُحكِّم) ومراجعة فهارس ومراجع.",
    summary_en: "Full institutional/thesis rigor with claim-evidence traceability, separate writer-and-examiner critique, and strict delivery QA.",
    best_for: "existing_work",
    auto_chains: ["self_critique_re"],
    always_on_capabilities: ["natural_human_academic_writing", "evidence_traceability", "numeric_consistency", "self_critique_role_r_and_e", "strict_delivery_qa"],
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
    always_on_capabilities: ["natural_human_academic_writing", "logged_assumptions", "safety_stop_gates", "delivery_and_activation_qa"],
    opt_in_capabilities: ["network_approval", "write_approval"],
    required_stages: [
      { stage_id: "record_provisional_assumptions", title: "Log Provisional Assumptions & Scope Bounds" },
      { stage_id: "autonomous_execution_with_stop_gates", title: "Execute Within Bounds, Stopping on Policy/Evidence Conflicts" },
      { stage_id: "delivery_and_activation_qa", title: "Verify Outputs, Disclose Assumptions & Audit Completeness" },
    ],
    required_roles: ["director", "scientific-reviewer", "quality-assurance"],
    required_qa_gates: ["scope_lock", "activation_completeness"],
  },
  tutor: {
    id: "tutor",
    canonical_name: "Tutor",
    label_ar: "سِراج المُعلِّم (Tutor — تدريب وتعلّم مهارات البحث)",
    label_en: "SIRAG Tutor (Skill Training & Independent Transfer)",
    aliases_ar: ["سراج معلم", "سراج معلّم", "سراج مُعلّم", "سراج المُعلِّم", "وضع المعلم", "وضع المُعلّم"],
    aliases_en: ["SIRAG Tutor", "Tutor Mode"],
    summary_ar: "يشرح المفهوم، يعرض نموذجًا، ويدرّبك على محاولة عملية بتغذية راجعة ومهمة نقل مستقل دون كتابة البحث نيابةً عنك.",
    summary_en: "Diagnoses gaps, models the skill, coaches your own practice with feedback, and verifies independent transfer without writing for you.",
    best_for: "learning",
    auto_chains: [],
    always_on_capabilities: ["natural_human_academic_writing", "diagnostic_check", "scaffolding_and_feedback", "independent_transfer_gate", "awt_teaching_integration"],
    opt_in_capabilities: ["assistance_level (beginner|intermediate|advanced)", "method_discovery_lesson", "handoff_to_writing_coach"],
    required_stages: [
      { stage_id: "diagnose_and_model", title: "Diagnose Learner Gap & Model With Licensed Card" },
      { stage_id: "practice_and_feedback", title: "Guided Learner Attempt & Evidence-First Feedback" },
      { stage_id: "transfer_and_reflect", title: "Independent Transfer Task & Progress Card" },
    ],
    required_roles: ["director", "domain-specialist", "methods-specialist", "language-editor", "quality-assurance"],
    required_qa_gates: ["no_mastery_without_transfer", "scope_lock"],
  },
  writing_coach: {
    id: "writing_coach",
    canonical_name: "Writing Coach",
    label_ar: "سِراج الكاتب (Writing Coach — كتابة تشاركية من فهرسك)",
    label_en: "SIRAG Writing Coach (Co-Drafting From Your Approved Outline)",
    aliases_ar: ["سراج كاتب", "سراج الكاتب", "وضع الكاتب", "مساعد الكتابة"],
    aliases_en: ["SIRAG Writing Coach", "Writing Coach Mode"],
    summary_ar: "يساعدك على البدء والكتابة تحت كل عنوان في فهرسك المعتمد، مع بطاقة قسم ومراجع موثّقة ومراجعة لأصالة وسلاسة الصياغة دون إعادة التخطيط.",
    summary_en: "Turns your approved outline and authorized sources into a real first step, section card, and natural academic prose revisions without re-running Plan.",
    best_for: "existing_outline",
    auto_chains: [],
    always_on_capabilities: ["natural_human_academic_writing", "approved_outline_preservation", "section_card_and_first_step", "awt_pre_rev_verify", "zero_fabricated_citations"],
    opt_in_capabilities: ["docx_native_review_export", "handoff_to_tutor"],
    required_stages: [
      { stage_id: "section_card_and_evidence_check", title: "Section Card, Model Card & Source/Data Readiness" },
      { stage_id: "first_step_and_draft_review", title: "Real First Step & Evidence-First AWT Review" },
      { stage_id: "author_decision_and_verify", title: "Explicit Author Decision (Resolve vs Apply) & H07 Verify" },
    ],
    required_roles: ["director", "academic-writer", "source-verifier", "language-editor", "quality-assurance"],
    required_qa_gates: ["h07_edit_verification", "zero_silent_deletion", "scope_lock"],
  },
});

/**
 * Normalize text for alias matching while keeping an exact map back to raw indices
 * so `remainder` always preserves original case, DOIs, EPSG codes, equations, and punctuation.
 */
function normalizeWithMap(rawInput) {
  const raw = String(rawInput || "");
  let norm = "";
  const map = [];
  let prevSpace = false;

  for (let i = 0; i < raw.length; i += 1) {
    const ch = raw[i];
    if (/[\u064b-\u065f\u0670\u0640]/u.test(ch)) continue;
    if (/\s/u.test(ch)) {
      if (norm.length === 0 || prevSpace) continue;
      norm += " ";
      map.push(i);
      prevSpace = true;
      continue;
    }
    prevSpace = false;
    let mapped = ch.toLowerCase();
    if (mapped === "أ" || mapped === "إ" || mapped === "آ" || mapped === "ٱ") mapped = "ا";
    else if (mapped === "ة") mapped = "ه";
    else if (mapped === "ى") mapped = "ي";
    else if (mapped >= "٠" && mapped <= "٩") mapped = String(mapped.charCodeAt(0) - 0x0660);
    else if (mapped >= "۰" && mapped <= "۹") mapped = String(mapped.charCodeAt(0) - 0x06f0);
    norm += mapped;
    map.push(i);
  }
  if (norm.endsWith(" ")) {
    norm = norm.slice(0, -1);
    map.pop();
  }
  return { raw, norm, map };
}

function normText(value) {
  return normalizeWithMap(value).norm;
}

function escapeRegExp(s) {
  return String(s).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

const BOUNDARY_AFTER_RX = /^(?:$|[\s:：،,.\-–—!?؟()\[\]"'«»/\\;؛])/u;
const BOUNDARY_BEFORE_RX = /(?:^|[\s:：،,.\-–—!?؟()\[\]"'«»/\\;؛])$/u;
const NEGATION_BEFORE_RX = /(?:مش\s+(?:عايز|عاوز|محتاج|حابب)?|لا\s+(?:اريد|تستخدم|تشغل|تفعل|تفتح)?|ما\s+(?:بدي|ابغي|ابي|تستخدم)|بدون|بلا|غير|بعيدا\s+عن|do\s+not\s+(?:use|run|activate|want)|don'?t\s+(?:use|run|activate|want)|not\s+(?:using|wanting)?|avoid|without)\s*$/iu;
const COMPARISON_CONTEXT_RX = /(?:قارن\s+بين|مقارنه\s+بين|الفرق\s+بين|ايه\s+الفرق\s+بين|ما\s+الفرق\s+بين|اشرح\s+(?:لي\s+)?الفرق|ايهما\s+افضل|ايهم\s+افضل|compare\s+(?:between\s+)?|difference\s+between|which\s+is\s+better|versus|\bvs\.?\b)/iu;

function buildRegistryAliasTable() {
  const rows = [];
  for (const [modeId, spec] of Object.entries(INTERACTION_MODES_REGISTRY)) {
    const allAliases = [...(spec.aliases_ar || []), ...(spec.aliases_en || [])];
    for (const alias of allAliases) {
      const normalized = normText(alias);
      if (!normalized) continue;
      rows.push({ modeId, alias, normalized });
      if (/^sirag\s+/i.test(normalized)) rows.push({ modeId, alias: `/${alias}`, normalized: `/${normalized}` });
      if (/^سراج\s+/u.test(normalized)) rows.push({ modeId, alias: `/${alias}`, normalized: `/${normalized}` });
    }
  }
  rows.sort((a, b) => b.normalized.length - a.normalized.length);
  return rows;
}

const REGISTRY_ALIAS_TABLE = Object.freeze(buildRegistryAliasTable());

function isQuotedRange(norm, start, end) {
  const before = norm.slice(Math.max(0, start - 2), start);
  const after = norm.slice(end, Math.min(norm.length, end + 2));
  return (/["'`«(]\s*$/u.test(before) && /^\s*["'`»)]/u.test(after)) || /["'`«]\s*$/u.test(before) || /^\s*["'`»]/u.test(after);
}

const AUTO_SELECT_PHRASE_RX = /^(?:(?:يا\s+)?(?:سراج|sirag)\s*[:：،,\-]?\s*)?(?:مش\s+عارف\s+(?:اختار|افعل\s+اي\s+وضع|اعمل\s+ايه|ابدا\s+منين)|لا\s+اعرف\s+(?:اي\s+وضع|ماذا\s+اختار)|اختر\s+لي|اختار\s+انت|اختارلي|دع\s+سراج\s+يختار|خلي\s+سراج\s+يختار|انت\s+اختر\s+الوضع|not\s+sure(?:\s+which\s+mode)?|let\s+sirag\s+(?:choose|decide|pick)|you\s+(?:choose|decide|pick)(?:\s+the\s+mode)?|auto\s*(?:select|pick)(?:\s+mode)?)(?=$|[\s:：،,.\-–—!?؟])/iu;

/**
 * Detect bare SIRAG launcher calls ("سراج" / "SIRAG"), contextual menu selections (1–7),
 * Option 8 / undecided auto-select requests, or explicit mode invocations derived directly
 * from `INTERACTION_MODES_REGISTRY`.
 * Preserves raw `remainder` case/DOIs/EPSG codes and guards against negation, comparison, and quotes.
 */
export function detectInvocationCommand(prompt, options = {}) {
  const raw = String(prompt || "").trim();
  const { norm, map } = normalizeWithMap(raw);
  if (!norm) {
    return { kind: "LAUNCHER_MENU", mode: null, matched_alias: null, remainder: "", guard_triggered: null };
  }

  // Whole-number menu selection supporting BOTH v2.0 (8=tutor, 9=writing_coach, 10=auto_select)
  // AND legacy v1.1 menu snapshots (auto_select_option.number === 8).
  const fullNumMatch = /^(?:(رقم|اختر|اختيار|option|mode)\s+)?(\d{1,2})(\s*[.)\-:])?(?:\s+(.+))?$/iu.exec(norm);
  if (fullNumMatch) {
    const hasExplicitPrefix = Boolean(fullNumMatch[1]);
    const num = Number(fullNumMatch[2]);
    const hasPunctSep = Boolean(fullNumMatch[3]);
    const hasRemainder = Boolean(fullNumMatch[4] && fullNumMatch[4].trim());
    const launcherCtx = options?.launcher_context;
    const autoNum = launcherCtx?.auto_select_option?.number
      ?? (launcherCtx?.schema_version === "1.1" ? 8 : (Array.isArray(launcherCtx?.modes) && launcherCtx.modes.length >= 9 ? 10 : null));
    const activeModes = Array.isArray(launcherCtx?.modes) ? launcherCtx.modes : null;

    // Ignore numbers inside normal prose (e.g. "8 مراجع" or "10 دراسات سابقة") unless standalone or explicitly prefixed/punctuated
    const isMenuCommandShape = !hasRemainder || hasExplicitPrefix || hasPunctSep;
    const isMenuAutoMatch = isMenuCommandShape && autoNum !== null && num === Number(autoNum);
    if (isMenuAutoMatch) {
      const tokenStr = String(num);
      const tokenIdx = norm.indexOf(tokenStr);
      const tokenEnd = tokenIdx >= 0 ? tokenIdx + tokenStr.length : norm.length;
      const rawAfter = tokenEnd < map.length ? raw.slice(map[tokenEnd]).replace(/^[\s.)\-:：،,]+/u, "").trim() : "";
      return {
        kind: "AUTO_SELECT_REQUEST",
        mode: null,
        matched_alias: tokenStr,
        remainder: rawAfter,
        selected_via: Number(autoNum) === 8 ? "LAUNCHER_MENU_OPTION_8" : "LAUNCHER_MENU_OPTION_10",
        guard_triggered: null,
      };
    }

    if (isMenuCommandShape && activeModes) {
      const selected = activeModes.find(m => Number(m?.number) === num);
      if (selected && Object.hasOwn(INTERACTION_MODES_REGISTRY, selected.id)) {
        const tokenStr = String(num);
        const tokenIdx = norm.indexOf(tokenStr);
        const tokenEnd = tokenIdx >= 0 ? tokenIdx + tokenStr.length : norm.length;
        const rawAfter = tokenEnd < map.length ? raw.slice(map[tokenEnd]).replace(/^[\s.)\-:：،,]+/u, "").trim() : "";
        return {
          kind: "EXPLICIT_MODE",
          mode: selected.id,
          matched_alias: hasRemainder ? raw.slice(0, map[tokenEnd] ?? raw.length).trim() : raw,
          remainder: hasRemainder ? rawAfter : "",
          selected_via: "LAUNCHER_MENU_NUMBER",
          guard_triggered: null,
        };
      }
    }
    if (!hasRemainder && num >= 1 && num <= 10) {
      return { kind: "NATURAL_LANGUAGE", mode: null, matched_alias: null, remainder: raw, guard_triggered: "NO_MENU_CONTEXT" };
    }
  }

  // Natural-language undecided request ("مش عارف أختار" / "اختر لي" / "Let SIRAG choose")
  const autoPhrase = AUTO_SELECT_PHRASE_RX.exec(norm);
  if (autoPhrase) {
    const endIdx = autoPhrase[0].length;
    const rawEnd = endIdx < map.length ? map[endIdx] : raw.length;
    const rawRemainder = raw.slice(rawEnd).replace(/^[\s:：،,\-–—.؟?!]+/u, "").trim();
    return {
      kind: "AUTO_SELECT_REQUEST",
      mode: null,
      matched_alias: raw.slice(0, rawEnd).trim() || autoPhrase[0],
      remainder: rawRemainder,
      selected_via: "NATURAL_AUTO_SELECT_PHRASE",
      guard_triggered: null,
    };
  }

  if (/^(?:يا\s+|شغل\s+|افتح\s+|فعل\s+|تفعيل\s+)?(?:سراج|sirag|\/sirag)(?:\s*[؟?!.:،]*)?$/iu.test(norm)) {
    return { kind: "LAUNCHER_MENU", mode: null, matched_alias: raw, remainder: "", guard_triggered: null };
  }

  const isComparison = COMPARISON_CONTEXT_RX.test(norm);

  for (const row of REGISTRY_ALIAS_TABLE) {
    if (norm.startsWith(row.normalized)) {
      const endNormIdx = row.normalized.length;
      const afterNorm = norm.slice(endNormIdx);
      if (!BOUNDARY_AFTER_RX.test(afterNorm)) continue;
      if (isComparison) {
        return { kind: "NATURAL_LANGUAGE", mode: null, matched_alias: null, remainder: raw, guard_triggered: "COMPARISON" };
      }
      const rawEnd = endNormIdx < map.length ? map[endNormIdx] : raw.length;
      const rawMatched = raw.slice(0, rawEnd).trim();
      const rawRemainder = raw.slice(rawEnd).replace(/^[\s:：،,\-–—]+/u, "").trim();
      return {
        kind: "EXPLICIT_MODE",
        mode: row.modeId,
        matched_alias: rawMatched || row.alias,
        remainder: rawRemainder,
        guard_triggered: null,
      };
    }
  }

  for (const row of REGISTRY_ALIAS_TABLE) {
    const rx = new RegExp(escapeRegExp(row.normalized), "gu");
    let m;
    while ((m = rx.exec(norm)) !== null) {
      const start = m.index;
      const end = start + row.normalized.length;
      const before = norm.slice(0, start);
      const after = norm.slice(end);
      if (!BOUNDARY_BEFORE_RX.test(before) || !BOUNDARY_AFTER_RX.test(after)) continue;
      if (NEGATION_BEFORE_RX.test(before)) {
        return { kind: "NATURAL_LANGUAGE", mode: null, matched_alias: null, remainder: raw, guard_triggered: "NEGATION" };
      }
      if (isComparison) {
        return { kind: "NATURAL_LANGUAGE", mode: null, matched_alias: null, remainder: raw, guard_triggered: "COMPARISON" };
      }
      if (isQuotedRange(norm, start, end)) {
        return { kind: "NATURAL_LANGUAGE", mode: null, matched_alias: null, remainder: raw, guard_triggered: "QUOTED_MENTION" };
      }
      if (/^(?:\/?(?:sirag|سراج)\s+|وضع\s+|الوضع\s+|tutor\s+mode$|writing\s+coach\s+mode$)/iu.test(row.normalized)) {
        const rawStart = map[start] ?? 0;
        const rawEnd = end < map.length ? map[end] : raw.length;
        const rawMatched = raw.slice(rawStart, rawEnd).trim();
        const cleanedRemainder = `${raw.slice(0, rawStart).trim()} ${raw.slice(rawEnd).trim()}`
          .replace(/\s+/g, " ")
          .replace(/^[\s:：،,\-–—]+/u, "")
          .trim();
        return {
          kind: "EXPLICIT_MODE",
          mode: row.modeId,
          matched_alias: rawMatched || row.alias,
          remainder: cleanedRemainder || raw,
          guard_triggered: null,
        };
      }
    }
  }

  return { kind: "NATURAL_LANGUAGE", mode: null, matched_alias: null, remainder: raw, guard_triggered: null };
}

/**
 * Mandatory anti-freelance Intake Protocol:
 * 1) Inspect attached files/context & understand request thoroughly.
 * 2) Confirm understanding & explicitly state actual capabilities.
 * 3) Present contextual 7-mode options in the researcher's exact language.
 * 4) Enforce mode entry gates (Research -> Plan first until approved; Mix -> Checklist first).
 */
export function buildStrictIntakeProtocol({
  locale = "ar",
  hasAttachment = false,
  hasGisData = false,
  invocationKind = "NATURAL_LANGUAGE",
  selectedMode = null,
  availableCapabilities = null,
} = {}) {
  const lang = String(locale || "ar").toLowerCase().split("-")[0];
  const explicitMode = invocationKind === "EXPLICIT_MODE" ? selectedMode : null;
  const requiresModeSelection = !explicitMode;
  return {
    schema_version: "1.0",
    enforced: true,
    no_freelancing: true,
    response_language: lang,
    steps: [
      {
        step: 1,
        id: "inspect_context_and_files",
        mandatory: true,
        required_action: hasAttachment
          ? "Read and inspect the attached file/folder thoroughly (structure, language, sections, data/CRS) before proposing any mode or edit."
          : "Read and analyze the researcher's full request, goals, constraints, and existing workspace context thoroughly.",
      },
      {
        step: 2,
        id: "confirm_understanding_and_capabilities",
        mandatory: true,
        required_action: "State concisely what was understood and explicitly declare what SIRAG can actually execute with available tools and inspected files.",
      },
      {
        step: 3,
        id: "present_contextual_modes_in_user_language",
        mandatory: requiresModeSelection,
        required_action: `Present the contextual 9-mode menu + Option 10 auto-select in the researcher's language (${lang}) ordered for ${hasAttachment ? "attached manuscript/files" : "new research/open request"} and wait for explicit mode choice.`,
      },
      {
        step: 4,
        id: "enforce_mode_entry_gate",
        mandatory: true,
        required_action: explicitMode === "research"
          ? "Enter Plan mode first, collaboratively agree on the outline/blueprint, and start research execution ONLY after explicit approval."
          : explicitMode === "mix"
            ? "Open the Mix interactive checklist so the researcher selects exact categories under Scope Lock and Conflict Guard."
            : "After mode selection: Research ALWAYS runs Plan first until approval; Mix ALWAYS opens the checklist; never silently expand scope.",
      },
    ],
    mode_selection_required: requiresModeSelection,
    research_requires_plan_first: true,
    mix_requires_checklist: true,
    human_writing_mandate: NATURAL_HUMAN_WRITING_MANDATE,
    clean_researcher_language_policy: CLEAN_RESEARCHER_LANGUAGE_POLICY,
    context: {
      has_attachment: Boolean(hasAttachment),
      has_gis_data: Boolean(hasGisData),
      available_capabilities: Array.isArray(availableCapabilities) ? [...availableCapabilities] : null,
    },
  };
}

/**
 * Automatically select and activate the best-fit canonical mode (among the 7 modes)
 * when the researcher chooses Option 8 ("Not sure / Let SIRAG choose") and explains what they want.
 * Preserves all mode entry gates: Research -> Plan first; Mix -> interactive checklist.
 */
export function autoSelectModeForResearcher({
  prompt = "",
  hasAttachment = false,
  hasGisData = false,
  locale = "ar",
} = {}) {
  const raw = String(prompt || "").trim();
  const norm = normText(raw);
  const isAr = String(locale || (/[\u0600-\u06FF]/u.test(raw) ? "ar" : "en")).toLowerCase().startsWith("ar");

  if (!norm && !hasAttachment) {
    return {
      schema_version: "1.0",
      auto_selected: false,
      awaiting_user_description: true,
      selected_mode: null,
      prompt_to_user: isAr
        ? "اكتب لي ببساطة وبأي أسلوب تريده ماذا تحاول أن تنجز (مثلاً: إنشاء بحث جديد، فحص مخطوطة، تدقيق لغة وتشكيل، أو تحليل بيانات مكانية)، وسأختار وأفعّل لك الوضع الأنسب تلقائيًا."
        : "Tell me in your own words what you want to accomplish (e.g., create a new paper, review an attached draft, proofread/diacritize, or analyze spatial data), and I will automatically select and activate the best mode for you.",
    };
  }

  let selectedMode = "guided";
  let reasonAr = "طلبك استكشافي أو يحتاج توضيحًا بسيطًا أولًا، لذا فُعّل الوضع الموجَّه (Guided) لتأكيد التفاصيل الأساسية دون افتراضات.";
  let reasonEn = "Your request is exploratory or benefits from brief clarification first, so Guided mode was activated.";

  const wantsTutor = /(?:علمني|درّبني|دربني|اتعلم|أتعلم|ازاي\s+استخرج|ازاي\s+اكتب|كيف\s+اتعلم|مفهوم|اشرح\s+لي\s+كيف|teach\s+me|train\s+me|coach\s+me\s+to\s+learn|how\s+do\s+i\s+learn)/iu.test(norm);
  const wantsWritingCoach = /(?:مش\s+عارف\s+ابدا|لا\s+اعرف\s+كيف\s+ابدا|ساعدني\s+اكتب|ابدا\s+تحت\s+العنوان|(?:عندي|معايا|لدي)\s+(?:فهرس|خطه).*(?:ابدا|اكتب|كتابه|مصادر|مقدمه|منهجيه|نتائج)|لدي\s+فهرس\s+جاهز|فهرس\s+جاهز|help\s+me\s+start\s+writing|start\s+writing\s+under)/iu.test(norm);
  const wantsPlan = /(?:خطه|خطة|مقترح|فهرس|هيكل|بلان|proposal|blueprint|outline|research\s+plan)/iu.test(norm);
  const wantsNewResearch = /(?:اعمل\s+بحث\s+كامل|انشئ\s+بحث\s+كامل|اكتب\s+بحث\s+كامل|write\s+a\s+full\s+research)/iu.test(norm) || (!hasAttachment && /(?:اعمل\s+بحث|انشئ\s+بحث|اكتب\s+بحث|بحث\s+جديد|تقرير\s+علمي|ورقه\s+علميه|مقال\s+علمي|رساله|create\s+(?:a\s+)?(?:paper|report|research)|write\s+(?:a\s+)?(?:paper|report)|new\s+research)/iu.test(norm));
  const wantsDelegated = /(?:فوض|باجتهادك|اتصرف|كمل\s+لوحدك|autonomously|delegat)/iu.test(norm);
  const wantsExpert = /(?:تحكيم|لجنه\s+مناقشه|مناقشه\s+الرساله|رد\s+على\s+المحكمين|نشر\s+دولي|صارم|peer\s*review|examiner|viva|reviewer\s+response|rigorous\s+audit)/iu.test(norm);
  const wantsQuick = /(?:سريع|فقره\s+واحده|املاء\s+فقط|تصحيح\s+املائي\s+فقط|سؤال\s+سريع|مرجع\s+واحد|تحقق\s+من\s+مرجع|spelling\s+only|quick\s+(?:check|brief|question)|single\s+paragraph)/iu.test(norm);
  const multiSignals = [
    /(?:املاء|نحو|لغو|proofread|spelling|grammar)/iu.test(norm),
    /(?:حشو|تكرار|اختصار|redundancy|padding|acr)/iu.test(norm),
    /(?:تشكيل|حركات|diacrit|tashkeel)/iu.test(norm),
    /(?:ترجم|translat)/iu.test(norm),
    /(?:تنسيق|فهارس|وورد|docx|format|index)/iu.test(norm),
    /(?:مراجع|ادله|تحوط|علمي|citation|evidence|hedging|contradiction)/iu.test(norm),
    hasGisData || /(?:خريطه|خرائط|crs|gis|map|spatial)/iu.test(norm),
  ].filter(Boolean).length;

  let dualIntent = false;
  let clarifyingQuestion = null;

  if (wantsTutor && wantsWritingCoach) {
    dualIntent = true;
    selectedMode = "writing_coach";
    reasonAr = "يحمل طلبك نية مزدوجة بين تعلّم المهارة (سِراج المُعلِّم) والبدء العملي في الكتابة (سِراج الكاتب)؛ رُجّح سِراج الكاتب للبدء الفوري مع إمكانية التبديل للمُعلِّم فورًا دون فقدان السياق.";
    reasonEn = "Your request blends learning the skill (Tutor) with starting to write (Writing Coach); Writing Coach was provisionally selected, with seamless switch to Tutor.";
    clarifyingQuestion = isAr
      ? "هل تفضّل أن نبدأ الآن بشرح المهارة والتدرّب عليها أولًا (المُعلِّم) أم ببداية فقرة فعلية تحت عنوانك الجاري (الكاتب)؟"
      : "Would you like to start with guided skill practice first (Tutor) or draft the opening paragraph under your current heading (Writing Coach)?";
  } else if (wantsTutor) {
    selectedMode = "tutor";
    reasonAr = "تريد تعلّم المهارة والتدرّب عليها بنفسك، لذا فُعّل سِراج المُعلِّم (Tutor) بدورة التشخيص والنمذجة والتدريب والنقل المستقل.";
    reasonEn = "You want to learn and practice the skill yourself, so SIRAG Tutor was activated with diagnosis, modeling, practice, and independent transfer.";
  } else if (wantsWritingCoach) {
    selectedMode = "writing_coach";
    reasonAr = "لديك فهرس أو خطة وتحتاج بداية كتابة عملية تحت العنوان الجاري، لذا فُعّل سِراج الكاتب (Writing Coach) دون إعادة التخطيط.";
    reasonEn = "You already have an outline/plan and need a practical starting step under your heading, so SIRAG Writing Coach was activated without re-running Plan.";
  } else if (wantsDelegated) {
    selectedMode = "delegated";
    reasonAr = "طلبت التفويض والتنفيذ باستقلالية، لذا فُعّل الوضع المفوَّض (Delegated) مع تسجيل الافتراضات وبوابات التوقف الآمنة.";
    reasonEn = "You requested autonomous execution, so Delegated mode was activated with logged assumptions and safety stop-gates.";
  } else if (wantsNewResearch) {
    selectedMode = "research";
    reasonAr = "تريد إعداد بحث أو تقرير علمي جديد، لذا فُعّل وضع الباحث (Research) وسيبدأ إلزاميًا بوضع التخطيط (Plan) أولًا حتى نتفق على الخطة.";
    reasonEn = "You want to create a new research paper/report, so Research mode was activated—starting obligatorily with Plan mode until outline approval.";
  } else if (wantsPlan) {
    selectedMode = "plan";
    reasonAr = "تريد بناء خطة أو مقترح أو فهرس علمي، لذا فُعّل وضع التخطيط (Plan) لبناء المخطط المكون من 6 عناصر.";
    reasonEn = "You want a research plan, proposal, or outline, so standalone Plan mode was activated.";
  } else if (wantsExpert) {
    selectedMode = "expert";
    reasonAr = "طلبك يتطلب تحكيمًا علميًا صارمًا أو تدقيق ردود المحكّمين، لذا فُعّل وضع الخبير (Expert) مع تتبّع الأدلة والتحكيم النقدي المزدوج.";
    reasonEn = "Your request requires rigorous examiner/peer-review scrutiny, so Expert mode was activated with full evidence tracking and separate examiner critique.";
  } else if (hasAttachment && (multiSignals >= 2 || /(?:راجع|عدل|فحص|مراجعه|review|edit|audit)/iu.test(norm))) {
    selectedMode = "mix";
    reasonAr = "لديك ملف مرفق وتحتاج مهام مراجعة أو تحرير متعددة، لذا فُعّل الوضع المُركَّب (Mix) لتختار البنود الدقيقة التي تريدها مع قفل النطاق.";
    reasonEn = "You attached a file needing review/editing tasks, so Mix mode was activated so you can pick exact scope-locked categories.";
  } else if (wantsQuick) {
    selectedMode = "quick";
    reasonAr = "طلبك محدد وضيق النطاق، لذا فُعّل الوضع السريع (Quick) للتنفيذ المباشر دون خطوات زائدة.";
    reasonEn = "Your request is narrow and unambiguous, so Quick mode was activated for direct scoped execution.";
  }

  const entry = INTERACTION_MODES_REGISTRY[selectedMode];
  const entryGate = selectedMode === "research"
    ? "PLAN_APPROVAL_REQUIRED_FIRST"
    : selectedMode === "mix"
      ? "MIX_CHECKLIST_SELECTION_REQUIRED"
      : "STANDARD_SCOPE_LOCK";

  return {
    schema_version: "1.0",
    auto_selected: true,
    awaiting_user_description: false,
    selected_mode: selectedMode,
    canonical_name: entry.canonical_name,
    label: isAr ? entry.label_ar : entry.label_en,
    summary: isAr ? entry.summary_ar : entry.summary_en,
    reason: isAr ? reasonAr : reasonEn,
    dual_intent: dualIntent,
    ...(clarifyingQuestion ? { clarifying_question: clarifyingQuestion } : {}),
    mandatory_entry_gate: entryGate,
    activation_ledger: compileActivationLedger(selectedMode),
    human_writing_mandate: NATURAL_HUMAN_WRITING_MANDATE,
    clean_researcher_language_policy: CLEAN_RESEARCHER_LANGUAGE_POLICY,
    locale: isAr ? "ar" : "en",
  };
}

/**
 * Render the contextual 7-mode SIRAG Launcher Menu with an explicit 1-line summary under every mode
 * PLUS Option 8 ("Not sure? Let SIRAG choose for you") while keeping the canonical 7 modes intact.
 */
export function renderModeLauncher({
  hasAttachment = false,
  hasGisData = false,
  locale = "ar",
  understandingSummary = null,
  declaredCapabilities = null,
} = {}) {
  const isAr = String(locale || "ar").toLowerCase().startsWith("ar");
  const orderedIds = hasAttachment
    ? ["mix", "quick", "expert", "guided", "plan", "delegated", "research", "tutor", "writing_coach"]
    : ["research", "plan", "guided", "mix", "quick", "expert", "delegated", "tutor", "writing_coach"];

  const modes = orderedIds.map((id, idx) => {
    const entry = INTERACTION_MODES_REGISTRY[id];
    const contextNote =
      hasAttachment && id === "research"
        ? (isAr ? "لإنشاء عمل جديد من الصفر فقط (لديك ملف مرفق حاليًا)" : "For creating a brand-new work only (attachment detected)")
        : (!hasAttachment && id === "research"
          ? (isAr ? "مُوصى به لبدء بحث أو تقرير جديد متكامل — يبدأ إلزاميًا بوضع التخطيط (Plan) أولًا" : "Recommended for creating a new research paper or report — always starts with Plan mode first")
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

  const autoSelectOption = {
    number: 10,
    id: "auto_select",
    kind: "HELPER_OPTION_NOT_CANONICAL_MODE",
    label: isAr
      ? "غير متأكد؟ دع سِراج يفهم طلبك ويختار لك الوضع الأنسب تلقائيًا"
      : "Not sure? Let SIRAG understand your goal and pick the right mode automatically",
    aliases: isAr
      ? ["مش عارف أختار", "اختر لي", "اختار أنت", "دع سراج يختار", "Let SIRAG choose"]
      : ["Let SIRAG choose", "Not sure", "Auto", "مش عارف أختار"],
    summary: isAr
      ? "اكتب لي بحرية ماذا تريد أن تفعل (أو سأعتمد على رسالتك وملفاتك المرفقة)، وسأحلل طلبك وأفعّل تلقائيًا أنسب وضع من الأوضاع التسعة مع توضيح سبب الاختيار."
      : "Describe in your own words what you want to achieve (or I will analyze your message and files), and I will automatically activate the best-fit mode among the 9 modes and explain why.",
  };

  const header = isAr
    ? "## مرحبًا بك في سِرَاج (SIRAG) — اختر الوضع المناسب لبدء العمل"
    : "## Welcome to SIRAG — Choose Your Working Mode";
  const subtitle = hasAttachment
    ? (isAr
      ? "تم فحص الملف/المخطوطة المرفقة، ولذلك رُتّبت أوضاع المراجعة والتحرير أولًا (اختر بالرقم 1–10 أو بالاسم):"
      : "An attached manuscript/file was inspected, so review and editing modes appear first (pick by number 1–10 or name):")
    : (isAr
      ? "اختر الوضع المناسب بالرقم (1–10) أو اكتب `سراج` متبوعًا باسم الوضع لتفعيله بكامل إمكانياته:"
      : "Pick a mode by number (1–10) or type `SIRAG <mode>` to activate its full capability set:");

  const preamble = [];
  if (typeof understandingSummary === "string" && understandingSummary.trim()) {
    preamble.push(isAr ? `**ملخص الفهم:** ${understandingSummary.trim()}` : `**Understanding Summary:** ${understandingSummary.trim()}`);
  }
  if (Array.isArray(declaredCapabilities) && declaredCapabilities.length > 0) {
    const list = declaredCapabilities.map(c => String(c).trim()).filter(Boolean).join(isAr ? "، " : ", ");
    if (list) preamble.push(isAr ? `**ما يمكنني تنفيذه فعليًا هنا:** ${list}` : `**What I can actually execute here:** ${list}`);
  }

  const lines = [
    header,
    ...preamble,
    subtitle,
    ...modes.map(m => {
      const aliasPreview = m.aliases.slice(0, 3).map(a => `\`${a}\``).join(" · ");
      const note = m.context_note ? ` — *(${m.context_note})*` : "";
      return `${m.number}. **${m.label}** (${aliasPreview})\n   - ${m.summary}${note}`;
    }),
    `${autoSelectOption.number}. **${autoSelectOption.label}** (${autoSelectOption.aliases.slice(0, 3).map(a => `\`${a}\``).join(" · ")})\n   - ${autoSelectOption.summary}`,
    ...(hasGisData ? [isAr ? "- *تم رصد بيانات مكانية/GIS: ستُفعَّل فحوصات CRS والخرائط ضمن الوضع المختار.*" : "- *Geospatial data detected: CRS and cartographic gates will activate within your chosen mode.*"] : []),
  ];

  const mapping = Object.fromEntries(modes.map(m => [String(m.number), m.id]));
  const menuId = `sirag-menu-v2-${hasAttachment ? "attached" : "open"}-${isAr ? "ar" : "en"}`;

  return {
    schema_version: "2.0",
    menu_id: menuId,
    launcher: "sirag_contextual_mode_launcher",
    locale: isAr ? "ar" : String(locale || "en").toLowerCase().split("-")[0],
    context: { has_attachment: Boolean(hasAttachment), has_gis_data: Boolean(hasGisData) },
    recommended_mode: modes[0].id,
    mapping,
    helper_option: 10,
    modes,
    auto_select_option: autoSelectOption,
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
  const taskId = typeof options.task_id === "string" && options.task_id.trim() ? options.task_id.trim() : null;
  const inputScopeHash = typeof options.input_scope_hash === "string" && options.input_scope_hash.trim() ? options.input_scope_hash.trim() : null;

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
    ...(taskId ? { task_id: taskId } : {}),
    ...(inputScopeHash ? { input_scope_hash: inputScopeHash } : {}),
  };

  const ledgerSha256 = createHash("sha256").update(JSON.stringify(ledgerCore)).digest("hex");

  return {
    schema_version: "1.1",
    ledger_sha256: ledgerSha256,
    mode_id: spec.id,
    canonical_name: spec.canonical_name,
    ...(taskId ? { task_id: taskId } : {}),
    ...(inputScopeHash ? { input_scope_hash: inputScopeHash } : {}),
    auto_chains: [...spec.auto_chains],
    always_on_capabilities: [...spec.always_on_capabilities],
    opt_in_capabilities: [...spec.opt_in_capabilities],
    opt_in_selections: optInSelections,
    required_stages: requiredStages,
    required_roles: [...spec.required_roles],
    required_qa_gates: [...spec.required_qa_gates],
    human_writing_mandate: NATURAL_HUMAN_WRITING_MANDATE,
    clean_researcher_language_policy: CLEAN_RESEARCHER_LANGUAGE_POLICY,
    no_silent_partial_activation: true,
  };
}

const ALLOWED_CLOSING_STATUSES = new Set(["EXECUTED_PASS", "SKIPPED_BY_USER", "BLOCKED_EXTERNAL"]);
const SHA256_HEX_RX = /^[a-f0-9]{64}$/i;

function hasVerifiableEvidence(rec) {
  if (typeof rec.evidence_ref === "string" && rec.evidence_ref.trim().length > 0) return true;
  if (typeof rec.tool_receipt_id === "string" && rec.tool_receipt_id.trim().length > 0) return true;
  if (typeof rec.artifact_sha256 === "string" && SHA256_HEX_RX.test(rec.artifact_sha256.trim())) return true;
  if (Array.isArray(rec.outputs) && rec.outputs.length > 0 && rec.outputs.every(o => o && typeof o.path === "string" && o.path.trim())) return true;
  return false;
}

/**
 * Audit whether every mandatory stage in a compiled Activation Ledger was genuinely completed
 * with verifiable evidence, explicitly skipped by researcher decision, or honestly blocked with
 * a concrete reason & remedy. Rejects missing evidence, duplicate stages, and stale/mismatched receipts.
 */
export function auditActivationCompleteness(ledger, receipts = [], options = {}) {
  if (!ledger || !Array.isArray(ledger.required_stages)) {
    throw Error("Valid compiled activation ledger required");
  }
  if (!Array.isArray(receipts)) {
    throw Error("Receipts must be an array");
  }
  const requiredStageIds = new Set(ledger.required_stages.map(s => s.stage_id));
  const byStage = new Map();
  const duplicateStages = [];
  const unexpectedStages = [];
  const invalidReceipts = [];

  for (const r of receipts) {
    if (!r || typeof r.stage_id !== "string" || !r.stage_id.trim()) {
      invalidReceipts.push({ stage_id: null, code: "MISSING_STAGE_ID", reason: "Receipt missing non-empty stage_id" });
      continue;
    }
    const sid = r.stage_id.trim();
    if (!requiredStageIds.has(sid)) {
      unexpectedStages.push(sid);
      continue;
    }
    if (byStage.has(sid)) {
      duplicateStages.push(sid);
      invalidReceipts.push({ stage_id: sid, code: "DUPLICATE_STAGE_RECEIPT", reason: `Duplicate receipt for stage '${sid}' is forbidden` });
      continue;
    }
    byStage.set(sid, r);
  }

  const missingMandatory = [];
  let executedCount = 0;
  let skippedByUserCount = 0;
  let blockedExternalCount = 0;

  const stageReport = ledger.required_stages.map(st => {
    const rec = byStage.get(st.stage_id);
    if (!rec) {
      missingMandatory.push(st.stage_id);
      return { stage_id: st.stage_id, status: "MISSING_NOT_EXECUTED", ok: false };
    }
    if (rec.ledger_sha256 !== undefined && rec.ledger_sha256 !== ledger.ledger_sha256) {
      invalidReceipts.push({ stage_id: st.stage_id, code: "LEDGER_HASH_MISMATCH", reason: "Receipt ledger_sha256 does not match compiled ledger" });
      return { stage_id: st.stage_id, status: "STALE_OR_MISMATCHED_RECEIPT", ok: false };
    }
    if (rec.mode_id !== undefined && String(rec.mode_id).toLowerCase() !== ledger.mode_id) {
      invalidReceipts.push({ stage_id: st.stage_id, code: "MODE_MISMATCH", reason: `Receipt mode_id '${rec.mode_id}' does not match ledger mode '${ledger.mode_id}'` });
      return { stage_id: st.stage_id, status: "STALE_OR_MISMATCHED_RECEIPT", ok: false };
    }
    if (ledger.input_scope_hash && rec.input_scope_hash !== undefined && rec.input_scope_hash !== ledger.input_scope_hash) {
      invalidReceipts.push({ stage_id: st.stage_id, code: "STALE_INPUT_SCOPE", reason: "Receipt input_scope_hash does not match current input version" });
      return { stage_id: st.stage_id, status: "STALE_OR_MISMATCHED_RECEIPT", ok: false };
    }
    if (ledger.task_id && rec.task_id !== undefined && rec.task_id !== ledger.task_id) {
      invalidReceipts.push({ stage_id: st.stage_id, code: "TASK_ID_MISMATCH", reason: "Receipt task_id does not match compiled ledger task_id" });
      return { stage_id: st.stage_id, status: "STALE_OR_MISMATCHED_RECEIPT", ok: false };
    }
    const status = String(rec.status || "");
    if (!ALLOWED_CLOSING_STATUSES.has(status)) {
      invalidReceipts.push({ stage_id: st.stage_id, code: "UNSUPPORTED_STATUS", reason: `Unsupported closing status '${status}'` });
      return { stage_id: st.stage_id, status, ok: false };
    }
    if (status === "SKIPPED_BY_USER") {
      if (!String(rec.decision_id || rec.reason || "").trim()) {
        invalidReceipts.push({ stage_id: st.stage_id, code: "SKIP_DECISION_REQUIRED", reason: "SKIPPED_BY_USER requires explicit decision_id or reason" });
        return { stage_id: st.stage_id, status, ok: false };
      }
      skippedByUserCount += 1;
      return { stage_id: st.stage_id, status, decision_id: rec.decision_id ?? null, reason: rec.reason ?? null, ok: true };
    }
    if (status === "BLOCKED_EXTERNAL") {
      if (!String(rec.reason || "").trim() || !String(rec.remedy || "").trim()) {
        invalidReceipts.push({ stage_id: st.stage_id, code: "BLOCKER_DETAILS_REQUIRED", reason: "BLOCKED_EXTERNAL requires both reason and remedy" });
        return { stage_id: st.stage_id, status, ok: false };
      }
      blockedExternalCount += 1;
      return { stage_id: st.stage_id, status, reason: rec.reason, remedy: rec.remedy, impact: rec.impact ?? "SUBSTANTIVE", ok: true };
    }
    if (rec.artifact_sha256 !== undefined && !SHA256_HEX_RX.test(String(rec.artifact_sha256).trim())) {
      invalidReceipts.push({ stage_id: st.stage_id, code: "INVALID_ARTIFACT_SHA256", reason: "artifact_sha256 must be a valid 64-character hex digest" });
      return { stage_id: st.stage_id, status: "INVALID_EVIDENCE", ok: false };
    }
    if (!hasVerifiableEvidence(rec)) {
      invalidReceipts.push({
        stage_id: st.stage_id,
        code: "MISSING_EXECUTION_EVIDENCE",
        reason: "EXECUTED_PASS requires verifiable evidence_ref, tool_receipt_id, artifact_sha256, or outputs",
      });
      return { stage_id: st.stage_id, status: "EVIDENCE_MISSING", ok: false };
    }
    if (options.require_ledger_binding === true && rec.ledger_sha256 !== ledger.ledger_sha256) {
      invalidReceipts.push({
        stage_id: st.stage_id,
        code: "LEDGER_BINDING_REQUIRED",
        reason: "Strict audit requires receipt.ledger_sha256 to match ledger.ledger_sha256",
      });
      return { stage_id: st.stage_id, status: "UNBOUND_RECEIPT", ok: false };
    }
    executedCount += 1;
    return {
      stage_id: st.stage_id,
      status: "EXECUTED_PASS",
      evidence_ref: rec.evidence_ref ?? null,
      tool_receipt_id: rec.tool_receipt_id ?? null,
      artifact_sha256: rec.artifact_sha256 ?? null,
      ok: true,
    };
  });

  const allStagesAccounted = missingMandatory.length === 0 && invalidReceipts.length === 0 && duplicateStages.length === 0;
  const executionComplete = allStagesAccounted && blockedExternalCount === 0;
  const executionOutcome = !allStagesAccounted
    ? "PARTIAL"
    : (blockedExternalCount > 0 ? "BLOCKED_EXTERNAL" : "PASS");

  return {
    schema_version: "1.1",
    mode_id: ledger.mode_id,
    ledger_sha256: ledger.ledger_sha256,
    all_stages_accounted: allStagesAccounted,
    complete: executionComplete,
    can_declare_complete: executionComplete,
    execution_outcome: executionOutcome,
    status: !allStagesAccounted
      ? "PARTIAL_ACTIVATION_DETECTED"
      : (blockedExternalCount > 0 ? "COMPLETE_WITH_DISCLOSED_BLOCKERS" : "FULL_ACTIVATION_VERIFIED"),
    total_mandatory_stages: ledger.required_stages.length,
    executed_count: executedCount,
    skipped_by_user_count: skippedByUserCount,
    blocked_external_count: blockedExternalCount,
    missing_mandatory: missingMandatory,
    duplicate_stages: duplicateStages,
    unexpected_stages: unexpectedStages,
    invalid_receipts: invalidReceipts,
    stages: stageReport,
  };
}

/**
 * Deep Research depth profiles wired into SIRAG's 9 existing modes (no 10th mode).
 * Enforces explicit PRISMA separation: early stopping on saturation is forbidden for systematic reviews.
 */
export const DEEP_RESEARCH_DEPTH_PROFILES = Object.freeze({
  focused: Object.freeze({ id: "focused", max_works: 10, max_rounds: 2, target_minutes: 5, saturation_rounds: 2, allow_early_stop_non_systematic: true }),
  comparative: Object.freeze({ id: "comparative", max_works: 30, max_rounds: 4, target_minutes: 20, saturation_rounds: 2, allow_early_stop_non_systematic: true }),
  deep: Object.freeze({ id: "deep", max_works: 80, max_rounds: 8, target_minutes: 60, saturation_rounds: 2, allow_early_stop_non_systematic: true }),
  extended: Object.freeze({ id: "extended", max_works: 500, max_rounds: 10, target_minutes: null, saturation_rounds: null, allow_early_stop_non_systematic: false, requires_explicit_budget_approval: true }),
});

/**
 * Format deep-research progress strictly in clean, natural academic prose for the researcher
 * (CLEAN_RESEARCHER_LANGUAGE_POLICY: zero internal codes like H07, Role R/E, E-T0..E-T5, DR-P0..P7, status_v14).
 */
export function formatResearchProgressForResearcher(metrics = {}, locale = "ar") {
  const isAr = String(locale || "ar").toLowerCase().startsWith("ar");
  const uniqueWorks = Number(metrics.unique_works ?? 0);
  const independentClusters = Number(metrics.independent_clusters ?? uniqueWorks);
  const fullTextRead = Number(metrics.full_text_read ?? 0);
  const abstractsOnly = Number(metrics.abstracts_only ?? 0);
  const metadataOnly = Number(metrics.metadata_only ?? 0);
  const contradictions = Number(metrics.contradictions_found ?? 0);
  const gaps = Number(metrics.open_gaps ?? 0);
  const counterChecked = metrics.counter_evidence_checked === true;
  const isAutomatedOnly = metrics.human_reviewed !== true;

  if (isAr) {
    return [
      `ملخص تقدم المراجعة والأدلة العلمية:`,
      `- الأعمال الفريدة المسترجعة: ${uniqueWorks} عملًا (تمثل ${independentClusters} مجموعة دليل مستقلة بعد تجميع النسخ والتقارير المشتقة).`,
      `- مستوى قراءة النصوص: ${fullTextRead} نصّ كامل مقروء، ${abstractsOnly} ملخص فقط، و${metadataOnly} سجل بيانات وصفية فقط.`,
      `- التعارضات والفجوات المرصودة: ${contradictions} حالة تعارض/عدم قابلية للمقارنة، و${gaps} فجوة بحثية مقيدة بنطاق البحث.`,
      `- فحص الأدلة المضادة: ${counterChecked ? "تم تنفيذ جولة بحث مضاد وموثّقة" : "لم تُنفّذ جولة البحث المضاد بعد؛ تبقى الاستنتاجات مبدئية"}.`,
      `- حدود التحقق: ${isAutomatedOnly ? "هذه المراجعة آلية ومبنية على فحص المصادر المتاحة، وليست بديلاً عن التحكيم البشري المتخصص." : "تتضمن مراجعة بشرية موثّقة."}`,
    ].join("\n");
  }
  return [
    `Research & Evidence Progress Summary:`,
    `- Unique works retrieved: ${uniqueWorks} (representing ${independentClusters} independent evidence clusters after grouping duplicates and derivative reports).`,
    `- Text inspection depth: ${fullTextRead} full texts read, ${abstractsOnly} abstracts only, and ${metadataOnly} metadata-only records.`,
    `- Observed conflicts and gaps: ${contradictions} contradiction or non-comparability cases, and ${gaps} coverage-qualified gaps.`,
    `- Counter-evidence pass: ${counterChecked ? "Executed and logged" : "Not yet executed; conclusions remain provisional"}.`,
    `- Verification scope: ${isAutomatedOnly ? "This check is automated and grounded in inspected sources, not independent human peer review." : "Includes documented human review."}`,
  ].join("\n");
}
