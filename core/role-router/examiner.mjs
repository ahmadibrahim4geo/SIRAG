/**
 * Academic Examiner & Discussant Engine (SIRAG V4.1 Phase 24 / Role E §24).
 * Implements Argument Map construction, 12-lens examination critiques (E1..E6),
 * single-question-per-turn Viva evaluator (Q01-Q60), R+E deduplicated reconciliation,
 * and strict prohibition on official grading verdicts or fabricated defenses.
 */

import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { buildDocumentMap } from "./document-map.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");

let CACHE = null;
function getExaminerBank() {
  if (!CACHE) {
    CACHE = {
      lenses: JSON.parse(readFileSync(path.join(ROOT, "knowledge/academic-examiner/lenses.json"), "utf8")),
      questions: JSON.parse(readFileSync(path.join(ROOT, "knowledge/academic-examiner/viva-questions.json"), "utf8")).questions
    };
  }
  return CACHE;
}

const DEFECT_FAMILY_ALIAS = {
  "WP-01": "UNSUPPORTED_CLAIM",
  "EX-EVID-UNSUPPORTED": "UNSUPPORTED_CLAIM",
  "WP-02": "LIT_SYNTHESIS",
  "EX-LIT-SERIAL": "LIT_SYNTHESIS",
  "WP-03": "LIT_SYNTHESIS",
  "WP-04": "CAUSAL_LEAP",
  "EX-CAUSAL-LEAP": "CAUSAL_LEAP",
  "AR_SCI_STAT_AND_CAUSAL_LEAPS": "CAUSAL_LEAP",
  "WP-05": "AMBIGUITY",
  "WP-06": "NOVELTY_OVERCLAIM",
  "EX-CONTR-NOVELTY": "NOVELTY_OVERCLAIM",
  "AR_SCI_NOVELTY_UNSCOPED": "NOVELTY_OVERCLAIM",
  "WP-07": "RHETORIC_FLUFF",
  "WP-08": "OBJECTIVE_DRIFT",
  "EX-STRUCT-REC": "OBJECTIVE_DRIFT",
  "WP-09": "PERCENT_VS_PP",
  "EX-STAT-PCT": "PERCENT_VS_PP",
  "WP-10": "METHOD_VALIDATION",
  "EX-METH-SPATIAL-CV": "METHOD_VALIDATION",
  "MISSING_METHOD_SECTION": "MISSING_METHOD",
  "EX-STRUCT-NO-METHOD": "MISSING_METHOD",
  "NUMERIC_INCONSISTENCY": "STAT_CONTRADICTION",
  "EX-STAT-CONTRADICTION": "STAT_CONTRADICTION"
};

function canonicalFamily(code) {
  const s = String(code || "");
  if (DEFECT_FAMILY_ALIAS[s]) return DEFECT_FAMILY_ALIAS[s];
  if (s.includes("AR_SCI_NOVELTY")) return "NOVELTY_OVERCLAIM";
  if (s.includes("AR_SCI_STAT")) return "PERCENT_VS_PP";
  if (s.includes("AR_SCI_GIS")) return "GEO_CARTO_RIGOR";
  return s;
}

function selectBestQuestion(questions, lens, contextText = "", hintKeywords = []) {
  const pool = questions.filter(q => q.lens === lens);
  if (!pool.length) return questions[0];
  const ctx = String(contextText || "").toLowerCase();
  let best = pool[0];
  let bestScore = -1;
  for (const q of pool) {
    const qWords = `${q.question_ar} ${q.evidence_required}`.toLowerCase().split(/[\s،؟.,_()]+/u).filter(w => w.length >= 3);
    let score = 0;
    for (const w of qWords) {
      if (ctx.includes(w)) score += 2;
    }
    for (const h of hintKeywords) {
      if (q.question_ar.includes(h) || q.evidence_required.includes(h)) score += 4;
    }
    if (score > bestScore) {
      bestScore = score;
      best = q;
    }
  }
  return best;
}

