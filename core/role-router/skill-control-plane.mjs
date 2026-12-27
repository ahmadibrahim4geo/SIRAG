/**
 * SIRAG v4.8.0 — Unified Skill Control Plane, 5-Persona Command Launcher, Direct Skill Shortcuts,
 * Reviewer Sequential Wizard & Full-Activation Ledger.
 *
 * Consolidates the researcher-facing surface into 5 clear personas (`researcher`, `reviewer`,
 * `examiner`, `mentor_writer`, `skill`) with invisible Guided intake behavior, 10 bilingual
 * direct skill shortcuts (`/سراج ...` / `/SIRAG ...`), full Research Board enforcement on every
 * mode and skill, and 100% backward-compatible aliasing for all legacy 9-mode commands.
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
    label_ar: "سِراج الباحث (إنشاء بحث/تقرير علمي متكامل)",
    label_en: "SIRAG Researcher (Full Scientific Creation)",
    aliases_ar: ["سراج باحث", "سراج بحث", "وضع الباحث", "سراج أنشئ", "سراج انشئ", "سراج إنشاء بحث", "سراج انشاء بحث", "سراج تقرير"],
    aliases_en: ["SIRAG Research", "SIRAG Researcher", "SIRAG Author", "SIRAG Create", "SIRAG Write"],
    persona_id: "researcher",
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
    label_ar: "وضع التخطيط (جزء من سِراج الباحث — خطة فقط)",
    label_en: "Plan Mode (Researcher Blueprint-Only Path)",
    aliases_ar: ["سراج خطة", "سراج خطه", "سراج بلان", "وضع الخطة", "وضع الخطه", "سراج تخطيط"],
    aliases_en: ["SIRAG Plan", "SIRAG Blueprint", "SIRAG Outline"],
    persona_id: "researcher",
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
    label_ar: "سِراج المراجِع (مراجعة شاملة وتصحيح وتنسيق على 3 ملفات)",
    label_en: "SIRAG Reviewer (Full 10-Item Review & 3-File Formatted Pipeline)",
    aliases_ar: ["سراج مراجع", "سراج مراجِع", "سراج مراجعة", "سراج مراجعه", "وضع المراجع", "سراج ميكس", "وضع الميكس", "الميكس"],
    aliases_en: ["SIRAG Review", "SIRAG Reviewer", "SIRAG Mix", "Mix Mode", "Custom Mix"],
    persona_id: "reviewer",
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
    label_ar: "سِراج مهارة (تنفيذ مباشر لمهارة محددة)",
    label_en: "SIRAG Skill (Direct Single-Skill Execution)",
    aliases_ar: ["سراج مهارة", "سراج مهاره", "سراج مهارات", "سراج سريع", "الوضع السريع"],
    aliases_en: ["SIRAG Skill", "SIRAG Skills", "SIRAG Quick", "Quick Mode"],
    persona_id: "skill",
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
    label_ar: "السلوك الموجَّه التلقائي (داخلي — لا يظهر في القائمة)",
    label_en: "Guided Intake Behavior (Internal Default — Hidden From Menu)",
    aliases_ar: ["سراج موجه", "سراج موجّه", "الوضع الموجه"],
    aliases_en: ["SIRAG Guided", "Guided Mode"],
    persona_id: "guided_behavior",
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
    label_ar: "سِراج المحكّم (تقييم وأسئلة مناقشة دون تعديل الملف)",
    label_en: "SIRAG Examiner (Read-Only Peer Review & Defense Questions)",
    aliases_ar: ["سراج محكم", "سراج محكّم", "سراج المحكم", "سراج تحكيم", "وضع المحكم", "سراج خبير", "وضع الخبير"],
    aliases_en: ["SIRAG Examiner", "Examiner Mode", "SIRAG Expert", "Expert Mode"],
    persona_id: "examiner",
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
    label_ar: "الوضع المفوَّض (مُدمج داخل سِراج الباحث)",
    label_en: "Delegated Behavior (Built Into SIRAG Researcher)",
    aliases_ar: ["سراج مفوض", "سراج مفوّض", "الوضع المفوض"],
    aliases_en: ["SIRAG Delegated", "Delegated Mode"],
    persona_id: "researcher",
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
    label_ar: "سِراج المعلّم والكاتب — مسار المعلّم (تدريب وتعلّم مهارات البحث)",
    label_en: "SIRAG Mentor & Writer — Tutor Path (Skill Training & Transfer)",
    aliases_ar: ["سراج معلم", "سراج معلّم", "سراج مُعلّم", "سراج المُعلِّم", "وضع المعلم", "وضع المُعلّم", "سراج المعلم والكاتب", "سراج معلم وكاتب"],
    aliases_en: ["SIRAG Tutor", "Tutor Mode", "SIRAG Mentor"],
    persona_id: "mentor_writer",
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
    label_ar: "سِراج المعلّم والكاتب — مسار الكاتب (كتابة تشاركية من فهرسك)",
    label_en: "SIRAG Mentor & Writer — Writer Path (Co-Drafting From Your Outline)",
    aliases_ar: ["سراج كاتب", "سراج الكاتب", "وضع الكاتب", "مساعد الكتابة"],
    aliases_en: ["SIRAG Writer", "SIRAG Writing Coach", "Writing Coach Mode"],
    persona_id: "mentor_writer",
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

export const CANONICAL_PERSONAS_REGISTRY = Object.freeze({
  researcher: Object.freeze({
    id: "researcher",
    number_default: 1,
    engine_mode: "research",
    absorbs_legacy_modes: Object.freeze(["research", "plan", "delegated"]),
    command_ar: "/سراج باحث",
    command_en: "/SIRAG research",
    label_ar: "سِراج الباحث",
    label_en: "SIRAG Researcher",
    summary_ar: "إنشاء بحث كامل: خطة ← بيانات ← أدبيات ← تحليل ← كتابة ← تحكيم ذاتي ← تسليم (أو «خطة فقط»).",
    summary_en: "Full scientific creation: plan -> data -> literature -> analysis -> natural human writing -> self-critique -> delivery (or plan-only).",
    edits_existing_file: false,
    creates_new_files: true,
    voice_policy: "natural_human_academic_prose",
    autonomous_stop_gates: Object.freeze(["before_online_download", "unclear_source_license", "conflicting_sources"]),
    research_board: Object.freeze({
      executor: ["director", "domain-specialist", "methods-specialist", "data-collector", "literature-researcher", "academic-writer", "document-specialist"],
      independent_reviewer: ["scientific-reviewer", "integrity-reviewer", "source-verifier"],
      qa: ["quality-assurance"],
      internal_roles_disclosure: "Internal functionally separated SIRAG roles; not independent human peer review.",
    }),
  }),
  reviewer: Object.freeze({
    id: "reviewer",
    number_default: 2,
    engine_mode: "mix",
    absorbs_legacy_modes: Object.freeze(["mix"]),
    command_ar: "/سراج مراجع",
    command_en: "/SIRAG review",
    label_ar: "سِراج المراجِع",
    label_en: "SIRAG Reviewer",
    summary_ar: "مراجعة شاملة لملفك (10 بنود إلزامية + أسئلة متسلسلة) وإخراج 3 ملفات منسّقة مع الحفاظ على أسلوبك.",
    summary_en: "Full 10-item manuscript review with sequential questions and a 3-file formatted pipeline preserving the author's voice 100%.",
    edits_existing_file: true,
    creates_new_files: true,
    voice_policy: "preserve_researcher_voice_100pct",
    three_file_pipeline: true,
    research_board: Object.freeze({
      executor: ["language-editor", "scientific-reviewer", "document-specialist"],
      independent_reviewer: ["integrity-reviewer", "source-verifier"],
      qa: ["quality-assurance"],
      internal_roles_disclosure: "Internal functionally separated SIRAG roles; not independent human peer review.",
    }),
  }),
  examiner: Object.freeze({
    id: "examiner",
    number_default: 3,
    engine_mode: "expert",
    absorbs_legacy_modes: Object.freeze(["expert"]),
    command_ar: "/سراج محكم",
    command_en: "/SIRAG examiner",
    label_ar: "سِراج المحكّم",
    label_en: "SIRAG Examiner",
    summary_ar: "يقرأ الرسالة ويقيّمها ويضع أسئلة مناقشة ومناقشة تجريبية اختيارية دون تعديل حرف واحد في ملفك.",
    summary_en: "Read-only committee examiner: review report, manuscript-grounded defense questions, optional mock viva, zero file edits.",
    edits_existing_file: false,
    creates_new_files: false,
    write_policy: "read_only",
    voice_policy: "natural_human_academic_prose",
    handoff_offer: "reviewer",
    research_board: Object.freeze({
      executor: ["scientific-reviewer", "domain-specialist"],
      independent_reviewer: ["integrity-reviewer", "source-verifier"],
      qa: ["quality-assurance"],
      internal_roles_disclosure: "Internal functionally separated SIRAG roles; not independent human peer review.",
    }),
  }),
  mentor_writer: Object.freeze({
    id: "mentor_writer",
    number_default: 4,
    engine_mode: "tutor",
    sub_modes: Object.freeze(["tutor", "writing_coach"]),
    absorbs_legacy_modes: Object.freeze(["tutor", "writing_coach"]),
    command_ar: "/سراج معلم | /سراج كاتب",
    command_en: "/SIRAG tutor | /SIRAG writer",
    label_ar: "سِراج المعلّم والكاتب",
    label_en: "SIRAG Mentor & Writer",
    summary_ar: "يبدأ بسؤال واحد: أعلّمك المهارة أم أساعدك تكتب وفقًا لخطتك؟ (مع استغلال كامل إمكانيات سِراج).",
    summary_en: "Starts with one question: teach you the skill or co-draft from your outline? (never writes the thesis for you).",
    opening_question_ar: "محتاج أعلّمك المهارة، ولا محتاج أساعدك في الكتابة وفقًا لخطتك؟",
    opening_question_en: "Do you want me to teach you the skill, or help you co-draft section by section from your outline?",
    edits_existing_file: false,
    creates_new_files: false,
    voice_policy: "natural_human_academic_prose",
    research_board: Object.freeze({
      executor: ["domain-specialist", "methods-specialist", "academic-writer", "language-editor"],
      independent_reviewer: ["scientific-reviewer", "source-verifier"],
      qa: ["quality-assurance"],
      internal_roles_disclosure: "Internal functionally separated SIRAG roles; not independent human peer review.",
    }),
  }),
  skill: Object.freeze({
    id: "skill",
    number_default: 5,
    engine_mode: "quick",
    absorbs_legacy_modes: Object.freeze(["quick"]),
    command_ar: "/سراج مهارة",
    command_en: "/SIRAG skill",
    label_ar: "سِراج مهارة",
    label_en: "SIRAG Skill",
    summary_ar: "قائمة مهارات في 6 مجموعات أو استدعاء مباشر لمهارة واحدة (ترجمة، تشكيل، أدبيات، خرائط...) مع هيئتها البحثية.",
    summary_en: "6-group skill menu or direct single-skill invocation (translate, diacritize, litreview, maps...) with its full Research Board.",
    edits_existing_file: "skill_dependent",
    creates_new_files: "skill_dependent",
    voice_policy: "skill_dependent",
    research_board: Object.freeze({
      executor: ["director", "domain-specialist"],
      independent_reviewer: ["scientific-reviewer"],
      qa: ["quality-assurance"],
      internal_roles_disclosure: "Internal functionally separated SIRAG roles; not independent human peer review.",
    }),
  }),
});

export const SKILL_MENU_GROUPS = Object.freeze([
  Object.freeze({
    id: "language",
    title_ar: "اللغة",
    title_en: "Language",
    shortcuts: Object.freeze(["proofread", "diacritize", "translate", "reduce"]),
    skills: Object.freeze(["arabic-proofreading", "english-proofreading", "arabic-diacritization", "academic-translation", "academic-writing-authenticity"]),
    examples_ar: "تدقيق لغوي · تشكيل · ترجمة أكاديمية · تقليل الحشو",
    examples_en: "Proofreading · Diacritization · Academic translation · Content reduction",
  }),
  Object.freeze({
    id: "literature_sources",
    title_ar: "المصادر والأدبيات",
    title_en: "Literature & Sources",
    shortcuts: Object.freeze(["litreview", "citations"]),
    skills: Object.freeze(["literature-review", "systematic-review", "source-verification", "claim-evidence-verification", "research-gap-detection", "bibliometrics"]),
    examples_ar: "مراجعة الأدبيات (LRA) · مراجعة منهجية (PRISMA) · التحقق من المراجع · الفجوة البحثية",
    examples_en: "Literature Review Assistant (LRA) · Systematic review (PRISMA) · Citation verification · Research gaps",
  }),
  Object.freeze({
    id: "data",
    title_ar: "البيانات",
    title_en: "Data",
    shortcuts: Object.freeze(["data"]),
    skills: Object.freeze(["data-source-discovery", "local-geospatial-data-discovery", "geospatial-data-inspection", "scientific-data-quality", "data-preparation", "field-research"]),
    examples_ar: "البحث عن بيانات معتمدة · فحص طبقات GIS · جودة البيانات وتجهيزها",
    examples_en: "Authorized data discovery · GIS layer inspection · Data quality & preparation",
  }),
  Object.freeze({
    id: "analysis",
    title_ar: "التحليل",
    title_en: "Analysis",
    shortcuts: Object.freeze(["stats"]),
    skills: Object.freeze(["statistical-analysis", "equation-validation", "spatial-analysis", "spatial-statistics", "network-analysis", "terrain-analysis", "hydrological-analysis", "multicriteria-analysis", "remote-sensing-analysis"]),
    examples_ar: "إحصاء ومعادلات · تحليل مكاني · تضاريس وهيدرولوجيا · استشعار عن بُعد",
    examples_en: "Statistics & equations · Spatial analysis · Terrain & hydrology · Remote sensing",
  }),
  Object.freeze({
    id: "maps_visuals",
    title_ar: "الخرائط والأشكال",
    title_en: "Maps & Visuals",
    shortcuts: Object.freeze(["maps"]),
    skills: Object.freeze(["scientific-map-production", "scientific-cartography", "cartographic-color-science", "cartographic-symbolization", "cartographic-quality-assurance", "map-analysis", "table-analysis", "chart-analysis", "scientific-visualization"]),
    examples_ar: "إنتاج خريطة · ألوان وتصنيف · جداول ورسوم بيانية",
    examples_en: "Map production · Cartographic color & classification · Tables & charts",
  }),
  Object.freeze({
    id: "formatting_delivery",
    title_ar: "التنسيق والتسليم",
    title_en: "Formatting & Delivery",
    shortcuts: Object.freeze(["format"]),
    skills: Object.freeze(["arabic-academic-formatting", "academic-document-indexing", "document-production", "scientific-document-architecture", "academic-document-quality-assurance"]),
    examples_ar: "تنسيق عربي RTL/LTR · فهارس وترقيم · إخراج التقرير",
    examples_en: "Academic RTL/LTR formatting · Indexes & numbering · Report delivery",
  }),
]);

export const DIRECT_SKILL_SHORTCUTS_REGISTRY = Object.freeze({
  translate: Object.freeze({
    id: "translate",
    group_id: "language",
    command_ar: "/سراج ترجمة",
    command_en: "/SIRAG translate",
    aliases_ar: ["سراج ترجمة", "سراج ترجمه", "سراج مترجم", "سراج ترجم"],
    aliases_en: ["SIRAG translate", "SIRAG translation", "SIRAG translator"],
    summary_ar: "ترجمة أكاديمية + مراجعة الترجمة (المعنى والأرقام والوحدات والمصطلحات من القاموس الجغرافي).",
    summary_en: "Academic translation + independent translation review (meaning, numbers, units, claim strength & SGD glossary).",
    route_mode: "academic-translation",
    skills: Object.freeze(["academic-translation"]),
    uses_three_file_pipeline: false,
    required_user_inputs_ar: "النص أو الملف واتجاه الترجمة (عربي ⇄ إنجليزي أو لغة أخرى).",
    required_user_inputs_en: "Text or file and target language direction.",
    research_board: Object.freeze({
      executor: ["academic-writer", "language-editor"],
      independent_reviewer: ["scientific-reviewer", "domain-specialist"],
      qa: ["quality-assurance"],
      role_note_ar: "المترجم الأكاديمي يترجم، ومراجع الترجمة يطابق المعنى والأرقام والوحدات وقوة الادعاء والمصطلحات، وضبط الجودة يتحقق من الاتجاه والتنسيق.",
      role_note_en: "Academic translator translates, independent translation reviewer audits meaning/numbers/units/claim-strength/terms, QA verifies bidi & formatting.",
      internal_roles_disclosure: "Internal functionally separated SIRAG roles; not independent human peer review.",
    }),
  }),
  diacritize: Object.freeze({
    id: "diacritize",
    group_id: "language",
    command_ar: "/سراج تشكيل",
    command_en: "/SIRAG diacritize",
    aliases_ar: ["سراج تشكيل", "سراج ضبط", "سراج حركات"],
    aliases_en: ["SIRAG diacritize", "SIRAG diacritization", "SIRAG tashkeel"],
    summary_ar: "تشكيل النص العربي مع حماية الحروف الأصلية والآيات والأسماء والأرقام (وعلى 3 ملفات للـ Word).",
    summary_en: "Arabic vocalization preserving base letters, Quranic verses, names & numbers (3-file pipeline for DOCX).",
    route_mode: "arabic-diacritization",
    skills: Object.freeze(["arabic-diacritization"]),
    uses_three_file_pipeline: true,
    required_user_inputs_ar: "النص أو ملف Word ومستوى التشكيل المطلوب (حروف ملتبسة / متوازن / كامل / أواخر الكلمات).",
    required_user_inputs_en: "Text or DOCX file and requested diacritization level (D1/D2/D4/D5).",
    research_board: Object.freeze({
      executor: ["language-editor"],
      independent_reviewer: ["integrity-reviewer"],
      qa: ["quality-assurance"],
      role_note_ar: "محرر لغوي للتشكيل، ومراجع لغوي ثانٍ يتأكد من عدم تغيير الحروف الأصلية أو الآيات أو الأسماء، وضبط الجودة.",
      role_note_en: "Language editor vocalizes, independent reviewer verifies base letters/verses/names untouched, QA checks final file.",
      internal_roles_disclosure: "Internal functionally separated SIRAG roles; not independent human peer review.",
    }),
  }),
  proofread: Object.freeze({
    id: "proofread",
    group_id: "language",
    command_ar: "/سراج تدقيق",
    command_en: "/SIRAG proofread",
    aliases_ar: ["سراج تدقيق", "سراج تدقيق لغوي", "سراج املاء", "سراج إملاء"],
    aliases_en: ["SIRAG proofread", "SIRAG proofreading", "SIRAG spelling"],
    summary_ar: "تدقيق لغوي فقط (إملاء ونحو وترقيم) دون المساس بأسلوب الباحث، مع 3 ملفات للـ Word.",
    summary_en: "Proofreading only (spelling, grammar, punctuation) preserving author voice via the 3-file DOCX pipeline.",
    route_mode: "proofreading",
    skills: Object.freeze(["arabic-proofreading", "english-proofreading"]),
    uses_three_file_pipeline: true,
    required_user_inputs_ar: "النص أو ملف Word المطلوب تدقيقه.",
    required_user_inputs_en: "Text or DOCX file to proofread.",
    research_board: Object.freeze({
      executor: ["language-editor"],
      independent_reviewer: ["integrity-reviewer"],
      qa: ["quality-assurance"],
      internal_roles_disclosure: "Internal functionally separated SIRAG roles; not independent human peer review.",
    }),
  }),
  reduce: Object.freeze({
    id: "reduce",
    group_id: "language",
    command_ar: "/سراج حشو",
    command_en: "/SIRAG reduce",
    aliases_ar: ["سراج حشو", "سراج اختصار", "سراج تقليل الحشو", "سراج تقليل حشو"],
    aliases_en: ["SIRAG reduce", "SIRAG concision", "SIRAG acr"],
    summary_ar: "تقليل الحشو والتكرار والاستطراد مع حماية النتائج والأرقام والادعاءات، على 3 ملفات للـ Word.",
    summary_en: "Reduce padding and repetition while protecting facts, numbers & evidence via the 3-file DOCX pipeline.",
    route_mode: "content-reduction",
    skills: Object.freeze(["scientific-review", "academic-writing-authenticity"]),
    uses_three_file_pipeline: true,
    required_user_inputs_ar: "النص أو ملف Word المطلوب ترشيده.",
    required_user_inputs_en: "Text or DOCX file to rationalize.",
    research_board: Object.freeze({
      executor: ["language-editor"],
      independent_reviewer: ["integrity-reviewer", "scientific-reviewer"],
      qa: ["quality-assurance"],
      internal_roles_disclosure: "Internal functionally separated SIRAG roles; not independent human peer review.",
    }),
  }),
  litreview: Object.freeze({
    id: "litreview",
    group_id: "literature_sources",
    command_ar: "/سراج أدبيات",
    command_en: "/SIRAG litreview",
    aliases_ar: ["سراج أدبيات", "سراج ادبيات", "سراج دراسات سابقة", "سراج دراسات سابقه", "سراج مراجعة ادبيات", "سراج مراجعة أدبيات", "سراج lra"],
    aliases_en: ["SIRAG litreview", "SIRAG lra", "SIRAG literature", "SIRAG literature review", "SIRAG review-assistant", "SIRAG literature review assistant"],
    summary_ar: "مساعد مراجعة الأدبيات (LRA): خطة بحث ← جمع مصادر ← تحميل قانوني ← فرز ← قراءة ← فجوة ← كتابة ← تصدير.",
    summary_en: "Literature Review Assistant (LRA): search plan -> source discovery -> lawful OA download -> screening -> extraction -> gap synthesis -> chapter -> citation export.",
    route_mode: "literature-review",
    skills: Object.freeze(["literature-review", "systematic-review", "research-gap-detection", "source-verification", "claim-evidence-verification"]),
    integration_id: "literature-review-assistant",
    uses_three_file_pipeline: false,
    workflow_steps: Object.freeze([
      { step: 1, id: "search_plan", title_ar: "خطة البحث (كلمات مفتاحية عربي/إنجليزي، قواعد بيانات، شروط إدخال واستبعاد)", title_en: "Search plan (bilingual keywords, databases, inclusion/exclusion criteria)" },
      { step: 2, id: "source_collection", title_ar: "جمع المصادر (Crossref/OpenAlex/Europe PMC/DOAJ/arXiv بعد موافقتك على الإنترنت)", title_en: "Source discovery (Crossref/OpenAlex/Europe PMC/DOAJ/arXiv after network approval)", requires_network_consent: true },
      { step: 3, id: "lawful_oa_download", title_ar: "تحميل المتاح مجانًا بشكل قانوني فقط", title_en: "Lawful open-access download only", requires_network_consent: true },
      { step: 4, id: "screening_and_dedupe", title_ar: "الفرز وحذف المكرر وتوثيق سبب استبعاد كل دراسة", title_en: "Deduplication and screening with logged exclusion reasons" },
      { step: 5, id: "extraction_and_reading", title_ar: "قراءة الدراسات واستخراج المنهج والمنطقة والفترة والنتائج والقيود", title_en: "Read studies and extract methods, AOI, period, findings & limitations" },
      { step: 6, id: "comparative_gap_synthesis", title_ar: "المقارنة وتحديد أين وصلت الأبحاث والفجوة والتناقضات", title_en: "Comparative synthesis, coverage-qualified gaps & contradictions" },
      { step: 7, id: "evidence_bound_chapter", title_ar: "كتابة فصل الدراسات السابقة مع ربط كل جملة بمرجعها", title_en: "Draft literature chapter with every claim linked to its verified source" },
      { step: 8, id: "reference_export", title_ar: "تصدير المراجع لـ Zotero/EndNote (RIS/BibTeX/CSL) أو قائمة مراجع بالأسلوب المختار", title_en: "Export references to Zotero/EndNote (RIS/BibTeX/CSL) or formatted bibliography" },
    ]),
    required_user_inputs_ar: "موضوع البحث والنطاق المكاني والزمني، وتحديد هل تتيح البحث على الإنترنت أم من ملفاتك المحلية فقط.",
    required_user_inputs_en: "Research topic, geographic/temporal scope, and whether online public database search is authorized.",
    research_board: Object.freeze({
      executor: ["literature-researcher", "academic-writer"],
      independent_reviewer: ["source-verifier", "integrity-reviewer"],
      qa: ["quality-assurance"],
      role_note_ar: "باحث الأدبيات يجمع ويحلل، ومحقّق المصادر يتأكد من وجود المرجع والـ DOI وعدم سحبه ودعمه للادعاء فعلًا، وضبط الجودة.",
      role_note_en: "Literature researcher gathers/synthesizes, source verifier checks DOI/retraction/claim support, QA verifies final output.",
      internal_roles_disclosure: "Internal functionally separated SIRAG roles; not independent human peer review.",
    }),
  }),
  citations: Object.freeze({
    id: "citations",
    group_id: "literature_sources",
    command_ar: "/سراج توثيق",
    command_en: "/SIRAG citations",
    aliases_ar: ["سراج توثيق", "سراج استشهادات", "سراج تحقق مراجع"],
    aliases_en: ["SIRAG citations", "SIRAG references", "SIRAG bib"],
    summary_ar: "التحقق من المراجع وتوحيد أسلوب التوثيق ومطابقة المتن لقائمة المراجع (تمييزًا له عن /سراج مراجع).",
    summary_en: "Verify references, unify citation style & cross-check in-text citations vs bibliography.",
    route_mode: "reference-verification",
    skills: Object.freeze(["source-verification", "claim-evidence-verification"]),
    uses_three_file_pipeline: false,
    required_user_inputs_ar: "قائمة المراجع أو ملف البحث، وأسلوب التوثيق المعتمد (أو طلب عرض أمثلة من مراجعك).",
    required_user_inputs_en: "Manuscript or reference list, and target citation style.",
    research_board: Object.freeze({
      executor: ["source-verifier"],
      independent_reviewer: ["integrity-reviewer"],
      qa: ["quality-assurance"],
      internal_roles_disclosure: "Internal functionally separated SIRAG roles; not independent human peer review.",
    }),
  }),
  data: Object.freeze({
    id: "data",
    group_id: "data",
    command_ar: "/سراج بيانات",
    command_en: "/SIRAG data",
    aliases_ar: ["سراج بيانات", "سراج داتا", "سراج مصادر بيانات"],
    aliases_en: ["SIRAG data", "SIRAG datasets", "SIRAG geodata"],
    summary_ar: "البحث عن بيانات معتمدة وتراخيصها أو فحص بياناتك المحلية وطبقات GIS والإسقاط.",
    summary_en: "Discover authorized data sources/licenses or inspect local datasets, GIS layers & CRS.",
    route_mode: "local-data-inspection",
    skills: Object.freeze(["data-source-discovery", "local-geospatial-data-discovery", "geospatial-data-inspection", "scientific-data-quality"]),
    uses_three_file_pipeline: false,
    required_user_inputs_ar: "مسار مجلد البيانات المحلية أو موضوع/منطقة البيانات المطلوبة.",
    required_user_inputs_en: "Authorized local data folder or target topic/AOI for dataset discovery.",
    research_board: Object.freeze({
      executor: ["data-collector", "gis-analyst"],
      independent_reviewer: ["domain-specialist"],
      qa: ["quality-assurance"],
      internal_roles_disclosure: "Internal functionally separated SIRAG roles; not independent human peer review.",
    }),
  }),
  maps: Object.freeze({
    id: "maps",
    group_id: "maps_visuals",
    command_ar: "/سراج خرائط",
    command_en: "/SIRAG maps",
    aliases_ar: ["سراج خرائط", "سراج خريطة", "سراج خريطه", "سراج gis"],
    aliases_en: ["SIRAG maps", "SIRAG map", "SIRAG gis", "SIRAG cartography"],
    summary_ar: "إنتاج الخرائط وفحص الإسقاط والتصنيف والألوان ومفتاح الخريطة مع مراجعة كارتوجرافية منفصلة.",
    summary_en: "Produce and audit maps (CRS, normalization, palettes, legend) with independent spatial/cartographic review.",
    route_mode: "map-production",
    skills: Object.freeze(["scientific-map-production", "scientific-cartography", "cartographic-color-science", "cartographic-quality-assurance", "geospatial-analysis-review"]),
    uses_three_file_pipeline: false,
    required_user_inputs_ar: "ملفات الطبقات المكانية أو الخريطة المراد إنتاجها/فحصها.",
    required_user_inputs_en: "Authorized geospatial layers or existing map to produce/audit.",
    research_board: Object.freeze({
      executor: ["gis-analyst", "cartographer"],
      independent_reviewer: ["scientific-reviewer"],
      qa: ["quality-assurance"],
      role_note_ar: "محلل GIS وكارتوجرافي ينفّذان، ومراجع التحليل المكاني يدقّق الإسقاط والتصنيف ومفتاح الخريطة، وضبط الجودة.",
      role_note_en: "GIS analyst + cartographer build, independent spatial reviewer audits CRS/classification/legend, QA checks output.",
      internal_roles_disclosure: "Internal functionally separated SIRAG roles; not independent human peer review.",
    }),
  }),
  stats: Object.freeze({
    id: "stats",
    group_id: "analysis",
    command_ar: "/سراج إحصاء",
    command_en: "/SIRAG stats",
    aliases_ar: ["سراج إحصاء", "سراج احصاء", "سراج معادلات"],
    aliases_en: ["SIRAG stats", "SIRAG statistics", "SIRAG equations"],
    summary_ar: "التحليل الإحصائي وفحص الافتراضات والمعادلات والوحدات واتساق الجداول.",
    summary_en: "Statistical analysis, assumption audits, equation/unit validation & table consistency.",
    route_mode: "statistical-review",
    skills: Object.freeze(["statistical-analysis", "equation-validation", "table-analysis"]),
    uses_three_file_pipeline: false,
    required_user_inputs_ar: "البيانات أو الجداول أو المعادلات والسؤال الإحصائي.",
    required_user_inputs_en: "Data, tables, or equations and analytical question.",
    research_board: Object.freeze({
      executor: ["statistician"],
      independent_reviewer: ["scientific-reviewer"],
      qa: ["quality-assurance"],
      internal_roles_disclosure: "Internal functionally separated SIRAG roles; not independent human peer review.",
    }),
  }),
  format: Object.freeze({
    id: "format",
    group_id: "formatting_delivery",
    command_ar: "/سراج تنسيق",
    command_en: "/SIRAG format",
    aliases_ar: ["سراج تنسيق", "سراج فهارس", "سراج ترقيم"],
    aliases_en: ["SIRAG format", "SIRAG formatting", "SIRAG indexing"],
    summary_ar: "تنسيق Word أكاديمي كامل (RTL/LTR لكل فقرة، أنماط عناوين، صور داخل السطر، جداول، فهارس وترقيم).",
    summary_en: "Full academic DOCX formatting (per-paragraph RTL/LTR, heading styles, inline images, tables, indexes & numbering).",
    route_mode: "document-formatting",
    skills: Object.freeze(["arabic-academic-formatting", "academic-document-indexing", "academic-document-quality-assurance"]),
    uses_three_file_pipeline: true,
    required_user_inputs_ar: "ملف Word ودليل التنسيق المؤسسي (إن وجد) أو اعتماد التنسيق الأكاديمي الافتراضي.",
    required_user_inputs_en: "DOCX file and optional institutional style guide (or confirm academic defaults).",
    research_board: Object.freeze({
      executor: ["document-specialist"],
      independent_reviewer: ["integrity-reviewer"],
      qa: ["quality-assurance"],
      internal_roles_disclosure: "Internal functionally separated SIRAG roles; not independent human peer review.",
    }),
  }),
});

export const REVIEWER_MANDATORY_CHECKLIST = Object.freeze([
  Object.freeze({ id: "language", order: 1, title_ar: "اللغة", title_en: "Language", scope_ar: "الإملاء، والنحو، وعلامات الترقيم، والأسلوب الأكاديمي (مع حفظ روح الباحث 100%).", scope_en: "Spelling, grammar, punctuation & academic style (preserving author voice 100%)." }),
  Object.freeze({ id: "redundancy", order: 2, title_ar: "الحشو والتكرار", title_en: "Redundancy & Padding", scope_ar: "الجمل المكررة، والحشو الإنشائي، والفقرات القابلة للدمج.", scope_en: "Repeated sentences, filler padding, and mergeable paragraphs." }),
  Object.freeze({ id: "hedging", order: 3, title_ar: "التحوّط العلمي", title_en: "Scientific Hedging", scope_ar: "الادعاءات المبالغ فيها، والسببية من غير دليل.", scope_en: "Overclaims and unsupported causal assertions." }),
  Object.freeze({ id: "methodology", order: 4, title_ar: "المنهج العلمي", title_en: "Scientific Methodology", scope_ar: "اتساق الأهداف مع المنهج والنتائج والتوصيات.", scope_en: "Alignment of objectives, methods, results, and recommendations." }),
  Object.freeze({ id: "consistency_numbers", order: 5, title_ar: "الاتساق والأرقام", title_en: "Consistency & Numbers", scope_ar: "التناقضات بين الفصول، والأرقام والوحدات، والملخص مقابل النتائج.", scope_en: "Cross-chapter contradictions, numbers/units, and abstract vs. results." }),
  Object.freeze({ id: "citations", order: 6, title_ar: "التوثيق والمراجع", title_en: "Citations & References", scope_ar: "توحيد أسلوب التوثيق، ومطابقة المتن لقائمة المراجع، والمراجع الناقصة أو الزائدة.", scope_en: "Unified citation style, in-text vs. bibliography reconciliation, missing/orphan entries." }),
  Object.freeze({ id: "headings_indexes", order: 7, title_ar: "العناوين والفهارس", title_en: "Headings & Indexes", scope_ar: "تسلسل العناوين، والترقيم، وفهرس المحتويات والأشكال والجداول والخرائط.", scope_en: "Heading hierarchy, numbering, and TOC / lists of figures, tables & maps." }),
  Object.freeze({ id: "tables", order: 8, title_ar: "الجداول", title_en: "Tables", scope_ar: "العناوين، والترقيم، والاتجاه RTL/LTR، وتكرار صف العناوين، وتناسق الأعمدة.", scope_en: "Captions, numbering, RTL/LTR direction, repeating header rows, column consistency." }),
  Object.freeze({ id: "maps_figures", order: 9, title_ar: "الخرائط والأشكال", title_en: "Maps & Figures", scope_ar: "عنوان الشكل، والمصدر، ومفتاح الخريطة، والإشارة في المتن، وعدم تغطية الصور للنص.", scope_en: "Figure captions, sources, legends, text cross-references, and inline/non-overlapping images." }),
  Object.freeze({ id: "diacritization", order: 10, title_ar: "التشكيل", title_en: "Diacritization", scope_ar: "حسب المستوى المختار (أو «بدون»).", scope_en: "According to the selected level (or none)." }),
]);

export const REVIEWER_THREE_FILE_PIPELINE = Object.freeze({
  schema_version: "1.0",
  original_never_modified: true,
  stages: Object.freeze([
    Object.freeze({
      file_number: 1,
      id: "file_1_diagnostic",
      docx_mode: "red-comments",
      deliverable_profile: "color-by-category",
      title_ar: "الملف 1: نسخة التشخيص الملونة بالتعليقات (على تنسيقك الأصلي دون لمس)",
      title_en: "File 1: Diagnostic color-coded copy with comments (original layout untouched)",
      mutates_text: false,
      mutates_layout: false,
      has_colors: true,
      has_legend_page: true,
      legend_languages: Object.freeze(["ar", "en"]),
      has_comments: true,
      comment_format_ar: "الأصل ← المقترح + السبب",
      comment_format_en: "Original -> Suggestion + Reason",
    }),
    Object.freeze({
      file_number: 2,
      id: "file_2_applied_formatted_comments",
      docx_mode: "applied-formatted-comments",
      optional_alt_mode: "track-and-comments",
      deliverable_profile: "applied-formatted-comments",
      title_ar: "الملف 2: نسخة معدَّلة ومنسَّقة بالكامل مع تعليقات «كان ← أصبح» (بدون ألوان في المتن؛ مع خيار تتبع التغييرات)",
      title_en: "File 2: Applied & academically formatted copy with 'Was -> Now' margin comments (no inline colors; optional Track Changes)",
      mutates_text: true,
      mutates_layout: true,
      has_colors: false,
      has_legend_page: false,
      has_comments: true,
      comment_format_ar: "كان كذا ← أصبح كذا + السبب",
      comment_format_en: "Was -> Now + Reason",
    }),
    Object.freeze({
      file_number: 3,
      id: "file_3_clean_final",
      docx_mode: "clean-revised-copy",
      finalize_applied: true,
      input_file_number: 2,
      deliverable_profile: "clean-revised-copy",
      title_ar: "الملف 3: النسخة النهائية النظيفة والمنسَّقة بالكامل (بدون ألوان وبدون تعليقات)",
      title_en: "File 3: Final clean academically formatted copy (no colors, no comments)",
      mutates_text: true,
      mutates_layout: true,
      has_colors: false,
      has_legend_page: false,
      has_comments: false,
    }),
  ]),
  office_compatibility_matrix: Object.freeze([
    "Word 2016",
    "Word 2019 / 2021",
    "Microsoft 365",
    "LibreOffice Writer (latest stable)",
  ]),
});

export function auditReviewerChecklistCompleteness(itemResults = []) {
  const byId = new Map();
  for (const row of Array.isArray(itemResults) ? itemResults : []) {
    if (row && typeof row.id === "string") byId.set(row.id, row);
  }
  const missing = [];
  const invalid = [];
  const report = REVIEWER_MANDATORY_CHECKLIST.map(item => {
    const rec = byId.get(item.id);
    if (!rec) {
      missing.push(item.id);
      return { id: item.id, order: item.order, status: "MISSING", ok: false };
    }
    const status = String(rec.status || "");
    if (!["EXECUTED_PASS", "NOT_APPLICABLE", "SKIPPED_BY_USER"].includes(status)) {
      invalid.push({ id: item.id, reason: `Invalid status '${status}'` });
      return { id: item.id, order: item.order, status, ok: false };
    }
    if ((status === "NOT_APPLICABLE" || status === "SKIPPED_BY_USER") && !String(rec.reason || rec.decision_id || "").trim()) {
      invalid.push({ id: item.id, reason: `${status} requires explicit reason` });
      return { id: item.id, order: item.order, status, ok: false };
    }
    return { id: item.id, order: item.order, status, reason: rec.reason ?? null, findings_count: Number(rec.findings_count ?? 0), ok: true };
  });
  const ok = missing.length === 0 && invalid.length === 0;
  return {
    schema_version: "1.0",
    total_items: REVIEWER_MANDATORY_CHECKLIST.length,
    complete: ok,
    can_declare_complete: ok,
    status: ok ? "ALL_10_REVIEWER_ITEMS_ACCOUNTED" : "INCOMPLETE_REVIEWER_CHECKLIST",
    missing_items: missing,
    invalid_items: invalid,
    items: report,
  };
}

export function buildCitationStyleExamples(references = [], locale = "ar") {
  const isAr = String(locale || "ar").toLowerCase().startsWith("ar");
  const validRef = Array.isArray(references)
    ? references.find(r => r && (r.author || r.authors) && r.title)
    : null;
  const fromManuscript = Boolean(validRef);
  const author = validRef
    ? String(Array.isArray(validRef.authors) ? validRef.authors[0] : (validRef.author || validRef.authors))
    : (isAr ? "الأحمد، محمد" : "Al-Ahmad, M.");
  const surname = author.split(/[،,]/u)[0].trim() || author;
  const year = validRef?.year ? String(validRef.year) : "2023";
  const title = validRef?.title
    ? String(validRef.title)
    : (isAr ? "تحليل التغير المكاني للغطاء الأرضي في الأراضي الجافة" : "Spatial analysis of land-cover change in arid regions");
  const venue = validRef?.venue || validRef?.journal || (isAr ? "المجلة الجغرافية العربية" : "Arab Journal of Geography");
  const volIssue = validRef?.volume ? `${validRef.volume}${validRef.issue ? `(${validRef.issue})` : ""}` : "14(2)";
  const pages = validRef?.pages || "45–68";

  return {
    from_researcher_manuscript: fromManuscript,
    source_note: fromManuscript
      ? (isAr ? "الأمثلة التالية مبنية مباشرة من مراجع بحثك:" : "Examples below are generated directly from your manuscript's references:")
      : (isAr ? "أمثلة توضيحية لعدم وجود قائمة مراجع مقروءة بعد:" : "Illustrative examples (no parsed reference list supplied yet):"),
    styles: [
      {
        id: "APA7",
        label: "APA (7th ed.)",
        in_text: `(${surname}، ${year})`,
        bibliography: `${author} (${year}). ${title}. ${venue}، ${volIssue}، ${pages}.`,
      },
      {
        id: "Harvard",
        label: "Harvard",
        in_text: `(${surname} ${year})`,
        bibliography: `${author} (${year}) '${title}', ${venue}, ${volIssue}, pp. ${pages}.`,
      },
      {
        id: "Chicago",
        label: "Chicago (Author-Date)",
        in_text: `(${surname} ${year}, ${pages.split(/[–-]/)[0]})`,
        bibliography: `${author}. ${year}. "${title}." ${venue} ${volIssue}: ${pages}.`,
      },
      {
        id: "MLA",
        label: "MLA (9th ed.)",
        in_text: `(${surname} ${pages.split(/[–-]/)[0]})`,
        bibliography: `${author}. "${title}." ${venue}, vol. ${volIssue}, ${year}, pp. ${pages}.`,
      },
      {
        id: "Arabic_Standard",
        label: isAr ? "الأسلوب العربي الأكاديمي الشائع" : "Arabic Academic Standard",
        in_text: `(${surname}، ${year}، ص ${pages.split(/[–-]/)[0]})`,
        bibliography: `${author} (${year}): ${title}، ${venue}، العدد ${volIssue}، ص ص ${pages}.`,
      },
    ],
  };
}

/**
 * Build the sequential (1-question-at-a-time) Reviewer wizard, asking ONLY questions that genuinely
 * need a researcher decision and skipping any question already answered in prompt/context.
 */
