/**
 * SIRAG v2.0 — Tutor (8: سِراج المُعلِّم) & Writing Coach (9: سِراج الكاتب) Engine.
 *
 * Reuses existing SIRAG engines without duplicating them:
 *  - `core/knowledge-router/lookup.mjs:lookupReviewedResearchModels` (32 verified RM cards, auto_apply: false)
 *  - `scripts/academic_writing_authenticity.mjs` (AWT-PRE / AWT-REV / AWT-VERIFY / H08 Word findings)
 *  - `scripts/academic_evidence.mjs:claimStrengthPreflight`
 *  - `scripts/quality_extensions.mjs:methodDiscovery`
 *  - `core/role-router/integration-bridge.mjs:executeScopedLiteratureLookupWithLra` (INT01)
 *  - `core/role-router/examiner.mjs:runExaminerCritique` (INT02 child call keeping parent mode)
 *
 * Strict Honesty Invariants:
 *  - Tutor NEVER claims learner mastery before prior practice + a substantive, topic-distinct independent transfer attempt.
 *  - Writing Coach NEVER re-runs Plan for an approved outline, NEVER invents citations or numeric results,
 *    preserves rejected proposals across resume (WR08), invalidates stale approvals on hash change,
 *    and strictly separates `Resolve` (closed with reason, no edit) from `Apply` (H07-verified copy-on-write edit).
 */

import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  preparePreDraftAuthenticityContext,
  reviewAcademicWritingAuthenticity,
  toUnifiedDocxFindings,
  verifyAuthenticityEdit,
} from "../../scripts/academic_writing_authenticity.mjs";
import { claimStrengthPreflight } from "../../scripts/academic_evidence.mjs";
import { methodDiscovery } from "../../scripts/quality_extensions.mjs";
import { lookupReviewedResearchModels } from "../knowledge-router/lookup.mjs";
import { executeScopedLiteratureLookupWithLra } from "./integration-bridge.mjs";
import { runExaminerCritique } from "./examiner.mjs";
import { NATURAL_HUMAN_WRITING_MANDATE } from "./skill-control-plane.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const MODEL_BANK_PATH = path.join(ROOT, "knowledge", "arabic-academic", "model-bank", "research-model-readings.json");

/**
 * Self-audit any agent-emitted prose (starter drafts, teaching models, explanations, feedback)
 * against AWT v2.0 stylistic/discourse/redundancy/language rules so SIRAG never outputs
 * AI-sounding clichés or mechanical templates in Tutor, Writing Coach, or any other mode.
 */
export function selfAuditAgentProse(text, { section_hint = "unknown", discipline = "geography" } = {}) {
  const report = reviewAcademicWritingAuthenticity(String(text || ""), {
    section_hint,
    discipline,
    scope: ["style", "discourse", "redundancy", "language"],
    propose_edits: false,
  });
  const aiTellFindings = (report.findings || []).filter(f => f.status === "CONFIRMED" || f.status === "POSSIBLE");
  return {
    schema_version: "1.0.0",
    gate: "AGENT_NATURAL_HUMAN_PROSE_SELF_AUDIT",
    clean: aiTellFindings.length === 0,
    ai_tell_count: aiTellFindings.length,
    ai_tell_findings: aiTellFindings,
    rules_evaluated: 30,
    ai_probability: null,
    human_score: null,
    authorship: "NOT_DETERMINED",
    evasion_supported: false,
  };
}

export const TUTOR_STATES = Object.freeze([
  "DIAGNOSE",
  "MODEL",
  "PRACTICE",
  "FEEDBACK",
  "RETRY",
  "TRANSFER",
  "REFLECT",
  "PAUSED",
  "BLOCKED",
]);

export const WRITER_STATES = Object.freeze([
  "SECTION_READY",
  "EVIDENCE_READY",
  "NEEDS_EVIDENCE",
  "FIRST_STEP",
  "DRAFT",
  "REVIEW",
  "USER_DECISION",
  "APPLY_IF_AUTHORIZED",
  "VERIFY",
  "NEXT_SECTION",
  "PAUSED",
  "BLOCKED",
]);

export const AUTHORSHIP_ROLES = Object.freeze([
  "authored_by_researcher",
  "co_drafted",
  "illustrative_example",
  "sourced_quote",
]);

