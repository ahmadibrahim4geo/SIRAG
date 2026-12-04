/**
 * Academic Examiner & Discussant Engine (SIRAG V4.1 Phase 24 / Role E §24).
 * Implements Argument Map construction, 12-lens examination critiques (E1..E6),
 * single-question-per-turn Viva evaluator (Q01-Q60), R+E deduplicated reconciliation,
 * and strict prohibition on official grading verdicts or fabricated defenses.
 */

import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { buildDocumentMap, runMultiLayerReview } from "./document-map.mjs";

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

const LENS_BY_SUBTYPE = {
  "WP-04": "E-RHET",
  "WP-06": "E-CONTR",
  "WP-09": "E-GEO",
  "WP-10": "E-METH",
  "WP-01": "E-EVID",
  "WP-02": "E-LIT",
  "WP-03": "E-LIT",
  "WP-05": "E-GEO",
  "WP-08": "E-STRUCT",
  "MISSING_METHOD_SECTION": "E-STRUCT",
  "NUMERIC_INCONSISTENCY": "E-STAT"
};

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
  return {
    document_sha256: docMap.document_sha256,
    sections_present: [...secs],
    objectives_declared: docMap.objectives,
    table_mentions: docMap.table_mentions,
    figure_mentions: docMap.figure_mentions,
    alignment_gaps: gaps
  };
}

/**
 * Execute simulated Academic Examiner critique (E1..E6) anchored strictly to document locators.
 */
export function runExaminerCritique(input, { mode = "E1_PRE_EXAM_REVIEW", attached_tables = [], attached_files = [], committee_remarks = [] } = {}) {
  const argMap = buildArgumentMap(input);
  const bank = getExaminerBank();
  const baseReview = runMultiLayerReview(input, { layers: ["L1", "L2", "L3", "L4", "L5"], max_per_round: 50 });

  const majorObjections = [];
  const missingArtifacts = [];

  // Check if text mentions an unattached Table or Appendix (E-S09 compliance: never judge absent file!)
  const docMap = buildDocumentMap(input);
  for (const p of docMap.paragraphs) {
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
  }

  for (const f of baseReview.all_findings) {
    const lens = LENS_BY_SUBTYPE[f.subtype] || (f.layer === "L1" ? "E-LANG" : f.layer === "L2" ? "E-RHET" : "E-EVID");
    const matchedQ = bank.questions.find(q => q.lens === lens) || bank.questions[0];
    majorObjections.push({
      objection_id: `EX-${majorObjections.length + 1}`,
      source_finding_id: f.id,
      lens,
      locator: f.location.locator,
      quote: f.quote,
      objection_summary: f.why || f.proposal?.text,
      examiner_question: matchedQ.question_ar,
      question_id: matchedQ.qid,
      required_evidence: matchedQ.evidence_required,
      severity: f.severity
    });
  }

  // Separate real committee remarks cleanly from internal simulation (E-S07)
  const externalCommitteeLog = committee_remarks.map((c, idx) => ({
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
    document_sha256: argMap.document_sha256,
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
export function evaluateVivaAnswer({ qid, answer_text, manuscript_text = "" }) {
  const bank = getExaminerBank();
  const qObj = bank.questions.find(q => q.qid === qid) || bank.questions[0];
  const ans = String(answer_text || "").trim();
  const docNorm = String(manuscript_text || "").toLowerCase();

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

  const evidenceInManuscript = docNorm.includes("cross-validation") || docNorm.includes("crs") || docNorm.includes("جدول") || docNorm.includes("حصر") || docNorm.includes("epsg");
  const admitsLimitHonestly = /لم يتسن|قيد|حدود|نقر|didn't|limitation|scope/iu.test(ans);

  return {
    qid: qObj.qid,
    lens: qObj.lens,
    status: admitsLimitHonestly || evidenceInManuscript ? "DEFENSE_GROUNDED_PASSABLE" : "FOLLOW_UP_NEEDED",
    assessment_ar: admitsLimitHonestly
      ? "إجابة أمينة تُقر بالقيد وتفصل ما نُفّذ عمّا يتطلب اختبارًا لاحقًا."
      : evidenceInManuscript
        ? "تتوافق الإجابة مبدئيًا مع وجود شواهد في المخطوطة، مع التثبت من موضعها الدقيق."
        : "الإجابة بحاجة إلى إسناد صريح بموضع جدول أو اختبار أو سجل بحث داخل الرسالة.",
    follow_up_question_ar: qObj.question_ar,
    required_evidence: qObj.evidence_required,
    simulated_examiner: true,
    official_verdict: false
  };
}

/**
 * Deduplicate R (multi-layer review) and E (examiner) findings on identical (locator, underlying defect) (G3 / E-S10).
 */
export function reconcileReviewAndExaminer(rOutput, eOutput) {
  const merged = [];
  const seen = new Map();

  for (const rf of rOutput.all_findings || []) {
    const key = `${rf.location?.locator || "doc"}::${rf.subtype}`;
    seen.set(key, {
      unified_id: `UNI-${merged.length + 1}`,
      locator: rf.location?.locator,
      subtype: rf.subtype,
      r_layer: rf.layer,
      e_lens: null,
      examiner_question: null,
      sources_contributing: ["R"],
      summary: rf.why || rf.proposal?.text,
      severity: rf.severity
    });
    merged.push(seen.get(key));
  }

  for (const ef of eOutput.major_objections || []) {
    // Extract subtype back from source_finding_id or match locator+summary
    const parts = String(ef.source_finding_id || "").split("-");
    const subtypeGuess = parts.slice(-1)[0];
    const match = merged.find(m => m.locator === ef.locator && (ef.source_finding_id && (m.subtype === subtypeGuess || ef.source_finding_id.includes(m.subtype))));
    if (match) {
      match.e_lens = ef.lens;
      match.examiner_question = ef.examiner_question;
      if (!match.sources_contributing.includes("E")) match.sources_contributing.push("E");
    } else {
      merged.push({
        unified_id: `UNI-${merged.length + 1}`,
        locator: ef.locator,
        subtype: ef.source_finding_id || ef.objection_id,
        r_layer: null,
        e_lens: ef.lens,
        examiner_question: ef.examiner_question,
        sources_contributing: ["E"],
        summary: ef.objection_summary,
        severity: ef.severity
      });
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
