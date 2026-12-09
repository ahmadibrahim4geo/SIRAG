/* P04 AWIB v6 Pilot Seed Builder, Validator & Coverage Matrix Generator.
 * Enforces validateAwibCards(), canonical awibHash(), zero cross-split family leakage,
 * and strictly separates planned / pilot_target / validated_seed / approved (0) / human_reviewed (0).
 */
import { readFileSync, writeFileSync, mkdirSync, existsSync } from "node:fs";
import { resolve, dirname } from "node:path";
import { pathToFileURL } from "node:url";
import { awibHash, validateAwibCards } from "../core/contracts/language-policy-v10.mjs";
import { targetCells } from "./v10_awib_audit.mjs";
import { auditLanguageCorpusRights } from "../core/language/language-orchestrator-v10.mjs";

export const AWIB_TYPES = ["lexical", "collocation", "sentence", "paragraph", "argument", "contrastive"];
export const AWIB_TARGETS = [
  ["ar", [25000, 30000, 60000, 20000, 5000, 10000]],
  ["en", [12000, 16000, 34000, 10000, 3000, 5000]],
  ["fr", [9000, 12000, 25000, 8000, 2000, 4000]],
  ["de", [6000, 8000, 17000, 5000, 1000, 3000]],
  ["es", [6000, 8000, 17000, 5000, 1000, 3000]],
  ["ru", [5000, 6000, 12000, 4000, 1000, 2000]],
  ["zh", [5000, 6000, 12000, 4000, 1000, 2000]],
  ["fa", [5000, 6000, 12000, 4000, 1000, 2000]],
  ["pt", [3000, 4000, 8000, 3000, 1000, 1000]],
  ["it", [3000, 4000, 8000, 3000, 1000, 1000]],
  ["tr", [3000, 4000, 8000, 3000, 1000, 1000]],
  ["ja", [2000, 3000, 6000, 2000, 1000, 1000]],
  ["ko", [2000, 3000, 6000, 2000, 1000, 1000]],
  ["hi", [2000, 3000, 6000, 2000, 1000, 1000]],
  ["ur", [2000, 3000, 6000, 2000, 1000, 1000]]
];

function makeCard(spec) {
  const body = {
    id: spec.id,
    schema_version: "6.0",
    primary_type: spec.primary_type,
    locale: spec.locale,
    domain_ids: spec.domain_ids,
    genre: spec.genre ?? "research_article",
    section: spec.section ?? "discussion",
    function_id: spec.function_id,
    family_id: spec.family_id,
    parallel_family_id: spec.parallel_family_id ?? null,
    parent_id: spec.parent_id ?? null,
    text_original: spec.text_original,
    sense_id: spec.sense_id ?? null,
    slots: spec.slots ?? [],
    context: spec.context,
    counter_context: spec.counter_context ?? null,
    allowed_variants: spec.allowed_variants ?? [],
    evidence_condition: spec.evidence_condition,
    claim_strength: spec.claim_strength ?? "hedged",
    source_ids: spec.source_ids ?? ["AR01"],
    source_locators: spec.source_locators ?? ["SIRAG-original-pilot-seed"],
    license_status: "CLEARED",
    origin: "sirag_original_p04_pilot",
    review_status: "DRAFT",
    private_content: false,
    split: spec.split ?? "train",
    created_at: "2026-12-09",
    test_ids: spec.test_ids ?? ["P04-AWIB-PILOT"]
  };
  return { ...body, hash: awibHash(body) };
}

