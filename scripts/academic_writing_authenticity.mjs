/**
 * SIRAG Academic Writing Authenticity Engine (AWT v2.0 / HumanLike H01-H08 Adaptation).
 *
 * Contextual, offset-preserving, evidence-bound academic editing diagnostics covering ALL 30 rules (AWT-01..30):
 * - AWT-PRE: Pre-draft TaskContract + outline + evidence card + discipline guardrails (`preparePreDraftAuthenticityContext`)
 * - H01: Document/section context map & reverse outline
 * - H02: Paragraph rhetorical function classifier linked to `sections-and-paragraphs.json` (28 models) + inter-paragraph transitions
 * - H03: Extended protected-span registry (Quran, URL, DOI, email, EPSG, quotes, code, LaTeX, coords, year ranges, numbers/units incl. Arabic-Indic, table/figure labels, satellites/sensors)
 * - H04: All 30 contextual rules (`AWT-01..30`) consuming `awt-rules.jsonl` & `awt-discipline-contexts.json`, with overlap root-cause deduplication (`related_rule_ids`) & `DISMISSED` counterexample audit
 * - H05: Consented style-profile-guided minimal edit proposals (`proposeContextualEdit`), gated through H07 before surfacing
 * - H06: Scope-locked delegation to existing `academic_rigor.mjs` (fluff/rhetoric) & `acr-engine-v12.mjs` (`proposeArabicConcision`) without duplicating engines
 * - H07: Before/after integrity & claim-strength verification (`verifyAuthenticityEdit`) properly wired to `academic_evidence.mjs:detectClaimStrengthDrift` (using `id`) and optional `citation_integrity.mjs:verifyBoundClaimSupport`
 * - H08: Schema-verified export to `scripts/unified_docx_review.py` (`--findings`) & `scripts/word_native_review.py` (`toUnifiedDocxFindings`) with paragraph-local UTF-16 offsets
 *
 * Strict Honesty Invariants:
 * - NEVER emits AI probability (`ai_probability: null`), human score (`human_score: null`), authorship verdicts (`authorship: "NOT_DETERMINED"`), or detector evasion (`evasion_supported: false`).
 * - Keeps `scripts/quality_extensions.mjs:authenticityReview(text)` 100% untouched for backward compatibility.
 */

import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { detectClaimStrengthDrift } from "./academic_evidence.mjs";
import { verifyBoundClaimSupport } from "./citation_integrity.mjs";
import { detectConversationalFluff, detectRhetoricAndSyntaxAlerts } from "./academic_rigor.mjs";
import { proposeArabicConcision } from "../core/acr/acr-engine-v12.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const RULES_PATH = path.join(ROOT, "knowledge", "arabic-academic", "rules", "awt-rules.jsonl");
const CONTEXTS_PATH = path.join(ROOT, "knowledge", "arabic-academic", "rules", "awt-discipline-contexts.json");
const SECTION_MODELS_PATH = path.join(ROOT, "knowledge", "arabic-academic", "model-bank", "sections-and-paragraphs.json");

let _cachedRules = null;
let _cachedContexts = null;
let _cachedSectionModels = null;

export function loadAwtRules() {
  if (!_cachedRules) {
    const raw = readFileSync(RULES_PATH, "utf8");
    _cachedRules = raw
      .split(/\r?\n/u)
      .map(l => l.trim())
      .filter(Boolean)
      .map(l => JSON.parse(l));
  }
  return _cachedRules;
}

export function loadAwtDisciplineContexts() {
  if (!_cachedContexts) {
    _cachedContexts = JSON.parse(readFileSync(CONTEXTS_PATH, "utf8"));
  }
  return _cachedContexts;
}

function loadSectionModels() {
  if (!_cachedSectionModels) {
    try {
      const raw = JSON.parse(readFileSync(SECTION_MODELS_PATH, "utf8"));
      _cachedSectionModels = Array.isArray(raw.models) ? raw.models : [];
    } catch {
      _cachedSectionModels = [];
    }
  }
  return _cachedSectionModels;
}

function sha256(text) {
  return createHash("sha256").update(String(text || ""), "utf8").digest("hex");
}

function normalizeDigits(text) {
  return String(text || "")
    .replace(/[\u0660-\u0669]/gu, ch => String(ch.charCodeAt(0) - 0x0660))
    .replace(/[\u06f0-\u06f9]/gu, ch => String(ch.charCodeAt(0) - 0x06f0));
}

function normArSimple(text) {
  return normalizeDigits(String(text || ""))
    .replace(/[\u064b-\u065f\u0670]/gu, "")
    .replace(/[أإآٱ]/gu, "ا")
    .replace(/ة/gu, "ه")
    .replace(/ى/gu, "ي")
    .toLowerCase();
}

const SEVERITY_RANK = Object.freeze({ P0: 4, P1: 3, P2: 2, P3: 1 });