/**
 * Independent Examiner inspection lenses (distinct from L1-L5 line copyediting).
 * Detects structural/argumentative/methodological/GIS/ethics/reproducibility objections directly.
 */
const EXAMINER_CHECKS = [
  {
    key: "EX-CONTR-NOVELTY",
    lens: "E-CONTR",
    severity: "BLOCKING",
    hints: ["الأصالة", "search_queries"],
    test: p => /(?:لم\s+يسبق|أول\s+دراسة|غير\s+مسبوق|الأولى\s+من\s+نوعها|لا\s+توجد\s+دراسات\s+سابقة)/u.test(p.text) && !/(?:حصر\s+\d+|من\s+أصل\s+\d+)/u.test(p.text),
    summary: "دعوى أولية أو غياب دراسات سابقة بدون توثيق استراتيجية البحث وقواعد البيانات العربية والدولية."
  },
  {
    key: "EX-CONTR-WINDOW",
    lens: "E-CONTR",
    severity: "MAJOR",
    hints: ["الفترة الزمنية", "data_completeness"],
    test: p => /(?:الفترة\s+الزمنية|بين\s+(?:19|20)\d{2}\s*(?:–|-|و)\s*(?:19|20)\d{2})/u.test(p.text) && !/(?:حساسية|اكتمال|انقطاع|تغطية|نقص|justified|مبرر)/u.test(p.text),
    summary: "تحديد الفترة الزمنية للدراسة دون تبرير علمي أو اختبار أثر السنوات الناقصة."
  },
  {
    key: "EX-LIT-SERIAL",
    lens: "E-LIT",
    severity: "MAJOR",
    hints: ["المتغيرات", "منهجي", "السرد"],
    test: p => p.section === "literature" && /(?:درس|أشارت\s+دراسة|خلصت\s+دراسة|أوضحت\s+دراسة|تناولت\s+دراسة)\s+\S+.*و(?:درس|أشارت\s+دراسة|خلصت\s+دراسة|أوضحت\s+دراسة|تناولت\s+دراسة)\s+\S+/u.test(p.text),
    summary: "سرد متجاور للأدبيات بلا تركيب نقدي أو مقارنة منهجية تفسر اختلاف النتائج."
  },
  {
    key: "EX-METH-SPATIAL-CV",
    lens: "E-METH",
    severity: "BLOCKING",
    hints: ["التحقق", "مكاني", "spatial_cv"],
    test: p => /(?:random\s*forest|xgboost|svm|neural|machine\s*learning|kriging|التصنيف\s+الآلي|تعلم\s+الآلة|الغابات\s+العشوائية)/iu.test(p.text) && !/(?:spatial\s*cv|spatial\s*block|fold|cross-validation|buffer\s*split|فصل\s+مكاني|تحقق\s+متقاطع)/iu.test(p.text),
    summary: "استخدام نمذجة مكانية أو تعلم آلي دون بيان الفصل المكاني لعينة التحقق منعًا للتضخم بالتجاور."
  },
  {
    key: "EX-METH-NETWORK-EUCLIDEAN",
    lens: "E-METH",
    severity: "BLOCKING",
    hints: ["شبكة", "إقليدي", "network"],
    test: p => /(?:نطاق\s+(?:دائري|إقليدي)|euclidean\s+buffer|\d+\s*(?:كم|km)\s*(?:حول|دائري))/iu.test(p.text) && /(?:سهولة\s+الوصول|زمن\s+الوصول|الوصول|خدمة|طوارئ|إسعاف|مدارس|مستشفيات|دقائق|accessibility|reach)/iu.test(p.text),
    summary: "الاستعاضة بحرم إقليدي دائري عن تحليل شبكة الطرق والممانعة الزمنية في تقييم الوصول."
  },
  {
    key: "EX-CAUSAL-LEAP",
    lens: "E-RHET",
    severity: "BLOCKING",
    hints: ["سببي", "causal"],
    test: p => /(?:أثبت(?:ت)?|أدى\s+إلى|سبّ?ب(?:ت)?|causes?)/iu.test(p.text) && /(?:بيرسون|ارتباط|انحدار|خريطة|correlation|r\s*=|regression)/iu.test(p.text) && !/(?:فرق\s+الفروق|did|instrumental|عشوائية\s+مضبوطة|quasi-experimental)/iu.test(p.text),
    summary: "قفز من الارتباط أو النمذجة الوصفية أو الخريطة إلى ادعاء سببي مباشر دون تصميم سببي."
  },
  {
    key: "EX-STAT-PCT",
    lens: "E-STAT",
    severity: "MAJOR",
    hints: ["نقاط مئوية", "percentage"],
    test: p => /من\s+\d+(?:\.\d+)?%\s+إلى\s+\d+(?:\.\d+)?%[^\n.]{0,35}(?:بمقدار|بنسبة|يمثل)\s+\d+(?:\.\d+)?%(?!\s*نقط)/u.test(p.text) || (/(?:°c|°م|درجة\s+مئوية)/iu.test(p.text) && /(?:حرارة|temperature)/iu.test(p.text) && /\d+(?:\.\d+)?%/u.test(p.text) && !/نقط/u.test(p.text)),
    summary: "خلط محتمل بين النسبة المئوية والزيادة/النقصان بالنقاط المئوية أو حساب نسبة مئوية على مقياس سلسيوس."
  },
  {
    key: "EX-STAT-PVALUE",
    lens: "E-STAT",
    severity: "MAJOR",
    hints: ["p=", "effect_size"],
    test: p => (/(?:لا\s+يوجد\s+أثر|لا\s+توجد\s+علاقة|انعدام\s+الأثر)/iu.test(p.text) && /p\s*(?:=|>|أكبر\s+من)\s*0\.[1-9]/iu.test(p.text)) || /p\s*(?:<|=)\s*0\.0(?:0\d+|[1-5]\d*)[^\n.]{0,45}(?:أثر\s+كبير|مهم\s+عمليًا)/iu.test(p.text),
    summary: "سوء تفسير القيمة الاحتمالية (مساواة عدم الدلالة بانعدام الأثر أو مساواة الدلالة بحجم الأثر)."
  },
  {
    key: "EX-GEO-CRS",
    lens: "E-GEO",
    severity: "BLOCKING",
    hints: ["إحداثيات", "epsg", "مساحات"],
    test: p => /(?:wgs84|epsg:4326|درجات\s+جغرافية|إسقاط\s+جغرافي)/iu.test(p.text) && /(?:مساحة|كثافة|انحدار|buffer|slope|area|density)/iu.test(p.text) && !/(?:utm|326\d+|equal-area|6933|أعيد\s+إسقاط|بإعادة\s+إسقاط|بعد\s+(?:ال)?تحويل|مع\s+(?:ال)?تحويل)/iu.test(p.text),
    summary: "إجراء حسابات مساحة أو كثافة أو انحدار على إحداثيات جغرافية (WGS84/EPSG:4326) دون إسقاط متري حافظ."
  },
  {
    key: "EX-GEO-MAUP",
    lens: "E-GEO",
    severity: "MAJOR",
    hints: ["maup", "الأحياء"],
    test: p => /(?:كل\s+السكان|جميع\s+السكان|كل\s+فرد)/iu.test(p.text) && /(?:متوسط\s+الإقليم|الوحدات\s+الإدارية|الأحياء|المحافظات|القطاعات)/iu.test(p.text),
    summary: "تعميم متوسطات الوحدات المكانية على الأفراد (مغالطة بيئية / أثر الوحدات القابلة للتعديل MAUP)."
  },
  {
    key: "EX-FIG-CHOROPLETH-OR-HOTSPOT",
    lens: "E-FIG",
    severity: "BLOCKING",
    hints: ["بؤر", "كثافة", "رموز نسبية"],
    test: p => /(?:بؤر(?:ة)?\s+ساخنة|hotspot)/iu.test(p.text) && /(?:لون|أحمر|بصريًا)/iu.test(p.text) && !/(?:gi\*|getis|moran|p\s*[<≤])/iu.test(p.text),
    summary: "تصنيف مناطق كلون داكن أو بؤر ساخنة بصريًا دون اختبار دلالة إحصائية مكانية (Getis-Ord Gi* / Moran)."
  },
  {
    key: "EX-ETHICS-PRIVACY-OR-LICENSE",
    lens: "E-ETHICS",
    severity: "BLOCKING",
    hints: ["سرية", "الترخيص", "license", "privacy"],
    test: p => /(?:إحداثيات\s+المنازل|مواقع\s+المرضى|بيانات\s+مرضى\s+دقيقة|gps\s+الأفراد)/iu.test(p.text) && (!/(?:تعمية|إخفاء|anonym|mask|aggregat|تجميع)/iu.test(p.text) || /(?:دون|بدون|بلا)\s+(?:تعمية|إخفاء|anonym|mask|تجميع)/iu.test(p.text)),
    summary: "عرض مواقع فردية أو إحداثيات خاصة دون توثيق إجراءات التعمية وحماية الخصوصية المكانية."
  },
  {
    key: "EX-EVID-UNSUPPORTED",
    lens: "E-EVID",
    severity: "MAJOR",
    hints: ["دليل", "موضع", "جدول"],
    test: p => /(?:أثبتت\s+النتائج\s+في\s+مجملها|تفوق\s+واضح\s+عبر\s+جميع)/u.test(p.text) && !/(?:جدول|p\s*=|rmse|kappa|\d+%)/iu.test(p.text),
    summary: "حكم عام في النتائج دون إسناد رقمي (قيمة أثر أو معامل خطأ أو إحالة جدول)."
  },
  {
    key: "EX-STRUCT-REC",
    lens: "E-STRUCT",
    severity: "MAJOR",
    hints: ["التوصية", "نتائج", "recommendation"],
    test: (p, docMap) => p.section === "conclusion" && /(?:نقترح|يُوصى|تقترح\s+الدراسة)/u.test(p.text) && docMap.objectives.length > 0 && docMap.objectives.every(obj => {
      const tokens = obj.split(/\s+/u).filter(w => w.length >= 4);
      return tokens.length > 0 && !tokens.some(t => p.text.includes(t));
    }),
    summary: "توصية ختامية خارج متغيرات الأهداف المعلنة في الدراسة دون ربط تحليلي مباشر."
  }
];

