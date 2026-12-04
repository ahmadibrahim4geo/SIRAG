/**
 * Mode P Researcher Path Orchestrator, Literature Matrix & Analysis-Claim-Gate
 * SIRAG V4.1 Phases 18-20 (T6.1 N11, T6.4 N19, §21-§21.1).
 */

import { verifyClaimSupport } from "./citation_integrity.mjs";

export const P_STAGE_GATES = [
  "intake",
  "title",
  "study_design",
  "outline",
  "literature",
  "methodology",
  "data",
  "analysis_claim_gate",
  "visuals",
  "writing",
  "abstract",
  "self_review",
  "assembly"
];

export const GAP_TYPES = new Set([
  "spatial",
  "temporal",
  "conceptual",
  "methodological",
  "data",
  "conflicting_evidence",
  "reporting_omission"
]);

/**
 * Create a gated Researcher Production Pipeline state tracking the 13 ordered Mode P checkpoints.
 */
export function createResearchPipeline({ topic, degree_level = "master", language = "ar", autonomy = "Guided", outline = [] } = {}) {
  if (!topic || typeof topic !== "string") throw new Error("Research topic required");
  return {
    pipeline_version: 1,
    topic,
    degree_level,
    language,
    autonomy,
    current_gate_index: 0,
    gates: P_STAGE_GATES.map((g, i) => ({
      gate: g,
      order: i + 1,
      status: i === 0 ? "IN_PROGRESS" : "PENDING",
      decision: null,
      evidence_ids: []
    })),
    outline,
    search_queries_log: [],
    literature_cards: [],
    claims_ledger: [],
    results_ledger: []
  };
}

export function advancePipelineGate(pipeline, gateName, { decision = "approved", evidence_ids = [] } = {}) {
  const idx = P_STAGE_GATES.indexOf(gateName);
  if (idx < 0) throw new Error(`Unknown Mode P gate: ${gateName}`);
  // Enforce sequential stage discipline before advancing later gates
  for (let i = 0; i < idx; i++) {
    if (pipeline.gates[i].status !== "COMPLETED") {
      throw new Error(`Cannot advance gate '${gateName}' while prior gate '${pipeline.gates[i].gate}' is ${pipeline.gates[i].status}`);
    }
  }
  const next = structuredClone(pipeline);
  next.gates[idx].status = "COMPLETED";
  next.gates[idx].decision = decision;
  next.gates[idx].evidence_ids = [...evidence_ids];
  if (idx + 1 < next.gates.length) {
    next.gates[idx + 1].status = "IN_PROGRESS";
    next.current_gate_index = idx + 1;
  }
  return next;
}

/**
 * Build an auditable bilingual Literature Strategy & Comparative Synthesis Matrix (Phase 19 / §21.1).
 */
export function buildLiteratureSynthesis({ search_queries = [], studies = [], declared_gaps = [] } = {}) {
  const searchWarnings = [];
  if (!Array.isArray(search_queries) || !search_queries.length) {
    searchWarnings.push("NO_DOCUMENTED_SEARCH_QUERIES: Cannot claim literature scarcity or priority without logged searches.");
  }

  const cardAudit = studies.map((st, idx) => {
    const access = st.access || "METADATA_ONLY";
    const canExtractMethodDetails = access === "FULL_TEXT" || access === "USER_PROVIDED";
    return {
      study_id: st.study_id || `LIT-${idx + 1}`,
      title: st.title,
      year: st.year,
      access,
      crs_or_resolution: canExtractMethodDetails ? (st.crs_or_resolution || "NOT_STATED") : "UNVERIFIED_ABSTRACT_ONLY",
      method: canExtractMethodDetails ? (st.method || "NOT_STATED") : "UNVERIFIED_ABSTRACT_ONLY",
      limitation: st.limitation || "NOT_DISCLOSED",
      citation_status: st.citation_status || "UNCHECKED"
    };
  });

  const validGaps = [];
  for (const g of declared_gaps) {
    if (!GAP_TYPES.has(g.gap_type)) throw new Error(`Unsupported gap type: ${g.gap_type}`);
    const narrowArtifact = !search_queries.length || search_queries.every(q => q.language === "en");
    validGaps.push({
      gap_id: g.gap_id,
      gap_type: g.gap_type,
      statement: g.statement,
      may_reflect_narrow_search: narrowArtifact,
      caveat: narrowArtifact ? "Gap may reflect English-only or incomplete retrieval coverage (exclude Arabic/non-indexed works warning)." : "Bounded by documented multi-source search ledger."
    });
  }

  return {
    status: cardAudit.length ? "SYNTHESIS_MATRIX_READY" : "NO_STUDIES_PROVIDED",
    search_queries_count: search_queries.length,
    full_text_count: cardAudit.filter(c => c.access === "FULL_TEXT" || c.access === "USER_PROVIDED").length,
    abstract_or_metadata_count: cardAudit.filter(c => c.access !== "FULL_TEXT" && c.access !== "USER_PROVIDED").length,
    warnings: searchWarnings,
    studies: cardAudit,
    gaps: validGaps
  };
}

