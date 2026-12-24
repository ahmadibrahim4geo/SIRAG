/**
 * Qualitative Weak Paragraph & Argument Flow Detector (SIRAG V4.1 Phase 14 / T5.2.2 WP-01..WP-10).
 * Produces structured Qualitative Findings (no fake 0-100 paragraph quality scores).
 * Every finding carries locator, quote (<=25 words), why, missing, proposal (no invented references), confidence, and basis.
 */

import {
  buildDocumentContext,
  buildParagraphContext,
  evaluateContextGate,
  verifyPostEditIntegrity,
} from "./context-gate.mjs";

function clipQuote(text, maxWords = 25) {
  const words = String(text || "").trim().split(/\s+/u).filter(Boolean);
  return words.length <= maxWords ? words.join(" ") : words.slice(0, maxWords).join(" ") + "…";
}

function normAr(text) {
  return String(text || "")
    .replace(/[\u064b-\u065f\u0670]/gu, "")
    .replace(/[أإآ]/gu, "ا")
    .toLowerCase();
}

const CITATION_RE = /\([^)]*(?:19|20)\d{2}[^)]*\)|\[[0-9,\s–-]+\]|جدول\s*\d+|الشكل\s*\d+|خريطة\s*\d+|table\s*\d+|fig(?:ure)?\.?\s*\d+|map\s*\d+/iu;
const NUMBER_UNIT_RE = /\b\d+(?:\.\d+)?\s?(?:°?[cm]|km²?|م²?|هكتار|نسمة|%|pp|rmse|mae|df|r\s*=|p\s*[<>=])/iu;

export function weakParagraphLayer(subtype) {
  return subtype === "WP-03" || subtype === "WP-07" ? "L2" : "L3";
}

/**
 * Inspect paragraphs and emit structured WP-01..WP-10 findings cleanly.
 */
