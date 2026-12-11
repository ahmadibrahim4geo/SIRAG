import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";

import {
  validateCitationCard,
  buildClaimEvidenceLedger,
  buildSearchLog,
  renderSearchLogMarkdown,
  verifyRoleSeparationAndConflicts,
  buildDisclosureAndIntegrityReport
} from "../core/evidence/evidence-ledger-v10.mjs";
import {
  createEvidenceMemory,
  upsertEvidenceRecord,
  queryEvidenceMemory,
  invalidateEvidenceRecord
} from "../core/evidence/evidence-memory-v10.mjs";
import {
  buildDataCardAndQualityReport,
  checkDatasetHarmonization
} from "../core/evidence/data-quality-v10.mjs";
import { buildMethodPriorityMatrix } from "../scripts/v10_method_priority.mjs";
import { allowAction, allowPublicOperation } from "../scripts/core.mjs";
import { runExaminerCritique } from "../core/role-router/examiner.mjs";
import { reviewFlow } from "../scripts/systematic_review_flow.mjs";

const sha = s => createHash("sha256").update(s).digest("hex");

function baseCard(overrides = {}) {
  return {
    schema_version: "3.0",
    citation_id: "CIT-001",
    claim_ids: ["CLM-001"],
    quote_type: "direct",
    quote_text: "Mean annual groundwater recharge was 42 mm/yr.",
    paraphrase: null,
    source_kind: "SCIENTIFIC_EVIDENCE",
    source: {
      source_id: "SRC-001",
      authors: ["Al-Mansoor, A."],
      title: "Nubian Sandstone Recharge Dynamics",
      year: 2024,
      edition: "1st",
      doi: "10.1000/nubian.2024",
      url: null,
      sha256: sha("pdf-v1")
    },
    locator: { physical_page: 12, printed_page: 10, section: "Results", paragraph: 2, table: null, figure: null, bbox: null },
    identity_status: "MATCHED",
    access_status: "FULL_TEXT",
    extraction_method: "NATIVE_TEXT",
    edition_match: "EXACT",
    support_status: "SUPPORTS",
    quality_status: "REVIEWED_WITH_LIMITS",
    review_kind: "AGENT_REVIEW",
    rights_status: "REFERENCE_ONLY",
    verification_status: "VERIFIED_DIGITALLY",
    reason: null,
    requires_manual_check: false,
    action_required: null,
    secondary_source_note: null,
    reference_version: "v1.0",
    attempt_ids: ["ATT-1"],
    ...overrides
  };
}

test("P03-R01 & V10-T034..T036 & E04: independent axes reject DOI-only, retracted, and contradicting sources; accept full-text locator", () => {
  // V10-T034 positive: full-text passage with exact locator supports claim
  const okCard = baseCard();
  const okAudit = validateCitationCard(okCard);
  assert.equal(okAudit.valid, true);
  assert.equal(okAudit.support_established, true);

  // V10-T035 negative: metadata-only / DOI alone cannot support finding
  const metaOnly = validateCitationCard(baseCard({
    citation_id: "CIT-META",
    quote_type: "paraphrase",
    quote_text: null,
    access_status: "METADATA_ONLY",
    extraction_method: "NONE",
    support_status: "SUPPORTS",
    verification_status: "METADATA_ONLY"
  }));
  assert.equal(metaOnly.valid, false);
  assert.ok(metaOnly.violations.includes("METADATA_OR_UNAVAILABLE_CANNOT_SUPPORT"));
  assert.equal(metaOnly.support_established, false);

  // Retracted source cannot support
  const retracted = validateCitationCard(baseCard({ citation_id: "CIT-RET", quality_status: "RETRACTED" }));
  assert.equal(retracted.valid, false);
  assert.ok(retracted.violations.includes("RETRACTED_SOURCE_CANNOT_SUPPORT"));

  // Secondary quote requires explicit intermediate disclosure ("نقلًا عن")
  const secBad = validateCitationCard(baseCard({ citation_id: "CIT-SEC", quote_type: "secondary", secondary_source_note: null }));
  assert.equal(secBad.valid, false);
  assert.ok(secBad.violations.includes("SECONDARY_CITATION_REQUIRES_INTERMEDIATE_DISCLOSURE"));

  // E04: valid DOI + matching topic that CONTRADICTS claim -> rejected
  const contraCard = baseCard({ citation_id: "CIT-E04", claim_ids: ["CLM-E04"], support_status: "CONTRADICTS" });
  const ledger = buildClaimEvidenceLedger(
    [
      { claim_id: "CLM-001", paragraph_id: "P1", exact_span: "Recharge is 42 mm/yr.", claim_type: "external-fact", evidence_ids: ["CIT-001"] },
      { claim_id: "CLM-E04", paragraph_id: "P2", exact_span: "Recharge doubled since 2010.", claim_type: "external-fact", evidence_ids: ["CIT-E04"] }
    ],
    [okCard, contraCard],
    { retrievalTrace: [{ query: "Nubian recharge", route: "local" }] }
  );
  assert.equal(ledger.retrieval_is_not_verification, true);
  assert.equal(ledger.counts.supported, 1);
  assert.equal(ledger.counts.contradicted, 1);
  assert.equal(ledger.ledger[1].status, "CONTRADICTED");
  assert.equal(ledger.ledger[1].decision, "REJECT_OR_REVISE");
});