/**
 * T6.1 (N11) & T6.4 (N19) Constrained Writing + Analysis-Claim-Gate Enforcer.
 * Check that the reviewed claim inventory is tied to exact sentences and declared evidence.
 * The final evidence audit separately observes actual files, values and scientific support.
 */
export function enforceAnalysisClaimGate(paragraphs, { claims_ledger = [], results_ledger = [] } = {}) {
  if (!Array.isArray(paragraphs)) throw new Error("paragraphs array required");
  const hasText = value => typeof value === "string" && value.trim().length > 0;
  const index = (rows, key) => {
    const entries = new Map();
    for (const row of rows) {
      if (!hasText(row?.[key]) || entries.has(row[key])) throw new Error(`Unique ${key} required`);
      entries.set(row[key], row);
    }
    return entries;
  };
  const claims = index(claims_ledger, "claim_id");
  const results = index(results_ledger, "result_id");
  const requiredQa = ["coverage", "resolution", "time", "comparability", "bias", "leakage", "uncertainty"];
  const resultHasQa = result => result?.qa_status === "PASS" && hasText(result.run_id)
    && hasText(result.result_locator) && /^[a-f0-9]{64}$/iu.test(result.artifact_sha256 ?? "")
    && requiredQa.every(key => {
      const check = result.review_checks?.[key];
      return (check?.status === "PASS" && hasText(check.evidence_locator))
        || (check?.status === "NOT_APPLICABLE" && hasText(check.reason));
    });
  const segmenter = new Intl.Segmenter("ar", { granularity: "sentence" });
  const empiricalCue = /\p{N}|[%٪]|ارتف|انخفض|سجلت|بلغت|أظهر|تتركز|ارتبط|ارتباط|سبّ?ب|correlation|significant|rmse|p\s*[<>=]/iu;

  const checked = [];
  let unsupportedCount = 0;

  for (let i = 0; i < paragraphs.length; i++) {
    const p = typeof paragraphs[i] === "string" ? { text: paragraphs[i] } : paragraphs[i];
    if (!hasText(p?.text)) throw new Error("Actual non-empty paragraph text required");
    const sentences = new Set([...segmenter.segment(p.text)].map(({ segment }) => segment.trim()));
    const cIds = p.claim_ids ?? [];
    const rIds = p.result_ids ?? [];
    if (!Array.isArray(cIds) || !Array.isArray(rIds)) throw new Error("Claim and result ID arrays required");
    const issues = [];
    if (p.claim_inventory_reviewed !== true) issues.push("CLAIM_INVENTORY_NOT_REVIEWED");
    const covered = new Set();
    const verifiedClaims = [];
    const verifiedResults = [];
    for (const id of cIds) {
      const claim = claims.get(id);
      if (!sentences.has(claim?.exact_claim) || verifyClaimSupport(claim.exact_claim, claim.evidence).status !== "SUPPORTED") {
        issues.push(`CLAIM_EVIDENCE_REQUIRED:${id}`);
        continue;
      }
      covered.add(claim.exact_claim);
      verifiedClaims.push(id);
    }
    for (const id of rIds) {
      const result = results.get(id);
      if (!sentences.has(result?.exact_claim) || !resultHasQa(result)) {
        issues.push(`ANALYSIS_QA_EVIDENCE_REQUIRED:${id}`);
        continue;
      }
      covered.add(result.exact_claim);
      verifiedResults.push(id);
    }
    const uncovered = [...sentences].filter(sentence => empiricalCue.test(sentence) && !covered.has(sentence));
    if (uncovered.length) issues.push("EMPIRICAL_SENTENCE_WITHOUT_MATCH");

    if (issues.length) {
      unsupportedCount++;
      checked.push({
        paragraph_index: i,
        status: "UNSUPPORTED_DRAFT",
        text: p.text,
        issues,
        uncovered_sentences: uncovered
      });
    } else {
      checked.push({
        paragraph_index: i,
        status: "EVIDENCE_DECLARATIONS_COMPLETE",
        verified_claim_ids: verifiedClaims,
        verified_result_ids: verifiedResults
      });
    }
  }

  return {
    status: unsupportedCount > 0 ? "CLAIM_GATE_BLOCKED" : "CLAIM_GATE_PASSED",
    total_paragraphs: paragraphs.length,
    unsupported_count: unsupportedCount,
    scientific_acceptance: "NOT_RUN",
    paragraphs: checked
  };
}