export const WRITER_SECTION_GUIDES = Object.freeze({
  introduction: {
    purpose_ar: "تحديد الظاهرة والإطار المكاني والزمني ومبرر الدراسة والسؤال البحثي، مع التمييز بين ما تمّ وما لم يتمّ.",
    must_not_include_ar: ["افتتاح كوني عام لا يرتبط بالدراسة (AWT-01)", "نتائج أو نسب غير مقاسة", "مراجع مختلقة"],
    starter: (title, place, period) => `تتناول الدراسة ${title || "الظاهرة محل البحث"}${place}${period}، وتستهدف فحص تباينها المكاني والزماني وفق البيانات الموثقة.`,
  },
  problem_objectives: {
    purpose_ar: "صياغة ما نعرفه وما لا نعرفه، وما الذي سيُقاس فعليًا، وكيف يرتبط كل هدف بالبيانات والمنهج دون تغيير الخطة المعتمدة.",
    must_not_include_ar: ["أهداف فضفاضة غير قابلة للقياس", "تعديل الفهرس المعتمد دون إذن"],
    starter: (title, place, period) => `تنطلق إشكالية الدراسة حول ${title || "الظاهرة"}${place}${period} من الحاجة إلى قياس مؤشرات محددة قابلة للتحقق.`,
  },
  literature_review: {
    purpose_ar: "تجميع الدراسات السابقة في محاور مقارنة (سؤال/منهج/نتيجة/حدود) وبيان موقع الدراسة الحالية بدل سرد ملخصات متتابعة.",
    must_not_include_ar: ["سرد ملخصات منفصلة بلا مقارنة", "إسناد مجهول («تشير الدراسات» بلا مرجع)", "ادعاء ندرة الدراسات بلا سجل بحث"],
    starter: (title) => `تناولت الأدبيات السابقة موضوع ${title || "الدراسة"} من زوايا منهجية متباينة، وتبرز المقارنة بينها مواضع الاتفاق والاختلاف وحدود التغطية.`,
  },
  theoretical_framework: {
    purpose_ar: "تعريف المصطلحات والعمليات وفق مراجع موثقة وربط المفهوم بسؤال البحث مع فصل الرأي عن الحقائق المقاسة.",
    must_not_include_ar: ["تعريفات مدرسية غير مربوطة بسؤال البحث", "خلط مصطلحات المفهوم الواحد"],
    starter: (title) => `يرتكز الإطار المفاهيمي لدراسة ${title || "الظاهرة"} على تحديد المصطلحات الإجرائية وعلاقاتها التحليلية وفق الأدبيات المعتمدة.`,
  },
  study_area: {
    purpose_ar: "اختيار خصائص منطقة الدراسة المرتبطة مباشرةً بسؤال البحث (جيولوجية/مناخية/سكانية) من خرائط ومصادر وقياسات فعلية.",
    must_not_include_ar: ["نسخ وصف منطقة أخرى", "افتراض تركيب صخري أو بيانات مكانية دون خريطة/مصدر"],
    starter: (title, place) => `تقع منطقة الدراسة${place || " [حدّد الموقع والحدود الإدارية والإحداثيات]"}، وتُعرض هنا الخصائص المكانية ذات الصلة المباشرة بموضوع ${title || "البحث"} فقط.`,
  },
  methods: {
    purpose_ar: "توثيق الإجراءات والبيانات والمقارنات الفعلية بصيغة مطابقة للحالة (مستقبل للمخطط، ماضٍ للمنفّذ)، مع فصل المنهج عن الأداة والبرنامج.",
    must_not_include_ar: ["تصنيف البرامج (ArcGIS/Excel) كمناهج", "إدراج مناهج لم تُنفّذ في المتن", "صياغة مدرسية فارغة"],
    starter: (title, place, period) => `تعتمد الدراسة${place}${period} على مقارنة البيانات المتاحة وفق حدود منطقة الدراسة الموحّدة، وستُفحَص قابلية المقارنة وجودة المدخلات قبل استخراج أي مؤشرات رقمية أو خرائط نهائية.`,
  },
  data: {
    purpose_ar: "توثيق مصدر كل مجموعة بيانات، والفترة الزمنية، والدقة المكانية/الزمنية، والوحدات، والمعالجة، والترخيص، والقيود.",
    must_not_include_ar: ["اختلاق دقة أو تواريخ أو مسميات مستشعرات", "إخفاء فجوات البيانات أو NoData"],
    starter: (title, place, period) => `تستند الدراسة${place}${period} إلى مجموعات البيانات المأذون بها والموثقة حسب المصدر والتاريخ والدقة والوحدة.`,
  },
  results: {
    purpose_ar: "عرض القيم المقاسة ووحداتها ومواقعها وربطها بالجداول والخرائط دون قفزات سببية أو اختلاق دقة.",
    must_not_include_ar: ["أرقام أو نسب دقة غير محسوبة", "تحويل الارتباط الإحصائي إلى سببية"],
    starter: (title, place, period, results) => (results?.length
      ? `تُعرض هنا النتائج المقاسة فقط وفق المخرجات الموثقة (${results.slice(0, 2).join("، ")}) مع تحديد الوحدة والفترة دون استنتاج سببي يتجاوز البيانات.`
      : `[أدخل الناتج الفعلي المقاس] — لا تُكتب نسب أو دقة تصنيف أو اتجاهات تغيّر قبل إتمام التحليل والتحقق.`),
  },
  discussion: {
    purpose_ar: "تفسير الأنماط المرصودة بضوابط عدم اليقين، ومقارنتها بالدراسات السابقة، ومناقشة التفسيرات البديلة والقيود.",
    must_not_include_ar: ["الجزم السببي من الارتباط أو الملاحظة البصرية للخريطة", "إغفال حدود العينة أو القياس"],
    starter: (title) => `تشير الأنماط المرصودة في دراسة ${title || "الظاهرة"} — ضمن حدود البيانات والفترة المدروسة — إلى تفسيرات محتملة تُقارَن بنتائج الأدبيات السابقة.`,
  },
  conclusion: {
    purpose_ar: "الإجابة المباشرة عن سؤال البحث في حدود القياس، وبيان دلالة النتائج وحدود التعميم، واقتصار التوصيات على ما تسنده النتائج.",
    must_not_include_ar: ["إعادة سرد إنشائي لعناوين الفصول", "توصيات عامة لا تسندها نتيجة مقاسة", "إدخال نتائج جديدة لم تُعرض"],
    starter: (title, place, period) => `خلصت الدراسة حول ${title || "الظاهرة"}${place}${period} إلى إجابات مقيدة بنطاق القياس الموثق [اربط كل استنتاج برقم/جدول محدد].`,
  },
  abstract_references: {
    purpose_ar: "تلخيص ما أُنجز فعليًا فقط (دون نتائج مستقبلية كواقع)، وضبط التوثيق والمراجع والإخراج وفق سياسة الجهة وحماية الأرقام.",
    must_not_include_ar: ["تلخيص نتائج لم تُنفّذ بعد", "اختلاق DOI أو تفاصيل ببليوغرافية"],
    starter: (title, place, period) => `تستعرض هذه الدراسة ${title || "الظاهرة"}${place}${period} [يُستكمل ملخص النتائج الفعلية بعد اعتماد التحليل النهائي فقط].`,
  },
});

let _cachedModels = null;
export function loadResearchModelCards() {
  if (!_cachedModels) {
    const raw = JSON.parse(readFileSync(MODEL_BANK_PATH, "utf8"));
    _cachedModels = Array.isArray(raw.readings) ? raw.readings : [];
  }
  return _cachedModels;
}

function sha256Short(val) {
  return createHash("sha256").update(typeof val === "string" ? val : JSON.stringify(val || ""), "utf8").digest("hex");
}

function rightsWarningFor(rightsState) {
  const rs = String(rightsState || "");
  if (rs === "OPEN_REUSE_LICENSE_UNVERIFIED" || rs.startsWith("PUBLISHER_COPYRIGHT")) {
    return `تنبيه حقوق (${rs}): الترخيص غير محقق لإعادة الاستخدام الحر؛ يُقتصر على الملاحظات البنيوية الأصلية دون نسخ نص المصدر.`;
  }
  return null;
}

/**
 * Retrieve relevant model cards through the canonical `lookupReviewedResearchModels` engine,
 * honoring `permitted_source_ids`, `model_source_language`, `access`, `rights_state`, and `auto_apply: false`.
 */
export function lookupModelCards({
  discipline = null,
  section = null,
  model_id = null,
  permitted_source_ids = null,
  model_source_language = null,
  limit = 3,
} = {}) {
  const allowed = Array.isArray(permitted_source_ids) && permitted_source_ids.length
    ? new Set(permitted_source_ids)
    : null;

  // Primary lookup via canonical core/knowledge-router/lookup.mjs
  let matches = lookupReviewedResearchModels(
    { model_id, discipline, section, model_source_language },
    allowed,
  );

  // Progressive broadening (§9.5.5) if exact discipline+section has 0 hits
  let broadened = false;
  if (!matches.length && !model_id) {
    matches = lookupReviewedResearchModels({ section, model_source_language }, allowed);
    if (matches.length) broadened = true;
  }
  if (!matches.length && !model_id) {
    matches = lookupReviewedResearchModels({ discipline, model_source_language }, allowed);
    if (matches.length) broadened = true;
  }
  if (!matches.length && !allowed && !model_id) {
    matches = lookupReviewedResearchModels({ model_source_language }, null);
    broadened = true;
  }

  return matches.slice(0, limit).map(c => ({
    model_id: c.model_id,
    bibliographic_id: c.bibliographic_id,
    source_title: c.source_title || null,
    source_language: c.source_language || null,
    discipline: c.discipline,
    section: c.section,
    locator: c.locator,
    url: c.url,
    access: c.access,
    rights_state: c.rights_state,
    rights_warning: rightsWarningFor(c.rights_state),
    auto_apply: false,
    retrieval_broadened: broadened,
    function: c.function,
    structure: c.structure,
    original_example: c.original_example,
    counterexample: c.counterexample,
    weaknesses: c.weaknesses,
    full_text_warning: c.access !== "FULL_TEXT"
      ? "البطاقة مبنية على قراءة قسم محدد (SECTION_REVIEWED) لا النص الكامل؛ لا تُستخدم لنسخ صياغات أو تعميم نتائج خارج الموضع."
      : null,
  }));
}