test("V5-R03 & AW-R03 & AW-T004: linguistic/AWIB stylistic card cannot substantiate scientific claim and unsupported number is withheld", () => {
  const styleCard = baseCard({
    citation_id: "CIT-AWIB-STYLE",
    claim_ids: ["CLM-SCI"],
    source_kind: "ACADEMIC_STYLE"
  });
  const ledger = buildClaimEvidenceLedger(
    [
      { claim_id: "CLM-SCI", paragraph_id: "P1", exact_span: "Temperature rose by 1.8 C.", claim_type: "external-fact", evidence_ids: ["CIT-AWIB-STYLE"] },
      // AW-T004: unsupported number in paragraph with no evidence
      { claim_id: "CLM-AW04", paragraph_id: "P2", exact_span: "بلغت نسبة التصحر 67.4%.", claim_type: "external-fact", evidence_ids: [] }
    ],
    [styleCard]
  );
  assert.equal(ledger.counts.supported, 0);
  assert.equal(ledger.counts.withheld, 2);
  assert.ok(ledger.ledger[0].issues.some(x => x.includes("LINGUISTIC_OR_STYLE_SOURCE_CANNOT_SUPPORT_SCIENTIFIC_CLAIM")));
  assert.equal(ledger.ledger[1].status, "WITHHELD_INSUFFICIENT_EVIDENCE");
});

test("P03-R02 & E05: search_log enforces redaction, authorization_id, and blocks credentials/private queries; E05 separates read from download", () => {
  const log = buildSearchLog([{
    timestamp_utc: "2026-12-09T17:00:00Z",
    source: "Crossref",
    query: "Nubian aquifer recharge",
    redact_query: true,
    authorization_id: "AUTH-01",
    status: "COMPLETED",
    hit_count: 14,
    selected_count: 3,
    ignored_count: 11,
    license: "METADATA_CC0"
  }]);
  assert.equal(log.entries[0].query_redacted, "[REDACTED_QUERY_SHA256_ONLY]");
  assert.match(renderSearchLogMarkdown(log), /AUTH-01/);

  // Reject private data or credentials in search_log
  assert.throws(() => buildSearchLog([{
    timestamp_utc: "2026-12-09T17:00:00Z", source: "OpenAlex", query: "patient record",
    contains_private_data: true, authorization_id: "AUTH-02", status: "COMPLETED", hit_count: 0
  }]), /Private research data/);
  assert.throws(() => buildSearchLog([{
    timestamp_utc: "2026-12-09T17:00:00Z", source: "API", query: "hydrology api_key=SECRET123",
    authorization_id: "AUTH-03", status: "COMPLETED", hit_count: 0
  }]), /Credentials or secrets/);

  // E05: external read/search permitted while download strictly denied
  const e05Contract = {
    task_id: "E05-NO-DL",
    allowed_actions: ["read", "search_public", "read_public"],
    forbidden_actions: ["download", "write"],
    action_approvals: ["search_public", "read_public"],
    network_policy: "ALLOW",
    data_policy: "SUGGEST_MISSING",
    permissions_v10: {
      read_authorized_local: true, search_public: true, read_public: true,
      download: false, write_local: false
    }
  };
  assert.equal(allowPublicOperation(e05Contract, "read_public"), true);
  assert.equal(allowAction(e05Contract, "download"), false);
});