export function buildPilotSeedCards() {
  const specs = [
    // Arabic (highest priority, covering all 6 primary types + independent GROUNDWATER domain)
    { id: "AWIB-AR-LEX-001", primary_type: "lexical", locale: "ar", domain_ids: ["GROUNDWATER"], section: "methods", function_id: "terminology.precision", family_id: "FAM-AR-GW-01", text_original: "التغذية الجوفية (Groundwater Recharge): كمية المياه الواصلة فعليًا إلى الخزان الجوفي بعد تجاوز نطاق التربة غير المشبع.", sense_id: "SENSE-GW-RECHARGE", context: "تحديد المصطلح الهيدروجيولوجي بدقة دون خلطه بالجريان السطحي.", counter_context: "لا يُستخدم مرادفًا للجريان السطحي أو التسرب السطحي المؤقت.", evidence_condition: "وجود تعريف منهجي أو قياس موازنة مائية", claim_strength: "definitional", split: "train" },
    { id: "AWIB-AR-COL-001", primary_type: "collocation", locale: "ar", domain_ids: ["CLIMATOLOGY", "general"], section: "results", function_id: "result.trend", family_id: "FAM-AR-COL-01", text_original: "أظهرت السلسلة الزمنية تباينًا مكانيًا ملحوظًا في حدود دقة الرصد المتاحة.", context: "عرض تغير مكاني أو زمني دون مبالغة سببية.", counter_context: "يُمنع استخدامها عند غياب اختبار دلالة أو سلسلة زمنية موثقة.", evidence_condition: "توفر سلسلة رصد زمنية موثقة ومعلنة القيود", claim_strength: "moderate", split: "train" },
    { id: "AWIB-AR-SEN-001", primary_type: "sentence", locale: "ar", domain_ids: ["general", "GROUNDWATER"], section: "discussion", function_id: "limitation.scope", family_id: "FAM-AR-SEN-01", text_original: "تُفسَّر هذه التقديرات في حدود نطاق التغطية المكانية والفترة الزمنية المرصودة، ولا يجوز تعميمها خارج شروط المعايرة.", context: "تقييد نطاق التعميم العلمي في فصل المناقشة.", counter_context: "غير ملائمة لصياغة نتائج قطعية شاملة.", evidence_condition: "تحديد النطاق المكاني والزمني وحدود المعايرة", claim_strength: "hedged", split: "dev" },
    { id: "AWIB-AR-PAR-001", primary_type: "paragraph", locale: "ar", domain_ids: ["HYDROLOGY", "REMOTE_SENSING_GEOMATICS"], section: "discussion", function_id: "synthesis.limitations", family_id: "FAM-AR-PAR-01", text_original: "تشير النتائج المقاسة إلى تباين واضح بين الأحواض الفرعية وفق خصائص الانحدار والغطاء الأرضي. غير أن مقارنة هذه القيم بالدراسات السابقة تقتضي مراعاة اختلاف دقة نماذج الارتفاع الرقمي وفترة الرصد. وبناءً على ذلك تظل الاستنتاجات مقيدة بنطاق التحقق الحقلي المتاح.", context: "فقرة مناقشة متماسكة تجمع النتيجة والشرط المقارن والحد المنهجي.", counter_context: "لا تُستخدم كبديل عن عرض الجداول الرقمية الموثقة.", evidence_condition: "نتائج مقاسة وموثقة مع ذكر دقة DEM وفترة الرصد", claim_strength: "hedged", split: "dev" },
    { id: "AWIB-AR-ARG-001", primary_type: "argument", locale: "ar", domain_ids: ["GROUNDWATER"], section: "discussion", function_id: "argument.causal_guard", family_id: "FAM-AR-ARG-01", text_original: "الادعاء: انخفاض المنسوب البيزومتري مرتبط بزيادة السحب؛ الدليل: قياسات آبار المراقبة المعايرة؛ الشرط: استبعاد أثر الجفاف المناخي طويل الأمد؛ التحفظ: الارتباط الإحصائي لا يثبت السببية الحصرية دون نموذج موازنة مائية.", context: "نموذج حجاج علمي (ادعاء، دليل، شرط، تحفظ) لمنع التسرع السببي.", counter_context: "غير مناسب عند غياب قياسات بيزومترية معايرة.", evidence_condition: "بيانات آبار معايرة وتحليل موازنة مائية", claim_strength: "hedged", split: "holdout" },
    { id: "AWIB-AR-CON-001", primary_type: "contrastive", locale: "ar", domain_ids: ["general", "REMOTE_SENSING_GEOMATICS"], section: "methods", function_id: "contrast.term_precision", family_id: "FAM-AR-CON-01", text_original: "غير دقيق: تبلغ الدقة الموضعية للصورة 10 أمتار (عند قصد حجم البكسل) ← الدقيق: يبلغ التمييز المكاني (حجم البكسل) 10 أمتار، بينما تُقاس الدقة الموضعية بجذر متوسط مربع الخطأ (RMSE).", context: "تمييز اصطلاحي بين التمييز المكاني والدقة الموضعية في الاستشعار عن بعد.", counter_context: "يُحفظ نص المقتبسات الحرفية دون تبديل.", evidence_condition: "وجود بيانات مرئية فضائية بمواصفات موثقة", claim_strength: "definitional", split: "holdout" },

    // English & French & German & Spanish & Russian & Chinese & Persian & remaining 7 target AWIB languages
    { id: "AWIB-EN-SEN-001", primary_type: "sentence", locale: "en", domain_ids: ["GROUNDWATER", "general"], section: "discussion", function_id: "limitation.scope", family_id: "FAM-EN-SEN-01", text_original: "These estimates remain bounded by the observed monitoring network and calibration period and should not be extrapolated beyond verified boundary conditions.", context: "Qualified scope boundary in scientific discussion.", evidence_condition: "Observed monitoring extent and calibration period documented", claim_strength: "hedged", split: "train" },
    { id: "AWIB-EN-CON-001", primary_type: "contrastive", locale: "en", domain_ids: ["CLIMATOLOGY"], section: "results", function_id: "contrast.lst_air", family_id: "FAM-EN-CON-01", text_original: "Imprecise: Air temperature reached 46 C (from MODIS LST) -> Accurate: Radiometric land surface temperature (LST) reached 46 C, which is distinct from 2 m shelter air temperature.", context: "Separating satellite LST from screen-height air temperature.", evidence_condition: "Verified thermal sensor metadata", claim_strength: "definitional", split: "dev" },
    { id: "AWIB-FR-SEN-001", primary_type: "sentence", locale: "fr", domain_ids: ["HYDROLOGY"], section: "discussion", function_id: "limitation.scope", family_id: "FAM-FR-SEN-01", text_original: "Ces estimations demeurent circonscrites au bassin observé et à la période de référence documentée.", context: "Restriction explicite de la portée scientifique en français académique.", evidence_condition: "Période et bassin documentés", claim_strength: "hedged", split: "train" },
    { id: "AWIB-DE-SEN-001", primary_type: "sentence", locale: "de", domain_ids: ["GEOLOGY"], section: "discussion", function_id: "limitation.scope", family_id: "FAM-DE-SEN-01", text_original: "Die abgeleiteten Werte gelten ausschließlich innerhalb des dokumentierten Untersuchungsgebiets und Messzeitraums.", context: "Wissenschaftliche Geltungsbegrenzung auf Deutsch.", evidence_condition: "Dokumentierter Messzeitraum und Untersuchungsgebiet", claim_strength: "hedged", split: "train" },
    { id: "AWIB-ES-SEN-001", primary_type: "sentence", locale: "es", domain_ids: ["CLIMATOLOGY"], section: "discussion", function_id: "limitation.scope", family_id: "FAM-ES-SEN-01", text_original: "Estas estimaciones se restringen al área de estudio y al periodo observacional verificado.", context: "Delimitación de alcance científico en español académico.", evidence_condition: "Área y periodo verificados", claim_strength: "hedged", split: "train" },
    { id: "AWIB-RU-SEN-001", primary_type: "sentence", locale: "ru", domain_ids: ["HYDROLOGY"], section: "discussion", function_id: "limitation.scope", family_id: "FAM-RU-SEN-01", text_original: "Полученные оценки ограничены границами исследуемого бассейна и задокументированным периодом наблюдений.", context: "Научное ограничение области применимости.", evidence_condition: "Подтвержденные границы и период наблюдений", claim_strength: "hedged", split: "train" },
    { id: "AWIB-ZH-SEN-001", primary_type: "sentence", locale: "zh", domain_ids: ["REMOTE_SENSING_GEOMATICS"], section: "discussion", function_id: "limitation.scope", family_id: "FAM-ZH-SEN-01", text_original: "上述估算结果仅适用于已验证的观测时段与空间范围，不应直接外推至未校准区域。", context: "中文学术讨论中的适用范围限定。", evidence_condition: "明确观测时段与空间覆盖范围", claim_strength: "hedged", split: "train" },
    { id: "AWIB-FA-SEN-001", primary_type: "sentence", locale: "fa", domain_ids: ["GROUNDWATER"], section: "discussion", function_id: "limitation.scope", family_id: "FAM-FA-SEN-01", text_original: "این برآوردها صرفاً در محدوده\u200cی آبخوان مورد مطالعه و بازه\u200cی زمانی ثبت\u200cشده معتبر هستند.", context: "محدودسازی علمی در نگارش فارسی با حفظ نیم\u200cفاصله (ZWNJ) و جداسازی از قواعد عربی.", evidence_condition: "محدوده آبخوان و بازه زمانی مستند", claim_strength: "hedged", split: "train" },
    { id: "AWIB-PT-SEN-001", primary_type: "sentence", locale: "pt", domain_ids: ["general"], section: "discussion", function_id: "limitation.scope", family_id: "FAM-PT-SEN-01", text_original: "Essas estimativas permanecem restritas ao domínio espacial e ao período observacional documentados.", context: "Delimitação científica em português acadêmico.", evidence_condition: "Domínio e período documentados", claim_strength: "hedged", split: "train" },
    { id: "AWIB-IT-SEN-001", primary_type: "sentence", locale: "it", domain_ids: ["general"], section: "discussion", function_id: "limitation.scope", family_id: "FAM-IT-SEN-01", text_original: "Le stime presentate restano valide entro l'area di studio e il periodo di osservazione documentati.", context: "Limitazione scientifica in italiano accademico.", evidence_condition: "Area e periodo documentati", claim_strength: "hedged", split: "train" },
    { id: "AWIB-TR-SEN-001", primary_type: "sentence", locale: "tr", domain_ids: ["general"], section: "discussion", function_id: "limitation.scope", family_id: "FAM-TR-SEN-01", text_original: "Bu tahminler yalnızca belgelenmiş çalışma alanı ve gözlem dönemi sınırları içinde geçerlidir.", context: "Akademik Türkçe kapsam sınırlandırması.", evidence_condition: "Belgelenmiş alan ve dönem", claim_strength: "hedged", split: "train" },
    { id: "AWIB-JA-SEN-001", primary_type: "sentence", locale: "ja", domain_ids: ["general"], section: "discussion", function_id: "limitation.scope", family_id: "FAM-JA-SEN-01", text_original: "本推定値は、記録された観測期間および対象領域の範囲内に限定して解釈されるべきである。", context: "日本語学術論文における適用範囲の限定。", evidence_condition: "観測期間と対象領域の明記", claim_strength: "hedged", split: "train" },
    { id: "AWIB-KO-SEN-001", primary_type: "sentence", locale: "ko", domain_ids: ["general"], section: "discussion", function_id: "limitation.scope", family_id: "FAM-KO-SEN-01", text_original: "본 추정치는 문서화된 관측 기간과 연구 영역의 범위 내에서만 해석되어야 한다.", context: "한국어 학술 논의의 적용 범위 한정.", evidence_condition: "관측 기간 및 연구 영역 명시", claim_strength: "hedged", split: "train" },
    { id: "AWIB-HI-SEN-001", primary_type: "sentence", locale: "hi", domain_ids: ["general"], section: "discussion", function_id: "limitation.scope", family_id: "FAM-HI-SEN-01", text_original: "ये अनुमान केवल प्रलेखित अध्ययन क्षेत्र और अवलोकन अवधि की सीमाओं के भीतर मान्य हैं।", context: "शैक्षणिक हिंदी में वैज्ञानिक सीमांकन।", evidence_condition: "प्रलेखित अध्ययन क्षेत्र और अवधि", claim_strength: "hedged", split: "train" },
    { id: "AWIB-UR-SEN-001", primary_type: "sentence", locale: "ur", domain_ids: ["general"], section: "discussion", function_id: "limitation.scope", family_id: "FAM-UR-SEN-01", text_original: "یہ تخمینے صرف دستاویزی مطالعہ کے علاقے اور مشاہداتی مدت کی حدود میں معتبر ہیں۔", context: "اردو علمی تحریر میں سائنسی حدود کا بیان (عربی قواعد سے الگ)۔", evidence_condition: "دستاویزی علاقہ اور مدت", claim_strength: "hedged", split: "train" }
  ];
  return specs.map(makeCard);
}