export function detectWeakParagraphs(paragraphs, { objectives = [], section = "unknown", meta = {} } = {}) {
  if (!Array.isArray(paragraphs)) throw new Error("paragraphs array required");
  const docContext = buildDocumentContext(paragraphs, { objectives, ...meta });
  const findings = [];
  const healthMap = [];

  for (let idx = 0; idx < paragraphs.length; idx++) {
    const raw = typeof paragraphs[idx] === "string" ? paragraphs[idx] : paragraphs[idx]?.text || "";
    const sec = (typeof paragraphs[idx] === "object" && paragraphs[idx]?.section) || section;
    const locator = (typeof paragraphs[idx] === "object" && paragraphs[idx]?.locator) || `paragraph:${idx}`;
    const trimmed = raw.trim();
    if (!trimmed) continue;

    const pCtx = buildParagraphContext(docContext, idx);
    const gateInfo = evaluateContextGate(pCtx, "REPHRASE", docContext);

    // Mask protected quotes/code/math from prose flaw heuristics where appropriate
    const clean = trimmed.replace(/«[^»]*»|﴿[^﴾]*﴾|`[^`\n]*`|https?:\/\/\S+/gu, " ");
    const norm = normAr(clean);
    const paraFlags = [];

    const pushFlag = ({ subtype, category = "SCIENTIFIC_REVIEW", severity = "MAJOR", confidence = "MEDIUM", basis = "METHOD_JUDGMENT", why, missing, proposalText, requiresAuthorInput = true }) => {
      const f = {
        id: `WP-F-${idx}-${subtype}`,
        layer: weakParagraphLayer(subtype),
        category,
        subtype,
        location: { locator, section: sec },
        quote: clipQuote(trimmed, 25),
        severity,
        confidence,
        basis,
        context_gate: gateInfo.context_gate,
        discourse_function: pCtx.discourse_function,
        read_locators: pCtx.read_locators,
        long_range_dependencies: pCtx.long_range_dependencies,
        why,
        missing,
        proposal: {
          type: requiresAuthorInput ? "QUESTION_TO_AUTHOR" : "REVISION_DIRECTION",
          text: proposalText,
          requires_author_input: requiresAuthorInput
        },
        auto_apply: false,
        status: "OPEN"
      };
      findings.push(f);
      paraFlags.push(subtype);
    };

    const hasCitationOrAnchor = CITATION_RE.test(clean);
    const hasNumeric = NUMBER_UNIT_RE.test(clean);

    // WP-06: Over-generalization, priority claims, or global best without search ledger/bounds
    if (/(?:لم يسبق\s+(?:ل)?احد|اول دراسة\s+(?:عالميا|في العالم)|جميع الباحثين يتفقون|جميع المؤثرات|تمثل الدولة كلها|تنطبق على جميع اقاليم|سيقضي نهائيا|بشكل قطعي|the best method globally|first study in the world|all researchers agree)/iu.test(norm) && !/(?:مسح|حصر\s+\d+|ضمن الفهارس)/iu.test(norm)) {
      pushFlag({
        subtype: "WP-06",
        why: "تعميم كلي أو ادعاء أولية مطلقة يتجاوز نطاق العينة أو سجل البحث الموثق.",
        missing: "استراتيجية بحث محددة بقواعد البيانات والتاريخ وأعداد الفرز، أو تقييد الحكم بعينة الدراسة.",
        proposalText: "ما قواعد البيانات والفترة وعدد الدراسات التي تسند هذا التعميم، أم يُقيد الادعاء بالنطاق المدروس؟ [REQUIRES_AUTHOR_INPUT]"
      });
    }

    // WP-04: Logical / Causal leap from correlation or map color shading
    if ((/(?:ارتباط|معامل الارتباط|pearson|رصد ارتباط|r\s*=|خريطة التوزيع|اللون\s+(?:الاحمر|القرمزي|الداكن))/iu.test(norm) && /(?:سبب|تسبب|ادي\s+.+?\s+الي|يثبت ان|توكد.*بؤر ساخنة|hotspot.*دال)/iu.test(norm) && !/(?:فرق الفروق|difference-in-differences|تجربة عشوائية|getis-ord|gi\*|moran|تصميم سببي)/iu.test(norm))) {
      pushFlag({
        subtype: "WP-04",
        why: "قفزة منطقية من الترابط الإحصائي أو اللون الفئوي إلى السببية المباشرة أو البؤرة الساخنة الدالة.",
        missing: "تصميم تعريفي سببي وضبط المتغيرات المربكة، أو اختبار Getis-Ord Gi* / Local Moran للدلالة المكانية.",
        proposalText: "هل أُجري تصميم سببي أو اختبار Gi* مستقل؛ وإلا يُقترح استبدال فعل السببية بوصف الارتباط المقيد؟ [REQUIRES_AUTHOR_INPUT]"
      });
    }

    // WP-09: Unit / Percentage Points / Unprojected Geo Area / Scale Conflation
    if ((/(?:من\s+\d+%\s+الي\s+\d+%.*?(?:بزيادة|بمقدار|تعني)\s+\d+%(?:\s+مئوية)?)/iu.test(norm)) ||
        (/(?:30\s*km².*30\s*هكتار|درجة مربعة|wgs84.*مساحة|معدل السكان لكل كم)/iu.test(norm)) ||
        (/(?:lst|حرارة السطح).*?(?:[يت]عادل|[يت]ساوي).*?حرارة الهواء/iu.test(norm)) ||
        (/(?:نطاق.*اقليدي|euclidean|buffer).*?(?:زمن الوصول|دقائق عبر الطرق)/iu.test(norm))) {
      pushFlag({
        subtype: "WP-09",
        severity: "BLOCKING",
        basis: "FACT_CHECKED",
        why: "تعارض وحدات قياس أو خلط بين النسبة المئوية والنقطة المئوية أو المساحة على إحداثيات غير مسقطة أو حرارة السطح بحرارة الهواء.",
        missing: "مراجعة القيم الأصلية أو إعادة الحساب بالوحدة المتسقة والإسقاط المتري.",
        proposalText: "يُرجى التحقق من الوحدة الأصلية (نقطة مئوية مقابل نسبة نسبية، كم² مقابل هكتار، إسقاط متري، LST مقابل حرارة الهواء)."
      });
    }

    // WP-05: Vagueness, undefined concept, or imprecise impressionistic score ('دقيق جدًا', 'صور عالية الدقة' بلا قيمة)
    if (/(?:دقيق جدا|صورة ممتازة|دقة عالية بدون|نموذج جيد للغاية|without metrics|very accurate\b|high resolution imagery\b)/iu.test(norm) && !hasNumeric) {
      pushFlag({
        subtype: "WP-05",
        why: "وصف انطباعي غامض لدقة الأداة أو النموذج دون تحديد وحدة التمييز المكاني أو مقاييس الأداء.",
        missing: "قيمة RMSE / MAE / Kappa / F1 واسم المستشعر ودقة البكسل الفعلية.",
        proposalText: "ما اسم المستشعر وقيمة التمييز المكاني ومقاييس خطأ التحقق المقاسة فعليًا؟ [REQUIRES_AUTHOR_INPUT]"
      });
    }

    // WP-10: Independent checks (NOT mutually exclusive else-if!) so simultaneous defects in one paragraph are all caught:
    // (a) classification/interpolation/regression without validation/CRS/assumptions
    if ((/(?:تصنيف|random forest|svm|supervised|استيفاء|kriging|idw|انحدار|regression|gwr)/iu.test(norm)) &&
        (/(?:نتيجة|دقة|accuracy|9[0-9]%|تم تطبيق)/iu.test(norm)) &&
        !/(?:تحقق|cross-validation|مصفوفة الالتباس|confusion matrix|عينة اختبار|holdout|residuals|vif|crs|epsg|moran|اوزان|فحص)/iu.test(norm) &&
        clean.split(/\s+/u).length >= 8) {
      pushFlag({
        subtype: "WP-10",
        why: "ذُكر المنهج أو نسبة دقة دون بيان إجراءات التحقق المستقل أو نظام الإسناد أو فحص الافتراضات.",
        missing: "حجم عينة التحقق المستقلة، مقاييس الالتباس، نظام CRS، أو اختبار بواقي النموذج.",
        proposalText: "أدرج مواصفات التحقق المستقل (عينة الاختبار أو CV RMSE) ومعرف CRS المستخدم في المعالجة. [REQUIRES_AUTHOR_INPUT]"
      });
    }
    // (b) software-as-method conflation (Arabic + English forms)
    if (/(?:(?:منهج|اسلوب|طريقه|طريقة)\s+(?:arcgis|arcmap|qgis|erdas|envi|spss|excel|python|google\s*earth)|(?:arcgis|arcmap|qgis|erdas|envi|spss|excel)\s*(?:كمنهج|كمناهج|methodology|method))/iu.test(norm)) {
      pushFlag({
        subtype: "WP-10",
        why: "خلط بين الأدوات البرمجية (Software) والمناهج أو الأساليب البحثية.",
        missing: "تصنيف البرنامج ضمن «الأدوات البرمجية والتقنية» وتسمية المنهج أو الأسلوب الفعلي الذي نُفذ به.",
        proposalText: "افصل البرنامج ضمن الأدوات البرمجية، واذكر المنهج/الأسلوب العلمي الذي استُخدم البرنامج لتنفيذه. [REQUIRES_AUTHOR_INPUT]"
      });
    }
    // (c) questionnaire/interview without sample size
    if (/(?:استبيان|استبانه|مقابلات|مقابله|مقابلة|questionnaire|interview)/iu.test(norm) &&
        (sec === "methodology" || /(?:السلوكي|سلوك|ادراك|behavioral)/iu.test(norm)) &&
        !/(?:عين[ةه]\s*(?:حجمها|مكون[ةه]|من|قوامها|=)?\s*\d+|حجم\s*العين[ةه]|ن\s*=\s*\d+|\bn\s*=\s*\d+|\d+\s*(?:استبيان|مبحوث|مقابل[ةه]|اسر[ةه]|فرد|respondent|participant|interview))/iu.test(norm)) {
      pushFlag({
        subtype: "WP-10",
        why: "ذُكر الاستبيان أو المقابلات في سياق المنهجية دون توثيق حجم العينة أو أسلوب اختيارها.",
        missing: "حجم العينة الفعلي، طريقة الاختيار، ومرجع الأداة أو الملحق.",
        proposalText: "أضف حجم العينة وأسلوب اختيارها وموعد تطبيق الاستبيان/المقابلات، أو قيّد الوصف بما هو موثق فعليًا. [REQUIRES_AUTHOR_INPUT]"
      });
    }

    // WP-01: Strong factual/empirical conclusion lacking any citation, table, figure, or data locator
    // P14.02 Context-first guard: do NOT flag if the immediately following paragraph explicitly supplies the citation scope!
    if (/(?:اثبتت النتائج|يتضح ان|توكد الدراسة|اثبت التحليل|تشير المخرجات|يبرز بوضوح ان|خلصت النتائج)/iu.test(norm) &&
        !hasCitationOrAnchor && !hasNumeric && !pCtx.next_supplies_citation && clean.split(/\s+/u).length >= 10) {
      pushFlag({
        subtype: "WP-01",
        why: "ادعاء أو استنتاج خبري قوي يفتقر إلى موضع جدول أو خريطة أو مرجع داعم.",
        missing: "إحالة إلى جدول أو شكل أو رقم مرصود أو مصدر موثق.",
        proposalText: "حدّد الجدول أو الشكل أو المصدر الفعلي الذي يستند إليه هذا الادعاء. [REQUIRES_AUTHOR_INPUT]"
      });
    }

    // WP-02: Insufficient or non-indexed citation warning (attributing absence/truth from limited coverage or secondary quote)
    if (/(?:مرجع.*وهمي|غير موجود.*crossref|دون الرجوع للنص|من الملخص فقط دون قراءة)/iu.test(norm) ||
        (sec === "literature" && /(?:تتفق الدراسات|اشار الباحثون|تري الادبيات|ترى الادبيات)/iu.test(norm) && !hasCitationOrAnchor)) {
      pushFlag({
        subtype: "WP-02",
        why: "استشهاد غير كافٍ في محور الدراسات السابقة أو خلط بين عدم الفهرسة وبطلان المرجع.",
        missing: "استشهادات صريحة بمصادر مقروءة فعليًا أو تحقق محلي للمراجع غير المفهرسة.",
        proposalText: "أضف الإحالات الببليوغرافية المقروءة فعليًا؛ ولا تصنّف العمل غير المفهرس كمرجع مختلق."
      });
    }

    // WP-03: Pure serial description without analytical synthesis in literature/discussion
    if ((sec === "discussion" || sec === "literature") &&
        /(?:درس\s+\S+.*ودرس\s+\S+|بلغت.*وبلغت.*وبلغت)/iu.test(norm) &&
        !/(?:مقارنة|تباين|تفسر|يعزى|على النقيض|بيد ان|في حين|قيد)/iu.test(norm)) {
      pushFlag({
        subtype: "WP-03",
        category: "STYLE_SUGGESTION",
        basis: "STYLE_PREFERENCE",
        requiresAuthorInput: false,
        why: "سرد وصفي متتابع يكرر القيم أو أسماء المؤلفين دون توليف أو مقارنة تفسيرية.",
        missing: "ربط المقارنة باتجاهات الأدبيات أو مناقشة أسباب التباين وحدود التصميم.",
        proposalText: "قارن بين النتائج الموصوفة وفسّر أوجه الاختلاف والقيود بدل السرد المتجاور."
      });
    }

    // WP-07: Boilerplate fluff inside academic body prose or generic textbook methodology definitions
    // P14.02 Context-first guard: suppress WP-07 if paragraph introduces a condition/exception/antecedent needed by next paragraph!
    const hasGenericFluff = /(?:من خلال ما سبق ذكره اعلاه|في حقيقة الامر فان|مما لا شك فيه ان|في عالمنا المتسارع|delve into|game-changer|needless to say)/iu.test(norm);
    const hasMethodBoilerplate = sec === "methodology" && /(?:تحويل البيانات الرقمي[ةه] ال[ىي] معلومات مبوب[ةه]|استخدم المنهج التحليلي لتحليل البيانات|استخدم المنهج الوصفي لوصف الظاهر[ةه]|لدراس[ةه] الظاهر[ةه] كما هي في الواقع|يهدف المنهج التحليلي ال[ىي] تحليل|استخدم الاسلوب الاحصائي لتحليل البيانات|descriptive method was used to describe the phenomenon)/iu.test(norm);
    if ((hasGenericFluff || hasMethodBoilerplate) && !pCtx.provides_condition_for_next) {
      pushFlag({
        subtype: "WP-07",
        category: "STYLE_SUGGESTION",
        basis: "STYLE_PREFERENCE",
        severity: "MINOR",
        requiresAuthorInput: false,
        why: hasMethodBoilerplate
          ? "صياغة مدرسية عامة للمنهج أو الأسلوب لا تبيّن كيف طُبِّق فعليًا على بيانات البحث وحدود استدلاله."
          : "عبارة حشو أو تمهيد تقليدي مكرر لا يضيف معلومة علمية.",
        missing: hasMethodBoilerplate
          ? "تحديد الإجراء الفعلي والبيانات والفترة الزمنية والمخرجات وحدود الاستدلال بدل التعريف المحفوظ."
          : "الانتقال المباشر إلى الفكرة الرئيسة للفقرة.",
        proposalText: hasMethodBoilerplate
          ? "استبدل التعريف العام بوصف إجرائي محدّد لما نُفّذ فعلًا في هذه الدراسة وبياناتها."
          : "يمكن اختصار التمهيد الإنشائي والبدء مباشرة بالحجة أو النتيجة."
      });
    }

    // WP-08: Objective drift when conclusions introduce out-of-scope policy demands disconnected from objectives
    if (objectives.length > 0 && (sec === "conclusion" || sec === "recommendations")) {
      const objTokens = objectives.join(" ").split(/\s+/u).filter(t => t.length >= 4);
      const overlap = objTokens.some(tok => norm.includes(normAr(tok)));
      if (!overlap && clean.split(/\s+/u).length >= 12) {
        pushFlag({
          subtype: "WP-08",
          why: "لا يظهر ارتباط لفظي أو موضوعي صريح بين هذه الخاتمة/التوصية والأهداف المعلنة للدراسة.",
          missing: "ربط مباشر بأحد أهداف البحث ونتائجه المقاسة.",
          proposalText: "أوضح صلة هذه التوصية بالهدف المقابل لها والنتيجة التي تسندها. [REQUIRES_AUTHOR_INPUT]"
        });
      }
    }

    if (paraFlags.length > 0) {
      healthMap.push({ locator, section: sec, flags: paraFlags, flag_count: paraFlags.length });
    }
  }

  return {
    status: findings.length ? "WEAK_PARAGRAPHS_FLAGGED" : "HEALTH_CHECK_CLEAN",
    numeric_scores_emitted: false,
    context_gate_enforced: true,
    document_context: {
      source_sha256: docContext.source_sha256,
      total_paragraphs: docContext.total_paragraphs,
      readable_paragraphs: docContext.readable_paragraphs,
      read_coverage_ratio: docContext.read_coverage_ratio,
      is_partial_excerpt: docContext.is_partial_excerpt,
      unread_gaps: docContext.unread_gaps,
    },
    paragraph_count: paragraphs.length,
    flagged_paragraphs_count: healthMap.length,
    paragraph_health_map: healthMap,
    findings
  };
}

export { buildDocumentContext, buildParagraphContext, evaluateContextGate, verifyPostEditIntegrity };
