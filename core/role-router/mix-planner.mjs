/**
 * SIRAG v4.3.0 — Mix Execution Mode Planner (compileMixPlan) & Adaptive Checklist.
 * Lets researchers combine capabilities from multiple modes into one Scope-Locked,
 * conflict-checked, deterministically ordered 6-stage TaskContract execution plan.
 */
import { createHash } from "node:crypto";

export const INTERACTION_MODES = Object.freeze(["research", "plan", "mix", "quick", "guided", "expert", "delegated", "tutor", "writing_coach"]);

export const MIX_CATEGORIES = Object.freeze({
  spelling: { group: "language", stage: 3, label_ar: "التصحيح الإملائي (الهمزات، التاء/الهاء، الألف اللينة)", label_en: "Spelling correction", safe_auto_apply: true, routes: ["proofreading"] },
  grammar: { group: "language", stage: 3, label_ar: "النحو وعلامات الترقيم", label_en: "Grammar and punctuation", safe_auto_apply: true, routes: ["proofreading"] },
  punctuation: { group: "language", stage: 3, label_ar: "علامات الترقيم والوصل", label_en: "Punctuation", safe_auto_apply: true, routes: ["proofreading"] },
  style: { group: "language", stage: 3, label_ar: "الأسلوب العربي الأكاديمي الرصين (ALKP)", label_en: "Formal academic Arabic style (ALKP)", safe_auto_apply: false, routes: ["academic-editing"] },
  authenticity: {
    group: "language",
    stage: 3,
    label_ar: "مراجعة أصالة الصياغة وجودة التعبير الأكاديمي (AWT v2.0 / 30 قاعدة)",
    label_en: "Academic writing authenticity & contextual prose quality (AWT v2.0)",
    safe_auto_apply: false,
    routes: ["academic-editing", "scientific-review"],
    sub_options: ["style_patterns", "coherence_argument", "translation_clarity", "specific_details", "citation_claim_calibration"],
  },
  redundancy: { group: "language", stage: 2, label_ar: "إزالة الحشو والتكرار والاستطراد (ACR++)", label_en: "Content reduction & anti-padding (ACR++)", safe_auto_apply: false, routes: ["content-reduction"] },
  scientific_hedging: { group: "science", stage: 1, label_ar: "التحوّط العلمي ومعايرة قوة الادعاء (منع الأحكام القاطعة غير المسنودة)", label_en: "Scientific hedging & claim-strength calibration", safe_auto_apply: false, routes: ["reference-verification", "scientific-review"] },
  contradiction: { group: "science", stage: 1, label_ar: "كشف التناقضات واتساق الأرقام والجداول مع المتن", label_en: "Contradiction & numeric consistency check", safe_auto_apply: false, routes: ["contradiction-detection"] },
  science: { group: "science", stage: 1, label_ar: "مراجعة المنهجية والفرضيات والقيود العلمية", label_en: "Methodology, hypotheses & scientific review", safe_auto_apply: false, routes: ["scientific-review"] },
  self_critique_re: { group: "science", stage: 1, label_ar: "حلقة النقد والتحكيم الذاتي المزدوج (Role R + Role E بـ 12 عدسة)", label_en: "Dual self-critique & examiner loop (Role R + Role E)", safe_auto_apply: false, routes: ["scientific-review", "peer-review-simulation"] },
  sources: { group: "science", stage: 1, label_ar: "تدقيق التوثيق والمراجع والاستشهادات", label_en: "Citation & bibliography audit", safe_auto_apply: false, routes: ["reference-verification"] },
  similarity: { group: "science", stage: 1, label_ar: "فحص التشابه والاقتباس (بطلب صريح)", label_en: "Pre-similarity & quotation audit", safe_auto_apply: false, routes: ["similarity"] },
  diacritization: { group: "diacritization", stage: 4, label_ar: "التشكيل العربي (مستوى محدد D1–D5 / الشدة / إزالة)", label_en: "Arabic diacritization (D1–D5 / Shadda / Remove)", safe_auto_apply: true, routes: ["arabic-diacritization"] },
  translation: { group: "specialized", stage: 3, label_ar: "الترجمة الأكاديمية (مع حفظ المصطلحات والأرقام والوحدات)", label_en: "Academic translation", safe_auto_apply: false, routes: ["academic-translation"] },
  maps: { group: "specialized", stage: 1, label_ar: "تدقيق الخرائط والبيانات المكانية والإسقاط CRS", label_en: "Maps, geospatial data & CRS audit", safe_auto_apply: false, routes: ["map-analysis", "local-data-inspection"] },
  statistics: { group: "specialized", stage: 1, label_ar: "تدقيق الجداول والرسوم والإحصاء والمعادلات", label_en: "Tables, charts, statistics & equation audit", safe_auto_apply: false, routes: ["statistical-review", "table-analysis"] },
  structure: { group: "formatting", stage: 5, label_ar: "مراجعة هيكل العناوين والأقسام", label_en: "Heading hierarchy & document architecture", safe_auto_apply: false, routes: ["document-formatting"] },
  numbering: { group: "formatting", stage: 5, label_ar: "إصلاح الترقيم والفهارس وقوائم الجداول والأشكال", label_en: "Numbering, TOC & index repair", safe_auto_apply: false, routes: ["document-formatting"] },
  formatting: { group: "formatting", stage: 5, label_ar: "التنسيق الأكاديمي العربي RTL والخطوط والهوامش", label_en: "Arabic academic RTL formatting", safe_auto_apply: false, routes: ["document-formatting"] },
});