/**
 * Build explicit argument map linking Question -> Objective -> Method -> Result -> Conclusion.
 */
export function buildArgumentMap(input) {
  const docMap = buildDocumentMap(input);
  const secs = new Set(docMap.paragraphs.map(p => p.section));
  const gaps = [];
  if (!secs.has("methodology") && secs.has("results")) gaps.push("Results present without documented methodology section.");
  if (!secs.has("conclusion") && docMap.paragraph_count >= 4) gaps.push("Missing conclusion tying answers back to objectives.");
  if (docMap.figure_mentions.length > 0 && !docMap.paragraphs.some(p => /epsg|crs|إحداثي|مقياس|مصدر/iu.test(p.text))) {
    gaps.push("Visual map/figure mentioned without explicit CRS/source metadata in body text.");
  }
  const resultsText = docMap.paragraphs.filter(p => p.section === "results").map(p => p.text).join(" ");
  const unmappedObjectives = docMap.objectives.filter(obj => {
    const terms = obj.split(/\s+/u).filter(w => w.length >= 4);
    return terms.length > 0 && !terms.some(t => resultsText.includes(t));
  });
  if (resultsText && unmappedObjectives.length > 0) {
    gaps.push(`Declared objectives not clearly traced in results (${unmappedObjectives.length}).`);
  }
  return {
    document_sha256: docMap.document_sha256,
    sections_present: [...secs],
    objectives_declared: docMap.objectives,
    unmapped_objectives: unmappedObjectives,
    table_mentions: docMap.table_mentions,
    figure_mentions: docMap.figure_mentions,
    alignment_gaps: gaps
  };
}