/**
 * Create a Tutor (Mode 8) session state with full §7.10 schema fields.
 */
export function createTutorSession({
  session_id = null,
  learner_goal = "",
  skill_topic = "research-writing",
  discipline = "geography",
  assistance_level = "beginner",
  outline_ref = null,
  outline_hash = null,
  document_hash = null,
  sources = [],
  permissions = null,
} = {}) {
  const level = ["beginner", "intermediate", "advanced"].includes(assistance_level) ? assistance_level : "beginner";
  return {
    schema_version: "2.0.0",
    session_id: session_id || `tutor-${sha256Short(`${learner_goal}|${skill_topic}|${Date.now()}`).slice(0, 12)}`,
    revision: 1,
    mode: "tutor",
    state: "DIAGNOSE",
    learner_goal: String(learner_goal || "").trim(),
    skill_topic,
    discipline,
    assistance_level: level,
    outline_ref,
    outline_hash: outline_hash || (outline_ref ? sha256Short(outline_ref) : null),
    current_document_hash: document_hash || null,
    sources: Array.isArray(sources) ? [...sources] : [],
    permissions: {
      edit: Boolean(permissions?.edit === true),
      network: Boolean(permissions?.network === true),
    },
    diagnostic_attempt: null,
    learner_attempts: [],
    skill_profile: {
      topic: skill_topic,
      rubric_score_0_3: 0,
      mastery_claimed: false,
      basis: "NO_ATTEMPT_YET",
    },
    feedback_history: [],
    independent_transfer_task: null,
    awt_findings: [],
    human_writing_mandate: NATURAL_HUMAN_WRITING_MANDATE,
    role_receipts: [],
    blockers: [],
    history: [{ revision: 1, to: "DIAGNOSE", reason: "SESSION_STARTED" }],
  };
}

function buildTransferTask(topic, discipline) {
  const map = {
    "research-question": "صُغ سؤالًا بحثيًا مكانيًا وزمانيًا لموضوع مختلف (مثل: تباين جودة المياه الجوفية في واحة الخارجة 2018–2024) دون افتراض سبب غير مقاس.",
    "confusion-matrix": "لديك مصفوفة التباس لخريطة غطاء أرضي بدقة كلية 82% لكن دقة منتج فئة العمران 54%؛ فسّر هذا التفاوت واذكر القيد المترتب على حساب المساحة دون تلميحات.",
    "result-interpretation": "يُظهر جدول نتائج معامل ارتباط r = 0.65 بين كثافة الطرق وقيمة الأرض؛ اكتب جملتين تميّزان الوصف الرقمي عن التفسير المشروط دون جزم سببي.",
  };
  return {
    task_id: `transfer-${topic}`,
    discipline,
    topic_distinct_required: true,
    hints_enabled: false,
    prompt_ar: map[topic] || `طبّق المهارة نفسها (${topic}) على مثال بحثي جديد ومختلف تمامًا عن مثالك السابق دون تلميحات، مع بيان الدليل وحدود الاستدلال.`,
  };
}

function evaluateTutorAttemptRubric(text, topic, awt) {
  const words = text.trim().split(/\s+/u).filter(Boolean);
  if (words.length < 6) {
    return {
      score: 0,
      domainIssues: ["المحاولة شديدة القِصر ولا تحتوي تطبيقًا كافيًا لتقييم المهارة (الحد الأدنى جملة علمية كاملة)."],
    };
  }
  const domainIssues = [];
  if (topic === "confusion-matrix" || /(?:مصفوفة الالتباس|confusion matrix|كثافة|معدل)/iu.test(text)) {
    if (/(?:دقة.*100%|تثبت.*خلوها من الأخطاء|بدون مقام)/iu.test(text) || (/(?:معدل|نسبة)/iu.test(text) && !/(?:مقام|فئة|عينة|تحقق|٪|%|نسمة|كم²)/iu.test(text))) {
      domainIssues.push("تحقّق من المقام ودقة الفئات (Producer/User Accuracy) بدل الاكتفاء بالدقة الإجمالية أو القيم المطلقة.");
    }
  }
  if (topic === "result-interpretation" && /(?:يسبب|تسبب|يثبت أن|causes)/iu.test(text) && !/(?:لا يكفي|دون إثبات سببية|حدود)/iu.test(text)) {
    domainIssues.push("يميّز المحكّم بين الوصف المرصود والسببية؛ لا تحوّل الارتباط أو النمط الظاهري إلى سبب قاطع.");
  }
  if (topic === "research-question" && !/(?:كيف|ما|هل|إلى أي مدى|بين|في|خلال|20\d{2}|19\d{2})/iu.test(text)) {
    domainIssues.push("السؤال البحثي يحتاج تحديد الظاهرة والنطاق المكاني أو الزمني بصورة قابلة للقياس.");
  }

  const hasSevereAwt = awt.findings.some(f => ["P0", "P1"].includes(f.severity));
  const hasMinorAwt = awt.findings.length > 0 && !hasSevereAwt;

  let score = 3;
  if (domainIssues.length > 0 || hasSevereAwt) score = 1;
  else if (hasMinorAwt) score = 2;
  return { score, domainIssues };
}

/**
 * Advance one genuine Tutor step (TUT-01..07) across ALL TUTOR_STATES including RETRY, PAUSED, BLOCKED,
 * and immediate-explanation opt-out (TUT08).
 */