export function buildReviewerQuestionWizard({
  locale = "ar",
  hasArabicText = true,
  detectedCitationStyles = [],
  dominantCitationStyle = null,
  wantsCitationStyleChoice = false,
  manuscriptReferences = [],
  hasInstitutionalTemplate = false,
  pageNumberingClear = true,
  stage = "before_file_1",
  answered = {},
} = {}) {
  const isAr = String(locale || "ar").toLowerCase().startsWith("ar");
  const ans = answered && typeof answered === "object" ? answered : {};
  const questions = [];

  if (hasArabicText && ans.diacritization_level === undefined) {
    questions.push({
      id: "diacritization_level",
      order: questions.length + 1,
      required_stage: "before_file_1",
      question: isAr ? "تحب نشكّل النص العربي؟" : "Would you like Arabic diacritization?",
      recommended: "D0",
      options: [
        { id: "D0", label: isAr ? "بدون تشكيل (مقترح)" : "None (Recommended)" },
        { id: "D1", label: isAr ? "تشكيل الحروف الملتبسة فقط" : "Ambiguous words only (D1)" },
        { id: "D2", label: isAr ? "تشكيل متوازن" : "Balanced diacritization (D2)" },
        { id: "D4", label: isAr ? "تشكيل كامل" : "Full diacritization (D4)" },
        { id: "D5", label: isAr ? "أواخر الكلمات فقط" : "Case endings only (D5)" },
      ],
    });
  }

  const mixedStyles = Array.isArray(detectedCitationStyles) && detectedCitationStyles.length > 1;
  if ((mixedStyles || wantsCitationStyleChoice) && ans.citation_style === undefined) {
    const examples = buildCitationStyleExamples(manuscriptReferences, locale);
    const promptText = dominantCitationStyle && !wantsCitationStyleChoice
      ? (isAr
        ? `لقيت إنك ماشي غالبًا على أسلوب ${dominantCitationStyle} مع وجود أساليب أخرى (${detectedCitationStyles.join("، ")})؛ أوحّد البحث كله على ${dominantCitationStyle} ولا تختار أسلوبًا آخر؟`
        : `Your manuscript mostly uses ${dominantCitationStyle} alongside (${detectedCitationStyles.join(", ")}); unify everything to ${dominantCitationStyle} or pick another style?`)
      : (isAr
        ? "اختر أسلوب التوثيق المعتمد (كل نوع معروض بمثال في المتن ومثال في قائمة المراجع):"
        : "Choose the target citation style (each shown with an in-text and bibliography example):");
    questions.push({
      id: "citation_style",
      order: questions.length + 1,
      required_stage: "before_file_1",
      question: promptText,
      recommended: dominantCitationStyle || "APA7",
      dominant_detected: dominantCitationStyle,
      examples,
      options: examples.styles.map(s => ({
        id: s.id,
        label: `${s.label} — ${isAr ? "المتن" : "In-text"}: ${s.in_text} | ${isAr ? "المراجع" : "Ref"}: ${s.bibliography}`,
      })),
    });
  }

  if (ans.exclusions === undefined) {
    questions.push({
      id: "exclusions",
      order: questions.length + 1,
      required_stage: "before_file_1",
      question: isAr ? "في بند من بنود المراجعة العشرة عايز تستبعده؟" : "Would you like to exclude any of the 10 review items?",
      recommended: "NONE_REVIEW_ALL",
      options: [
        { id: "NONE_REVIEW_ALL", label: isAr ? "لا، راجع كل حاجة (مقترح)" : "No, review all 10 items (Recommended)" },
        ...REVIEWER_MANDATORY_CHECKLIST.map(it => ({ id: it.id, label: isAr ? `استبعاد: ${it.title_ar}` : `Exclude: ${it.title_en}` })),
      ],
    });
  }

  if ((stage === "before_file_2" || stage === "all") && !hasInstitutionalTemplate && ans.formatting_template === undefined) {
    questions.push({
      id: "formatting_template",
      order: questions.length + 1,
      required_stage: "before_file_2",
      question: isAr
        ? "عندك دليل تنسيق من الجامعة أو المجلة، ولا نستخدم التنسيق الأكاديمي الافتراضي (خط عربي تقليدي/أميري 14pt + Times New Roman 12pt + هوامش 2.5 سم + تباعد 1.15–1.5 + RTL/LTR لكل فقرة)؟"
        : "Do you have a university/journal style guide, or should SIRAG use the default academic profile (Arabic 14pt / Times New Roman 12pt, 2.5 cm margins, per-paragraph RTL/LTR)?",
      recommended: "ACADEMIC_DEFAULT",
      options: [
        { id: "ACADEMIC_DEFAULT", label: isAr ? "استخدم التنسيق الأكاديمي الافتراضي (مقترح)" : "Use academic default profile (Recommended)" },
        { id: "UPLOAD_INSTITUTIONAL_GUIDE", label: isAr ? "عندي دليل تنسيق من الجامعة أو المجلة" : "I have an institutional/journal guide" },
      ],
    });
  }

  if ((stage === "before_file_2" || stage === "all") && !pageNumberingClear && !hasInstitutionalTemplate && ans.page_numbering === undefined) {
    questions.push({
      id: "page_numbering",
      order: questions.length + 1,
      required_stage: "before_file_2",
      question: isAr ? "كيف تفضّل ترقيم الصفحات؟" : "How should page numbering be configured?",
      recommended: "PRELIM_ABJAD_MAIN_DECIMAL",
      options: [
        { id: "PRELIM_ABJAD_MAIN_DECIMAL", label: isAr ? "المقدمات بالحروف (أ، ب، ج) أو الرومانية والمتن بالأرقام (مقترح)" : "Preliminaries in Arabic abjad/Roman, main matter in decimal (Recommended)" },
        { id: "CONTINUOUS_DECIMAL", label: isAr ? "أرقام عادية متصلة من البداية" : "Continuous decimal from page 1" },
      ],
    });
  }

  if ((stage === "before_file_2" || stage === "all") && ans.file2_revision_style === undefined) {
    questions.push({
      id: "file2_revision_style",
      order: questions.length + 1,
      required_stage: "before_file_2",
      question: isAr ? "في الملف الثاني المنسَّق والمعدَّل، كيف تفضّل عرض التعديلات؟" : "For File 2 (applied & formatted), how should changes be presented?",
      recommended: "applied-formatted-comments",
      options: [
        { id: "applied-formatted-comments", label: isAr ? "تعديلات منفّذة ومنسّقة بدون ألوان + تعليقات جانبية «كان ← أصبح» (مقترح)" : "Applied & formatted with no inline colors + 'Was -> Now' comments (Recommended)" },
        { id: "track-and-comments", label: isAr ? "نسخة تفاعلية بتتبّع التغييرات في Word (قبول/رفض كل تعديل) + تعليقات" : "Interactive Word Track Changes (Accept/Reject) + comments" },
      ],
    });
  }

  return {
    schema_version: "1.0",
    presentation_policy: "SEQUENTIAL_ONE_QUESTION_AT_A_TIME",
    stage,
    total_pending: questions.length,
    next_question: questions[0] || null,
    questions,
  };
}