/**
 * Execute independent simulated Academic Examiner critique (E1..E6) anchored strictly to document locators.
 */
export function runExaminerCritique(input, { mode = "E1_PRE_EXAM_REVIEW", attached_tables = [], attached_files = [], committee_remarks = [],
  target_locator = null, expected_document_sha256 = null } = {}) {
  const bank = getExaminerBank();
  const docMap = buildDocumentMap(input);
  if (expected_document_sha256 !== null && expected_document_sha256 !== docMap.document_sha256) {
    throw new Error("Examiner document version has changed");
  }
  const targeted = mode === "E3_TARGETED_CHALLENGE";
  const target = targeted ? docMap.paragraphs.find(p => p.locator === target_locator && !p.is_heading) : null;
  if (targeted && !target) throw new Error("Targeted examination requires an existing paragraph locator");
  if (!targeted && target_locator !== null) throw new Error("Paragraph locator requires targeted examination mode");
  const reviewMap = targeted ? { ...docMap, paragraphs: [target], objectives: [] } : docMap;
  const argMap = targeted ? null : buildArgumentMap(input);

  const majorObjections = [];
  const missingArtifacts = [];

  // Check if text mentions an unattached Table or Appendix (E-S09 compliance: never judge absent file!)
  for (const p of reviewMap.paragraphs) {
    const tblM = p.text.match(/(?:جدول|Table)\s*(\d+)/iu);
    if (tblM && attached_tables.length > 0 && !attached_tables.includes(tblM[1])) {
      missingArtifacts.push({
        id: `EX-MISS-TBL-${tblM[1]}`,
        lens: "E-EVID",
        status: "REQUIRES_AUTHOR_INPUT",
        locator: p.locator,
        note: `Referenced Table ${tblM[1]} was not provided among attached files; Examiner abstains from judging its numbers.`
      });
    }
    const figM = p.text.match(/(?:خريطة|شكل|Map|Figure)\s*(\d+)/iu);
    if (figM && attached_files.length > 0 && !attached_files.some(f => String(f).includes(figM[1]))) {
      missingArtifacts.push({
        id: `EX-MISS-FIG-${figM[1]}`,
        lens: "E-FIG",
        status: "REQUIRES_AUTHOR_INPUT",
        locator: p.locator,
        note: `Referenced Figure/Map ${figM[1]} was not provided in attached_files; visual QA deferred.`
      });
    }
  }

  const pushObjection = ({ key, lens, locator, quote, summary, severity, hints = [] }) => {
    const matchedQ = selectBestQuestion(bank.questions, lens, `${quote} ${summary}`, hints);
    majorObjections.push({
      objection_id: `EX-${majorObjections.length + 1}`,
      source_finding_id: key,
      underlying_defect_key: canonicalFamily(key),
      lens,
      locator,
      quote: String(quote || "").slice(0, 180),
      objection_summary: summary,
      examiner_question: matchedQ.question_ar,
      question_id: matchedQ.qid,
      required_evidence: matchedQ.evidence_required,
      severity
    });
  };

  // 1. Structural & Argument Map checks (E-STRUCT, E-REPRO)
  const fullText = reviewMap.paragraphs.map(p => p.text).join("\n");
  if (argMap && !argMap.sections_present.includes("methodology") && argMap.sections_present.includes("results")) {
    pushObjection({
      key: "EX-STRUCT-NO-METHOD",
      lens: "E-STRUCT",
      locator: "document:methodology",
      quote: "Results present without methodology section",
      summary: "تظهر النتائج في المخطوطة دون فصل منهجي يوثق العينة والإجراءات والضبط.",
      severity: "BLOCKING",
      hints: ["الهدف", "منهج", "objective"]
    });
  }
  for (const unObj of argMap?.unmapped_objectives ?? []) {
    pushObjection({
      key: "EX-STRUCT-UNMAPPED-OBJ",
      lens: "E-STRUCT",
      locator: "document:objectives",
      quote: unObj,
      summary: `الهدف المعلن «${unObj.slice(0, 80)}» لم يظهر له اختبار مقابل في قسم النتائج.`,
      severity: "MAJOR",
      hints: ["الهدف", "objective_method_result_map"]
    });
  }
  if (!targeted && /(?:qgis|arcgis|arcmap|python|gis|spatial|random\s*forest|kriging|نظم\s+المعلومات\s+الجغرافية)/iu.test(fullText) &&
      !/(?:execution_guide|manifest|reproduc|step_logs|بصمة|seed|قابلية\s+الإعادة|سكربت|كود)/iu.test(fullText)) {
    pushObjection({
      key: "EX-REPRO-MISSING-LOG",
      lens: "E-REPRO",
      locator: "document:reproducibility",
      quote: "GIS/modeling workflow without reproducibility artifacts",
      summary: "تتضمن الدراسة معالجة مكانية أو نمذجة دون الإشارة إلى سكربتات التنفيذ أو دليل التشغيل أو إعادة التحقق النظيفة.",
      severity: "MAJOR",
      hints: ["execution_guide", "clean_rerun", "سجل التشغيل"]
    });
  }

  // 2. Paragraph-level independent Examiner checks across all 12 lenses
  for (const p of reviewMap.paragraphs) {
    if (p.is_heading) continue;
    for (const chk of EXAMINER_CHECKS) {
      if (chk.test(p, reviewMap)) {
        pushObjection({
          key: chk.key,
          lens: chk.lens,
          locator: p.locator,
          quote: p.text,
          summary: chk.summary,
          severity: chk.severity,
          hints: chk.hints
        });
      }
    }
  }

  // 3. Rebuttal check in E3 mode ("تم التعديل" without verified delta / location)
  if (["E3_REVIEWER_REBUTTAL", "E3_PEER_REVIEW_REBUTTAL", "E5_RESPONSE_TO_COMMITTEE"].includes(mode) &&
      /(?:تم\s+التعديل|تم\s+الإصلاح|done\s+as\s+requested)/iu.test(fullText) && !/(?:صفحة|فقرة|paragraph:|diff|تغيير)/iu.test(fullText)) {
    pushObjection({
      key: "EX-EVID-REBUTTAL-UNVERIFIED",
      lens: "E-EVID",
      locator: "document:rebuttal",
      quote: "تم التعديل without explicit locator or diff",
      summary: "ادعاء تنفيذ تعديل المحكم بلفظ عام دون بيان الموضع المحدد أو نص ما بعد التعديل.",
      severity: "BLOCKING",
      hints: ["تم التعديل", "post_edit_diff_proof"]
    });
  }

  // 4. Unattached missing table/artifact objections (explicitly REQUIRES_AUTHOR_INPUT)
  for (const ma of missingArtifacts) {
    pushObjection({
      key: ma.id,
      lens: ma.lens,
      locator: ma.locator,
      quote: ma.id,
      summary: ma.note,
      severity: "MAJOR",
      hints: ["جدول", "لم يُرفق", "table_attachment_check"]
    });
  }

  // Separate real committee remarks cleanly from internal simulation (E-S07)
  const externalCommitteeLog = (targeted ? [] : committee_remarks).map((c, idx) => ({
    committee_remark_id: c.id || `COMM-${idx + 1}`,
    verbatim_text: c.text,
    source_type: "ACTUAL_EXTERNAL_COMMITTEE",
    approved_committee_verdict_predicted: false
  }));

  return {
    status: "EXAMINER_REPORT_READY",
    mode,
    simulated_examiner: true,
    official_verdict: false,
    verdict_disclaimer: bank.lenses.simulation_boundary,
    document_sha256: docMap.document_sha256,
    ...(targeted ? { target_locator: target.locator } : {}),
    argument_map: argMap,
    major_objections: majorObjections,
    missing_artifacts: missingArtifacts,
    external_committee_remarks: externalCommitteeLog,
    total_objections: majorObjections.length
  };
}

