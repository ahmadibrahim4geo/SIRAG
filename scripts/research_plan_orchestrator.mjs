/**
 * Mode P Researcher Path Orchestrator, Literature Matrix & Analysis-Claim-Gate
 * SIRAG V4.1 Phases 18-20 (T6.1 N11, T6.4 N19, §21-§21.1).
 */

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
 * Flags any empirical sentence lacking a matching claim_id/result_id/passage anchor as UNSUPPORTED_DRAFT.
 */
export function enforceAnalysisClaimGate(paragraphs, { claims_ledger = [], results_ledger = [] } = {}) {
  if (!Array.isArray(paragraphs)) throw new Error("paragraphs array required");
  const validClaims = new Set(claims_ledger.filter(c => c.verified === true).map(c => c.claim_id));
  const validResults = new Set(results_ledger.filter(r => r.qa_status === "PASS").map(r => r.result_id));

  const checked = [];
  let unsupportedCount = 0;

  for (let i = 0; i < paragraphs.length; i++) {
    const p = typeof paragraphs[i] === "string" ? { text: paragraphs[i], claim_ids: [], result_ids: [] } : paragraphs[i];
    const hasEmpiricalCue = /\d+|%|ارتف|انخفض|سجلت|بلغت|أظهر|تتركز|correlation|significant|rmse|p\s*[<>=]/iu.test(p.text || "");
    const cIds = (p.claim_ids || []).filter(id => validClaims.has(id));
    const rIds = (p.result_ids || []).filter(id => validResults.has(id));

    if (hasEmpiricalCue && cIds.length === 0 && rIds.length === 0) {
      unsupportedCount++;
      checked.push({
        paragraph_index: i,
        status: "UNSUPPORTED_DRAFT",
        text: p.text,
        reason: "Empirical assertion lacks a verified claim_id or QA-passed result_id; blocked from causal/quantitative final release."
      });
    } else {
      checked.push({
        paragraph_index: i,
        status: "GROUNDED",
        verified_claim_ids: cIds,
        verified_result_ids: rIds
      });
    }
  }

  return {
    status: unsupportedCount > 0 ? "CLAIM_GATE_BLOCKED" : "CLAIM_GATE_PASSED",
    total_paragraphs: paragraphs.length,
    unsupported_count: unsupportedCount,
    paragraphs: checked
  };
}