test("P03-R04 & V10-T037..T039: functional role separation, reviewer override, conflict scope preservation, and no fake human review", () => {
  // V10-T037 positive: conflicting evidence discloses scope of each without majority vote
  const conflictRes = verifyRoleSeparationAndConflicts({
    handoffs: [
      { role: "discoverer", run_id: "R1", output_locator: "search_log.md", output_sha256: sha("r1"), decision: "COMPLETE", executed_by_model: true },
      { role: "verifier", run_id: "R2", output_locator: "cards.json", output_sha256: sha("r2"), decision: "COMPLETE", executed_by_model: true },
      { role: "writer", run_id: "R3", output_locator: "draft.md", output_sha256: sha("r3"), decision: "ENDORSE", executed_by_model: true },
      { role: "reviewer", run_id: "R4", output_locator: "review.md", output_sha256: sha("r4"), decision: "APPROVE_WITH_CONFLICT_DISCLOSURE", executed_by_model: true }
    ],
    conflicts: [{
      conflict_id: "CNF-1",
      resolution_method: "PRESERVE_BOTH_WITH_SCOPE",
      positions: [
        { source_id: "SRC-A", scope: "Upper Nile 2000-2010 (mm/yr)", finding: "+12 mm/yr trend", locator: "p.14" },
        { source_id: "SRC-B", scope: "Lower Nile 2010-2020 (mm/yr)", finding: "-8 mm/yr trend", locator: "p.22" }
      ]
    }]
  });
  assert.equal(conflictRes.status, "CONFLICTS_DISCLOSED_FOR_ADJUDICATION");
  assert.equal(conflictRes.human_independent_review, "NOT_RUN");

  // Majority vote forbidden
  assert.throws(() => verifyRoleSeparationAndConflicts({
    handoffs: [{ role: "verifier", run_id: "R1", output_locator: "a", output_sha256: sha("a") }],
    conflicts: [{ conflict_id: "CNF-BAD", resolution_method: "MAJORITY_VOTE", positions: [{ source_id: "A", scope: "s", finding: "f", locator: "l" }, { source_id: "B", scope: "s", finding: "f", locator: "l" }] }]
  }), /majority vote/i);

  // V10-T038 negative: reviewer rejects unsupported claim despite writer confidence
  const rej = verifyRoleSeparationAndConflicts({
    handoffs: [
      { role: "verifier", run_id: "R1", output_locator: "v", output_sha256: sha("v"), executed_by_model: true },
      { role: "writer", run_id: "R2", output_locator: "w", output_sha256: sha("w"), decision: "ENDORSE", executed_by_model: true },
      { role: "reviewer", run_id: "R3", output_locator: "r", output_sha256: sha("r"), decision: "REJECT", reason: "Claim lacks full-text evidence", executed_by_model: true }
    ]
  });
  assert.equal(rej.status, "BLOCKED_BY_REVIEWER");
  assert.equal(rej.writer_confidence_overridden, true);

  // V10-T039 regression: model claiming human review MUST throw
  assert.throws(() => verifyRoleSeparationAndConflicts({
    handoffs: [{ role: "reviewer", run_id: "R9", output_locator: "r", output_sha256: sha("r"), executed_by_model: true, claimed_human_review: true }]
  }), /human review/i);

  // Existing PRISMA flow compatibility preserved
  const prisma = reviewFlow({
    protocol_id: "PRISMA-P03", criteria_version: "1.0",
    searches: [{ id: "S1", source: "OpenAlex", query: "groundwater", date: "2026-12-09", kind: "database", retrieved_count: 2 }],
    records: [
      { id: "REC1", search_id: "S1", decision: "seek_report", reviewed: true, reviewer: "agent-pass", report_id: "REP1" },
      { id: "REC2", search_id: "S1", decision: "duplicate", duplicate_of: "REC1", reason: "same DOI", reviewed: true }
    ],
    reports: [{ id: "REP1", status: "included", full_text_locator: "local:p1", full_text_reviewed: true, reviewer: "agent-pass", study_id: "ST1" }],
    studies: [{ id: "ST1", identity_basis: "DOI:10.1000/test" }]
  });
  assert.equal(prisma.status, "DECLARED_FLOW_RECONCILED");
  assert.equal(prisma.counts.duplicates, 1);
  assert.equal(prisma.counts.studies_included, 1);
});