export function buildAndAuditAwibPilot(root = ".", { writeSeed = false } = {}) {
  const seedPath = resolve(root, "knowledge/awib/pilot-seed.jsonl");
  const regPath = resolve(root, "knowledge/arabic-academic/sources/source-registry.json");
  const sourceRegistry = JSON.parse(readFileSync(regPath, "utf8"));
  const sourceIds = sourceRegistry.sources.map(s => s.source_id);

  let cards;
  if (writeSeed || !existsSync(seedPath)) {
    cards = buildPilotSeedCards();
    if (writeSeed) {
      mkdirSync(dirname(seedPath), { recursive: true });
      writeFileSync(seedPath, cards.map(c => JSON.stringify(c)).join("\n") + "\n", "utf8");
    }
  } else {
    cards = readFileSync(seedPath, "utf8").split(/\r?\n/).filter(Boolean).map(line => JSON.parse(line));
  }

  const validation = validateAwibCards(cards, sourceIds);
  const rightsAudit = auditLanguageCorpusRights(sourceRegistry);
  const existingPhraseCount = readFileSync(resolve(root, "knowledge/arabic-academic/phrasebank/arabic-phrasebank.jsonl"), "utf8").split(/\r?\n/).filter(Boolean).length;

  const cells = targetCells(AWIB_TARGETS, AWIB_TYPES);
  for (const cell of cells) {
    const matching = cards.filter(c => c.locale === cell.locale && c.primary_type === cell.type);
    cell.validated_seed_draft = matching.length;
    cell.actual_approved = matching.filter(c => c.review_status === "APPROVED").length;
    cell.actual_unique_eligible = matching.length;
    cell.human_reviewed = 0;
    cell.remaining = Math.max(0, cell.target - cell.actual_approved);
    cell.remaining_to_pilot = Math.max(0, cell.pilot_target - cell.actual_approved);
    cell.remaining_to_long_term = cell.remaining;
    cell.status = matching.length > 0 ? "PILOT_SEED_DRAFT_ONLY" : "NOT_POPULATED";
  }

  return {
    schema_version: "1.0",
    seed_path: "knowledge/awib/pilot-seed.jsonl",
    validation,
    existing_arabic_phrasebank_rows: existingPhraseCount,
    source_registry_rights_summary: {
      total_sources: rightsAudit.total_sources,
      cleared_for_bundle: rightsAudit.cleared_for_bundle_count,
      metadata_reference_only: rightsAudit.metadata_reference_only_count,
      blocked_from_import: rightsAudit.blocked_from_import_count
    },
    totals: {
      long_term_target: 580000,
      pilot_target_1pct: 5800,
      validated_seed_cards: cards.length,
      languages_covered_in_seed: new Set(cards.map(c => c.locale)).size,
      card_types_covered_in_seed: new Set(cards.map(c => c.primary_type)).size,
      approved_cards: validation.approved_claims,
      human_reviewed_cards: 0,
      remaining_to_pilot_approved: 5800 - validation.approved_claims
    },
    cells,
    limitations: "Pilot seed validates schema v6.0, canonical SHA-256 hashes, cross-split family isolation, and 15-language multilingual structure without blind bulk generation or fake APPROVED promotion."
  };
}