export function renderSkillMenu({ locale = "ar" } = {}) {
  const isAr = String(locale || "ar").toLowerCase().startsWith("ar");
  const groups = SKILL_MENU_GROUPS.map((g, idx) => ({
    number: idx + 1,
    id: g.id,
    title: isAr ? g.title_ar : g.title_en,
    examples: isAr ? g.examples_ar : g.examples_en,
    shortcuts: g.shortcuts.map(sid => {
      const sc = DIRECT_SKILL_SHORTCUTS_REGISTRY[sid];
      return {
        id: sc.id,
        command_ar: sc.command_ar,
        command_en: sc.command_en,
        summary: isAr ? sc.summary_ar : sc.summary_en,
        uses_three_file_pipeline: sc.uses_three_file_pipeline,
        research_board: sc.research_board,
      };
    }),
    skills: [...g.skills],
  }));

  const lines = [
    isAr ? "## قائمة مهارات سِراج (6 مجموعات — اختر مهارة لتنفيذها مع هيئتها البحثية)" : "## SIRAG Skill Directory (6 Groups — Pick a Single Skill With Its Research Board)",
    ...groups.map(g => {
      const scLines = g.shortcuts.map(s => `  - \`${s.command_ar}\` · \`${s.command_en}\` ← ${s.summary}`);
      return `${g.number}. **${g.title}** (${g.examples})\n${scLines.join("\n")}`;
    }),
  ];

  return {
    schema_version: "1.0",
    persona: "skill",
    locale: isAr ? "ar" : "en",
    groups,
    text_menu: lines.join("\n"),
  };
}