export function stepTutorSession(session, {
  action = "diagnose",
  learner_text = "",
  immediate_explanation = false,
  method_question = null,
  method_candidates = [],
  blocker_reason = null,
} = {}) {
  const next = structuredClone(session);
  next.revision = (next.revision || 1) + 1;
  const text = String(learner_text || "").trim();

  if (action === "pause") {
    next.state = "PAUSED";
    next.history.push({ revision: next.revision, to: "PAUSED", reason: "LEARNER_PAUSED" });
    return { session: next, response_kind: "PAUSED", resume_ready: true, prompt_ar: "حُفظت نقطة التوقف ويمكنك الاستئناف لاحقًا دون مضاعفة الإنجاز." };
  }

  if (action === "block") {
    next.state = "BLOCKED";
    const reason = blocker_reason || "مصدر غير مقروء أو أداة غير متاحة محليًا.";
    next.blockers = [...(next.blockers || []), { revision: next.revision, reason, status: "BLOCKED_EXTERNAL" }];
    next.history.push({ revision: next.revision, to: "BLOCKED", reason });
    return {
      session: next,
      response_kind: "BLOCKED",
      status: "BLOCKED_EXTERNAL",
      reason,
      safe_fallback_ar: "يمكننا مواصلة التدريب على مثال مفاهيمي آمن لحين توفر المصدر أو الأداة.",
    };
  }

  // TUT08: Honor learner requesting direct explanation without pretending mastery
  if (immediate_explanation) {
    const models = lookupModelCards({ discipline: next.discipline, limit: 1 });
    next.state = "MODEL";
    next.skill_profile.mastery_claimed = false;
    next.skill_profile.basis = "EXPLANATION_ONLY_NO_INDEPENDENT_ATTEMPT";
    next.history.push({ revision: next.revision, to: "MODEL", reason: "IMMEDIATE_EXPLANATION_REQUESTED" });
    return {
      session: next,
      response_kind: "DIRECT_EXPLANATION",
      mastery_claimed: false,
      human_writing_mandate: NATURAL_HUMAN_WRITING_MANDATE,
      explanation_ar: "إليك الشرح والمثال مباشرةً بناءً على طلبك؛ لا يُسجَّل إتقان المهارة قبل محاولة مستقلة في تمرين جديد.",
      model_card: models[0] || null,
      next_step: "جرّب صياغة مثال قصير بنفسك عندما تكون مستعدًا لتقييم الفهم.",
    };
  }

  if (action === "method_lesson" || method_question) {
    const discovery = methodDiscovery(
      method_question || next.learner_goal || "اختيار المنهج الجغرافي",
      Array.isArray(method_candidates) ? method_candidates : [],
      { networkAllowed: false },
    );
    next.state = "MODEL";
    next.history.push({ revision: next.revision, to: "MODEL", reason: "METHOD_DISCOVERY_LESSON" });
    return {
      session: next,
      response_kind: "METHOD_LESSON",
      discovery,
      warning_ar: "التزامن أو مقارنة صورتين في تاريخين وحدهما لا يثبت منهجًا تاريخيًا أو علاقة سببية دون إجراءات ومستندات موثقة.",
      practice_prompt: "اكتب جملتين توضّح فيهما: ما الإجراء الفعلي الذي ستنفّذه، وما حدود الاستدلال منه؟",
    };
  }

  if (action === "diagnose") {
    const models = lookupModelCards({ discipline: next.discipline, limit: 1 });
    const scaffolds = {
      beginner: {
        state: "MODEL",
        kind: "DIAGNOSE_AND_MODEL",
        prompt_ar: "إليك نموذجًا محلولًا قصيرًا أولًا؛ ثم جرّب كتابة جملتين توضحان فكرتك أو المشكلة البحثية بلغتك وسأعطيك تغذية راجعة محددة.",
      },
      intermediate: {
        state: "PRACTICE",
        kind: "GUIDED_CHECKLIST_PRACTICE",
        prompt_ar: "قائمة تحقق سريعة قبل محاولتك: (1) حدد الظاهرة والمكان والزمن، (2) اذكر الدليل أو المقياس، (3) تجنب الجزم السببي غير المسنود. اكتب فقرتك الآن.",
      },
      advanced: {
        state: "PRACTICE",
        kind: "CRITICAL_CHALLENGE",
        prompt_ar: "قارن بين البديلين المنهجيين في حالتك واذكر أهم افتراض أو قيد قد يبطل الاستنتاج ثم ادعم ترجيحك بمعيار تحقق.",
      },
    };
    const sc = scaffolds[next.assistance_level] || scaffolds.beginner;
    next.state = sc.state;
    next.history.push({ revision: next.revision, to: next.state, reason: "DIAGNOSIS_COMPLETED" });
    return {
      session: next,
      response_kind: sc.kind,
      assistance_level: next.assistance_level,
      human_writing_mandate: NATURAL_HUMAN_WRITING_MANDATE,
      model_card: models[0] || null,
      prompt_ar: sc.prompt_ar,
    };
  }

  if (action === "submit_attempt" || action === "retry" || action === "transfer") {
    if (!text) {
      return {
        session: next,
        response_kind: "AWAITING_LEARNER_ATTEMPT",
        prompt_ar: "أرسل محاولتك أولًا (حتى لو كانت جملة واحدة مبدئية) لأقدّم لك تغذية راجعة مرتبطة بما كتبته.",
      };
    }

    // Strict anti-false-mastery gate: transfer REQUIRES at least 1 prior practice/retry attempt
    const priorPractice = (next.learner_attempts || []).filter(a => a.kind === "submit_attempt" || a.kind === "retry");
    if (action === "transfer" && priorPractice.length === 0) {
      next.state = "PRACTICE";
      next.skill_profile.mastery_claimed = false;
      next.history.push({ revision: next.revision, to: "PRACTICE", reason: "TRANSFER_BLOCKED_NEEDS_PRIOR_PRACTICE" });
      return {
        session: next,
        response_kind: "TRANSFER_PREREQUISITE_REQUIRED",
        mastery_claimed: false,
        prompt_ar: "لا يُسجَّل النقل المستقل أو الإتقان قبل محاولة تدريبية أولى وتغذية راجعة؛ أرسل محاولة تدريبية أولًا (`submit_attempt`).",
      };
    }

    // Verify transfer text is not a copy-paste of prior practice attempt
    const textHash = sha256Short(text);
    const repeatedPrior = action === "transfer" && priorPractice.some(a => a.text_hash === textHash);

    const awt = reviewAcademicWritingAuthenticity(text, { section_hint: "discussion", scope: ["all"] });
    const { score: rawScore, domainIssues } = evaluateTutorAttemptRubric(text, next.skill_topic, awt);
    const score = repeatedPrior ? 1 : rawScore;
    if (repeatedPrior) {
      domainIssues.push("مهمة النقل المستقل تتطلب مثالًا جديدًا مختلفًا عن المحاولة التدريبية السابقة، لا تكرار النص نفسه.");
    }

    const attemptRecord = {
      attempt_index: next.learner_attempts.length + 1,
      kind: action,
      authorship_role: "authored_by_researcher",
      text_hash: textHash,
      findings_count: awt.findings.length,
      rubric_score_0_3: score,
    };
    next.learner_attempts.push(attemptRecord);
    if (!next.diagnostic_attempt) next.diagnostic_attempt = attemptRecord;
    next.awt_findings = awt.findings;

    const achievedMastery = action === "transfer" && priorPractice.length >= 1 && !repeatedPrior && score >= 3;
    next.skill_profile = {
      topic: next.skill_topic,
      rubric_score_0_3: score,
      mastery_claimed: achievedMastery,
      basis: achievedMastery ? "INDEPENDENT_TRANSFER_ATTEMPT" : (action === "transfer" ? "TRANSFER_NEEDS_FURTHER_PRACTICE" : "GUIDED_PRACTICE_ATTEMPT"),
    };

    if (action === "transfer") {
      next.state = achievedMastery ? "REFLECT" : "RETRY";
    } else if (action === "retry") {
      next.state = score >= 2 ? "TRANSFER" : "RETRY";
    } else {
      next.state = score >= 2 ? "TRANSFER" : "FEEDBACK";
    }
    if (next.state === "TRANSFER" && !next.independent_transfer_task) {
      next.independent_transfer_task = buildTransferTask(next.skill_topic, next.discipline);
    }
    next.history.push({ revision: next.revision, to: next.state, reason: `LEARNER_${action.toUpperCase()}_EVALUATED` });

    const allIssues = [
      ...domainIssues,
      ...awt.findings.slice(0, 3).map(f => `${f.rule_id}: ${f.reason_ar}`),
    ];
    const feedback = {
      strengths_ar: allIssues.length === 0
        ? "صياغتك واضحة ومقيدة دون قفزات سببية أو حشو إنشائي ظاهر."
        : "بدأت الفكرة بوضوح؛ وتحتاج الآن لضبط النقاط المحددة أدناه.",
      issues_ar: allIssues.slice(0, 3),
      rubric_score_0_3: score,
      mastery_claimed: achievedMastery,
    };
    next.feedback_history.push(feedback);
    return {
      session: next,
      response_kind: action === "transfer" ? "TRANSFER_EVALUATED" : (action === "retry" ? "RETRY_EVALUATED" : "FEEDBACK"),
      feedback,
      awt_summary: awt.summary,
      independent_transfer_task: next.state === "TRANSFER" ? next.independent_transfer_task : null,
      next_prompt_ar: next.state === "TRANSFER"
        ? `أحسنت! مهمة النقل المستقل: ${next.independent_transfer_task.prompt_ar}`
        : (next.state === "REFLECT"
          ? "انتهت الجولة التدريبية بنقل مستقل موثق؛ يمكنك حفظ التقدم أو الانتقال إلى سِراج الكاتب لتطبيق المهارة على فصل رسالتك."
          : "أعد صياغة نقطة واحدة من الملاحظات أعلاه (`retry`) ثم أرسلها لنتحقق من التحسّن."),
    };
  }

  return { session: next, response_kind: "NOOP", prompt_ar: "اختر خطوة تعليمية: diagnose | method_lesson | submit_attempt | retry | transfer | pause | block." };
}

