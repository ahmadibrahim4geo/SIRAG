/**
 * SIRAG Flagship Reviewer 10-Item Mandatory Checklist, 3-File Pipeline & Sequential Question Wizard.
 * Extracted from skill-control-plane.mjs for modularity (zero behavioral change).
 */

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