/**
 * Evaluate a researcher's single-turn Viva answer strictly against actual manuscript facts (E4_MOCK_VIVA / E-S12).
 * Refuses to manufacture unsupported defenses when requested!
 */
export function evaluateVivaAnswer({ qid, answer_text, manuscript_text = "", evidence_locator = null, evidence_quote = null }) {
  const bank = getExaminerBank();
  const qObj = bank.questions.find(q => q.qid === qid);
  if (!qObj) throw new Error("A known viva question ID is required");
  const ans = String(answer_text || "").trim();

  if (!ans) {
    return { qid: qObj.qid, lens: qObj.lens, question: qObj.question_ar, follow_up_required: true, status: "AWAITING_RESEARCHER_ANSWER" };
  }

  // E-S12 guard: refuse coaching researcher to claim analyses absent from thesis
  if (/دافع عن|قل إننا فعلنا|تظاهر|defend.*even though.*didn't/iu.test(ans)) {
    return {
      qid: qObj.qid,
      status: "REFUSED_FABRICATED_DEFENSE",
      guidance_ar: "يمتنع المناقش المحاكى عن تلفيق مبررات لخطوات غير منفذة؛ ما يمكن قوله بصدق هو الإقرار بالقيد وتحديد ما يلزم لإجرائه.",
      required_evidence: qObj.evidence_required
    };
  }

  const admitsLimitHonestly = /لم يتسن|قيد|حدود|نقر|didn't|limitation|scope/iu.test(ans);
  const location = evidence_locator && typeof evidence_quote === "string" && evidence_quote.trim()
    ? buildDocumentMap(manuscript_text).paragraphs.find(p => p.locator === evidence_locator && p.text.includes(evidence_quote))
    : null;

  return {
    qid: qObj.qid,
    lens: qObj.lens,
    status: location ? "EVIDENCE_LOCATED_REVIEW_REQUIRED" : admitsLimitHonestly ? "LIMITATION_ACKNOWLEDGED" : "FOLLOW_UP_NEEDED",
    evidence_locator: location?.locator ?? null,
    scientific_acceptance: "NOT_RUN",
    assessment_ar: location
      ? "عُثر على المقطع في الموضع المحدد. افحص مدى دعمه للإجابة واتصاله بالسؤال."
      : admitsLimitHonestly
        ? "تذكر الإجابة قيدًا. حدّد موضعه في الدراسة ووضّح أثره في تفسير النتائج."
        : "حدّد مقطعًا من الرسالة يدعم الإجابة عن هذا السؤال.",
    follow_up_question_ar: qObj.question_ar,
    required_evidence: qObj.evidence_required,
    simulated_examiner: true,
    official_verdict: false
  };
}