function buildRegistryAliasTable() {
  const rows = [];
  // 1. Direct skill shortcuts (evaluated cleanly alongside mode aliases, sorted longest-first)
  for (const [shortcutId, sc] of Object.entries(DIRECT_SKILL_SHORTCUTS_REGISTRY)) {
    const allAliases = [...(sc.aliases_ar || []), ...(sc.aliases_en || [])];
    for (const alias of allAliases) {
      const normalized = normText(alias);
      if (!normalized) continue;
      rows.push({ kind: "EXPLICIT_SKILL", shortcutId, modeId: "quick", personaId: "skill", alias, normalized });
      if (/^sirag\s+/i.test(normalized) || /^سراج\s+/u.test(normalized)) {
        rows.push({ kind: "EXPLICIT_SKILL", shortcutId, modeId: "quick", personaId: "skill", alias: `/${alias}`, normalized: `/${normalized}` });
      }
    }
  }
  // 2. Canonical persona & legacy interaction mode aliases
  for (const [modeId, spec] of Object.entries(INTERACTION_MODES_REGISTRY)) {
    const allAliases = [...(spec.aliases_ar || []), ...(spec.aliases_en || [])];
    for (const alias of allAliases) {
      const normalized = normText(alias);
      if (!normalized) continue;
      rows.push({ kind: "EXPLICIT_MODE", shortcutId: null, modeId, personaId: spec.persona_id || modeId, alias, normalized });
      if (/^sirag\s+/i.test(normalized) || /^سراج\s+/u.test(normalized)) {
        rows.push({ kind: "EXPLICIT_MODE", shortcutId: null, modeId, personaId: spec.persona_id || modeId, alias: `/${alias}`, normalized: `/${normalized}` });
      }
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
      if (selected && (Object.hasOwn(INTERACTION_MODES_REGISTRY, selected.id) || Object.hasOwn(CANONICAL_PERSONAS_REGISTRY, selected.id))) {
        const personaEntry = CANONICAL_PERSONAS_REGISTRY[selected.id] || null;
        const resolvedMode = personaEntry ? personaEntry.engine_mode : selected.id;
        const resolvedPersona = personaEntry ? personaEntry.id : (INTERACTION_MODES_REGISTRY[resolvedMode]?.persona_id || resolvedMode);
        const tokenStr = String(num);
        const tokenIdx = norm.indexOf(tokenStr);
        const tokenEnd = tokenIdx >= 0 ? tokenIdx + tokenStr.length : norm.length;
        const rawAfter = tokenEnd < map.length ? raw.slice(map[tokenEnd]).replace(/^[\s.)\-:：،,]+/u, "").trim() : "";
        return {
          kind: "EXPLICIT_MODE",
          mode: resolvedMode,
          persona: resolvedPersona,
          research_board: CANONICAL_PERSONAS_REGISTRY[resolvedPersona]?.research_board || null,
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

  if (/^(?:يا\s+|شغل\s+|افتح\s+|فعل\s+|تفعيل\s+)?(?:\/?سراج|\/?sirag)(?:\s*[؟?!.:،]*)?$/iu.test(norm)) {
    return { kind: "LAUNCHER_MENU", mode: null, matched_alias: raw, remainder: "", guard_triggered: null };
  }

  const isComparison = COMPARISON_CONTEXT_RX.test(norm);

  const buildMatchResult = (row, rawMatched, rawRemainder) => {
    if (row.kind === "EXPLICIT_SKILL") {
      const sc = DIRECT_SKILL_SHORTCUTS_REGISTRY[row.shortcutId];
      return {
        kind: "EXPLICIT_SKILL",
        mode: "quick",
        persona: "skill",
        skill_shortcut: sc.id,
        route_mode: sc.route_mode,
        skills: [...sc.skills],
        uses_three_file_pipeline: sc.uses_three_file_pipeline,
        ...(sc.integration_id ? { integration_id: sc.integration_id } : {}),
        ...(sc.workflow_steps ? { workflow_steps: sc.workflow_steps } : {}),
        research_board: sc.research_board,
        matched_alias: rawMatched || row.alias,
        remainder: rawRemainder,
        guard_triggered: null,
      };
    }
    const personaId = row.personaId;
    const pSpec = CANONICAL_PERSONAS_REGISTRY[personaId] || null;
    const isNeutralMentorWriter = personaId === "mentor_writer" && /(?:معلم\s+وكاتب|المعلم\s+والكاتب|mentor)/iu.test(row.normalized);
    return {
      kind: "EXPLICIT_MODE",
      mode: row.modeId,
      persona: personaId,
      ...(isNeutralMentorWriter ? { opening_question_required: true, opening_question_ar: pSpec.opening_question_ar, opening_question_en: pSpec.opening_question_en } : {}),
      research_board: pSpec?.research_board || null,
      matched_alias: rawMatched || row.alias,
      remainder: rawRemainder,
      guard_triggered: null,
    };
  };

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
      return buildMatchResult(row, rawMatched, rawRemainder);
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
        return buildMatchResult(row, rawMatched, cleanedRemainder || raw);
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
        required_action: `Present the 5-persona command launcher + direct skill shortcuts in the researcher's language (${lang}) ordered for ${hasAttachment ? "attached manuscript/files (Reviewer first)" : "new research/open request (Researcher first)"} with invisible Guided behavior (never show Guided as a mode option) and wait for explicit choice.`,
      },
      {
        step: 4,
        id: "enforce_mode_entry_gate",
        mandatory: true,
        required_action: explicitMode === "research"
          ? "Enter Researcher Plan stage first, collaboratively agree on the outline/blueprint, and start research execution ONLY after explicit approval."
          : explicitMode === "mix"
            ? "Run all 10 mandatory Reviewer checklist items, ask only needed sequential questions (1 at a time), and execute the 3-file pipeline (File 1 colored+comments on original layout -> File 2 applied+formatted+comments -> File 3 clean formatted)."
            : explicitMode === "expert"
              ? "Run Examiner read-only committee review, defense questions, and optional mock viva without modifying the manuscript."
              : "Enforce the selected persona's entry gates and Research Board separation; never silently expand scope.",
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
  const resolvedPersonaId = entry.persona_id || selectedMode;
  const resolvedPersona = CANONICAL_PERSONAS_REGISTRY[resolvedPersonaId] || null;
  const entryGate = selectedMode === "research"
    ? "PLAN_APPROVAL_REQUIRED_FIRST"
    : selectedMode === "mix"
      ? "REVIEWER_SEQUENTIAL_WIZARD_AND_3FILE_PIPELINE"
      : selectedMode === "expert"
        ? "EXAMINER_READ_ONLY_COMMITTEE"
        : "STANDARD_SCOPE_LOCK";

  return {
    schema_version: "1.1",
    auto_selected: true,
    awaiting_user_description: false,
    persona: resolvedPersonaId,
    selected_mode: selectedMode,
    canonical_name: entry.canonical_name,
    label: isAr ? entry.label_ar : entry.label_en,
    summary: isAr ? entry.summary_ar : entry.summary_en,
    reason: isAr ? reasonAr : reasonEn,
    dual_intent: dualIntent,
    ...(clarifyingQuestion ? { clarifying_question: clarifyingQuestion } : {}),
    mandatory_entry_gate: entryGate,
    research_board: resolvedPersona?.research_board || null,
    activation_ledger: compileActivationLedger(selectedMode),
    human_writing_mandate: NATURAL_HUMAN_WRITING_MANDATE,
    clean_researcher_language_policy: CLEAN_RESEARCHER_LANGUAGE_POLICY,
    locale: isAr ? "ar" : "en",
  };
}

/**
 * Render the v3.0 5-Persona SIRAG Command Launcher (Arabic & English `/سراج` / `/SIRAG` commands,
 * 1-line summary per persona, invisible Guided intake behavior, and 10 direct skill shortcuts).
 * Never displays `Guided` as a mode option.
 */
export function renderModeLauncher({
  hasAttachment = false,
  hasGisData = false,
  locale = "ar",
  understandingSummary = null,
  declaredCapabilities = null,
} = {}) {
  const isAr = String(locale || "ar").toLowerCase().startsWith("ar");
  const orderedPersonaIds = hasAttachment
    ? ["reviewer", "examiner", "mentor_writer", "skill", "researcher"]
    : ["researcher", "reviewer", "examiner", "mentor_writer", "skill"];

  const personas = orderedPersonaIds.map((pid, idx) => {
    const p = CANONICAL_PERSONAS_REGISTRY[pid];
    const engineEntry = INTERACTION_MODES_REGISTRY[p.engine_mode];
    const contextNote =
      hasAttachment && pid === "researcher"
        ? (isAr ? "لإنشاء بحث جديد من الصفر فقط (لديك ملف مرفق حاليًا)" : "For creating a brand-new work only (attachment detected)")
        : (hasAttachment && pid === "reviewer"
          ? (isAr ? "مُوصى به لملفك المرفق — يفحص 10 بنود إلزامية ويخرج 3 ملفات منسّقة مع حفظ أسلوبك" : "Recommended for your attached file — 10 mandatory checks & 3-file formatted pipeline preserving your voice")
          : (!hasAttachment && pid === "researcher"
            ? (isAr ? "مُوصى به لبدء بحث أو تقرير جديد — يبدأ ببناء الخطة أولًا حتى اعتمادها" : "Recommended for a new research paper/report — starts with Plan approval first")
            : null));
    return {
      number: idx + 1,
      id: p.id,
      engine_mode: p.engine_mode,
      canonical_name: p.label_en,
      command_ar: p.command_ar,
      command_en: p.command_en,
      label: isAr ? p.label_ar : p.label_en,
      aliases: isAr
        ? [p.command_ar, p.command_en, ...engineEntry.aliases_ar.slice(0, 2)]
        : [p.command_en, p.command_ar, ...engineEntry.aliases_en.slice(0, 2)],
      summary: isAr ? p.summary_ar : p.summary_en,
      edits_existing_file: p.edits_existing_file,
      voice_policy: p.voice_policy,
      research_board: p.research_board,
      recommended_first: idx === 0,
      context_note: contextNote,
    };
  });

  const skillShortcuts = Object.values(DIRECT_SKILL_SHORTCUTS_REGISTRY).map(sc => ({
    id: sc.id,
    group_id: sc.group_id,
    command_ar: sc.command_ar,
    command_en: sc.command_en,
    summary: isAr ? sc.summary_ar : sc.summary_en,
    uses_three_file_pipeline: sc.uses_three_file_pipeline,
    research_board: sc.research_board,
  }));

  const header = isAr
    ? "## مرحبًا بك في سِرَاج (SIRAG) — الأوضاع الخمسة وأوامر الاستدعاء"
    : "## Welcome to SIRAG — 5 Clear Personas & Direct Commands";
  const subtitle = hasAttachment
    ? (isAr
      ? "تم فحص الملف المرفق؛ يمكنك اختيار أحد الأوضاع الخمسة (بالرقم 1–5 أو بالأمر) أو استدعاء مهارة مباشرة، أو اشرح هدفك وسأختار لك تلقائيًا:"
      : "Your attached file was inspected; pick one of the 5 personas (1–5 or command), invoke a direct skill, or describe your goal and SIRAG will pick automatically:")
    : (isAr
      ? "اختر وضعًا من الخمسة (1–5 أو بالأمر عربي/إنجليزي) أو استدعِ مهارة مباشرة، أو احكِ طلبك وسأختار لك تلقائيًا:"
      : "Pick one of the 5 personas (1–5 or Arabic/English command), invoke a direct skill, or describe your goal for automatic selection:");

  const preamble = [];
  if (typeof understandingSummary === "string" && understandingSummary.trim()) {
    preamble.push(isAr ? `**ملخص الفهم:** ${understandingSummary.trim()}` : `**Understanding Summary:** ${understandingSummary.trim()}`);
  }
  if (Array.isArray(declaredCapabilities) && declaredCapabilities.length > 0) {
    const list = declaredCapabilities.map(c => String(c).trim()).filter(Boolean).join(isAr ? "، " : ", ");
    if (list) preamble.push(isAr ? `**ما يمكنني تنفيذه فعليًا هنا:** ${list}` : `**What I can actually execute here:** ${list}`);
  }

  const commandBlock = [
    "```text",
    isAr
      ? "/سراج            /SIRAG             ← سِراج كامل: يفحص طلبك أو ملفك ويقترح الأنسب"
      : "/SIRAG           /سراج              <- Full SIRAG: inspects your request/file and suggests the best fit",
    isAr ? "─── الأوضاع الخمسة ───" : "─── 5 Personas ───",
    "/سراج باحث       /SIRAG research    ← " + (isAr ? CANONICAL_PERSONAS_REGISTRY.researcher.summary_ar : CANONICAL_PERSONAS_REGISTRY.researcher.summary_en),
    "/سراج مراجع      /SIRAG review      ← " + (isAr ? CANONICAL_PERSONAS_REGISTRY.reviewer.summary_ar : CANONICAL_PERSONAS_REGISTRY.reviewer.summary_en),
    "/سراج محكم       /SIRAG examiner    ← " + (isAr ? CANONICAL_PERSONAS_REGISTRY.examiner.summary_ar : CANONICAL_PERSONAS_REGISTRY.examiner.summary_en),
    "/سراج معلم       /SIRAG tutor       ← " + (isAr ? "أعلّمك المهارة خطوة بخطوة دون الكتابة بدالك" : "Teach you the skill step by step without writing for you"),
    "/سراج كاتب       /SIRAG writer      ← " + (isAr ? "أساعدك تكتب حسب خطتك المعتمدة قسمًا بقسم" : "Co-draft section by section from your approved outline"),
    "/سراج مهارة      /SIRAG skill       ← " + (isAr ? CANONICAL_PERSONAS_REGISTRY.skill.summary_ar : CANONICAL_PERSONAS_REGISTRY.skill.summary_en),
    isAr ? "─── مهارات مباشرة (اختصارات مع هيئتها البحثية) ───" : "─── Direct Skill Shortcuts (With Research Board) ───",
    ...skillShortcuts.map(sc => `${sc.command_ar.padEnd(16, " ")} ${sc.command_en.padEnd(18, " ")} ← ${sc.summary}`),
    "```",
  ];

  const lines = [
    header,
    ...preamble,
    subtitle,
    ...personas.map(p => {
      const note = p.context_note ? ` — *(${p.context_note})*` : "";
      return `${p.number}. **${p.label}** (\`${p.command_ar}\` · \`${p.command_en}\`)\n   - ${p.summary}${note}`;
    }),
    "",
    ...commandBlock,
    ...(hasGisData ? [isAr ? "- *تم رصد بيانات مكانية/GIS: ستُفعَّل فحوصات CRS والخرائط ضمن الوضع المختار.*" : "- *Geospatial data detected: CRS and cartographic gates will activate within your chosen persona.*"] : []),
  ];

  const mapping = Object.fromEntries(personas.map(p => [String(p.number), p.id]));
  const menuId = `sirag-menu-v3-${hasAttachment ? "attached" : "open"}-${isAr ? "ar" : "en"}`;

  return {
    schema_version: "3.0",
    menu_id: menuId,
    launcher: "sirag_five_persona_command_launcher",
    guided_behavior: "INVISIBLE_DEFAULT",
    locale: isAr ? "ar" : String(locale || "en").toLowerCase().split("-")[0],
    context: { has_attachment: Boolean(hasAttachment), has_gis_data: Boolean(hasGisData) },
    recommended_persona: personas[0].id,
    recommended_mode: personas[0].engine_mode,
    mapping,
    personas,
    modes: personas,
    skill_shortcuts: skillShortcuts,
    skill_groups: SKILL_MENU_GROUPS,
    text_menu: lines.join("\n"),
  };
}

/**
 * Compile a Full-Activation Ledger for a selected persona or internal engine mode.
 * Prevents partial/incomplete activation by explicitly enumerating every mandatory stage, role, and QA gate.
 */
export function compileActivationLedger(modeId, options = {}) {
  const rawKey = String(modeId || "").toLowerCase();
  const personaSpec = Object.hasOwn(CANONICAL_PERSONAS_REGISTRY, rawKey) ? CANONICAL_PERSONAS_REGISTRY[rawKey] : null;
  const key = personaSpec ? personaSpec.engine_mode : rawKey;
  if (!Object.hasOwn(INTERACTION_MODES_REGISTRY, key)) {
    throw Error(`Unknown SIRAG interaction mode: ${modeId}`);
  }
  const spec = INTERACTION_MODES_REGISTRY[key];
  const resolvedPersonaId = personaSpec ? personaSpec.id : (spec.persona_id || key);
  const resolvedPersona = CANONICAL_PERSONAS_REGISTRY[resolvedPersonaId] || null;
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
    persona_id: resolvedPersonaId,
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
    schema_version: "1.2",
    ledger_sha256: ledgerSha256,
    mode_id: spec.id,
    persona_id: resolvedPersonaId,
    canonical_name: spec.canonical_name,
    ...(taskId ? { task_id: taskId } : {}),
    ...(inputScopeHash ? { input_scope_hash: inputScopeHash } : {}),
    research_board: resolvedPersona?.research_board || null,
    ...(resolvedPersonaId === "reviewer" ? {
      mandatory_checklist: REVIEWER_MANDATORY_CHECKLIST,
      three_file_pipeline: REVIEWER_THREE_FILE_PIPELINE,
    } : {}),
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