export const DIACRITIZATION_LEVELS = Object.freeze(["D0", "D1", "D2", "D3", "D4", "D5", "SHADDA_ONLY", "REMOVE"]);
export const ALKP_MODES = Object.freeze(["OFF", "AUTO", "LITE", "STANDARD", "EXPERT"]);
export const WRITE_MODES = Object.freeze(["suggest", "apply"]);
export const DELIVERABLE_PROFILES = Object.freeze([
  "audit",
  "track-and-comments",
  "color-by-category",
  "applied-formatted-comments",
  "annotated-full-copy",
  "track",
  "clean-revised-copy",
  "corrected-paragraphs",
]);
export const SCOPE_GRANULARITIES = Object.freeze(["document", "chapter", "section", "paragraph"]);

export const MIX_PRESETS = Object.freeze({
  "diagnostic-color-review": {
    label_ar: "الملف 1 — مراجعة تشخيصية ملونة بالتعليقات (النص والتنسيق الأصلي غير معدَّلين)",
    label_en: "File 1 — Diagnostic color-coded review with comments (original text & layout untouched)",
    selected_categories: ["spelling", "grammar", "punctuation", "redundancy", "style", "scientific_hedging", "contradiction", "sources"],
    single_select: { diacritization_mode: "D0", alkp_mode: "STANDARD", hedging_policy: "propose_only", write_mode: "apply", deliverable_profile: "color-by-category" },
  },
  "reviewer-full-3stage": {
    label_ar: "سِراج المراجِع الشامل — البنود العشرة الإلزامية ومسار الملفات الثلاثة",
    label_en: "SIRAG Reviewer Full — All 10 mandatory items & 3-file formatted pipeline",
    selected_categories: ["spelling", "grammar", "punctuation", "style", "authenticity", "redundancy", "scientific_hedging", "contradiction", "science", "sources", "structure", "numbering", "formatting", "statistics", "maps"],
    single_select: { diacritization_mode: "D0", alkp_mode: "STANDARD", hedging_policy: "propose_only", write_mode: "apply", deliverable_profile: "applied-formatted-comments" },
  },
  "thesis-pre-submission": {
    label_ar: "مراجعة رسالة قبل التسليم",
    label_en: "Thesis pre-submission review",
    selected_categories: ["spelling", "grammar", "punctuation", "redundancy", "style", "scientific_hedging", "contradiction", "numbering"],
    single_select: { diacritization_mode: "D0", alkp_mode: "STANDARD", hedging_policy: "propose_only", write_mode: "apply", deliverable_profile: "track-and-comments" },
  },
  "paper-publication-ready": {
    label_ar: "تجهيز ورقة للنشر العلمي",
    label_en: "Paper publication readiness",
    selected_categories: ["scientific_hedging", "contradiction", "sources", "redundancy", "spelling", "grammar", "style"],
    single_select: { diacritization_mode: "D0", alkp_mode: "STANDARD", hedging_policy: "propose_only", write_mode: "apply", deliverable_profile: "annotated-full-copy" },
  },
  "arabic-language-diacritization": {
    label_ar: "ضبط لغوي وتشكيل احترافي",
    label_en: "Arabic proofreading & diacritization",
    selected_categories: ["spelling", "grammar", "punctuation", "diacritization"],
    single_select: { diacritization_mode: "D2", alkp_mode: "LITE", hedging_policy: "propose_only", write_mode: "apply", deliverable_profile: "track-and-comments" },
  },
  "geospatial-research-audit": {
    label_ar: "تدقيق بحث جغرافي/مكاني شامل",
    label_en: "Comprehensive geospatial research audit",
    selected_categories: ["scientific_hedging", "maps", "statistics", "contradiction", "spelling", "grammar", "numbering"],
    single_select: { diacritization_mode: "D0", alkp_mode: "LITE", hedging_policy: "propose_only", write_mode: "suggest", deliverable_profile: "audit" },
  },
  "research-creation-full": {
    label_ar: "إنتاج بحث/تقرير علمي متكامل (وضع الباحث Research — يُشغّل أوتوماتيك بعد اعتماد Plan)",
    label_en: "Full scientific research/report creation (Research Mode auto-Mix core)",
    always_on_categories: ["spelling", "grammar", "punctuation", "style", "redundancy", "scientific_hedging", "contradiction", "sources", "science", "self_critique_re", "structure", "numbering", "formatting"],
    opt_in_controls: ["diacritization_mode", "translation", "maps", "statistics"],
    selected_categories: ["spelling", "grammar", "punctuation", "style", "redundancy", "scientific_hedging", "contradiction", "sources", "science", "self_critique_re", "structure", "numbering", "formatting"],
    single_select: { diacritization_mode: "D0", alkp_mode: "STANDARD", hedging_policy: "propose_only", write_mode: "apply", deliverable_profile: "clean-revised-copy" },
  },
  custom: {
    label_ar: "مخصّص بالكامل (Custom Mix)",
    label_en: "Fully custom selection",
    selected_categories: [],
    single_select: { diacritization_mode: "D0", alkp_mode: "OFF", hedging_policy: "propose_only", write_mode: "suggest", deliverable_profile: "audit" },
  },
});