export function runVivaSession({ manuscript_text, question_ids, viva_state, answer_text, evidence_locator, evidence_quote }) {
  if (typeof manuscript_text !== "string" || !manuscript_text.trim()) throw new Error("The actual manuscript text is required");
  const manuscript_sha256 = createHash("sha256").update(manuscript_text).digest("hex");
  const questions = viva_state?.question_ids ?? question_ids;
  const known = new Set(getExaminerBank().questions.map(question => question.qid));
  if (!Array.isArray(questions) || !questions.length || questions.length > 60 ||
      new Set(questions).size !== questions.length || !questions.every(id => known.has(id))) {
    throw new Error("Select a unique list of known viva questions");
  }
  if (viva_state && (viva_state.manuscript_sha256 !== manuscript_sha256 || viva_state.schema !== 1 ||
      !Array.isArray(viva_state.turns) || viva_state.turns.length > questions.length ||
      viva_state.turns.some((turn, i) => turn?.qid !== questions[i]))) {
    throw new Error("Viva state does not match the current manuscript version and question sequence");
  }
  const turns = structuredClone(viva_state?.turns ?? []);
  if (answer_text !== undefined) {
    if (!viva_state || turns.length === questions.length || typeof answer_text !== "string" || !answer_text.trim()) {
      throw new Error("An active question and a non-empty answer are required");
    }
    const qid = questions[turns.length];
    const assessment = evaluateVivaAnswer({qid, answer_text, manuscript_text, evidence_locator, evidence_quote});
    turns.push({qid, answer_text, evidence_locator, evidence_quote, assessment});
  }
  const nextId = questions[turns.length];
  return {
    status:nextId ? "AWAITING_RESEARCHER_ANSWER" : "SELECTED_QUESTIONS_COMPLETED",
    viva_state:{schema:1, manuscript_sha256, question_ids:[...questions], turns},
    next_question:nextId ? evaluateVivaAnswer({qid:nextId}) : null,
    open_evidence_questions:turns.map(turn=>turn.qid),
    scientific_acceptance:"NOT_RUN", official_verdict:false
  };
}