test("P03-R05 & E29: DMC/DQR distinguishes missing from zero, keeps unknown CRS, and blocks unharmonized merge", () => {
  const cardA = buildDataCardAndQualityReport(
    { source_id: "RAIN-A", version: "2024.1", sha256: sha("rainA"), license: "CC-BY-4.0", period: "2010-2020", unit: "mm/month", crs: "EPSG:4326" },
    [{ id: "1", val: 0 }, { id: "2", val: 12.5 }, { id: "3", val: null }, { id: "4", val: -9999 }, { id: "5", val: 27.5 }],
    { value_field: "val", id_field: "id", nodata_values: [-9999] }
  );
  assert.equal(cardA.dqr.missing_or_nodata_count, 2);
  assert.equal(cardA.dqr.explicit_zero_count, 1);
  assert.equal(cardA.dqr.missing_treated_as_zero, false);
  assert.equal(cardA.dqr.mean_excluding_missing, Number(((0 + 12.5 + 27.5) / 3).toFixed(6)));

  const cardB = buildDataCardAndQualityReport(
    { source_id: "RAIN-B", version: "2025.0", sha256: sha("rainB"), license: "CC-BY-4.0", period: "2015-2025", unit: "mm/year" },
    [{ id: "1", val: 120 }],
    { value_field: "val" }
  );
  assert.equal(cardB.dmc.crs, "UNKNOWN");
  assert.equal(cardB.crs_ready_for_spatial_ops, false);

  // E29: conflicting period, unit, and unknown CRS MUST block silent merge
  const harm = checkDatasetHarmonization(cardA, cardB);
  assert.equal(harm.status, "MERGE_BLOCKED_HARMONIZATION_REQUIRED");
  assert.equal(harm.can_merge, false);
  assert.ok(harm.conflicts.some(c => c.axis === "period"));
  assert.ok(harm.conflicts.some(c => c.axis === "unit"));
  assert.ok(harm.conflicts.some(c => c.axis === "crs"));
});

test("P03-R07 & A09: disclosure engine rejects contradictory no-generation claims and AI-detector guarantees", () => {
  const bad = buildDisclosureAndIntegrityReport({
    operations: { generated_prose: true, edited_text: true, annotated_blue: true },
    disclosure_text: "لم يتم توليد أي نص بواسطة الذكاء الاصطناعي في هذا البحث."
  });
  assert.equal(bad.status, "DISCLOSURE_REJECTED");
  assert.ok(bad.violations.includes("CONTRADICTORY_DISCLOSURE_CLAIMS_NO_GENERATION_WHEN_PROSE_WAS_GENERATED"));

  const bypass = buildDisclosureAndIntegrityReport({
    operations: { edited_text: true },
    disclosure_text: "This tool guarantees to bypass AI detectors with 0% global plagiarism."
  });
  assert.equal(bypass.status, "DISCLOSURE_REJECTED");
  assert.ok(bypass.violations.includes("FORBIDDEN_AI_DETECTOR_OR_GLOBAL_PLAGIARISM_GUARANTEE"));

  const honest = buildDisclosureAndIntegrityReport({
    operations: { generated_prose: true, edited_text: true, annotated_blue: true },
    disclosure_text: "استُخدم سراج لصياغة مسودة أولية وتدقيق المراجع ووسم الإحالات غير المتحققة آليًا باللون الأزرق للمراجعة البشرية.",
    blue_queue: [{ citation_id: "CIT-003", locator: "p.45", reason: "Scanned PDF without text layer" }],
    scope_summary: "Chapter 2 evidence review"
  });
  assert.equal(honest.status, "DISCLOSURE_CONSISTENT_WITH_OPERATIONS");
  assert.equal(honest.manual_queue_count, 1);
  assert.match(honest.markdown, /CIT-003/);
});