const STAGE_ORDER = Object.freeze([
  { id: "stage_0_context_and_protection", stage: 0, title: "Context-first read, source SHA-256 & protected spans lock" },
  { id: "stage_1_scientific_rigor_and_hedging", stage: 1, title: "Scientific hedging, claim calibration, contradictions, citations & domain QA" },
  { id: "stage_2_content_rationalization_acr", stage: 2, title: "Content reduction & anti-padding (ACR++)" },
  { id: "stage_3_language_style_and_translation", stage: 3, title: "Spelling, grammar, punctuation, ALKP style & translation (S0-S6)" },
  { id: "stage_4_arabic_diacritization", stage: 4, title: "Arabic diacritization (DIA D1-D5 / S6b) after wording stabilizes" },
  { id: "stage_5_formatting_render_and_delivery_qa", stage: 5, title: "Formatting, indexing, single-pass DOCX render & Delivery Finalizer" },
]);

export function renderAdaptiveMixMenu({ hasDocx = true, hasGis = false, locale = "ar" } = {}) {
  const isAr = String(locale || "ar").toLowerCase().startsWith("ar");
  const groups = [
    { id: "language", title: isAr ? "1. اللغة والأسلوب والمحتوى (اختيار متعدد)" : "1. Language, Style & Content (multi-select)", kind: "multi", items: ["spelling", "grammar", "punctuation", "style", "redundancy"] },
    { id: "science", title: isAr ? "2. الرصانة العلمية والتحوّط والأدلة والتحكيم الذاتي (اختيار متعدد)" : "2. Scientific Rigor, Hedging, Evidence & Self-Critique (multi-select)", kind: "multi", items: ["scientific_hedging", "contradiction", "science", "self_critique_re", "sources", "similarity"] },
    { id: "diacritization", title: isAr ? "3. التشكيل العربي (اختياري — مستوى واحد فقط)" : "3. Arabic Diacritization (optional — single level)", kind: "single_optional", options: DIACRITIZATION_LEVELS },
    ...(hasGis ? [{ id: "specialized", title: isAr ? "4. التدقيق المكاني والإحصائي (اختيار متعدد)" : "4. Geospatial & Statistical Audit (multi-select)", kind: "multi", items: ["maps", "statistics", "translation"] }] : []),
    ...(hasDocx ? [{ id: "formatting", title: isAr ? "5. البنية والتنسيق والفهارس (اختيار متعدد)" : "5. Structure, Formatting & Indexing (multi-select)", kind: "multi", items: ["structure", "numbering", "formatting"] }] : []),
    { id: "deliverable", title: isAr ? "6. صلاحية الكتابة وشكل المخرج (اختيار واحد لكل محور)" : "6. Write Policy & Deliverable Profile (single-select)", kind: "single", write_modes: WRITE_MODES, deliverable_profiles: DELIVERABLE_PROFILES },
  ].map(g => g.items ? {
    ...g,
    items: g.items.map(id => ({ id, label: isAr ? MIX_CATEGORIES[id].label_ar : MIX_CATEGORIES[id].label_en })),
  } : g);

  const presets = Object.entries(MIX_PRESETS).map(([id, p]) => ({
    id,
    label: isAr ? p.label_ar : p.label_en,
    selected_categories: [...p.selected_categories],
    single_select: { ...p.single_select },
  }));

  const textLines = [
    isAr ? "## قائمة وضع التنفيذ المُركَّب (Mix)" : "## Mix Mode Execution Checklist",
    isAr ? "اختر قالبًا جاهزًا أو حدّد البنود المطلوبة فقط (ما لا يُختار يُمنع تعديله):" : "Pick a preset or check only the desired items (unchecked items stay locked):",
    ...groups.map(g => {
      if (g.items) {
        return `- **${g.title}**: ` + g.items.map((it, idx) => `(${idx + 1}) ${it.label} [\`${it.id}\`]`).join(" · ");
      }
      if (g.options) return `- **${g.title}**: ${g.options.join(" | ")}`;
      return `- **${g.title}**: ${g.write_modes.join("/")} — ${g.deliverable_profiles.join(" | ")}`
        + (isAr
          ? " (المرحلة 1 التشخيصية قبل التعديل: `color-by-category` نص أصلي غير معدَّل بألوان الفئات + تعليقات مقترحات واضحة؛ والمرحلة 2 بعد الموافقة: `clean-revised-copy` لنسخة منقّحة نظيفة، أو `track-and-comments` لأزرار قبول/رفض التعديلات في Microsoft Word)"
          : " (Stage 1 diagnostic before editing: `color-by-category` untouched original text with category colors + clean proposal comments; Stage 2 after approval: `clean-revised-copy` for clean final copy OR `track-and-comments` for native Word Accept/Reject Track Changes)");
    }),
  ];

  return { mode: "mix", locale: isAr ? "ar" : "en", presets, groups, text_menu: textLines.join("\n") };
}

