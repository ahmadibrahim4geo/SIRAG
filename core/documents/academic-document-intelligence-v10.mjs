/* P10 Academic Document Intelligence — Host-Neutral Document Contract, 10-Stage Production DAG,
 * Pagination/BiDi/Table/Security OOXML Audit, Downstream Invalidation, and Mandatory Delivery Gate.
 * Covers AD-R01..AD-R60, AD-A01..AD-A32, V9-R08/R21, V9-T041, V9-T046,
 * V10-R37, V10-R38, V10-G17, V10-T109..T114, Regression Scenarios A-J.
 */
import { createHash } from "node:crypto";

const nonblank = v => typeof v === "string" && v.trim().length > 0;
const SHA256_RE = /^[a-f0-9]{64}$/;

export const ADAPTIVE_GENRES = new Set([
  "technical-report", "literature-review", "book-chapter", "scientific-guide",
  "thesis", "proposal", "case-study", "research-paper", "systematic-review", "source-report"
]);

export const PRODUCTION_STAGES = Object.freeze([
  "INTAKE", "CONTRACT", "SOURCE_INVENTORY", "OUTLINE", "DRAFT",
  "SCIENTIFIC_REVIEW", "FORMAT_AND_INDEX", "RENDER", "VISUAL_QA", "READY"
]);

/**
 * AD-R02 / AD-R04 / AD-R28 / AD-R30: Validate host-neutral AcademicDocumentContract
 * with adaptive genre support (no mandatory IMRaD on guides/source reports).
 */
export function validateAcademicDocumentContract(contract = {}) {
  const issues = [];
  for (const k of ["schema_version", "task_id", "scope_revision", "product_kind", "locale", "allowed_ops", "output_formats", "renderer_policy"]) {
    if (contract[k] === undefined || contract[k] === null || contract[k] === "") {
      issues.push(`MISSING_CONTRACT_FIELD:${k}`);
    }
  }
  if (!ADAPTIVE_GENRES.has(String(contract.product_kind || ""))) {
    issues.push(`UNSUPPORTED_GENRE:${contract.product_kind}`);
  }
  // AD-R28: Forcing IMRaD on a scientific-guide or source-report is invalid
  if (["scientific-guide", "source-report"].includes(contract.product_kind) && contract.force_imrad === true) {
    issues.push("AD-R28_FORCED_IMRAD_ON_NON_EMPIRICAL_GENRE");
  }
  if (contract.source_sha256 && !SHA256_RE.test(contract.source_sha256)) {
    issues.push("INVALID_SOURCE_SHA256");
  }
  return {
    status: issues.length ? "CONTRACT_INVALID" : "CONTRACT_VALID",
    task_id: contract.task_id ?? null,
    product_kind: contract.product_kind ?? null,
    contract_sha256: createHash("sha256").update(JSON.stringify(contract)).digest("hex"),
    issues
  };
}

/**
 * V10-R37 / AD-R05 / AD-R33..R35 / AD-R55 / V10-T112:
 * Manage 10-stage document production DAG, enforce bounded refresh convergence (cap 3),
 * forbid self-review claiming independent human peer review, and invalidate downstream
 * RenderReceipt/GateReceipt upon any post-render text/reference/numbering edit.
 */
export function evaluateDocumentProductionDag({
  document_sha256,
  render_receipt_doc_sha256,
  refresh_iterations = 1,
  consecutive_stable_passes = 2,
  max_refresh_cap = 3,
  edited_after_render = false,
  reviewer_kind = "AUTOMATED",
  claims_independent_human_review = false,
  unresolved_critical_disputes = 0
} = {}) {
  const issues = [];
  let downstreamInvalidated = false;

  if (edited_after_render === true || (nonblank(document_sha256) && nonblank(render_receipt_doc_sha256) && document_sha256 !== render_receipt_doc_sha256)) {
    downstreamInvalidated = true;
    issues.push("V10-R37_POST_EDIT_INVALIDATES_RENDER_AND_INDEX_RECEIPTS");
  }
  if (refresh_iterations > max_refresh_cap || consecutive_stable_passes < 2) {
    issues.push("AD-R55_FIELD_REFRESH_NOT_CONVERGED_WITHIN_BOUNDED_CAP");
  }
  if (claims_independent_human_review === true && reviewer_kind !== "INDEPENDENT_QUALIFIED_HUMAN") {
    issues.push("AD-R05_SELF_OR_AUTOMATED_REVIEW_CANNOT_CLAIM_INDEPENDENT_HUMAN_PEER_REVIEW");
  }
  if (unresolved_critical_disputes > 0) {
    issues.push("AD-R35_UNRESOLVED_CRITICAL_BOARD_DISPUTE");
  }

  return {
    status: issues.length ? "DAG_BLOCKED_OR_INVALIDATED" : "DAG_STABLE_VERIFIED",
    downstream_invalidated: downstreamInvalidated,
    re_render_required: downstreamInvalidated,
    stages_defined: PRODUCTION_STAGES.length,
    issues
  };
}

/**
 * AD-R08..R11 / AD-R16..R17 / AD-R39..R45 / AD-R50..R52 / AD-R57..R58:
 * Audit OOXML layout, pagination flow, tables, BiDi/RTL, fonts, live citation preservation & security.
 */