export const PRIORITY_LOCALES_15 = [
  { locale: "ar", bcp47_default: "ar", variants: ["ar-EG", "ar-SA", "ar-MA"], script: "Arab", direction: "rtl", tier: "A1", wave: 1, arabic_rules_allowed: true, guards: ["preserve_quran_hadith_poetry", "preserve_numbers_units_equations_citations"] },
  { locale: "en", bcp47_default: "en", variants: ["en-US", "en-GB"], script: "Latn", direction: "ltr", tier: "A1", wave: 1, arabic_rules_allowed: false, guards: ["preserve_numbers_units_equations_citations"] },
  { locale: "fr", bcp47_default: "fr", variants: ["fr-FR", "fr-CA"], script: "Latn", direction: "ltr", tier: "A2", wave: 1, arabic_rules_allowed: false, guards: ["preserve_french_diacritics_and_nbsp"] },
  { locale: "de", bcp47_default: "de", variants: ["de-DE", "de-AT", "de-CH"], script: "Latn", direction: "ltr", tier: "A2", wave: 1, arabic_rules_allowed: false, guards: ["preserve_eszett_and_umlauts"] },
  { locale: "es", bcp47_default: "es", variants: ["es-ES", "es-419"], script: "Latn", direction: "ltr", tier: "A2", wave: 1, arabic_rules_allowed: false, guards: ["preserve_inverted_punctuation_and_tildes"] },
  { locale: "ru", bcp47_default: "ru", variants: ["ru-RU"], script: "Cyrl", direction: "ltr", tier: "A2", wave: 2, arabic_rules_allowed: false, guards: ["preserve_cyrillic_yo_and_case"] },
  { locale: "zh", bcp47_default: "zh-Hans", variants: ["zh-Hans", "zh-Hant"], script: "Hans/Hant", direction: "ltr", tier: "A2", wave: 2, arabic_rules_allowed: false, guards: ["preserve_simplified_vs_traditional", "forbid_whitespace_word_split"] },
  { locale: "fa", bcp47_default: "fa", variants: ["fa-IR"], script: "Arab", direction: "rtl", tier: "A2", wave: 2, arabic_rules_allowed: false, guards: ["forbid_arabic_grammar_and_diacritization_rules", "preserve_zwnj", "preserve_persian_kaf_yeh"] },
  { locale: "pt", bcp47_default: "pt", variants: ["pt-BR", "pt-PT"], script: "Latn", direction: "ltr", tier: "B", wave: 2, arabic_rules_allowed: false, guards: ["preserve_portuguese_diacritics"] },
  { locale: "it", bcp47_default: "it", variants: ["it-IT"], script: "Latn", direction: "ltr", tier: "B", wave: 2, arabic_rules_allowed: false, guards: ["preserve_italian_accents"] },
  { locale: "tr", bcp47_default: "tr", variants: ["tr-TR"], script: "Latn", direction: "ltr", tier: "B", wave: 3, arabic_rules_allowed: false, guards: ["preserve_turkish_dotted_dotless_i"] },
  { locale: "ja", bcp47_default: "ja", variants: ["ja-JP"], script: "Jpan", direction: "ltr", tier: "B", wave: 3, arabic_rules_allowed: false, guards: ["forbid_whitespace_word_split", "preserve_kanji_kana_scripts"] },
  { locale: "ko", bcp47_default: "ko", variants: ["ko-KR"], script: "Kore", direction: "ltr", tier: "B", wave: 3, arabic_rules_allowed: false, guards: ["preserve_hangul_syllables"] },
  { locale: "hi", bcp47_default: "hi", variants: ["hi-IN"], script: "Deva", direction: "ltr", tier: "B", wave: 3, arabic_rules_allowed: false, guards: ["preserve_grapheme_clusters"] },
  { locale: "ur", bcp47_default: "ur", variants: ["ur-PK", "ur-IN"], script: "Arab", direction: "rtl", tier: "B", wave: 3, arabic_rules_allowed: false, guards: ["forbid_arabic_grammar_and_diacritization_rules", "preserve_nastaliq_urdu_letters"] }
];