/**
 * TUT07: Resume a paused/saved Tutor session while checking outline/document hash integrity
 * and never doubling previously logged attempts or mastery progress.
 */
export function resumeTutorSession(session, { outline_hash = null, document_hash = null } = {}) {
  const next = structuredClone(session);
  const hashChanged = Boolean(
    (outline_hash && next.outline_hash && outline_hash !== next.outline_hash) ||
    (document_hash && next.current_document_hash && document_hash !== next.current_document_hash),
  );
  if (outline_hash) next.outline_hash = outline_hash;
  if (document_hash) next.current_document_hash = document_hash;
  next.revision = (next.revision || 1) + 1;
  const resumeState = next.state === "PAUSED" ? (next.learner_attempts.length ? "PRACTICE" : "DIAGNOSE") : next.state;
  next.state = resumeState;
  next.history.push({ revision: next.revision, to: resumeState, reason: hashChanged ? "RESUMED_WITH_HASH_CHANGE" : "RESUMED_CLEAN" });
  return {
    session: next,
    resumed: true,
    progress_preserved_without_duplication: true,
    hash_changed: hashChanged,
    attempts_count: next.learner_attempts.length,
    current_state: next.state,
  };
}

/**
 * Create a Writing Coach (Mode 9) section card WITHOUT re-running Plan mode!
 * Integrates AWT-PRE (`preparePreDraftAuthenticityContext`), supports all 11 section roles (§9.5.3),
 * handles foreign-language sources (WR04), and retrieves RM cards via canonical lookup.
 */
export function buildWriterSectionCard({
  research_title = "",
  section_heading = "",
  section_role = "introduction",
  approved_outline = [],
  discipline = "geography",
  aoi = null,
  period = null,
  available_sources = [],
  available_results = [],
  network_allowed = false,
  model_id = null,
  permitted_source_ids = null,
  model_source_language = null,
  research_question = null,
  task_contract = null,
} = {}) {
  const normalizedRole = Object.hasOwn(WRITER_SECTION_GUIDES, section_role) ? section_role : "introduction";
  const guide = WRITER_SECTION_GUIDES[normalizedRole];
  const hasEvidence = (Array.isArray(available_sources) && available_sources.length > 0) ||
    (Array.isArray(available_results) && available_results.length > 0);

  const models = lookupModelCards({
    discipline,
    section: normalizedRole === "introduction" || normalizedRole === "methods" || normalizedRole === "results" || normalizedRole === "discussion"
      ? normalizedRole
      : null,
    model_id,
    permitted_source_ids,
    model_source_language,
    limit: 2,
  });

  const awtPre = preparePreDraftAuthenticityContext({
    task_contract,
    section_role: normalizedRole,
    section_heading: section_heading || normalizedRole,
    research_question: research_question || research_title || null,
    approved_outline,
    discipline,
    available_sources,
    available_results,
  });

  // WR04: Detect foreign-language sources and emit explicit Arabic attribution guidance
  const foreignSourceNotes = (Array.isArray(available_sources) ? available_sources : [])
    .filter(s => typeof s === "object" && s !== null && s.language && !String(s.language).toLowerCase().startsWith("ar"))
    .map(s => ({
      source_id: s.id || s.source_id || s.title || "foreign-source",
      source_language: s.language,
      guidance_ar: "يُشرح دور المصدر ونتائجه بالعربية مع إسناد صريح للمصدر الأصلي، دون تقديم ترجمة حرفية بوصفها كتابة أصلية للباحث.",
    }));

  const placePart = aoi ? ` في ${aoi}` : "";
  const periodPart = period ? ` بين عامي ${period}` : "";
  const starterSentence = guide.starter(research_title, placePart, periodPart, available_results);

  const placeholders = [];
  if (!available_sources.length) placeholders.push("[مصدر مطلوب: أضف المرجع أو الملف المحلي المأذون لإسناد الجملة التالية]");
  if (!available_results.length && ["results", "discussion", "conclusion", "abstract_references"].includes(normalizedRole)) {
    placeholders.push("[أدخل الناتج الفعلي: لم تُرفق نتائج محلّلة بعد]");
  }
  if (["methods", "introduction", "data", "study_area"].includes(normalizedRole)) {
    placeholders.push("[يلزم مصدر البيانات/المرئيات وتواريخها ودقتها المكانية]");
  }

  const starterDraftText = `${starterSentence} ${placeholders.join(" ")}`.trim();
  const starterProseAudit = selfAuditAgentProse(starterSentence, { section_hint: normalizedRole, discipline });

  return {
    schema_version: "2.0.0",
    mode: "writing_coach",
    state: hasEvidence ? "FIRST_STEP" : "NEEDS_EVIDENCE",
    plan_rerun_required: false,
    approved_outline: Array.isArray(approved_outline) ? [...approved_outline] : [],
    approved_outline_preserved: Array.isArray(approved_outline) && approved_outline.length > 0,
    section_heading: section_heading || normalizedRole,
    section_role: normalizedRole,
    purpose_ar: guide.purpose_ar,
    must_not_include_ar: [...guide.must_not_include_ar],
    available_sources,
    available_results,
    foreign_source_notes: foreignSourceNotes,
    network_performed: false,
    network_allowed: Boolean(network_allowed),
    human_writing_mandate: NATURAL_HUMAN_WRITING_MANDATE,
    awt_pre_context: awtPre,
    model_cards: models,
    first_step_draft: {
      authorship_role: "illustrative_example",
      text: starterDraftText,
      placeholders,
      prose_self_audit: starterProseAudit,
    },
    steps_ar: [
      "راجع الجملة الافتتاحية المبدئية وعدّلها لتعبر عن هدفك الدقيق.",
      "املأ خانة الدليل/المصدر من ملفاتك المحلية المأذون بها فقط.",
      "أرسل الفقرة لنراجعها أولًا بالأدلة والتحوط (AWT-REV) ثم الأسلوب واللغة.",
    ],
    one_question_ar: available_sources.length
      ? "هل تودّ أن نبدأ بصياغة الفقرة التالية من المصدر الأول أم بمراجعة مسودتك الحالية؟"
      : "ما مصادر البيانات أو المرئيات المتوفرة لديك حاليًا في المجلد المحلي لنُدرج وصفها الدقيق؟",
    decisions: [],
  };
}