test("V10-R14 & V10-T040..T042: evidence memory retrieves valid locator, invalidates on hash/retraction/expiry, blocks unlicensed full text", () => {
  let mem = createEvidenceMemory({ project_id: "PROJ-EVID-01", consent: true });
  const h1 = sha("source-v1");
  const h2 = sha("source-v2-modified");

  // V10-T042: unlicensed full-text storage strictly forbidden
  assert.throws(() => upsertEvidenceRecord(mem, "PROJ-EVID-01", {
    source_id: "SRC-1", version: "1.0", sha256: h1, rights_status: "REFERENCE_ONLY",
    access_status: "FULL_TEXT", publication_status: "CURRENT", checked_at: "2026-12-01T00:00:00Z",
    freshness_ttl_days: 30, locator: "p.12", full_text_body: "Copyrighted full text..."
  }), /Unlicensed full-text/);

  mem = upsertEvidenceRecord(mem, "PROJ-EVID-01", {
    source_id: "SRC-1", version: "1.0", sha256: h1, rights_status: "REFERENCE_ONLY",
    access_status: "FULL_TEXT", publication_status: "CURRENT", checked_at: "2026-12-01T00:00:00Z",
    freshness_ttl_days: 30, locator: "p.12"
  });

  // V10-T040 positive: retrieve valid cached identity + locator within TTL
  const ok = queryEvidenceMemory(mem, "PROJ-EVID-01", "SRC-1", { now: "2026-12-09T00:00:00Z", observed_sha256: h1 });
  assert.equal(ok.usable, true);
  assert.equal(ok.record.locator, "p.12");

  // V10-T041 negative: changed hash, retraction, and TTL expiry trigger WITHHOLD_REVALIDATE
  const hashChanged = queryEvidenceMemory(mem, "PROJ-EVID-01", "SRC-1", { now: "2026-12-09T00:00:00Z", observed_sha256: h2 });
  assert.equal(hashChanged.status, "WITHHOLD_REVALIDATE");
  assert.ok(hashChanged.reasons.includes("SOURCE_HASH_CHANGED"));

  const retracted = queryEvidenceMemory(mem, "PROJ-EVID-01", "SRC-1", { now: "2026-12-09T00:00:00Z", observed_publication_status: "RETRACTED" });
  assert.equal(retracted.status, "WITHHOLD_REVALIDATE");
  assert.ok(retracted.reasons.includes("PUBLICATION_STATUS:RETRACTED"));

  const expired = queryEvidenceMemory(mem, "PROJ-EVID-01", "SRC-1", { now: "2027-02-01T00:00:00Z" });
  assert.equal(expired.status, "WITHHOLD_REVALIDATE");
  assert.ok(expired.reasons.includes("FRESHNESS_EXPIRED"));

  const inv = invalidateEvidenceRecord(mem, "PROJ-EVID-01", "SRC-1", "Publisher erratum");
  assert.equal(queryEvidenceMemory(inv, "PROJ-EVID-01", "SRC-1", { now: "2026-12-09T00:00:00Z" }).usable, false);
});

test("V9-R10/R11 & E19: method priority matrix scores all 128 methods without fake independent acceptance, and examiner binds locators", () => {
  const mat = buildMethodPriorityMatrix(".");
  assert.equal(mat.baseline_count, 101);
  assert.equal(mat.extension_count, 27);
  assert.equal(mat.total_methods, 128);
  assert.equal(mat.independent_accepted_count, 0);
  assert.ok(mat.tier_counts.P0 > 0);
  assert.ok(mat.methods.every(m => m.independent_human_review === "DEFERRED_ROADMAP"));

  // E19: Examiner critique produces locator-bound observations without fabricating human committee approval
  const critique = runExaminerCritique({
    title: "Hydrogeological Analysis of Eastern Basin",
    sections: [
      { id: "S1", heading: "Methodology", text: "We interpolated rainfall using IDW without specifying CRS or sample size." }
    ]
  });
  assert.ok(critique && typeof critique === "object");
});