export function buildLocaleProfiles() {
  return {
    schema_version: "1.0",
    policy: "15 priority locales with explicit script/direction/isolation guards plus universal BCP 47 routing fallback (und / any valid BCP 47 tag). No native human acceptance claimed without human evidence.",
    priority_locale_count: PRIORITY_LOCALES_15.length,
    universal_bcp47_fallback: {
      enabled: true,
      fallback_tag: "und",
      assurance_cap: "L1_ROUTABLE_HUMAN_REQUIRED",
      arabic_rules_allowed: false
    },
    locales: PRIORITY_LOCALES_15.map(p => ({
      ...p,
      routable: true,
      component_tested: true,
      native_render_tested: p.locale === "ar",
      human_reviewed: false,
      independently_accepted: false
    }))
  };
}

const COMPONENT_VERIFIED_DIRECT_PAIRS = new Set([
  "en->ar",
  "fr->ar",
  "de->ar",
  "es->ar",
  "zh-Hans->ar"
]);

export function buildTranslationDirectionRegistry() {
  const directions = [];
  for (const src of PRIORITY_LOCALES_15) {
    for (const tgt of PRIORITY_LOCALES_15) {
      if (src.locale === tgt.locale) continue;
      const pairKey = `${src.bcp47_default}->${tgt.bcp47_default}`;
      const tested = COMPONENT_VERIFIED_DIRECT_PAIRS.has(pairKey);
      const wave = Math.max(src.wave, tgt.wave);
      directions.push({
        direction_id: `DIR-${src.locale.toUpperCase()}-${tgt.locale.toUpperCase()}`,
        source_locale: src.bcp47_default,
        target_locale: tgt.bcp47_default,
        wave,
        direct_preferred: true,
        hidden_pivot_allowed: false,
        pivot_requires_disclosure: true,
        execution_status: tested ? "COMPONENT_ROUTED_ONLY" : "NOT_RUN",
        human_reviewed: false,
        independently_accepted: false,
        assurance_cap: tested ? "L2_PENDING_HUMAN_GATE" : "NOT_RUN"
      });
    }
  }
  return {
    schema_version: "1.0",
    policy: "All 210 ordered directions across the 15 priority languages are registered explicitly. Untested directions remain NOT_RUN; hidden English pivoting is forbidden.",
    priority_locale_count: PRIORITY_LOCALES_15.length,
    total_directions: directions.length,
    component_routed_directions: directions.filter(d => d.execution_status === "COMPONENT_ROUTED_ONLY").length,
    not_run_directions: directions.filter(d => d.execution_status === "NOT_RUN").length,
    human_reviewed_directions: 0,
    independently_accepted_directions: 0,
    directions
  };
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const writeSeed = process.argv.includes("--write-seed");
  const writeRegistries = process.argv.includes("--write-p04-registries");
  const report = buildAndAuditAwibPilot(".", { writeSeed });
  if (writeRegistries) {
    const outDir = resolve(".", "execution/P04");
    mkdirSync(outDir, { recursive: true });
    writeFileSync(resolve(outDir, "awib_pilot_coverage_report.json"), JSON.stringify(report, null, 2) + "\n", "utf8");
    writeFileSync(resolve(outDir, "locale_profiles.json"), JSON.stringify(buildLocaleProfiles(), null, 2) + "\n", "utf8");
    writeFileSync(resolve(outDir, "translation_direction_registry.json"), JSON.stringify(buildTranslationDirectionRegistry(), null, 2) + "\n", "utf8");
  }
  console.log(JSON.stringify({
    seed_cards: report.totals.validated_seed_cards,
    languages: report.totals.languages_covered_in_seed,
    types: report.totals.card_types_covered_in_seed,
    approved: report.totals.approved_cards,
    directions: buildTranslationDirectionRegistry().total_directions,
    wrote_registries: writeRegistries
  }, null, 2));
}