/**
 * Create a full stateful Writing Coach (Mode 9) session covering ALL WRITER_STATES (§7.10).
 */
export function createWriterSession({
  session_id = null,
  research_title = "",
  approved_outline = [],
  section_heading = "",
  section_role = "introduction",
  discipline = "geography",
  aoi = null,
  period = null,
  available_sources = [],
  available_results = [],
  document_hash = null,
  outline_hash = null,
  permissions = null,
} = {}) {
  const card = buildWriterSectionCard({
    research_title,
    section_heading,
    section_role,
    approved_outline,
    discipline,
    aoi,
    period,
    available_sources,
    available_results,
    network_allowed: Boolean(permissions?.network === true),
  });
  return {
    schema_version: "2.0.0",
    session_id: session_id || `writer-${sha256Short(`${research_title}|${section_role}|${Date.now()}`).slice(0, 12)}`,
    revision: 1,
    mode: "writing_coach",
    state: "SECTION_READY",
    research_title,
    discipline,
    approved_outline: Array.isArray(approved_outline) ? [...approved_outline] : [],
    outline_hash: outline_hash || sha256Short(approved_outline),
    current_document_hash: document_hash || null,
    section_card: card,
    human_writing_mandate: NATURAL_HUMAN_WRITING_MANDATE,
    permissions: {
      edit: Boolean(permissions?.edit === true),
      network: Boolean(permissions?.network === true),
    },
    current_draft: null,
    last_review: null,
    decisions: [],
    rejected_finding_ids: [],
    applied_receipts: [],
    unresolved_claims: [],
    child_receipts: [],
    history: [{ revision: 1, to: "SECTION_READY", reason: "WRITER_SESSION_STARTED" }],
  };
}

/**
 * Advance a stateful Writing Coach session cleanly through WRITER_STATES, preserving rejected proposals (WR08)
 * and invalidating stale approvals when the source document hash changes.
 */
export function stepWriterSession(session, {
  action = "check_evidence",
  paragraph_text = "",
  scope = ["all"],
  proposed_edit = null,
  decision_payload = null,
  next_section = null,
  document_hash = null,
  blocker_reason = null,
} = {}) {
  const next = structuredClone(session);
  next.revision = (next.revision || 1) + 1;

  if (action === "pause") {
    next.state = "PAUSED";
    next.history.push({ revision: next.revision, to: "PAUSED", reason: "WRITER_PAUSED" });
    return { session: next, state: next.state };
  }

  if (action === "block") {
    next.state = "BLOCKED";
    next.history.push({ revision: next.revision, to: "BLOCKED", reason: blocker_reason || "BLOCKED_EXTERNAL" });
    return { session: next, state: next.state, status: "BLOCKED_EXTERNAL", reason: blocker_reason || "BLOCKED_EXTERNAL" };
  }

  if (action === "check_evidence") {
    const hasEv = (next.section_card?.available_sources?.length || 0) > 0 || (next.section_card?.available_results?.length || 0) > 0;
    next.state = hasEv ? "EVIDENCE_READY" : "NEEDS_EVIDENCE";
    next.history.push({ revision: next.revision, to: next.state, reason: "EVIDENCE_CHECKED" });
    return { session: next, state: next.state, section_card: next.section_card };
  }

  if (action === "first_step") {
    next.state = "FIRST_STEP";
    next.history.push({ revision: next.revision, to: "FIRST_STEP", reason: "STARTER_PROVIDED" });
    return { session: next, state: next.state, first_step_draft: next.section_card.first_step_draft };
  }

  if (action === "submit_draft") {
    const draftHash = sha256Short(paragraph_text);
    next.current_draft = { text: paragraph_text, authorship_role: "authored_by_researcher", sha256: draftHash };
    next.current_document_hash = document_hash || draftHash;
    next.state = "DRAFT";
    next.history.push({ revision: next.revision, to: "DRAFT", reason: "RESEARCHER_DRAFT_RECORDED" });
    return { session: next, state: next.state, draft: next.current_draft };
  }

  if (action === "review") {
    const textToReview = paragraph_text || next.current_draft?.text || "";
    const rev = reviewWriterParagraph({
      paragraph_text: textToReview,
      section_role: next.section_card?.section_role || "introduction",
      scope,
      proposed_edit,
      include_docx_findings: true,
    });
    next.last_review = rev;
    next.unresolved_claims = rev.awt_report.findings.filter(f => f.action === "REQUEST_EVIDENCE").map(f => f.finding_id);
    next.state = "REVIEW";
    next.history.push({ revision: next.revision, to: "REVIEW", reason: "PARAGRAPH_REVIEWED" });
    return { session: next, state: next.state, review: rev };
  }

  if (action === "decide" && decision_payload) {
    const fid = decision_payload.finding_id;
    // WR08: Do not silently apply a previously rejected proposal without explicit `override_prior_rejection: true`
    if (decision_payload.decision === "accept_apply" && next.rejected_finding_ids.includes(fid) && decision_payload.override_prior_rejection !== true) {
      next.state = "USER_DECISION";
      next.history.push({ revision: next.revision, to: "USER_DECISION", reason: "REJECTED_PROPOSAL_PROTECTED" });
      return {
        session: next,
        state: next.state,
        decision_result: {
          finding_id: fid,
          decision: "blocked_prior_rejection",
          text_modified: false,
          status: "PRIOR_REJECTION_PRESERVED",
        },
      };
    }
    // Hash-bound approval check
    if (document_hash && next.current_document_hash && document_hash !== next.current_document_hash && decision_payload.decision === "accept_apply") {
      next.state = "USER_DECISION";
      next.history.push({ revision: next.revision, to: "USER_DECISION", reason: "STALE_APPROVAL_DOCUMENT_HASH_CHANGED" });
      return {
        session: next,
        state: next.state,
        decision_result: {
          finding_id: fid,
          decision: "stale_approval",
          text_modified: false,
          status: "INVALIDATED_DOCUMENT_HASH_CHANGED",
        },
      };
    }
    const res = recordWriterDecision(decision_payload);
    next.decisions.push({ revision: next.revision, ...res });
    if (res.decision === "reject" && fid && !next.rejected_finding_ids.includes(fid)) {
      next.rejected_finding_ids.push(fid);
    }
    if (res.status === "APPROVED_FOR_NEW_COPY") {
      next.state = "APPLY_IF_AUTHORIZED";
      next.applied_receipts.push({ revision: next.revision, finding_id: fid, verification: res.verification });
    } else {
      next.state = "USER_DECISION";
    }
    next.history.push({ revision: next.revision, to: next.state, reason: `DECISION_${String(res.status || "RECORDED")}` });
    return { session: next, state: next.state, decision_result: res };
  }

  if (action === "verify") {
    const hasBlocked = next.decisions.some(d => d.status === "BLOCKED_BY_H07_VERIFY");
    next.state = "VERIFY";
    next.history.push({ revision: next.revision, to: "VERIFY", reason: hasBlocked ? "VERIFY_HAS_BLOCKED_EDITS" : "VERIFY_CLEAN" });
    return { session: next, state: next.state, ready_for_next_section: !hasBlocked && next.unresolved_claims.length === 0 };
  }

  if (action === "next_section" && next_section) {
    next.section_card = buildWriterSectionCard({
      research_title: next.research_title,
      section_heading: next_section.section_heading || next_section.title || next_section.section_role,
      section_role: next_section.section_role || "methods",
      approved_outline: next.approved_outline,
      discipline: next.discipline,
      available_sources: next_section.available_sources || next.section_card.available_sources,
      available_results: next_section.available_results || next.section_card.available_results,
    });
    next.current_draft = null;
    next.last_review = null;
    next.state = "NEXT_SECTION";
    next.history.push({ revision: next.revision, to: "NEXT_SECTION", reason: `ADVANCED_TO_${next.section_card.section_role}` });
    return { session: next, state: next.state, section_card: next.section_card };
  }

  return { session: next, state: next.state };
}

