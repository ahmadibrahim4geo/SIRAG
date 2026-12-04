/**
 * Academic Advisor & Comparative Phrasing Engine (SIRAG V4.1 Phase 17 / Role A §20).
 * Answers linguistic doubts neutrally, separates grammar from permissible variants and preferences,
 * compares formulations against evidence bounds, and never cites dictionaries to prove literature scarcity.
 */

import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

let CACHE = null;
function getAdvisorData() {
  if (!CACHE) {
    CACHE = {
      disputed: JSON.parse(readFileSync(path.join(ROOT, "knowledge/arabic-academic/grammar/disputed-variants.json"), "utf8")).variants,
      concepts: readFileSync(path.join(ROOT, "knowledge/arabic-academic/terminology/concepts.jsonl"), "utf8").split(/\r?\n/u).filter(Boolean).map(l => JSON.parse(l))
    };
  }
  return CACHE;
}

/**
 * Evaluate two candidate academic formulations side by side (semantic impact, grammar correctness, evidence boundary).
 */
export function compareFormulations(optionA, optionB, { evidence_state = "partial", design = "observational", context = "" } = {}) {
  if (!optionA || !optionB) throw new Error("Both optionA and optionB formulations required");
  const data = getAdvisorData();

  // Check if comparison triggers a known disputed/permissible grammar pair
  for (const dv of data.disputed) {
    const matchA = dv.forms.some(f => optionA.includes(f) || f.includes(optionA.trim()));
    const matchB = dv.forms.some(f => optionB.includes(f) || f.includes(optionB.trim()));
    if (matchA && matchB) {
      return {
        status: "ADVISORY_COMPARISON_READY",
        verdict: dv.id === "VAR-NADIRAN-FREQUENCY" ? "LEXICAL_VS_EMPIRICAL_BOUNDARY" : dv.status,
        both_grammatically_acceptable: true,
        auto_replace: false,
        explanation_ar: dv.rule_note,
        guidance: "كلا التعبيرين مقبول وفق المراجع النحوية؛ الترجيح يعتمد على دليل المؤسسة والاتساق الداخلي في الرسالة.",
        source_ids: dv.source_ids
      };
    }
  }

  // Check scientific strength calibration (e.g. association vs causal effect)
  const causalRx = /(?:سبب|تسب[ّ]?ب|أدى\s+.*?\s+إلى|أدى إلى|أنتج|causes|proves)/iu;
  const assocRx = /(?:ارتبط|تزامن|ترافق|associated|correlated)/iu;
  const aCausal = causalRx.test(optionA);
  const bCausal = causalRx.test(optionB);

  if (aCausal !== bCausal && design === "observational") {
    const safer = aCausal ? optionB : optionA;
    const riskier = aCausal ? optionA : optionB;
    return {
      status: "ADVISORY_COMPARISON_READY",
      verdict: "EVIDENCE_CALIBRATION_DIFFERENCE",
      preferred_for_evidence: safer,
      risky_overclaim: riskier,
      explanation_ar: "التعبير السببي («أدى إلى / تسبّب») يتطلب تصميمًا سببيًا ضابطًا؛ أما في التصاميم الرصدية والارتباطية فيُفضّل التعبير المقيّد («ارتبط / تزامن») حفظًا لحدود الدليل.",
      source_ids: ["WR02", "WR15"]
    };
  }

  if (/نادرًا|قليلًا/u.test(optionA + " " + optionB)) {
    return {
      status: "ADVISORY_COMPARISON_READY",
      verdict: "LEXICAL_VS_EMPIRICAL_BOUNDARY",
      both_grammatically_acceptable: true,
      explanation_ar: "اللفظان فصيحان لغويًا؛ ولا يحسم المعجم دعوى ندرة الدراسات بل يتوقف الحكم على حصر قواعد البيانات والفترة وأعداد الفرز. لا تستبدل «نادرًا» بـ«قليلًا» تلقائيًا.",
      source_ids: ["WR02"]
    };
  }

  return {
    status: "ADVISORY_COMPARISON_READY",
    verdict: "CONTEXTUAL_NUANCE",
    option_a: optionA,
    option_b: optionB,
    explanation_ar: "ينبغي مقارنة الدقة الدلالية والوحدة والمطابقة للمعنى الأصلي قبل ترجيح إحدى الصياغتين بحسب دليل المؤسسة.",
    source_ids: ["AR01"]
  };
}

/**
 * Answer a bilingual geospatial term clarification question grounded in concepts.jsonl.
 */
export function adviseTerminologyQuestion(queryTerm) {
  const q = String(queryTerm || "").trim().toLowerCase();
  const matches = getAdvisorData().concepts.filter(c =>
    c.en_term.toLowerCase().includes(q) || c.ar_preferred.includes(queryTerm) ||
    (c.ar_accepted_variants || []).some(v => v.includes(queryTerm))
  );
  if (!matches.length) {
    return { status: "NOT_IN_CONCEPT_BANK", query: queryTerm, recommendation: "Provide domain context and institutional reference before locking term." };
  }
  return { status: "CONCEPT_ADVICE_READY", query: queryTerm, entries: matches.slice(0, 5) };
}
