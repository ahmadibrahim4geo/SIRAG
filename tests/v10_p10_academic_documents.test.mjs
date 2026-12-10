import test from "node:test";
import assert from "node:assert/strict";
import {
  validateAcademicDocumentContract,
  evaluateDocumentProductionDag,
  auditPaginationAndBidiRules,
  evaluateAcademicDeliveryGate
} from "../core/documents/academic-document-intelligence-v10.mjs";

const SHA_A = "a".repeat(64);
const SHA_B = "b".repeat(64);

test("AD-R02, AD-R04, AD-R28 & AD-R30: AcademicDocumentContract supports adaptive genres & rejects forced IMRaD on guides", () => {
  const guide = validateAcademicDocumentContract({
    schema_version: "1.0",
    task_id: "DOC-P10-01",
    scope_revision: 1,
    product_kind: "scientific-guide",
    locale: "ar-EG",
    allowed_ops: ["create", "format", "render"],
    output_formats: ["DOCX", "PDF"],
    renderer_policy: "word_com_native",
    force_imrad: false
  });
  assert.equal(guide.status, "CONTRACT_VALID");

  const badImrad = validateAcademicDocumentContract({
    schema_version: "1.0",
    task_id: "DOC-P10-02",
    scope_revision: 1,
    product_kind: "scientific-guide",
    locale: "ar-EG",
    allowed_ops: ["create"],
    output_formats: ["DOCX"],
    renderer_policy: "word_com_native",
    force_imrad: true
  });
  assert.equal(badImrad.status, "CONTRACT_INVALID");
  assert.ok(badImrad.issues.includes("AD-R28_FORCED_IMRAD_ON_NON_EMPIRICAL_GENRE"));
});

test("V10-R37, AD-R05, AD-R55 & V10-T112: post-edit invalidates downstream render/index receipts & blocks fake human self-review", () => {
  const ok = evaluateDocumentProductionDag({
    document_sha256: SHA_A,
    render_receipt_doc_sha256: SHA_A,
    refresh_iterations: 2,
    consecutive_stable_passes: 2,
    edited_after_render: false
  });
  assert.equal(ok.status, "DAG_STABLE_VERIFIED");
  assert.equal(ok.downstream_invalidated, false);

  const invalidated = evaluateDocumentProductionDag({
    document_sha256: SHA_B,
    render_receipt_doc_sha256: SHA_A,
    refresh_iterations: 4,
    consecutive_stable_passes: 1,
    edited_after_render: true,
    reviewer_kind: "AUTOMATED",
    claims_independent_human_review: true,
    unresolved_critical_disputes: 1
  });
  assert.equal(invalidated.status, "DAG_BLOCKED_OR_INVALIDATED");
  assert.equal(invalidated.downstream_invalidated, true);
  assert.ok(invalidated.issues.includes("V10-R37_POST_EDIT_INVALIDATES_RENDER_AND_INDEX_RECEIPTS"));
  assert.ok(invalidated.issues.includes("AD-R55_FIELD_REFRESH_NOT_CONVERGED_WITHIN_BOUNDED_CAP"));
  assert.ok(invalidated.issues.includes("AD-R05_SELF_OR_AUTOMATED_REVIEW_CANNOT_CLAIM_INDEPENDENT_HUMAN_PEER_REVIEW"));
});

test("AD-R08..R11, AD-R16..R17, AD-R39..R58 & Scenario D: pagination/BiDi/table/security audit honors justified template breaks and catches defects", () => {
  // Scenario D: justified chapter-start template break is allowed
  const ok = auditPaginationAndBidiRules({
    page_breaks: [{ in_body: true, justified_template_exception: true }],
    unintended_blank_pages: 0,
    max_unjustified_trailing_blank_pct: 12,
    locale_is_rtl: true,
    missing_rtl_bidi_props: false
  });
  assert.equal(ok.status, "OOXML_AUDIT_PASS");

  const bad = auditPaginationAndBidiRules({
    page_breaks: [{ in_body: true, justified_template_exception: false }],
    unintended_blank_pages: 1,
    max_unjustified_trailing_blank_pct: 45,
    chained_body_keep_next: true,
    orphan_headings: 1,
    multipage_table_missing_tblHeader: true,
    tall_row_blind_cant_split: true,
    manual_arabic_string_reversal: true,
    locale_is_rtl: true,
    missing_rtl_bidi_props: true,
    live_citation_fields_flattened: true,
    contains_macros_or_external_ooxml_rel: true
  });
  assert.equal(bad.status, "OOXML_AUDIT_FAILED");
  assert.equal(bad.defects.length, 11);
});

test("V10-R38, V10-G17, V9-T041, V9-T046 & V10-T109..T114: delivery gate blocks LibreOffice-as-Word, stale TOC, blanks, missing evidence, and partial page checks", () => {
  const ready = evaluateAcademicDeliveryGate({
    evidence_supported: true,
    renderer: "word_com_native",
    claims_word_native_pass: true,
    document_sha256: SHA_A,
    rendered_doc_sha256: SHA_A,
    total_pages: 4,
    inspected_pages: 4,
    stale_toc_or_broken_refs: 0,
    unintended_blank_pages: 0,
    ooxml_defects_count: 0
  });
  assert.equal(ready.delivery_state, "READY_VERIFIED_AUTOMATED");
  assert.equal(ready.v8_scale_targets_preserved, true);

  // V9-T041 (LibreOffice != Word), V9-T046 (stale TOC + blank page), V10-T113 (lacking evidence), AD-R54 (incomplete pages)
  const blocked = evaluateAcademicDeliveryGate({
    work_mode: "review-only",
    source_modified_in_review_only: true,
    evidence_supported: false,
    renderer: "libreoffice",
    claims_word_native_pass: true,
    document_sha256: SHA_A,
    rendered_doc_sha256: SHA_B,
    total_pages: 10,
    inspected_pages: 3,
    stale_toc_or_broken_refs: 2,
    unintended_blank_pages: 1,
    ooxml_defects_count: 1
  });
  assert.equal(blocked.delivery_state, "BLOCKED_NOT_READY");
  assert.ok(blocked.blockers.includes("SCENARIO_G_REVIEW_ONLY_MODIFIED_SOURCE_FILE"));
  assert.ok(blocked.blockers.includes("V10-T113_FORMATTED_REPORT_LACKING_EVIDENCE_SUPPORT"));
  assert.ok(blocked.blockers.includes("V9-T041_LIBREOFFICE_CANNOT_CLAIM_WORD_NATIVE_PASS"));
  assert.ok(blocked.blockers.includes("AD-R21_AD-R54_DOCUMENT_AND_RENDER_SHA256_MISMATCH"));
  assert.ok(blocked.blockers.some(b => b.includes("AD-R54_INCOMPLETE_PAGE_INSPECTION")));
  assert.ok(blocked.blockers.some(b => b.includes("V9-T046_V10-T110_STALE_TOC_OR_BROKEN_REFS")));
});