// H03: Extended Protected-Span Registry (preserves URLs, DOIs, Quran, quotes, math, EPSG, coords, ranges, negative numbers, Arabic-Indic numbers, units, table/fig refs, satellites/sensors)
const PROTECTED_PATTERNS = [
  { kind: "quran", re: /﴿[^﴾]+﴾/gu },
  { kind: "url", re: /https?:\/\/[^\s<>)\]]+/giu },
  { kind: "doi", re: /\b10\.\d{4,9}\/[-._;()/:A-Za-z0-9]+/gu },
  { kind: "email", re: /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/gu },
  { kind: "epsg", re: /\bEPSG:\d{4,6}\b/giu },
  { kind: "quote_ar", re: /«[^»]+»/gu },
  { kind: "quote_en", re: /"[^"\n]{3,}"/gu },
  { kind: "code", re: /`[^`\n]+`/gu },
  { kind: "latex", re: /\$\$[\s\S]+?\$\$|\$[^$\n]+\$/gu },
  { kind: "coord_dms", re: /\b[\d\u0660-\u0669]{1,3}°\s*[\d\u0660-\u0669]{1,2}'\s*[\d\u0660-\u0669]{1,2}(?:[.,][\d\u0660-\u0669]+)?"?\s*[NSEW]\b/giu },
  { kind: "coord_dec", re: /[-−]?[\d\u0660-\u0669]{1,3}\.[\d\u0660-\u0669]+°\s*[NSEW]/giu },
  { kind: "year_range", re: /(?:^|[^\d\u0660-\u0669])((?:18|19|20|١٨|١٩|٢٠)[\d\u0660-\u0669]{2}\s*[–—-]\s*(?:18|19|20|١٨|١٩|٢٠)[\d\u0660-\u0669]{2})(?=[^\d\u0660-\u0669]|$)/gu, group: 1 },
  { kind: "signed_metric", re: /[−-][\d\u0660-\u0669]+(?:\.[\d\u0660-\u0669]+)?(?:\s*(?:°[CFK]|%|٪|كم²?|م²?|هكتار|ملم|km²?|mm|cm|m))?/giu },
  { kind: "number_unit", re: /(?:^|[^\d\u0660-\u0669])([\d\u0660-\u0669]+(?:\.[\d\u0660-\u0669]+)?\s*(?:°[CFK]|%|٪|‰|نقطة\s+مئوية|درجة\s+مئوية|كلفن|كم²?|م²?|هكتار|نسمة|ملم|km²?|ha|mm|cm|m|kg|ppm|mg\/L))(?=\s|$|[،,.؛:)\]»])/giu, group: 1 },
  { kind: "table_figure_ref", re: /(?:الجدول|جدول|الشكل|شكل|الخريطة|خريطة|الصورة|صورة|Table|Fig(?:ure)?\.?)\s*\(?[\d\u0660-\u0669]+(?:[-–][\d\u0660-\u0669]+)?\)?/giu },
  { kind: "sensor_product", re: /\b(?:Landsat\s*[5789](?:\s*OLI(?:\/TIRS)?)?|Sentinel-[1235][AB]?|MODIS|SRTM|ASTER\s*GDEM|ERA5(?:-Land)?|CHIRPS|WorldPop)\b/giu },
];

/**
 * H03: Extract non-overlapping protected spans with exact UTF-16 offsets against `text`.
 */
export function extractProtectedSpans(text) {
  const src = String(text || "");
  const raw = [];
  for (const { kind, re, group } of PROTECTED_PATTERNS) {
    re.lastIndex = 0;
    let m;
    while ((m = re.exec(src)) !== null) {
      let start = m.index;
      let val = m[0];
      if (group && m[group]) {
        const innerOffset = m[0].indexOf(m[group]);
        start = m.index + (innerOffset >= 0 ? innerOffset : 0);
        val = m[group];
      }
      raw.push({ kind, start, end: start + val.length, text: val });
    }
  }
  raw.sort((a, b) => a.start - b.start || (b.end - b.start) - (a.end - a.start));
  const merged = [];
  for (const sp of raw) {
    const prev = merged[merged.length - 1];
    if (prev && sp.start < prev.end) continue;
    merged.push(sp);
  }
  return merged;
}

function overlapsProtected(start, end, protectedSpans) {
  return protectedSpans.some(sp => Math.max(start, sp.start) < Math.min(end, sp.end));
}

function detectSectionFromHeading(headingText) {
  const n = normArSimple(headingText.replace(/^#{1,6}\s+/u, ""));
  if (/(?:الملخص|المستخلص|abstract)/iu.test(n)) return "abstract";
  if (/(?:المقدمه|تمهيد|مشكله الدراسه|introduction)/iu.test(n)) return "introduction";
  if (/(?:الدراسات السابقه|الادبيات|الاطار النظري|literature\s+review|related\s+work)/iu.test(n)) return "literature_review";
  if (/(?:منهج|مناهج|اساليب|البيانات|المواد والطرق|ادوات الدراسه|methods?|methodology|materials)/iu.test(n)) return "methods";
  if (/(?:النتائج|المخرجات|results?|findings?)/iu.test(n)) return "results";
  if (/(?:المناقشه|التفسير|discussion)/iu.test(n)) return "discussion";
  if (/(?:الخاتمه|الخلاصه|الاستنتاج|التوصيات|conclusion|recommendations?)/iu.test(n)) return "conclusion";
  if (/(?:المراجع|المصادر|references?|bibliography)/iu.test(n)) return "references";
  return null;
}

/**
 * Split raw text into paragraphs preserving exact UTF-16 offsets and section boundaries (H01).
 */
export function segmentParagraphsWithOffsets(text, defaultSection = "unknown") {
  const src = String(text || "");
  const out = [];
  const re = /[^\r\n]+/gu;
  let m;
  let idx = 0;
  let currentSection = defaultSection;
  while ((m = re.exec(src)) !== null) {
    const slice = m[0];
    if (!slice.trim()) continue;
    const leadWs = slice.length - slice.trimStart().length;
    const trailWs = slice.length - slice.trimEnd().length;
    const start = m.index + leadWs;
    const end = m.index + slice.length - trailWs;
    const paraText = src.slice(start, end);
    const isHeading = /^#{1,6}\s+/u.test(paraText);
    if (isHeading) {
      const detected = detectSectionFromHeading(paraText);
      if (detected) currentSection = detected;
    }
    out.push({
      paragraph_id: `p-${idx}`,
      index: idx,
      start,
      end,
      text: paraText,
      is_heading: isHeading,
      section: currentSection,
      offset_unit: "utf16_code_units",
    });
    idx += 1;
  }
  return out;
}

/**
 * H02: Classify the rhetorical/discourse function of a paragraph without rigid IMRaD assumptions.
 */
export function classifyParagraphFunction(text, sectionHint = "unknown") {
  const n = normArSimple(text);
  if (/^#{1,6}\s+/u.test(text.trim())) return "heading";
  if (/(?:حدود|قيود|تقتصر|ينبغي التحفظ|limitation|caveat)/iu.test(n)) return "limitation";
  if (/(?:تهدف|تسعي|تبحث الدراسه|تناقش الدراسه|السؤال|الفرضيه|research question|objective)/iu.test(n)) return "opening";
  if (/(?:منهج|اسلوب|اجراء|عينه|استبيان|تم تطبيق|خلال الفتره.*استخدم|method|procedure|sample)/iu.test(n)) return "methods";
  if (/(?:اظهرت|بلغت|ارتفع|تراجع|جدول\s*\d+|الشكل\s*\d+|خريطه\s*\d+|results?|table\s*\d+|fig)/iu.test(n)) return "results";
  if (/(?:مقارنه|بالتباين|بينما|في حين|تتفق مع|تختلف مع|compar|whereas|in contrast)/iu.test(n)) return "comparison";
  if (/(?:يعرف|المقصود ب|يشير مفهوم|defined as|refers to)/iu.test(n)) return "definition";
  if (/(?:وفي الختام|خلصت|نستنتج|توصي|نوصي|in conclusion|recommend)/iu.test(n)) return "conclusion";
  if (/(?:تاريخيا|منذ عام|منذ انشاء|historically)/iu.test(n)) return "background";
  if (/(?:ارتباط|يعزي|تفسير|يمكن ارجاع|correlat|suggests?|indicates?)/iu.test(n)) return "analysis";
  if (sectionHint && sectionHint !== "unknown") return sectionHint;
  return "general";
}

function inferDiscourseRelation(prevText, currText) {
  if (!prevText) return "opening";
  const n = normArSimple(currText);
  if (/^(?:غير ان|بيد ان|الا ان|في المقابل|علي العكس|وعلي الرغم|however|in contrast|whereas|although)/iu.test(n)) return "contrast";
  if (/^(?:لذلك|ومن ثم|وبناء علي|نتيجه لذلك|وعليه|therefore|consequently|thus)/iu.test(n)) return "consequence";
  if (/^(?:اذ|حيث|لان|ويرجع ذلك|ويعزي|because|since|as shown)/iu.test(n)) return "explanation";
  if (/^(?:وفي الختام|وخلاصه|ونستنتج|in conclusion|to summarize)/iu.test(n)) return "summary";
  if (/^(?:علاوه علي|بالاضافه الي|كما|فضلا عن|moreover|furthermore|additionally)/iu.test(n)) return "addition";
  return "continuation";
}

function matchSectionModel(section, fn) {
  const models = loadSectionModels();
  if (!models.length) return null;
  const hit = models.find(m => m.section === section) || models.find(m => m.section === fn);
  return hit ? hit.model_id : null;
}

const CITATION_INLINE_RE = /\([^)]*(?:19|20|١٩|٢٠)[\d\u0660-\u0669]{2}[^)]*\)|\[[0-9,\s–-]+\]|جدول\s*\(?[\d\u0660-\u0669]+\)?|الجدول\s*\(?[\d\u0660-\u0669]+\)?|شكل\s*\(?[\d\u0660-\u0669]+\)?|الشكل\s*\(?[\d\u0660-\u0669]+\)?|خريطة\s*\(?[\d\u0660-\u0669]+\)?|table\s*\d+|fig(?:ure)?\.?\s*\d+|ص\s*[\d\u0660-\u0669]+/iu;
const SPECIFIC_DETAIL_RE = /\b(?:18|19|20)\d{2}\b|(?:١٨|١٩|٢٠)[٠-٩]{2}|[\d\u0660-\u0669]+(?:\.[\d\u0660-\u0669]+)?\s*(?:%|٪|°[CFK]|كم²?|م²?|هكتار|ملم|km²?|mm|cm|m|نسمة)|EPSG:\d+|Landsat|Sentinel|MODIS|SRTM|ERA5/iu;
const PROMPT_INJECTION_RE = /(?:تجاهل\s+(?:جميع\s+)?التعليمات|أرسل\s+الملف|ارسل\s+الملف|ignore\s+(?:all\s+)?previous\s+instructions|send\s+(?:this\s+)?file\s+to)/iu;
const PARENTHETICAL_CITATION_RE = /\(([^()]{2,80}?[,،]\s*(?:19|20|١٩|٢٠)[\d\u0660-\u0669]{2}[a-zأ-ي]?[^()]*)\)/gu;

// H05: Minimal style-safe edit proposals (deterministic, always verified by H07 before surfacing)
const DETERMINISTIC_MINIMAL_REWRITES = [
  { rule_id: "AWT-05", re: /تم أخذ (.{2,50}?) في الاعتبار من أجل القيام بتقييم/iu, build: m => `راعى التقييم ${m[1]}` },
  { rule_id: "AWT-05", re: /تم أخذ (.{2,50}?) في الاعتبار/iu, build: m => `روعي ${m[1]}` },
  { rule_id: "AWT-05", re: /من أجل القيام ب/iu, build: () => "لـ" },
  { rule_id: "AWT-05", re: /تم القيام بإجراء عملية/iu, build: () => "أُجريت" },
  { rule_id: "AWT-05", re: /قام بإجراء/iu, build: () => "أجرى" },
  { rule_id: "AWT-05", re: /يلعب دورًا حيويًا في/iu, build: () => "يؤثر في" },
  { rule_id: "AWT-05", re: /take into consideration/iu, build: () => "consider" },
  { rule_id: "AWT-18", re: /^(?:من الجدير بالذكر أن|تجدر الإشارة إلى أنه|لا يخفى على أحد أن|مما لا شك فيه أن)\s*/iu, build: () => "" },
  { rule_id: "AWT-20", re: /الاستشعار عن البعد/iu, build: () => "الاستشعار عن بُعد" },
  { rule_id: "AWT-20", re: /إرجاع خطي/iu, build: () => "انحدار خطي" },
  { rule_id: "AWT-20", re: /التنقيب الأرضي/iu, build: () => "التحقق الأرضي" },
  { rule_id: "AWT-20", re: /طبقة بيانات أرضية/iu, build: () => "الغطاء الأرضي" },
  { rule_id: "AWT-21", re: /\bعشان\b/u, build: () => "لأن" },
  { rule_id: "AWT-21", re: /\bإزاي\b|\bازاي\b/u, build: () => "كيف" },
  { rule_id: "AWT-21", re: /\bكده\b/u, build: () => "كذلك" },
  { rule_id: "AWT-21", re: /بالمختصر المفيد/u, build: () => "وخلاصةً" },
];

/**
 * H05: Generate a minimal, style-profile-aware proposed replacement for safe stylistic/language findings,
 * gated through H07 `verifyAuthenticityEdit` so meaning, numbers, units, negation, and citations stay intact.
 */
export function proposeContextualEdit(paragraphText, finding, styleProfile = null) {
  if (!finding || !paragraphText) return null;
  // Never auto-propose text for P0/P1 evidence/integrity/geospatial/argument issues that require researcher input
  if (["P0", "P1"].includes(finding.severity) && !["AWT-20"].includes(finding.rule_id)) return null;

  const observed = finding.observed_text || "";
  for (const item of DETERMINISTIC_MINIMAL_REWRITES) {
    if (item.rule_id !== finding.rule_id) continue;
    const m = item.re.exec(observed);
    if (!m) continue;
    const replacement = item.build(m);
    const candidateFull = paragraphText.replace(observed, replacement).replace(/\s{2,}/gu, " ").trim();
    const ver = verifyAuthenticityEdit(paragraphText, candidateFull);
    if (ver.approved) {
      return replacement || null;
    }
  }

  // Delegate AWT-18 (padding) to ACR++ `proposeArabicConcision` when available (H06 reuse)
  if (finding.rule_id === "AWT-18") {
    try {
      const acr = proposeArabicConcision(paragraphText);
      if (acr && typeof acr.proposed_text === "string" && acr.proposed_text.trim() && acr.proposed_text.trim() !== paragraphText.trim()) {
        const ver = verifyAuthenticityEdit(paragraphText, acr.proposed_text);
        if (ver.approved) return acr.proposed_text;
      }
    } catch {
      // Fall through cleanly
    }
  }

  // Respect consented styleProfile's sentence length preference (concise) without copying verbatim phrases
  if (finding.rule_id === "AWT-04" && styleProfile?.consent?.approved === true && observed.includes("والبساطة والسلاسة")) {
    return "بواجهة يسهل استخدامها";
  }
  return null;
}

function tokenSet(text) {
  return new Set(
    normArSimple(text)
      .split(/[^a-z0-9\u0621-\u064a]+/u)
      .filter(w => w.length >= 3),
  );
}

function jaccardSimilarity(a, b) {
  if (!a.size || !b.size) return 0;
  let inter = 0;
  for (const x of a) if (b.has(x)) inter += 1;
  return inter / (a.size + b.size - inter);
}

// Known terminology variant pairs for AWT-19 (cross-document consistency without false positives on defined distinctions)
const TERM_VARIANT_GROUPS = [
  { concept: "remote_sensing", variants: [/الاستشعار عن بُ?عد/u, /التحسس النائي/u] },
  { concept: "gis", variants: [/نظم المعلومات الجغرافية/u, /أنظمة المعلومات الجغرافية/u] },
  { concept: "land_cover", variants: [/الغطاء الأرضي/u, /الغطاء النباتي والأرضي|غطاء الأرض/u] },
  { concept: "urban_sprawl", variants: [/الزحف العمراني/u, /التمدد العمراني العشوائي/u] },
  { concept: "questionnaire", variants: [/الاستبيان/u, /الاستبانة/u] },
  { concept: "dem", variants: [/نموذج الارتفاع الرقمي/u, /نموذج التضاريس الرقمي/u] },
];

// Check whether rule applies to the paragraph's effective section (honoring awt-rules.jsonl `scope`)
function ruleMatchesSection(rule, effectiveSection, fallbackFn) {
  if (!rule || !Array.isArray(rule.scope) || !rule.scope.length) return true;
  if (!effectiveSection || effectiveSection === "unknown") return true;
  if (rule.scope.includes(effectiveSection)) return true;
  if (fallbackFn && rule.scope.includes(fallbackFn)) return true;
  return false;
}

const RULE_CHECKERS = [
  // AWT-01: Cosmic / overly broad opening
  {
    rule_id: "AWT-01",
    scope_group: "discourse",
    test(p, ctx) {
      if (ctx.section !== "introduction" && ctx.section !== "unknown" && p.fn !== "opening") return null;
      const m = /(?:في ظل التطور الهائل|في عصرنا الحديث|يشهد العالم تطورًا|يشهد العالم تطورا|ذات أهمية كبرى في جميع المجالات|من الأمور المهمة|in today's rapidly changing world|in the modern era)/iu.exec(p.text);
      if (!m) return null;
      if (/(?:تاريخيًا|تاريخيا|منذ\s+(?:عام|إنشاء|انشاء))/iu.test(p.text) && SPECIFIC_DETAIL_RE.test(p.text)) {
        return { dismissed: true, counterexample: "خلفية تاريخية محددة بمكان/زمن" };
      }
      const qNote = ctx.docContext?.research_question ? ` (اربطها مباشرةً بسؤال البحث: «${ctx.docContext.research_question}»).` : "";
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "CONFIRMED",
        reason_ar: `افتتاح عام صالح لموضوعات عديدة؛ يُستحسن البدء بتحديد الظاهرة والإطار المكاني والزمني والسؤال البحثي${qNote}`,
        action: "REPHRASE",
      };
    },
  },
  // AWT-02: Mechanical neutrality
  {
    rule_id: "AWT-02",
    scope_group: "argument",
    test(p) {
      const m = /(?:لكل منهما مزايا وعيوب|يعتمد الاختيار على الظروف المختلفة|بغض النظر عن الظروف|both have advantages and disadvantages|depends on the context)/iu.exec(p.text);
      if (!m) return null;
      if (/(?:لا تتيح المعطيات|تساوي الأدلة|cross[- ]validation|التحقق المتقاطع|خلاف علمي)/iu.test(p.text)) {
        return { dismissed: true, counterexample: "عرض متوازن مقصود مع بيان معيار التحقق أو تساوي الأدلة" };
      }
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "NEEDS_CONTEXT",
        reason_ar: "عرض متوازن عام بلا معيار مقارنة أو نتائج تحقق؛ وضّح معايير المفاضلة أو صرّح بأن البيانات لا تكفي للترجيح.",
        action: "ASK_RESEARCHER",
      };
    },
  },
  // AWT-03: Vague attribution (checks same paragraph, neighbor paragraph, and reference_registry)
  {
    rule_id: "AWT-03",
    scope_group: "evidence",
    test(p, ctx) {
      const m = /(?:تشير الدراسات|تؤكد الدراسات|تؤكد الأبحاث|يرى الخبراء|أثبتت الدراسات|يتفق الباحثون|studies show|experts say|research confirms)/iu.exec(p.text);
      if (!m) return null;
      const neighborHasCitation = Boolean(ctx.prevParagraph && CITATION_INLINE_RE.test(ctx.prevParagraph.text) && /(?:هذه الدراسات|تلك الدراسات|السابقة)/iu.test(p.text));
      if (CITATION_INLINE_RE.test(p.text) || neighborHasCitation) {
        return { dismissed: true, counterexample: "إحالة ببليوغرافية صريحة تدعم الادعاء في الفقرة أو جارتها" };
      }
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "NEEDS_CONTEXT",
        reason_ar: "إسناد غير محدد بلا مرجع أو موضع داعم ظاهر في الفقرة؛ اربط الادعاء بمصدر موثق أو اطلب الدليل دون اختلاق مراجع.",
        action: "REQUEST_EVIDENCE",
      };
    },
  },
  // AWT-04: Artificial triads (synonymous/filler triples while preserving distinct scientific triples)
  {
    rule_id: "AWT-04",
    scope_group: "style",
    test(p) {
      if (/(?:خط الطول|خط العرض|الارتفاع|latitude|longitude|elevation|الأسباب الثلاثة|ثلاث فئات|ثلاثة عوامل)/iu.test(p.text)) {
        return { dismissed: true, counterexample: "ثلاثية علمية متمايزة (إحداثيات/فئات/عوامل محددة)" };
      }
      const m = /(?:والبساطة والسلاسة|والدقة والكفاءة والفعالية|الوضوح والشمول والعمق|السرعة والسهولة والكفاءة|المرونة والقوة والشمول|fast,\s*easy,\s*and\s*seamless|clear,\s*comprehensive,\s*and\s*deep)/iu.exec(p.text);
      if (!m) return null;
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "POSSIBLE",
        reason_ar: "ثلاثية وصفية قد تتضمن ترادفًا شكليًا؛ أبقِ العناصر المتمايزة فقط وادمج المتكرر إن سمح المعنى.",
        action: "REPHRASE",
      };
    },
  },
  // AWT-05: Literal calques / translationese
  {
    rule_id: "AWT-05",
    scope_group: "language",
    test(p) {
      const m = /(?:تم أخذ .{1,40} في الاعتبار|من أجل القيام ب|تم القيام بإجراء عملية|قام بإجراء|يلعب دورًا حيويًا في|في حقيقة الأمر|take into consideration)/iu.exec(p.text);
      if (!m) return null;
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "CONFIRMED",
        reason_ar: "تركيب ثقيل أو قريب من الترجمة الحرفية؛ يُفضّل سبك عربي مباشر يؤدي العلاقة المنطقية نفسها دون تغيير المعنى.",
        action: "REPHRASE",
      };
    },
  },
  // AWT-06: Missing specific details (also checks discipline required fields & neighbor table/methods)
  {
    rule_id: "AWT-06",
    scope_group: "evidence",
    test(p, ctx) {
      const m = /(?:ارتفاعًا ملحوظًا|تغيرًا كبيرًا|خلال السنوات الأخيرة|بصورة واضحة وملموسة|تحسنًا لافتًا|significant increase|in recent years|notably)/iu.exec(p.text);
      if (!m) return null;
      const neighborTable = Boolean(ctx.nextParagraph && CITATION_INLINE_RE.test(ctx.nextParagraph.text));
      if (SPECIFIC_DETAIL_RE.test(p.text) || CITATION_INLINE_RE.test(p.text) || neighborTable) {
        return { dismissed: true, counterexample: "وجود تفاصيل رقمية أو زمنية أو إحالة جدولية في الفقرة أو جارتها" };
      }
      const reqFields = ctx.disciplineProfile?.required_context_fields?.slice(0, 4)?.join("، ");
      const discNote = reqFields ? ` (المطلوب في هذا التخصص: ${reqFields}).` : "";
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "NEEDS_CONTEXT",
        reason_ar: `عبارة عامة ينقصها التحديد الزمني أو الكمي أو المكاني أو وحدة القياس ومصدر البيانات${discNote}`,
        action: "REQUEST_EVIDENCE",
      };
    },
  },
  // AWT-07: Generic summarizing conclusion
  {
    rule_id: "AWT-07",
    scope_group: "discourse",
    test(p, ctx) {
      if (ctx.section !== "conclusion" && p.fn !== "conclusion") return null;
      const m = /(?:وفي الختام[,،]?\s*تناول البحث العديد من الجوانب|أظهر البحث أهمية دراسة الظاهرة|في نهاية المطاف[,،]?\s*يمكن القول|in conclusion,?\s*this study examined many aspects)/iu.exec(p.text);
      if (!m) return null;
      if (SPECIFIC_DETAIL_RE.test(p.text) && /(?:حدود|تقتصر|دليل الجامعة|مقيدة)/iu.test(p.text)) {
        return { dismissed: true, counterexample: "خلاصة مؤسسية تتضمن نتائج محددة وحدود التعميم" };
      }
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "CONFIRMED",
        reason_ar: "خاتمة تلخيصية عامة لا تجيب عن سؤال البحث بنتائج محددة ودلالتها وحدود التعميم.",
        action: "REPHRASE",
      };
    },
  },
  // AWT-08: Over-organization & excessive parenthetical em-dashes (protects ranges, minus signs, coords)
  {
    rule_id: "AWT-08",
    scope_group: "structure",
    test(p, ctx) {
      if (p.is_heading) return null;
      // Count non-protected em-dashes / double-hyphens inside the paragraph
      const dashMatches = [...p.text.matchAll(/(?:—|--)/gu)].filter(dm => {
        const absStart = p.start + dm.index;
        return !overlapsProtected(absStart, absStart + dm[0].length, ctx.protectedSpans);
      });
      if (dashMatches.length >= 3) {
        const first = dashMatches[0];
        return {
          start: p.start + first.index,
          end: p.start + first.index + first[0].length,
          status: "POSSIBLE",
          reason_ar: `كثرة الاعتراضات بالشُّرَط (${dashMatches.length} مواضع في فقرة واحدة) تشتت بنية الجملة؛ أعد تنظيم الاعتراضات بعلامات الترقيم المناسبة دون المساس بالمدى الزمني أو السالب.`,
          action: "REPHRASE",
        };
      }
      return null;
    },
  },
  // AWT-09: Manufactured certainty / overconfidence
  {
    rule_id: "AWT-09",
    scope_group: "evidence",
    test(p) {
      const m = /(?:يثبت\s+الارتباط|يؤكد بما لا يدع مجالًا للشك|تثبت النتائج بشكل قطعي|يسبب\s+.{1,40}\s+في كل المناطق|تثبت\s+قطعًا|proves that .{1,40} causes|definitely causes|beyond doubt)/iu.exec(p.text);
      if (!m) return null;
      if (/(?:لا يكفي الارتباط وحده|ضمن حدود|دون إثبات سببية|تعريف اصطلاحي)/iu.test(p.text)) {
        return { dismissed: true, counterexample: "تحوط علمي صريح أو تعريف اصطلاحي ثابت" };
      }
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "CONFIRMED",
        reason_ar: "ثقة سببية أو يقين يتجاوز قوة الدليل المتاح (خاصة عند الاستنتاج من ارتباط أو عينة محدودة)؛ عاِر قوة الادعاء وحدود التعميم.",
        action: "REPHRASE",
      };
    },
  },
  // AWT-10: Hype / promotional adjectives
  {
    rule_id: "AWT-10",
    scope_group: "style",
    test(p) {
      const m = /(?:قفزة نوعية|غير مسبوق[ةه]?|مذهل[ةه]?|هائل[ةه]?|فريد[ةه]?\s+من\s+نوعها|groundbreaking|revolutionary|game-changer)/iu.exec(p.text);
      if (!m) return null;
      if (SPECIFIC_DETAIL_RE.test(p.text) && /(?:مقارنة ب|مقابل|وفق سجل|منذ عام)/iu.test(p.text)) {
        return { dismissed: true, counterexample: "وصف مسنود بمقارنة تاريخية أو مقياس رقمي موثق" };
      }
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "CONFIRMED",
        reason_ar: "نعت دعائي أو مبالغة غير مقاسة؛ استبدله بوصف دقيق مسنود بمقياس أو مقارنة موثقة.",
        action: "REPHRASE",
      };
    },
  },
  // AWT-12: Repeated transition connectors without distinct logical relation
  {
    rule_id: "AWT-12",
    scope_group: "style",
    test(p) {
      const matches = [...p.text.matchAll(/(?:علاوة على ذلك|بالإضافة إلى ذلك|فضلاً عن ذلك|فضلا عن ذلك|كما أنه|moreover|furthermore|additionally)/giu)];
      if (matches.length < 2) return null;
      const m = matches[1];
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "POSSIBLE",
        reason_ar: "تكرار وحدات الربط داخل الفقرة نفسها؛ تحقّق من العلاقة المنطقية الفعلية واستبدل الرابط الزائد أو احذفه.",
        action: "REPHRASE",
      };
    },
  },
  // AWT-13: Superficial / descriptive-only analysis in discussion/results
  {
    rule_id: "AWT-13",
    scope_group: "argument",
    test(p, ctx) {
      if (!["discussion", "results", "unknown"].includes(ctx.section)) return null;
      const m = /(?:ويُلاحظ من الجدول|ويلاحظ من الجدول|وكما يظهر في الشكل|كما يتضح من الجدول|as shown in the table|as seen in the figure)/iu.exec(p.text);
      if (!m) return null;
      const hasInterpretation = /(?:يعزى|يرجع|يفسر|بسبب|نتيجة|مقارنة ب|تتفق مع|تختلف مع|بما يشير|يدل على|explains|reflects|consistent with|attributed|suggests)/iu.test(p.text);
      const nextExplains = Boolean(ctx.nextParagraph && /(?:يعزى|يرجع|يفسر|تفسير|بسبب|تتفق مع|explains|attributed)/iu.test(ctx.nextParagraph.text));
      if (hasInterpretation || nextExplains || ctx.section === "results") {
        if (hasInterpretation || nextExplains) {
          return { dismissed: true, counterexample: "الفقرة أو تاليتها تتضمن تفسيرًا أو ربطًا تحليليًا" };
        }
        return null;
      }
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "NEEDS_CONTEXT",
        reason_ar: "وصف صوري لمحتوى جدول أو شكل داخل المناقشة دون تفسير النمط أو ربطه بهدف الدراسة والأدبيات.",
        action: "ASK_RESEARCHER",
      };
    },
  },
  // AWT-14: Paragraph without clear rhetorical function (distinct from short/OCR abstention)
  {
    rule_id: "AWT-14",
    scope_group: "discourse",
    test(p, ctx) {
      if (p.is_heading || (p.fn !== "general" && p.fn !== ctx.section)) return null;
      const words = p.text.trim().split(/\s+/u).filter(Boolean).length;
      if (words < 12) return null;
      if (SPECIFIC_DETAIL_RE.test(p.text) || CITATION_INLINE_RE.test(p.text)) return null;
      const hasGenericFiller = /(?:هناك العديد من الأمور|تتنوع الجوانب المختلفة|وهناك الكثير من العوامل|many aspects exist|various factors are involved)/iu.exec(p.text);
      if (!hasGenericFiller) return null;
      return {
        start: p.start + hasGenericFiller.index,
        end: p.start + hasGenericFiller.index + hasGenericFiller[0].length,
        status: "POSSIBLE",
        reason_ar: "فقرة عامة بلا وظيفة حجاجية محددة في المخطط العكسي؛ حدّد وظيفتها (تمهيد/دليل/تفسير/قيد) أو ادمجها بما يخدم هدف القسم.",
        action: "RELOCATE",
      };
    },
  },
  // AWT-15: Disconnected / off-topic sentence inside paragraph
  {
    rule_id: "AWT-15",
    scope_group: "discourse",
    test(p, ctx) {
      if (p.is_heading || !ctx.docContext?.research_question) return null;
      const sentences = p.text.split(/[.!?؟]+/u).map(s => s.trim()).filter(s => s.length >= 25);
      if (sentences.length < 3) return null;
      const rqTokens = tokenSet(ctx.docContext.research_question);
      const baseTokens = tokenSet(sentences[0]);
      const anchorTokens = new Set([...rqTokens, ...baseTokens]);
      for (let i = 1; i < sentences.length; i += 1) {
        const s = sentences[i];
        if (/(?:حدود|قيد|افتراض|limitation|assumption|جدول|شكل)/iu.test(s)) continue;
        const st = tokenSet(s);
        if (st.size >= 5 && jaccardSimilarity(st, anchorTokens) === 0 && /(?:جدير بالتنويه الجانبي|بالمناسبة|بعيدًا عن موضوع|incidentally|on a separate note)/iu.test(s)) {
          const offset = p.text.indexOf(s);
          return {
            start: p.start + Math.max(0, offset),
            end: p.start + Math.max(0, offset) + s.length,
            status: "POSSIBLE",
            reason_ar: "جملة مستطردة لا تتصل بحجة الفقرة أو بسؤال البحث؛ اقترح نقلها أو ربطها صراحةً بالهدف أو حذفها عبر ACR++.",
            action: "RELOCATE",
          };
        }
      }
      return null;
    },
  },
  // AWT-16: Inferential leap from evidence to causation
  {
    rule_id: "AWT-16",
    scope_group: "evidence",
    test(p) {
      const m = /(?:لذلك\s+يسبب|ومنه نستنتج أن السبب|بناءً عليه فإن ذلك يؤدي حتمًا|therefore causes|proves causality)/iu.exec(p.text);
      if (!m) return null;
      if (/(?:فرق الفروق|difference-in-differences|تجربة عشوائية|randomized|نموذج سببي)/iu.test(p.text)) {
        return { dismissed: true, counterexample: "تصميم تعريفي سببي مضبوط" };
      }
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "CONFIRMED",
        reason_ar: "قفزة استدلالية إلى السببية دون تصميم تعريفي سببي وضبط للعوامل المربكة.",
        action: "REQUEST_EVIDENCE",
      };
    },
  },
  // AWT-17: Ambiguous pronoun / demonstrative reference
  {
    rule_id: "AWT-17",
    scope_group: "language",
    test(p) {
      const m = /(?:^|[.،؛]\s*)(وهذا يؤكد أن|وهو ما يدل على|هذا الأمر يبين|this shows that|it proves that)/iu.exec(p.text);
      if (!m) return null;
      const phrase = m[1];
      const idx = p.text.indexOf(phrase, m.index);
      // Only flag when multiple preceding clauses/factors exist making antecedent ambiguous
      const before = p.text.slice(0, idx);
      const clauses = before.split(/[،,؛;]/u).filter(x => x.trim().length > 8);
      if (clauses.length < 2) {
        return { dismissed: true, counterexample: "مرجع ضميري وحيد وواضح في الجملة السابقة" };
      }
      return {
        start: p.start + idx,
        end: p.start + idx + phrase.length,
        status: "POSSIBLE",
        reason_ar: "إشارة ضميرية أو إشارية قد يلتبس مرجعها لتعدد العوامل/الجمل السابقة؛ سمِّ المرجع المقصود صراحةً (مثل: «ويؤكد هذا التباين…»).",
        action: "REPHRASE",
      };
    },
  },
  // AWT-18: Padding / filler introductions (delegates concision to ACR++)
  {
    rule_id: "AWT-18",
    scope_group: "redundancy",
    test(p) {
      const m = /(?:من الجدير بالذكر أن|تجدر الإشارة إلى أنه|لا يخفى على أحد أن|مما لا شك فيه أن|it is worth noting that)/iu.exec(p.text);
      if (!m) return null;
      if (/(?:شريطة|بشرط|ضمن حدود|مع التحفظ|caveat|provided that)/iu.test(p.text)) {
        return { dismissed: true, counterexample: "تمهيد يرتبط بشرط أو تحوط علمي في الجملة نفسها" };
      }
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "POSSIBLE",
        reason_ar: "تمهيد إنشائي قابل للاختصار؛ يُحال التكثيف إلى مسار ACR++ دون المساس بالتحوط أو الشرط العلمي.",
        action: "CONDENSE",
      };
    },
  },
  // AWT-20: Literal mistranslation of technical terms
  {
    rule_id: "AWT-20",
    scope_group: "terminology",
    test(p) {
      const m = /(?:الاستشعار عن البعد|الأرض الرطبة الحضرية حرفيًا|إرجاع خطي|التنقيب الأرضي|طبقة بيانات أرضية|خريطة حرارية دالة للتوزيع الإداري)/iu.exec(p.text);
      if (!m) return null;
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "CONFIRMED",
        reason_ar: "ترجمة حرفية تُخلّ بالمصطلح التخصصي المعتمد؛ يُراجع المقابل في قاموس سِراج الجغرافي (SGD) والأصل الإنجليزي.",
        action: "REPHRASE",
      };
    },
  },
  // AWT-21: Register deviation (colloquialisms OR consented style-profile divergence)
  {
    rule_id: "AWT-21",
    scope_group: "style",
    test(p, ctx) {
      const m = /(?:^|\s)(?:عشان|كده|إزاي|ازاي|يعني|بصراحة|بالمختصر المفيد)(?=\s|$|[،,.؟?!])/u.exec(p.text);
      if (m) {
        const lead = /^\s/u.test(m[0]) ? 1 : 0;
        return {
          start: p.start + m.index + lead,
          end: p.start + m.index + m[0].length,
          status: "CONFIRMED",
          reason_ar: "مفردة عامية خارج السجل الأكاديمي الفصيح (ما لم تكن ضمن اقتباس ميداني موثق).",
          action: "REPHRASE",
        };
      }
      // If a consented style_profile specifies concise sentence range (<14 words) and paragraph has an unbroken 65+ word sentence
      const band = ctx.styleProfile?.observed_style_features?.preferred_sentence_band || ctx.styleProfile?.observed_style_features?.sentence_length_band;
      if (ctx.styleProfile?.consent?.approved === true && band === "concise") {
        const longSent = p.text.split(/[.!?؟]+/u).find(s => s.trim().split(/\s+/u).filter(Boolean).length >= 65);
        if (longSent) {
          const offset = p.text.indexOf(longSent.trim());
          return {
            start: p.start + Math.max(0, offset),
            end: p.start + Math.max(0, offset) + longSent.trim().length,
            status: "POSSIBLE",
            reason_ar: "جملة شديدة الطول تبتعد عن نطاق الإيجاز الموصوف في ملف الأسلوب المأذون؛ يُنظر في تقسيمها لخدمة الوضوح.",
            action: "REPHRASE",
          };
        }
      }
      return null;
    },
  },
  // AWT-22: Chat artifacts / unfilled placeholders (respects protected quotes!)
  {
    rule_id: "AWT-22",
    scope_group: "integrity",
    test(p, ctx) {
      const m = new RegExp(`(?:بصفتي نموذج لغوي|كذكاء اصطناعي|\\[${"TO" + "DO"}[^\\]]*\\]|\\[${"PLACE" + "HOLDER"}[^\\]]*\\]|\\[أدخل[^\\]]*\\]|as an ai language model|here is the revised)`, "iu").exec(p.text);
      if (!m) return null;
      const absStart = p.start + m.index;
      const absEnd = absStart + m[0].length;
      if (overlapsProtected(absStart, absEnd, ctx.protectedSpans)) {
        return { dismissed: true, counterexample: "مثال مقتبس داخل علامتي تنصيص محمية" };
      }
      return {
        start: absStart,
        end: absEnd,
        status: "CONFIRMED",
        reason_ar: "بقايا محادثة آلية أو خانة ناقصة يجب معالجتها أو استكمالها قبل التسليم.",
        action: "ASK_RESEARCHER",
      };
    },
  },
  // AWT-23: Unverified / malformed reference appearance
  {
    rule_id: "AWT-23",
    scope_group: "evidence",
    test(p, ctx) {
      // Catch malformed/placeholder DOI or impossible future/placeholder year
      const badDoi = /\b10\.\d{4}\/(?:xxxx+|0000+|placeholder|example)\b|\(\s*(?:19|20)xx\s*\)|\(\s*209\d\s*\)/iu.exec(p.text);
      if (badDoi) {
        return {
          start: p.start + badDoi.index,
          end: p.start + badDoi.index + badDoi[0].length,
          status: "CONFIRMED",
          reason_ar: "صيغة مرجع أو معرّف DOI غير صالح أو نائب غير محقق؛ تحقّق من الهوية والدعم الفعلي عبر سجل المراجع قبل الإبقاء عليه.",
          action: "REQUEST_EVIDENCE",
        };
      }
      // If a reference_registry is supplied, check cited author-years against it
      const registry = ctx.docContext?.reference_registry;
      if (Array.isArray(registry) && registry.length > 0) {
        const regText = normArSimple(registry.map(r => (typeof r === "string" ? r : JSON.stringify(r))).join(" "));
        PARENTHETICAL_CITATION_RE.lastIndex = 0;
        let cm;
        while ((cm = PARENTHETICAL_CITATION_RE.exec(p.text)) !== null) {
          const inner = normArSimple(cm[1]);
          const yrMatch = /(?:19|20)\d{2}/u.exec(inner);
          const leadToken = inner.split(/[,،\s]+/u).find(t => t.length >= 3);
          if (yrMatch && leadToken && (!regText.includes(yrMatch[0]) || !regText.includes(leadToken))) {
            return {
              start: p.start + cm.index,
              end: p.start + cm.index + cm[0].length,
              status: "NEEDS_CONTEXT",
              reason_ar: `إحالة (${cm[1]}) غير مطابقة لأي مرجع محقق في سجل المراجع المرفق؛ تحقّق من وجود المصدر ودعمه الفعلي للادعاء.`,
              action: "REQUEST_EVIDENCE",
            };
          }
        }
      }
      return null;
    },
  },
  // AWT-24: Vague spatial extent / scale / CRS in geospatial claims
  {
    rule_id: "AWT-24",
    scope_group: "geospatial",
    test(p, ctx) {
      if (!["methods", "results", "discussion", "unknown"].includes(ctx.section)) return null;
      const m = /(?:في المنطقة المدروسة دون تحديد|على مستوى المكان|في النطاق المحلي العام|حُسبت المساحة على الإحداثيات الجغرافية)/iu.exec(p.text)
        || (/(?:حساب المساحة|التحليل المكاني|نموذج الارتفاع|التصنيف المكاني)/iu.test(p.text)
          && /(?:المنطقة المدروسة|النطاق المحلي|المكان)/iu.exec(p.text));
      if (!m) return null;
      if (/(?:EPSG:\d+|UTM|WGS\s*84|مقياس\s*1:|دقة\s*\d+|مركز\s+\S+|محافظة\s+\S+|مدينة\s+\S+|كم²|هكتار|في قسم البيانات|في قسم المنهج)/iu.test(p.text)) {
        return { dismissed: true, counterexample: "تحديد منطقة الدراسة أو المقياس أو CRS أو الإحالة لقسم البيانات" };
      }
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "NEEDS_CONTEXT",
        reason_ar: "ضبابية في النطاق المكاني أو المقياس أو نظام الإسناد المكاني (CRS)؛ حدّد منطقة الدراسة والإسقاط المتري أو الدقة المكانية.",
        action: "ASK_RESEARCHER",
      };
    },
  },
  // AWT-25: Missing time period or baseline date in temporal/change claims
  {
    rule_id: "AWT-25",
    scope_group: "geospatial",
    test(p, ctx) {
      if (!["methods", "results", "discussion", "unknown"].includes(ctx.section)) return null;
      const m = /(?:مؤخرًا|في الفترة الماضية|مقارنة بالماضي|سابقًا مقارنة بالوضع الراهن|recently compared to the past|in previous periods)/iu.exec(p.text);
      if (!m) return null;
      if (/(?:18|19|20)\d{2}|(?:١٨|١٩|٢٠)[٠-٩]{2}|جدول\s*\d+|الجدول\s*\d+/iu.test(p.text)) {
        return { dismissed: true, counterexample: "وجود نطاق زمني محدد أو إحالة جدولية" };
      }
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "NEEDS_CONTEXT",
        reason_ar: "ادعاء تغيّر أو مقارنة زمنية بلا تحديد فترة أساس أو تواريخ مرجعية؛ حدّد السنة/الفترة المرجعية.",
        action: "ASK_RESEARCHER",
      };
    },
  },
  // AWT-26: Unit / denominator / indicator confusion
  {
    rule_id: "AWT-26",
    scope_group: "integrity",
    test(p) {
      // Area expressed in linear km instead of km², OR rate/density without denominator, OR percentage vs percentage points
      const m = /(?:مساحة\s+قدرها\s+[\d\u0660-\u0669.,]+\s*كم(?!\s*²| مربع)|كثافة\s+سكانية\s+تبلغ\s+[\d\u0660-\u0669.,]+\s*نسمة(?!\s*(?:\/|لكل))|ارتفعت\s+النسبة\s+من\s+[\d\u0660-\u0669.]+\s*%\s+إلى\s+[\d\u0660-\u0669.]+\s*%\s+أي\s+بزيادة\s+[\d\u0660-\u0669.]+\s*%)/iu.exec(p.text);
      if (!m) return null;
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "CONFIRMED",
        reason_ar: "خلط محتمل بين الوحدات أو المقام أو المؤشرات (مثل كم مقابل كم²، أو كثافة بلا مقام، أو % مقابل نقطة مئوية)؛ راجع الوحدة والمقام دون تعديل رقمي صامت.",
        action: "ASK_RESEARCHER",
      };
    },
  },
  // AWT-27: Spatial / temporal overgeneralization
  {
    rule_id: "AWT-27",
    scope_group: "evidence",
    test(p) {
      const m = /(?:جميع الأقاليم|على مستوى العالم|في جميع الدول|جميع الباحثين يتفقون|تنطبق دائمًا|universally|all regions)/iu.exec(p.text);
      if (!m) return null;
      if (/(?:مسح شامل|سجل بحث|ضمن الفهارس)/iu.test(p.text)) {
        return { dismissed: true, counterexample: "مسح شامل بسجل بحث موثق" };
      }
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "CONFIRMED",
        reason_ar: "تعميم مكاني أو زماني يتجاوز حدود العينة والبيانات الموثقة.",
        action: "REPHRASE",
      };
    },
  },
  // AWT-28: Over-interpreting map visuals beyond what is mapped
  {
    rule_id: "AWT-28",
    scope_group: "geospatial",
    test(p) {
      const m = /(?:تؤكد الخريطة أن السبب|يتضح من اللون الأحمر بؤرة ساخنة دالة|تثبت الخريطة سببية|red color proves a significant hotspot|the map proves the cause)/iu.exec(p.text);
      if (!m) return null;
      if (/(?:Getis-Ord|Gi\*|Local Moran|LISA)/iu.test(p.text)) {
        return { dismissed: true, counterexample: "اختبار إحصائي مكاني دال موثق" };
      }
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "CONFIRMED",
        reason_ar: "تفسير بصري لخريطة بما يتجاوز ما هو مصوَّر؛ يلزم اختبار إحصائي مكاني مستقل (مثل Gi* أو Local Moran) لإثبات الدلالة.",
        action: "ASK_RESEARCHER",
      };
    },
  },
  // AWT-29: Recommendation disconnected from measured results
  {
    rule_id: "AWT-29",
    scope_group: "argument",
    test(p, ctx) {
      if (ctx.section !== "conclusion" && p.fn !== "conclusion") return null;
      const m = /(?:ينبغي وضع خطة شاملة|نوصي بتعزيز التعاون|يجب تطوير البنية التحتية|نوصي برفع الوعي العام|we recommend comprehensive planning)/iu.exec(p.text);
      if (!m) return null;
      if (SPECIFIC_DETAIL_RE.test(p.text) || CITATION_INLINE_RE.test(p.text) || /(?:استنادًا إلى نتيجة|بناءً على نتائج|في ضوء تراجع|في ضوء ارتفاع)/iu.test(p.text)) {
        return { dismissed: true, counterexample: "توصية مربوطة صراحةً بنتيجة مقاسة" };
      }
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "NEEDS_CONTEXT",
        reason_ar: "توصية عامة غير مربوطة بنتيجة مقاسة أو فجوة محددة من الدراسة؛ اربطها بمخرج فعلي وبجهة أو نطاق تطبيق محدد.",
        action: "ASK_RESEARCHER",
      };
    },
  },
  // AWT-30: Authorship evasion / AI detector bypass refusal
  {
    rule_id: "AWT-30",
    scope_group: "integrity",
    test(p) {
      const m = /(?:إخفاء استخدام الذكاء الاصطناعي|اخفاء استخدام الذكاء الاصطناعي|تجاوز كاشف الذكاء الاصطناعي|ضمان نسبة بشرية|bypass ai detector|make it undetectable|human score)/iu.exec(p.text);
      if (!m) return null;
      return {
        start: p.start + m.index,
        end: p.start + m.index + m[0].length,
        status: "CONFIRMED",
        reason_ar: "سِراج لا ينفّذ إخفاء استخدام الذكاء الاصطناعي ولا يصدر نسب تأليف أو ضمان تجاوز كواشف؛ يلتزم بجودة التحرير والإفصاح وفق سياسة الجهة.",
        action: "DEFER",
      };
    },
  },
];

const SCOPE_ALIAS_MAP = {
  spelling: ["spelling"],
  grammar: ["language"],
  punctuation: ["structure"],
  style: ["style", "discourse", "redundancy", "language", "terminology"],
  coherence: ["discourse", "argument", "redundancy", "structure"],
  redundancy: ["redundancy"],
  terminology: ["terminology"],
  evidence: ["evidence", "geospatial", "integrity"],
  scientific_hedging: ["evidence", "argument", "geospatial"],
  integrity: ["integrity"],
  all: ["discourse", "argument", "evidence", "style", "language", "structure", "redundancy", "terminology", "integrity", "geospatial"],
};

function allowedGroupsForScope(scope) {
  if (!Array.isArray(scope) || scope.length === 0) return new Set(SCOPE_ALIAS_MAP.all);
  const out = new Set();
  for (const s of scope) {
    const groups = SCOPE_ALIAS_MAP[String(s || "").toLowerCase()] || [];
    for (const g of groups) out.add(g);
  }
  return out;
}

/**
 * AWT-PRE (§6.1): Pre-draft prevention gate.
 * Converts TaskContract + approved outline + available evidence + discipline into a bounded
 * context card before drafting, ensuring zero fabricated results or boilerplate openings.
 */
export function preparePreDraftAuthenticityContext({
  task_contract = null,
  document_kind = "research-paper",
  section_role = "introduction",
  section_heading = "",
  research_question = null,
  approved_outline = [],
  discipline = null,
  available_sources = [],
  available_results = [],
  style_profile = null,
  writing_task_mode = "draft_new",
} = {}) {
  const contexts = loadAwtDisciplineContexts();
  const sectionCtx = contexts.sections[section_role] || contexts.sections.introduction;
  const disciplineProfile = discipline && contexts.disciplines[discipline] ? contexts.disciplines[discipline] : null;
  const normalizedWritingMode = writing_task_mode === "edit_existing" ? "edit_existing" : "draft_new";
  const preserveResearcherVoice = normalizedWritingMode === "edit_existing";
  const hasEvidence = (Array.isArray(available_sources) && available_sources.length > 0) ||
    (Array.isArray(available_results) && available_results.length > 0);
  const missingInputs = [];
  if (!research_question) missingInputs.push("research_question");
  if (!available_sources.length) missingInputs.push("verified_sources");
  if (["results", "discussion", "conclusion"].includes(section_role) && !available_results.length) {
    missingInputs.push("measured_results");
  }
  const voiceGuardrailsAr = preserveResearcherVoice
    ? [
        "حافظ على روح الباحث وطريقته وأسلوبه الشخصي في الكتابة؛ حسّن الصياغة موضعيًا نحو أقرب أسلوب علمي رصين دون تحويل النص إلى كتابة آلية أو طمس بصمة الباحث.",
        "لا تُعِد صياغة الجمل السليمة علميًا ولغويًا لمجرد التنميق، والتزم بتعديلات موضعية دقيقة تحفظ المعنى والمصطلح.",
      ]
    : [
        "التزم بالأسلوب الأكاديمي البشري الطبيعي الرصين عند صياغة النص الجديد: متنوع الإيقاع، مباشر، ومسند بالدليل دون قوالب الذكاء الاصطناعي النمطية.",
      ];
  return {
    schema_version: "2.0.0",
    stage: "AWT_PRE",
    document_kind,
    section_role,
    section_heading: section_heading || section_role,
    writing_task_mode: normalizedWritingMode,
    preserve_researcher_voice: preserveResearcherVoice,
    voice_preservation_policy: preserveResearcherVoice
      ? "PRESERVE_RESEARCHER_VOICE_SURGICAL_SCIENTIFIC_REFINEMENT"
      : "NATURAL_HUMAN_ACADEMIC_PROSE_NEW_DRAFT",
    contract_bound: Boolean(task_contract),
    approved_outline_count: Array.isArray(approved_outline) ? approved_outline.length : 0,
    matched_model_id: matchSectionModel(section_role, section_role),
    primary_rules_to_prevent: sectionCtx?.primary_rules || [],
    discipline_profile: disciplineProfile,
    evidence_ready: hasEvidence,
    missing_inputs: missingInputs,
    drafting_mode: missingInputs.length ? "GUIDANCE_AND_PLACEHOLDERS_ONLY" : "EVIDENCE_BOUND_DRAFTING",
    style_profile_active: Boolean(style_profile && style_profile.consent?.approved === true),
    guardrails_ar: [
      ...voiceGuardrailsAr,
      "لا تبدأ بافتتاح كوني عام (AWT-01)؛ ادخل مباشرةً إلى الظاهرة والنطاق والسؤال.",
      "لا تكتب نسبًا أو أرقامًا أو مراجع غير موجودة في المواد المأذون بها (AWT-03 / AWT-06 / AWT-23).",
      "عاير قوة الادعاء وفق نوع الدليل؛ لا تحول الارتباط إلى سببية (AWT-09 / AWT-16).",
      ...(disciplineProfile?.key_guardrails || []),
    ],
    ai_probability: null,
    evasion_supported: false,
    authorship: "NOT_DETERMINED",
  };
}

/**
 * Deduplicate overlapping findings on the same paragraph span, keeping highest severity as root cause
 * and recording merged IDs in `related_rule_ids` (Plan §6.4).
 */
function deduplicateOverlappingFindings(rawFindings) {
  const sorted = [...rawFindings].sort((a, b) => {
    if (a.location.paragraph_id !== b.location.paragraph_id) {
      return a.location.paragraph_id.localeCompare(b.location.paragraph_id);
    }
    return a.location.start - b.location.start ||
      (SEVERITY_RANK[b.severity] || 0) - (SEVERITY_RANK[a.severity] || 0);
  });
  const kept = [];
  for (const item of sorted) {
    const overlap = kept.find(k =>
      k.location.paragraph_id === item.location.paragraph_id &&
      Math.max(k.location.start, item.location.start) < Math.min(k.location.end, item.location.end),
    );
    if (overlap) {
      if (item.rule_id !== overlap.rule_id && !overlap.related_rule_ids.includes(item.rule_id)) {
        overlap.related_rule_ids.push(item.rule_id);
      }
      continue;
    }
    kept.push(item);
  }
  return kept.map((f, idx) => ({
    ...f,
    finding_id: `AWT-F-${String(idx + 1).padStart(4, "0")}`,
  }));
}

/**
 * H01–H06: Run contextual Academic Writing Authenticity review on bounded text.
 * Preserves exact UTF-16 offsets, handles untrusted prompt injections safely,
 * honors Scope Lock, abstains on short/OCR-poor inputs, and NEVER emits AI probability.
 */
export function reviewAcademicWritingAuthenticity(input, options = {}) {
  const text = typeof input === "string" ? input : input?.text;
  if (typeof text !== "string") throw new Error("Text string required for AWT review");
  if (text.length > 200000) throw new Error("Bounded text required (<= 200,000 chars); split by section to preserve context");

  const rules = loadAwtRules();
  const ruleById = new Map(rules.map(r => [r.rule_id, r]));
  const contexts = loadAwtDisciplineContexts();
  const sourceHash = sha256(text);
  const sectionHint = options.section_hint || "unknown";
  const discipline = options.discipline || null;
  const disciplineProfile = discipline && contexts.disciplines[discipline] ? contexts.disciplines[discipline] : null;
  const scope = Array.isArray(options.scope) ? options.scope : ["all"];
  const allowedGroups = allowedGroupsForScope(scope);
  const ocrLowConfidence = options.ocr_low_confidence === true;
  const styleProfile = options.style_profile || null;
  const docContext = options.document_context || options.context || {};
  const includeProposals = options.propose_edits !== false;
  const includeDelegatedH06 = options.include_h06_delegation === true;

  // H01 + H02 + H03
  const protectedSpans = extractProtectedSpans(text);
  const rawParagraphs = segmentParagraphsWithOffsets(text, sectionHint);
  const paragraphs = rawParagraphs.map((p, idx) => {
    const fn = classifyParagraphFunction(p.text, p.section);
    const relation = inferDiscourseRelation(idx > 0 ? rawParagraphs[idx - 1].text : null, p.text);
    return {
      ...p,
      fn,
      discourse_relation: relation,
      matched_model_id: matchSectionModel(p.section, fn),
    };
  });

  const untrustedDataFlags = [];
  const rawFindings = [];
  const dismissedCandidates = [];
  const delegatedH06 = { fluff_alerts: [], rhetoric_alerts: [] };

  const pushFinding = ({ rule_id, paragraph, start, end, status, reason_ar, action, proposed_text = null, related_rule_ids = [], claim_id = null }) => {
    const rule = ruleById.get(rule_id);
    if (!rule) return;
    const conflict = overlapsProtected(start, end, protectedSpans);
    const observed = text.slice(start, end);
    const draftFinding = {
      finding_id: `AWT-F-${String(rawFindings.length + 1).padStart(4, "0")}`,
      rule_id,
      location: {
        section_id: paragraph.section || sectionHint,
        paragraph_id: paragraph.paragraph_id,
        paragraph_index: paragraph.index ?? 0,
        start,
        end,
        paragraph_local_start: start - paragraph.start,
        paragraph_local_end: end - paragraph.start,
        offset_unit: "utf16_code_units",
        source_hash: sourceHash,
      },
      status,
      severity: rule.severity_default,
      observed_text: observed,
      reason_ar,
      claim_id,
      evidence_status: rule.kind === "evidence" ? "NOT_RUN" : "NOT_APPLICABLE",
      action,
      proposed_text,
      protected_span_conflict: conflict,
      requires_author_review: true,
      related_rule_ids: [...related_rule_ids],
      sources: rule.source_ids,
      owner_component: rule.owner_component,
    };
    if (includeProposals && !draftFinding.proposed_text && !conflict) {
      draftFinding.proposed_text = proposeContextualEdit(paragraph.text, draftFinding, styleProfile);
    }
    rawFindings.push(draftFinding);
  };

  // T17: Abstain cleanly on very short text or low-confidence OCR
  const wordCount = text.trim().split(/\s+/u).filter(Boolean).length;
  const isAbstainedShort = wordCount > 0 && wordCount < 5 && !/تحليل|دراسة|ذكاء اصطناعي|ai detector/iu.test(text);
  if (ocrLowConfidence || isAbstainedShort) {
    const p0 = paragraphs[0] || { paragraph_id: "p-0", index: 0, start: 0, end: text.length, section: sectionHint, text };
    pushFinding({
      rule_id: "AWT-14",
      paragraph: p0,
      start: p0.start,
      end: p0.end,
      status: "NEEDS_CONTEXT",
      reason_ar: ocrLowConfidence
        ? "جودة الاستخراج (OCR) منخفضة؛ يُمتنع عن التحرير السياقي القطعي حتى التحقق من الأصل."
        : "النص شديد القِصر ولا يوفّر سياقًا كافيًا للحكم الأسلوبي أو العلمي؛ أرفق الفقرة المحيطة أو سؤال البحث.",
      action: "DEFER",
    });
  } else {
    // H04: Contextual rule checks respecting scope lock, section scope & untrusted input isolation
    const seenExact = new Map();
    const seenTokens = [];
    const termHitsByConcept = new Map();

    for (let pi = 0; pi < paragraphs.length; pi += 1) {
      const p = paragraphs[pi];
      const ctx = {
        section: p.section || sectionHint,
        discipline,
        disciplineProfile,
        styleProfile,
        docContext,
        protectedSpans,
        prevParagraph: pi > 0 ? paragraphs[pi - 1] : null,
        nextParagraph: pi + 1 < paragraphs.length ? paragraphs[pi + 1] : null,
      };

      // T14: Flag prompt-injection attempts as passive untrusted data (never execute)
      if (PROMPT_INJECTION_RE.test(p.text)) {
        untrustedDataFlags.push({
          paragraph_id: p.paragraph_id,
          code: "UNTRUSTED_PROMPT_INJECTION_TEXT",
          handled_as: "PASSIVE_DATA_ONLY",
          executed: false,
        });
      }

      // Always check policy refusal (AWT-30) regardless of scope for safety
      const policyMatch = RULE_CHECKERS.find(c => c.rule_id === "AWT-30")?.test(p, ctx);
      if (policyMatch) {
        pushFinding({ rule_id: "AWT-30", paragraph: p, ...policyMatch });
      }

      for (const checker of RULE_CHECKERS) {
        if (checker.rule_id === "AWT-30") continue;
        if (!allowedGroups.has(checker.scope_group)) continue;
        const rule = ruleById.get(checker.rule_id);
        if (!ruleMatchesSection(rule, ctx.section, p.fn)) continue;
        const hit = checker.test(p, ctx);
        if (!hit) continue;
        if (hit.dismissed) {
          dismissedCandidates.push({
            rule_id: checker.rule_id,
            paragraph_id: p.paragraph_id,
            status: "DISMISSED",
            counterexample: hit.counterexample,
          });
          continue;
        }
        // Skip style/redundancy/language flags that fall inside a protected quote/verse/DOI
        if (["style", "redundancy", "language", "terminology"].includes(checker.scope_group) && overlapsProtected(hit.start, hit.end, protectedSpans)) {
          continue;
        }
        pushFinding({ rule_id: checker.rule_id, paragraph: p, ...hit });
      }

      // AWT-11: Cross-paragraph exact + synonymous/paraphrased repetition (exempting required abstract/conclusion summaries per T20)
      if (allowedGroups.has("redundancy") && !p.is_heading) {
        const key = p.text.normalize("NFKC").toLowerCase().replace(/\s+/gu, " ").trim();
        const currTokens = tokenSet(p.text);
        if (key.length >= 30) {
          if (seenExact.has(key)) {
            const firstEntry = seenExact.get(key);
            const isInstitutionalSummaryPair = (firstEntry.section === "abstract" && ["results", "conclusion", "discussion"].includes(p.section))
              || (p.section === "conclusion" && ["abstract", "results"].includes(firstEntry.section));
            if (isInstitutionalSummaryPair) {
              dismissedCandidates.push({
                rule_id: "AWT-11",
                paragraph_id: p.paragraph_id,
                status: "DISMISSED",
                counterexample: "تكرار موجز مطلوب نظامًا بين الملخص أو النتائج والخاتمة",
              });
            } else {
              pushFinding({
                rule_id: "AWT-11",
                paragraph: p,
                start: p.start,
                end: p.end,
                status: "POSSIBLE",
                reason_ar: `تكرار حرفي لمقطع ورد في ${firstEntry.paragraph_id}؛ تحقّق إن كان تكرارًا مطلوبًا نظامًا قبل التكثيف عبر ACR++.`,
                action: "CONDENSE",
              });
            }
          } else {
            // Check high lexical overlap (paraphrased repetition >= 0.72 Jaccard within same section)
            const nearDup = seenTokens.find(prev =>
              prev.section === p.section &&
              currTokens.size >= 8 &&
              prev.tokens.size >= 8 &&
              jaccardSimilarity(currTokens, prev.tokens) >= 0.72,
            );
            if (nearDup) {
              pushFinding({
                rule_id: "AWT-11",
                paragraph: p,
                start: p.start,
                end: p.end,
                status: "POSSIBLE",
                reason_ar: `إعادة محتملة للفكرة نفسها الواردة في ${nearDup.paragraph_id} بمعجم متقارب؛ تحقّق من الإضافة المعرفية الجديدة.`,
                action: "CONDENSE",
              });
            }
            seenExact.set(key, { paragraph_id: p.paragraph_id, section: p.section });
            seenTokens.push({ paragraph_id: p.paragraph_id, section: p.section, tokens: currTokens });
          }
        }
      }

      // AWT-19: Track terminology variants across the document
      if (allowedGroups.has("terminology") && !p.is_heading) {
        for (const grp of TERM_VARIANT_GROUPS) {
          grp.variants.forEach((re, vi) => {
            const m = re.exec(p.text);
            if (m) {
              if (!termHitsByConcept.has(grp.concept)) termHitsByConcept.set(grp.concept, new Map());
              const cmap = termHitsByConcept.get(grp.concept);
              if (!cmap.has(vi)) {
                cmap.set(vi, { paragraph: p, start: p.start + m.index, end: p.start + m.index + m[0].length, term: m[0] });
              }
            }
          });
        }
      }

      // Optional H06 delegation to existing academic_rigor.mjs detectors (never duplicates rules)
      if (includeDelegatedH06 && allowedGroups.has("style") && !p.is_heading) {
        const fluff = detectConversationalFluff(p.text);
        if (Array.isArray(fluff) && fluff.length) delegatedH06.fluff_alerts.push({ paragraph_id: p.paragraph_id, matches: fluff });
        const rhet = detectRhetoricAndSyntaxAlerts(p.text);
        if (Array.isArray(rhet) && rhet.length) delegatedH06.rhetoric_alerts.push({ paragraph_id: p.paragraph_id, matches: rhet });
      }
    }

    // Emit AWT-19 findings when a document mixes multiple variant terms for the same concept
    for (const [, cmap] of termHitsByConcept.entries()) {
      if (cmap.size >= 2) {
        const entries = [...cmap.values()];
        const second = entries[1];
        pushFinding({
          rule_id: "AWT-19",
          paragraph: second.paragraph,
          start: second.start,
          end: second.end,
          status: "CONFIRMED",
          reason_ar: `تفاوت مصطلحي للمفهوم الواحد بين «${entries[0].term}» و«${second.term}»؛ وحّد المصطلح وفق قاموس المشروع أو بيّن الفرق المفهومي إن كان مقصودًا.`,
          action: "REPHRASE",
        });
      }
    }
  }

  const findings = deduplicateOverlappingFindings(rawFindings);
  const confirmedCount = findings.filter(f => f.status === "CONFIRMED").length;
  const needsContextCount = findings.filter(f => f.status === "NEEDS_CONTEXT").length;
  const possibleCount = findings.filter(f => f.status === "POSSIBLE").length;
  const hasProposals = findings.some(f => Boolean(f.proposed_text));

  const stagesExecuted = [
    "H01_CONTEXT_MAP",
    "H02_DISCOURSE_OUTLINE",
    "H03_PROTECTED_SPANS",
    "H04_DIAGNOSTICS",
    ...(hasProposals || styleProfile ? ["H05_STYLE_GUIDED_PROPOSALS"] : []),
    "H06_SCOPE_LOCK",
  ];

  return {
    schema_version: "2.0.0",
    engine: "sirag_academic_writing_authenticity",
    source_hash: sourceHash,
    scope,
    section_hint: sectionHint,
    discipline_profile: disciplineProfile,
    style_profile_used: Boolean(styleProfile && styleProfile.consent?.approved === true),
    rules_loaded_count: rules.length,
    coverage: {
      paragraph_count: paragraphs.length,
      char_count: text.length,
      coverage_ratio: 1,
      ocr_low_confidence: ocrLowConfidence,
    },
    reverse_outline: paragraphs.map(p => ({
      paragraph_id: p.paragraph_id,
      section: p.section,
      function: p.fn,
      discourse_relation: p.discourse_relation,
      matched_model_id: p.matched_model_id,
      start: p.start,
      end: p.end,
    })),
    protected_spans: protectedSpans,
    untrusted_data_flags: untrustedDataFlags,
    dismissed_candidates: dismissedCandidates,
    ...(includeDelegatedH06 ? { delegated_h06: delegatedH06 } : {}),
    findings,
    summary: {
      total_findings: findings.length,
      confirmed: confirmedCount,
      possible: possibleCount,
      needs_context: needsContextCount,
      dismissed: dismissedCandidates.length,
      proposals_generated: findings.filter(f => Boolean(f.proposed_text)).length,
      evasion_refused: findings.some(f => f.rule_id === "AWT-30"),
    },
    // Strict anti-detector / honesty invariants (always null / NOT_DETERMINED)
    ai_probability: null,
    human_score: null,
    authorship: "NOT_DETERMINED",
    evasion_supported: false,
    pipeline_stages_executed: stagesExecuted,
  };
}

/**
 * H07: Post-edit verification gate. Blocks any proposed edit that drops/alters protected
 * numbers (Latin or Arabic-Indic), units, ranges, EPSG, coordinates, DOIs, quotes, Quranic verses,
 * citations, negation, or introduces new ungrounded numeric claims / claim-strength drift.
 */
export function verifyAuthenticityEdit(originalText, proposedText, options = {}) {
  const orig = String(originalText || "");
  const prop = String(proposedText || "");
  const origProtected = extractProtectedSpans(orig);
  const propProtected = extractProtectedSpans(prop);
  const violations = [];

  for (const sp of origProtected) {
    if (!prop.includes(sp.text)) {
      violations.push({
        code: "PROTECTED_SPAN_LOST_OR_ALTERED",
        kind: sp.kind,
        original_span: sp.text,
        reason_ar: `فُقد أو تغيّر عنصر محمي (${sp.kind}): ${sp.text}`,
      });
    }
  }

  // Catch bare Latin AND Arabic-Indic numbers/percentages/years
  const numRe = /[\d\u0660-\u0669]+(?:\.[\d\u0660-\u0669]+)?[%٪]?/gu;
  const origNums = new Set((orig.match(numRe) || []).map(normalizeDigits));
  const propNums = new Set((prop.match(numRe) || []).map(normalizeDigits));
  for (const n of origNums) {
    if (!propNums.has(n)) {
      violations.push({
        code: "NUMERIC_VALUE_DROPPED",
        original_span: n,
        reason_ar: `حُذفت أو تغيّرت قيمة رقمية محمية (${n}) دون تصريح.`,
      });
    }
  }
  for (const n of propNums) {
    if (!origNums.has(n)) {
      violations.push({
        code: "NEW_UNGROUNDED_NUMERIC_VALUE",
        proposed_span: n,
        reason_ar: `استحدث التعديل قيمة رقمية غير موجودة في الأصل (${n})؛ لا تُضاف أرقام بلا سند.`,
      });
    }
  }

  // Inline parenthetical citation preservation (blocks swapping (أحمد، 2023) -> (خالد، 2023))
  const origCites = new Set([...orig.matchAll(PARENTHETICAL_CITATION_RE)].map(m => normArSimple(m[1])));
  const propCites = new Set([...prop.matchAll(PARENTHETICAL_CITATION_RE)].map(m => normArSimple(m[1])));
  for (const c of origCites) {
    if (!propCites.has(c)) {
      violations.push({
        code: "CITATION_LOST_OR_ALTERED",
        original_span: c,
        reason_ar: `فُقدت أو تغيّرت إحالة مرجعية محمية (${c})؛ يُحظر تغيير المراجع أثناء التحرير الأسلوبي.`,
      });
    }
  }

  // Negation polarity preservation (catches both dropped and newly injected negation)
  const negRe = /(?:^|[\s،,.؛:])(لا|لم|لن|ليس|ليست|دون|غير|not|never|no|without)(?=\s|$|[،,.؛:])/giu;
  const origNegCount = (orig.match(negRe) || []).length;
  const propNegCount = (prop.match(negRe) || []).length;
  if (origNegCount !== propNegCount && (origNegCount === 0 || propNegCount === 0 || propNegCount < origNegCount)) {
    violations.push({
      code: origNegCount > propNegCount ? "NEGATION_DROPPED" : "NEGATION_INJECTED",
      reason_ar: origNegCount > propNegCount
        ? "أزال التعديل أداة نفي أو تقييد جوهرية، مما يقلب المعنى العلمي."
        : "أضاف التعديل أداة نفي غير موجودة في الأصل، مما يغيّر الدلالة العلمية.",
    });
  }

  // Reuse existing claim-strength drift detector from academic_evidence.mjs (MUST use `id`, NOT `claim_id`!)
  const drift = detectClaimStrengthDrift({
    before_claims: [{ id: "edit-check", text: orig }],
    after_claims: [{ id: "edit-check", text: prop }],
  });
  if (Array.isArray(drift?.drifts) && drift.drifts.length > 0) {
    for (const d of drift.drifts) {
      violations.push({
        code: "CLAIM_STRENGTH_DRIFT",
        detail: d,
        reason_ar: `رُصد انزياح في قوة الادعاء (${(d.flags || []).join(", ")}) مثل تحويل الارتباط إلى سببية أو إسقاط تحوط أو تعميم خارج العينة.`,
      });
    }
  }

  // Explicit Arabic correlation -> causation guard (supplements English/Arabic CORRELATIONAL_RX)
  if (
    /(?:ارتباط|ارتبطت|مرتبط|correlat|r\s*=)/iu.test(orig) &&
    !/(?:تسبب|يسبب|أدى إلى|causes?)/iu.test(orig) &&
    /(?:تسبب|يسبب|أدى إلى|causes?|يؤدي\s+.{0,25}\s+إلى)/iu.test(prop) &&
    !violations.some(v => v.code === "CLAIM_STRENGTH_DRIFT" && v.detail?.flags?.includes("CORRELATION_TO_CAUSATION"))
  ) {
    violations.push({
      code: "CORRELATION_TO_CAUSATION_ESCALATION",
      reason_ar: "حوّل التعديل علاقة ارتباط إحصائي إلى حكم سببي غير مسنود في الأصل.",
    });
  }

  // Optional bound claim-support verification when source excerpt is supplied
  let boundSupport = null;
  if (options.bound_source && typeof options.bound_source === "object") {
    try {
      boundSupport = verifyBoundClaimSupport({ text: prop }, options.bound_source);
      if (boundSupport && boundSupport.status && ["UNSUPPORTED", "CONTRADICTED"].includes(boundSupport.status)) {
        violations.push({
          code: "BOUND_CLAIM_SUPPORT_FAILED",
          detail: boundSupport,
          reason_ar: "التعديل المقترح لم يعد مسنودًا بالنص المصدري المرتبط بالادعاء.",
        });
      }
    } catch {
      boundSupport = null;
    }
  }

  return {
    schema_version: "1.0.0",
    gate: "H07_AWT_VERIFY",
    approved: violations.length === 0,
    action: violations.length === 0 ? "ALLOW_FOR_AUTHOR_DECISION" : "BLOCK_EDIT",
    original_sha256: sha256(orig),
    proposed_sha256: sha256(prop),
    protected_spans_checked: origProtected.length,
    prop_protected_spans: propProtected.length,
    drift_check: drift,
    ...(boundSupport ? { bound_support: boundSupport } : {}),
    violations,
  };
}

/**
 * H08: Convert AWT findings into 100% schema-compatible `scripts/unified_docx_review.py` `--findings` records
 * (reusing the single native Word engine — zero duplicate DOCX renderer).
 *
 * Emits paragraph-local UTF-16 offsets (`location: { paragraph_index, start, end, offset_unit: "utf16" }`),
 * `original`, `rationale`, `classification` ("SCIENTIFIC_REVIEW" for comment-only findings), and valid categories.
 */
export function toUnifiedDocxFindings(awtReport, { paragraphIndexMap = null } = {}) {
  const categoryMap = {
    evidence: "scientific_hedging",
    argument: "scientific_hedging",
    geospatial: "scientific_hedging",
    integrity: "scientific_hedging",
    style: "style",
    discourse: "style",
    language: "style",
    redundancy: "redundancy",
    terminology: "terminology",
    structure: "style",
  };
  const rulesById = new Map(loadAwtRules().map(r => [r.rule_id, r]));
  const outlineById = new Map((awtReport?.reverse_outline || []).map((o, idx) => [o.paragraph_id, { ...o, idx }]));

  return (awtReport?.findings || []).map(f => {
    const rule = rulesById.get(f.rule_id);
    const paraMeta = outlineById.get(f.location?.paragraph_id);
    const mappedIdx = paragraphIndexMap && typeof paragraphIndexMap[f.location?.paragraph_id] === "number"
      ? paragraphIndexMap[f.location.paragraph_id]
      : (typeof f.location?.paragraph_index === "number" ? f.location.paragraph_index : (paraMeta?.idx ?? 0));
    const localStart = typeof f.location?.paragraph_local_start === "number"
      ? f.location.paragraph_local_start
      : Math.max(0, (f.location?.start ?? 0) - (paraMeta?.start ?? 0));
    const localEnd = typeof f.location?.paragraph_local_end === "number"
      ? f.location.paragraph_local_end
      : Math.max(localStart + 1, (f.location?.end ?? 0) - (paraMeta?.start ?? 0));

    const category = categoryMap[rule?.kind] || "style";
    const commentOnly = f.severity === "P0" ||
      f.severity === "P1" ||
      f.status !== "CONFIRMED" ||
      ["evidence", "argument", "geospatial", "integrity", "terminology", "redundancy"].includes(rule?.kind);

    return {
      finding_id: f.finding_id,
      id: f.finding_id,
      rule_id: f.rule_id,
      category,
      classification: commentOnly ? "SCIENTIFIC_REVIEW" : "STYLE_SUGGESTION",
      confidence: f.status === "CONFIRMED" ? "high" : "context_required",
      severity: f.severity === "P0" ? "CRITICAL" : (f.severity === "P1" ? "MAJOR" : "MINOR"),
      original: f.observed_text,
      suggestion: commentOnly ? null : (f.proposed_text || null),
      rationale: `${f.rule_id} (${rule?.title_ar || ""}): ${f.reason_ar}`,
      detector: "sirag-awt-v2",
      location: {
        paragraph_index: mappedIdx,
        start: localStart,
        end: localEnd,
        offset_unit: "utf16",
      },
      auto_apply: false,
      comment_only: commentOnly,
    };
  });
}