/**
 * WR08: Resume a Writing Coach session while preserving rejected proposals and flagging document hash drift.
 */
export function resumeWriterSession(session, { document_hash = null } = {}) {
  const next = structuredClone(session);
  const hashChanged = Boolean(document_hash && next.current_document_hash && document_hash !== next.current_document_hash);
  if (hashChanged) next.current_document_hash = document_hash;
  next.revision = (next.revision || 1) + 1;
  if (next.state === "PAUSED") next.state = next.current_draft ? "REVIEW" : "FIRST_STEP";
  next.history.push({ revision: next.revision, to: next.state, reason: hashChanged ? "RESUMED_WITH_HASH_CHANGE" : "RESUMED_CLEAN" });
  return {
    session: next,
    resumed: true,
    hash_changed: hashChanged,
    rejected_finding_ids_preserved: [...(next.rejected_finding_ids || [])],
    stale_approvals_invalidated: hashChanged,
  };
}

/**
 * Review a researcher's drafted paragraph in Writing Coach, hooking AWT-REV + claimStrengthPreflight (WR05/WR06)
 * + optional H07 verifyAuthenticityEdit + H08 Word findings payload (WR09).
 */
export function reviewWriterParagraph({
  paragraph_text = "",
  section_role = "introduction",
  scope = ["all"],
  proposed_edit = null,
  include_docx_findings = false,
  claim_evidence_type = null,
} = {}) {
  const awt = reviewAcademicWritingAuthenticity(paragraph_text, { section_hint: section_role, scope });
  let verification = null;
  if (typeof proposed_edit === "string" && proposed_edit.trim()) {
    verification = verifyAuthenticityEdit(paragraph_text, proposed_edit);
  }
  // WR06: Check absolute rarity / novelty overclaims ("الدراسات نادرة جدًا") via claimStrengthPreflight
  const rarityOverclaim = /(?:الدراسات\s+نادرة\s+جدًا|لا\s+توجد\s+أي\s+دراسات|أول\s+دراسة\s+على\s+الإطلاق|no\s+studies\s+exist|first\s+study\s+ever)/iu.test(paragraph_text);
  let claimPreflight = null;
  if (claim_evidence_type || rarityOverclaim) {
    try {
      claimPreflight = claimStrengthPreflight({
        claim_text: paragraph_text,
        evidence_type: claim_evidence_type || "none",
      });
    } catch {
      claimPreflight = null;
    }
  }
  return {
    schema_version: "2.0.0",
    mode: "writing_coach",
    state: "REVIEW",
    scope_locked: scope,
    awt_report: awt,
    rarity_overclaim_flagged: rarityOverclaim,
    ...(rarityOverclaim ? { rarity_guidance_ar: "قيّد دعوى ندرة الدراسات بنطاق وقواعد البحث المفحوصة فعليًا أو علّقها حتى إجراء مسح أدبيات موثق." } : {}),
    ...(claimPreflight ? { claim_preflight: claimPreflight } : {}),
    edit_verification: verification,
    ...(include_docx_findings ? { docx_findings: toUnifiedDocxFindings(awt) } : {}),
    apply_policy: "REQUIRES_EXPLICIT_ACCEPT_AND_NEW_FILE",
  };
}

/**
 * Record an explicit decision on a Writing Coach finding: strictly distinguishes `RESOLVE`
 * (closed with reason, zero text edit) from `APPLY` (authorized edit gated by H07 verifyAuthenticityEdit).
 */
export function recordWriterDecision({ finding_id, decision, reason = "", original_text = null, proposed_text = null } = {}) {
  const d = String(decision || "").toLowerCase();
  if (!["accept_apply", "reject", "resolve", "defer"].includes(d)) {
    throw new Error("Unsupported decision: use accept_apply | reject | resolve | defer");
  }
  if (d === "resolve") {
    return { finding_id, decision: "resolve", text_modified: false, reason, status: "CLOSED_NO_EDIT" };
  }
  if (d === "reject" || d === "defer") {
    return { finding_id, decision: d, text_modified: false, reason, status: d.toUpperCase() };
  }
  if (typeof original_text === "string" && typeof proposed_text === "string") {
    const ver = verifyAuthenticityEdit(original_text, proposed_text);
    if (!ver.approved) {
      return { finding_id, decision: "accept_apply", text_modified: false, status: "BLOCKED_BY_H07_VERIFY", verification: ver };
    }
    return { finding_id, decision: "accept_apply", text_modified: true, status: "APPROVED_FOR_NEW_COPY", verification: ver };
  }
  return { finding_id, decision: "accept_apply", text_modified: false, status: "PENDING_EXACT_DIFF" };
}