export function compileMixPlan(rawSelection = {}, contract = {}) {
  if (!rawSelection || typeof rawSelection !== "object" || Array.isArray(rawSelection)) {
    throw Error("Explicit Mix selection object required");
  }
  const presetId = rawSelection.preset && Object.hasOwn(MIX_PRESETS, rawSelection.preset) ? rawSelection.preset : "custom";
  const preset = MIX_PRESETS[presetId];

  const requestedCats = Array.isArray(rawSelection.selected_categories)
    ? rawSelection.selected_categories
    : [...preset.selected_categories];

  const uniqueCats = [...new Set(requestedCats)];
  if (!uniqueCats.length) {
    throw Error("At least one Mix category must be selected");
  }
  const unknown = uniqueCats.filter(c => !Object.hasOwn(MIX_CATEGORIES, c));
  if (unknown.length) {
    throw Error(`Unknown Mix categories: ${unknown.join(", ")}`);
  }

  const single = {
    ...preset.single_select,
    ...(rawSelection.single_select || {}),
  };

  const diaMode = single.diacritization_mode ?? (uniqueCats.includes("diacritization") ? "D1" : "D0");
  const alkpMode = single.alkp_mode ?? (uniqueCats.includes("style") ? "STANDARD" : "OFF");
  const writeMode = single.write_mode ?? "suggest";
  const explicitDeliverable = rawSelection.single_select?.deliverable_profile;
  const deliverableProfile =
    explicitDeliverable ??
    (presetId === "custom"
      ? (writeMode === "suggest" ? "audit" : "track-and-comments")
      : (single.deliverable_profile ?? (writeMode === "suggest" ? "audit" : "track-and-comments")));
  const scopeGranularity = rawSelection.scope_granularity || "document";

  if (!DIACRITIZATION_LEVELS.includes(diaMode)) throw Error(`Invalid diacritization_mode: ${diaMode}`);
  if (!ALKP_MODES.includes(alkpMode)) throw Error(`Invalid alkp_mode: ${alkpMode}`);
  if (!WRITE_MODES.includes(writeMode)) throw Error(`Invalid write_mode: ${writeMode}`);
  if (!DELIVERABLE_PROFILES.includes(deliverableProfile)) throw Error(`Invalid deliverable_profile: ${deliverableProfile}`);
  if (!SCOPE_GRANULARITIES.includes(scopeGranularity)) throw Error(`Invalid scope_granularity: ${scopeGranularity}`);

  // Conflict Guard
  const conflicts = [];
  const warnings = [];
  const mutatingProfiles = new Set(["track-and-comments", "color-by-category", "applied-formatted-comments", "annotated-full-copy", "track", "clean-revised-copy", "corrected-paragraphs"]);
  if (writeMode === "suggest" && mutatingProfiles.has(deliverableProfile)) {
    conflicts.push({
      code: "WRITE_MODE_PROFILE_CONFLICT",
      message: `write_mode='suggest' conflicts with mutating deliverable_profile='${deliverableProfile}'. Choose 'audit' or set write_mode='apply'.`,
    });
  }
  if (writeMode === "apply" && deliverableProfile === "audit") {
    conflicts.push({
      code: "APPLY_WITH_AUDIT_ONLY_CONFLICT",
      message: "write_mode='apply' conflicts with deliverable_profile='audit'. Choose a DOCX deliverable or set write_mode='suggest'.",
    });
  }
  if (Array.isArray(rawSelection.diacritization_modes) && new Set(rawSelection.diacritization_modes).size > 1) {
    conflicts.push({
      code: "CONFLICTING_DIACRITIZATION_LEVELS",
      message: `Multiple diacritization levels selected (${rawSelection.diacritization_modes.join(", ")}); choose exactly one level.`,
    });
  }
  if (uniqueCats.includes("diacritization") && diaMode === "D0") {
    conflicts.push({
      code: "DIACRITIZATION_SELECTED_WITH_D0",
      message: "Category 'diacritization' is checked while diacritization_mode='D0'. Select D1..D5, SHADDA_ONLY, or REMOVE.",
    });
  }
  if (!uniqueCats.includes("diacritization") && diaMode !== "D0") {
    conflicts.push({
      code: "DIACRITIZATION_MODE_WITHOUT_CATEGORY",
      message: `diacritization_mode='${diaMode}' set while 'diacritization' category is unchecked (Scope Lock violation).`,
    });
  }

  const networkAllowed = contract?.network_policy === "ALLOW";
  if (uniqueCats.includes("sources") && rawSelection.require_network === true && !networkAllowed) {
    conflicts.push({
      code: "NETWORK_DENIED_FOR_SOURCE_VERIFICATION",
      message: "External source verification requested while TaskContract network_policy is DENY.",
    });
  } else if (uniqueCats.includes("sources") && !networkAllowed) {
    warnings.push("SOURCE_VERIFICATION_LOCAL_ONLY_NETWORK_DENY");
  }
  if (uniqueCats.includes("similarity") && !rawSelection.corpus_dir) {
    warnings.push("SIMILARITY_NO_CORPUS_NOT_COMPUTABLE_EXTERNAL");
  }

  if (conflicts.length) {
    return {
      status: "CONFLICT_BLOCKED",
      valid: false,
      conflicts,
      warnings,
      stages: [],
      selected_categories: uniqueCats,
    };
  }

  // Scope Lock: every unchecked category is explicitly excluded
  const excludedCategories = Object.keys(MIX_CATEGORIES).filter(c => !uniqueCats.includes(c));

  // Tiered Apply Policy: high-risk scientific / deletion items stay propose-only even in clean-revised-copy
  const safeAutoApply = uniqueCats.filter(c => MIX_CATEGORIES[c].safe_auto_apply);
  const proposeOnly = uniqueCats.filter(c => !MIX_CATEGORIES[c].safe_auto_apply);

  // Build deterministic 6-stage pipeline containing ONLY selected categories
  const stages = STAGE_ORDER.map(st => {
    if (st.stage === 0) {
      return { ...st, active: true, categories: ["context_protection_lock"] };
    }
    if (st.stage === 5) {
      const fmtCats = uniqueCats.filter(c => MIX_CATEGORIES[c].stage === 5);
      return { ...st, active: true, categories: [...fmtCats, "single_pass_render", "delivery_finalizer"] };
    }
    const cats = uniqueCats.filter(c => MIX_CATEGORIES[c].stage === st.stage);
    // Keep deterministic intra-stage order: translation before diacritization (stage 3 < stage 4)
    return { ...st, active: cats.length > 0, categories: cats };
  }).filter(st => st.active);

  const routes = [...new Set(uniqueCats.flatMap(c => MIX_CATEGORIES[c].routes))];

  // Single-pass unified_docx_review.py mapping
  const reviewCats = uniqueCats.filter(c =>
    ["spelling", "grammar", "punctuation", "style", "redundancy", "diacritization", "sources", "scientific_hedging"].includes(c)
  ).map(c => (c === "sources" ? "citation" : c));

  const planHash = createHash("sha256")
    .update(JSON.stringify({
      presetId,
      uniqueCats: [...uniqueCats].sort(),
      single: { diaMode, alkpMode, writeMode, deliverableProfile },
      scopeGranularity,
      locations: rawSelection.locations || [],
      source_sha256: rawSelection.source_sha256 || null,
    }))
    .digest("hex");

  return {
    schema_version: "1.0",
    status: "READY",
    valid: true,
    mode: "mix",
    preset: presetId,
    plan_hash: planHash,
    source_sha256: rawSelection.source_sha256 || null,
    scope_granularity: scopeGranularity,
    locations: Array.isArray(rawSelection.locations) ? [...new Set(rawSelection.locations)] : [],
    selected_categories: uniqueCats,
    excluded_categories: excludedCategories,
    single_select: {
      diacritization_mode: diaMode,
      alkp_mode: alkpMode,
      hedging_policy: "propose_only",
      write_mode: writeMode,
      deliverable_profile: deliverableProfile,
    },
    tiered_apply_policy: {
      safe_auto_apply_categories: writeMode === "apply" ? safeAutoApply : [],
      propose_only_categories: writeMode === "apply" ? proposeOnly : uniqueCats,
      never_auto_mutate_scientific_claims: true,
    },
    stages,
    routes,
    unified_docx_review_spec: {
      workflow_stage: deliverableProfile === "color-by-category"
        ? "stage1_diagnostic"
        : (deliverableProfile === "applied-formatted-comments"
          ? "stage2_applied_formatted_comments"
          : (deliverableProfile === "clean-revised-copy" ? "stage3_clean_final" : "stage2_apply")),
      mode: deliverableProfile === "color-by-category" ? "red-comments" : deliverableProfile,
      color_by_category: deliverableProfile === "color-by-category" || deliverableProfile === "track-and-comments",
      author_by_category: deliverableProfile === "color-by-category" || deliverableProfile === "applied-formatted-comments" || deliverableProfile === "track-and-comments" || deliverableProfile === "track",
      attach_rationale_comments: deliverableProfile === "color-by-category" || deliverableProfile === "applied-formatted-comments" || deliverableProfile === "track-and-comments",
      format_academically: deliverableProfile === "applied-formatted-comments" || deliverableProfile === "clean-revised-copy",
      categories: reviewCats,
      diacritization_mode: diaMode === "D0" ? null : diaMode,
      alkp_mode: alkpMode,
      include_scientific_hedging: uniqueCats.includes("scientific_hedging"),
    },
    warnings,
    conflicts: [],
  };
}

export function exportMixProfile(plan, { consent = false } = {}) {
  if (consent !== true) throw Error("Explicit researcher consent required to save a Mix profile");
  if (!plan?.valid || plan.mode !== "mix") throw Error("Valid compiled Mix plan required");
  return {
    schema_version: "1.0",
    preset: plan.preset,
    selected_categories: [...plan.selected_categories],
    single_select: { ...plan.single_select },
    bound_source_sha256: plan.source_sha256,
    contains_manuscript_text: false,
  };
}

export function isMixProfileValidForSource(profile, currentSourceSha256) {
  if (!profile || profile.schema_version !== "1.0") return false;
  if (!profile.bound_source_sha256) return true;
  return profile.bound_source_sha256 === currentSourceSha256;
}