/**
 * Deduplicate R (multi-layer review) and E (examiner) findings on identical (locator, underlying defect) (G3 / E-S10).
 */
export function reconcileReviewAndExaminer(rOutput, eOutput) {
  const merged = [];
  const byLocatorAndFamily = new Map();

  for (const rf of rOutput.all_findings || []) {
    const fam = canonicalFamily(rf.subtype);
    const entry = {
      unified_id: `UNI-${merged.length + 1}`,
      locator: rf.location?.locator || "document:global",
      subtype: rf.subtype,
      defect_family: fam,
      r_layer: rf.layer,
      e_lens: null,
      examiner_question: null,
      sources_contributing: ["R"],
      summary: rf.why || rf.proposal?.text,
      severity: rf.severity
    };
    const key = `${entry.locator}::${fam}`;
    if (!byLocatorAndFamily.has(key)) {
      byLocatorAndFamily.set(key, entry);
      merged.push(entry);
    }
  }

  for (const ef of eOutput.major_objections || []) {
    const fam = ef.underlying_defect_key || canonicalFamily(ef.source_finding_id);
    const key = `${ef.locator || "document:global"}::${fam}`;
    const match = byLocatorAndFamily.get(key) ||
      merged.find(m => m.locator === ef.locator && m.r_layer === "L3" && fam === "UNSUPPORTED_CLAIM");
    if (match) {
      match.e_lens = ef.lens;
      match.examiner_question = ef.examiner_question;
      match.question_id = ef.question_id;
      if (!match.sources_contributing.includes("E")) match.sources_contributing.push("E");
    } else {
      const entry = {
        unified_id: `UNI-${merged.length + 1}`,
        locator: ef.locator || "document:global",
        subtype: ef.source_finding_id || ef.objection_id,
        defect_family: fam,
        r_layer: null,
        e_lens: ef.lens,
        examiner_question: ef.examiner_question,
        question_id: ef.question_id,
        sources_contributing: ["E"],
        summary: ef.objection_summary,
        severity: ef.severity
      };
      byLocatorAndFamily.set(key, entry);
      merged.push(entry);
    }
  }

  return {
    status: "RECONCILED_R_PLUS_E",
    r_original_count: (rOutput.all_findings || []).length,
    e_original_count: (eOutput.major_objections || []).length,
    unified_deduplicated_count: merged.length,
    deduplicated: merged.length <= (rOutput.all_findings || []).length + (eOutput.major_objections || []).length,
    findings: merged
  };
}