/**
 * INT01: Run scoped LRA lookup inside Tutor or Writing Coach without forcing Research mode.
 */
export async function runScopedLraInTutorOrWriter(mode, request = {}) {
  return executeScopedLiteratureLookupWithLra({ mode, ...request });
}

/**
 * INT02: Invoke Expert examiner critique as a child call from Writing Coach while preserving
 * `parent_mode: "writing_coach"` and honest `human_reviewed: false` disclosure.
 */
export function invokeExpertChildCritique(writerSession, draftText, options = {}) {
  const critique = runExaminerCritique(draftText, { discipline: writerSession?.discipline || "geography", ...options });
  const childReceipt = {
    child_call_id: `expert-child-${sha256Short(draftText).slice(0, 10)}`,
    parent_mode: writerSession?.mode || "writing_coach",
    invoked_capability: "expert_examiner_critique",
    human_reviewed: false,
    objections_count: (critique.major_objections || []).length,
    status: "EXECUTED_PASS",
  };
  const updatedSession = writerSession ? structuredClone(writerSession) : null;
  if (updatedSession) {
    updatedSession.child_receipts = [...(updatedSession.child_receipts || []), childReceipt];
  }
  return {
    parent_mode: childReceipt.parent_mode,
    parent_mode_preserved: true,
    human_reviewed: false,
    receipt: childReceipt,
    critique,
    ...(updatedSession ? { session: updatedSession } : {}),
  };
}

/**
 * INT03: Honestly probe a local engine or source file path; returns BLOCKED_EXTERNAL / PARTIAL
 * with safe fallback and remedy instead of fabricating execution.
 */
export function probeCapabilityOrSource({ mode = "writing_coach", file_path = null, engine_name = null } = {}) {
  if (file_path) {
    const resolved = path.resolve(file_path);
    if (!existsSync(resolved)) {
      return {
        mode,
        status: "BLOCKED_EXTERNAL",
        reason: `المصدر المحلي غير موجود أو تعذّر الوصول إليه: ${file_path}`,
        safe_fallback_ar: "يُنتج سِراج بطاقة قسم بخانات دليل معلَّمة دون اختلاق بيانات أو مراجع.",
        remedy: "تحقّق من مسار الملف المحلي وصلاحية القراءة ثم أعد المحاولة.",
      };
    }
    return { mode, status: "EXECUTED_PASS", file_path: resolved, readable: true };
  }
  if (engine_name) {
    return {
      mode,
      status: "BLOCKED_EXTERNAL",
      reason: `المحرك المطلوب (${engine_name}) غير مثبّت أو غير متاح في بيئة التشغيل الحالية.`,
      safe_fallback_ar: "تُقدَّم الخطوات المنهجية والإرشاد الكتابي الآمن مع إعلان عدم التنفيذ الفعلي للمحرك.",
      remedy: `ثبّت ${engine_name} أو نفّذ التحليل في بيئة داعمة ثم أرفق المخرجات.`,
    };
  }
  return { mode, status: "PARTIAL", reason: "لم يُحدَّد مصدر أو محرك للفحص." };
}

/**
 * WR10: Explicit context-preserving transition between Tutor (8) and Writing Coach (9).
 * Preserves full outline array, sources, skill profile, attempts, section heading, decisions,
 * and unresolved claims — and ALWAYS resets `edit`/`network` permissions to `false`.
 */
export function transitionTutorWriterMode(currentState, targetMode, { reason = "" } = {}) {
  if (!["tutor", "writing_coach"].includes(targetMode)) {
    throw new Error("Transition target must be 'tutor' or 'writing_coach'");
  }
  const outlineArr = Array.isArray(currentState?.approved_outline)
    ? [...currentState.approved_outline]
    : (Array.isArray(currentState?.section_card?.approved_outline)
      ? [...currentState.section_card.approved_outline]
      : (currentState?.outline_ref ? (Array.isArray(currentState.outline_ref) ? [...currentState.outline_ref] : [currentState.outline_ref]) : []));

  const preservedContext = {
    discipline: currentState?.discipline || "geography",
    approved_outline: outlineArr,
    outline_ref: currentState?.outline_ref || (outlineArr.length ? outlineArr : null),
    sources: Array.isArray(currentState?.sources)
      ? [...currentState.sources]
      : (Array.isArray(currentState?.available_sources)
        ? [...currentState.available_sources]
        : (Array.isArray(currentState?.section_card?.available_sources) ? [...currentState.section_card.available_sources] : [])),
    learner_goal: currentState?.learner_goal || currentState?.research_title || "",
    section_heading: currentState?.section_heading || currentState?.section_card?.section_heading || null,
    skill_profile: currentState?.skill_profile ? structuredClone(currentState.skill_profile) : null,
    learner_attempts: Array.isArray(currentState?.learner_attempts) ? structuredClone(currentState.learner_attempts) : [],
    feedback_history: Array.isArray(currentState?.feedback_history) ? structuredClone(currentState.feedback_history) : [],
    decisions: Array.isArray(currentState?.decisions) ? structuredClone(currentState.decisions) : [],
    unresolved_claims: Array.isArray(currentState?.unresolved_claims) ? [...currentState.unresolved_claims] : [],
  };

  // Explicit zero-escalation permission reset
  const resetPermissions = { edit: false, network: false };

  return {
    schema_version: "2.0.0",
    transitioned_from: currentState?.mode || "unknown",
    transitioned_to: targetMode,
    reason,
    permissions_escalated: false,
    permissions_after_transition: resetPermissions,
    preserved_context: preservedContext,
    next_state: targetMode === "tutor"
      ? {
          ...createTutorSession({
            learner_goal: preservedContext.learner_goal,
            discipline: preservedContext.discipline,
            outline_ref: preservedContext.outline_ref,
            sources: preservedContext.sources,
            permissions: resetPermissions,
          }),
          ...(preservedContext.skill_profile ? { skill_profile: preservedContext.skill_profile } : {}),
          learner_attempts: preservedContext.learner_attempts,
          feedback_history: preservedContext.feedback_history,
        }
      : {
          ...buildWriterSectionCard({
            research_title: preservedContext.learner_goal,
            section_heading: preservedContext.section_heading || "",
            discipline: preservedContext.discipline,
            available_sources: preservedContext.sources,
            approved_outline: preservedContext.approved_outline,
            network_allowed: false,
          }),
          decisions: preservedContext.decisions,
          unresolved_claims: preservedContext.unresolved_claims,
        },
  };
}