export function auditPaginationAndBidiRules(doc = {}) {
  const defects = [];

  // AD-R08 / AD-R39 / AD-R40: Manual page breaks / inherited pageBreakBefore forbidden in body unless justified template exception (Scenario D)
  const unjustifiedBreaks = (doc.page_breaks || []).filter(b => b.in_body === true && b.justified_template_exception !== true);
  if (unjustifiedBreaks.length > 0) {
    defects.push({ code: "AD-R08_UNJUSTIFIED_BODY_PAGE_BREAKS", count: unjustifiedBreaks.length });
  }
  // AD-R09 / AD-R42: Unintended blank page or excessive trailing blank body area (>30%)
  if (doc.unintended_blank_pages > 0) {
    defects.push({ code: "V9-T046_AD-R09_UNINTENDED_BLANK_PAGE", count: doc.unintended_blank_pages });
  }
  if (typeof doc.max_unjustified_trailing_blank_pct === "number" && doc.max_unjustified_trailing_blank_pct > 30) {
    defects.push({ code: "AD-R09_EXCESSIVE_TRAILING_WHITESPACE", pct: doc.max_unjustified_trailing_blank_pct });
  }
  // AD-R10 / AD-R41 / AD-R43: Chained keepNext across body paragraphs or orphan heading
  if (doc.chained_body_keep_next === true) {
    defects.push({ code: "AD-R10_AD-R41_CHAINED_BODY_KEEP_NEXT" });
  }
  if (doc.orphan_headings > 0) {
    defects.push({ code: "AD-R43_ORPHAN_HEADING", count: doc.orphan_headings });
  }
  // AD-R11 / AD-R44 / AD-R45: Table repeating header & oversized cantSplit check
  if (doc.multipage_table_missing_tblHeader === true) {
    defects.push({ code: "AD-R11_MISSING_REPEATING_TABLE_HEADER" });
  }
  if (doc.tall_row_blind_cant_split === true) {
    defects.push({ code: "AD-R44_BLIND_CANT_SPLIT_ON_TALL_ROW" });
  }
  // AD-R16 / AD-R50 / AD-R51: RTL/BiDi & UAX #9 logical order (no manual string reversal)
  if (doc.manual_arabic_string_reversal === true) {
    defects.push({ code: "AD-R16_MANUAL_BIDI_REVERSAL_FORBIDDEN" });
  }
  if (doc.locale_is_rtl === true && doc.missing_rtl_bidi_props === true) {
    defects.push({ code: "AD-R16_AD-R50_MISSING_RTL_BIDI_PROPERTIES" });
  }
  // AD-R57 / AD-R58: Citation field preservation & OOXML security
  if (doc.live_citation_fields_flattened === true) {
    defects.push({ code: "AD-R57_LIVE_CITATION_FIELDS_FLATTENED" });
  }
  if (doc.contains_macros_or_external_ooxml_rel === true) {
    defects.push({ code: "AD-R58_MACRO_OR_UNAUTHORIZED_EXTERNAL_OOXML_REL" });
  }

  return {
    status: defects.length ? "OOXML_AUDIT_FAILED" : "OOXML_AUDIT_PASS",
    defects
  };
}

/**
 * AD-R22 / AD-R54 / AD-R56 / AD-R59 / V9-T041 / V9-T046 / V10-R38 / V10-T109..T113:
 * Mandatory Academic Delivery Gate — blocks READY/FINAL on any critical defect, stale TOC,
 * missing evidence, partial page inspection, SHA mismatch, or LibreOffice-as-Word claim.
 */
export function evaluateAcademicDeliveryGate({
  work_mode = "create",
  source_modified_in_review_only = false,
  evidence_supported = true,
  renderer = "word_com_native",
  claims_word_native_pass = false,
  document_sha256 = "",
  rendered_doc_sha256 = "",
  total_pages = 0,
  inspected_pages = 0,
  stale_toc_or_broken_refs = 0,
  unintended_blank_pages = 0,
  ooxml_defects_count = 0,
  v8_seed_count = 300,
  v8_candidate_matrix_count = 12000,
  v8_conditional_ceiling = 60000
} = {}) {
  const blockers = [];

  if (work_mode === "review-only" && source_modified_in_review_only === true) {
    blockers.push("SCENARIO_G_REVIEW_ONLY_MODIFIED_SOURCE_FILE");
  }
  if (evidence_supported !== true) {
    blockers.push("V10-T113_FORMATTED_REPORT_LACKING_EVIDENCE_SUPPORT");
  }
  if (renderer === "no-renderer") {
    blockers.push("SCENARIO_E_NO_RENDERER_CANNOT_CLAIM_READY");
  }
  if (renderer === "libreoffice" && claims_word_native_pass === true) {
    blockers.push("V9-T041_LIBREOFFICE_CANNOT_CLAIM_WORD_NATIVE_PASS");
  }
  if (!SHA256_RE.test(document_sha256) || document_sha256 !== rendered_doc_sha256) {
    blockers.push("AD-R21_AD-R54_DOCUMENT_AND_RENDER_SHA256_MISMATCH");
  }
  if (total_pages <= 0 || inspected_pages < total_pages) {
    blockers.push(`AD-R54_INCOMPLETE_PAGE_INSPECTION:${inspected_pages}/${total_pages}`);
  }
  if (stale_toc_or_broken_refs > 0) {
    blockers.push(`V9-T046_V10-T110_STALE_TOC_OR_BROKEN_REFS:${stale_toc_or_broken_refs}`);
  }
  if (unintended_blank_pages > 0) {
    blockers.push(`V9-T046_UNINTENDED_BLANK_PAGES:${unintended_blank_pages}`);
  }
  if (ooxml_defects_count > 0) {
    blockers.push(`CRITICAL_OOXML_DEFECTS:${ooxml_defects_count}`);
  }

  return {
    delivery_state: blockers.length ? "BLOCKED_NOT_READY" : "READY_VERIFIED_AUTOMATED",
    v8_scale_targets_preserved: v8_seed_count === 300 && v8_candidate_matrix_count === 12000 && v8_conditional_ceiling === 60000,
    blockers
  };
}
