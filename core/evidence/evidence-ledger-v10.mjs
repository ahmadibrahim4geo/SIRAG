/* P03 Evidence Ledger, Multi-Axis Citation Cards, Role Separation, Search Log & Honest Disclosure.
 * Independent axes per P03/01_DETAILED_PLAN.md §6.1–6.4, V5-R03, AW-R03, V10-R12, V10-R13.
 */
import { createHash } from "node:crypto";

const SHA256 = /^[a-f0-9]{64}$/;
const IDENTITY_STATUSES = new Set(["MATCHED", "AMBIGUOUS", "NOT_FOUND", "NOT_CHECKED"]);
const ACCESS_STATUSES = new Set(["FULL_TEXT", "ABSTRACT_AVAILABLE", "METADATA_ONLY", "LINK_ONLY", "UNAVAILABLE"]);
const EXTRACTION_METHODS = new Set(["NATIVE_TEXT", "OCR", "MANUAL", "NONE"]);
const EDITION_MATCHES = new Set(["EXACT", "DIFFERENT", "UNKNOWN"]);
const SUPPORT_STATUSES = new Set(["SUPPORTS", "PARTIAL", "CONTRADICTS", "INSUFFICIENT", "NOT_CHECKED"]);
const QUALITY_STATUSES = new Set(["REVIEWED_WITH_LIMITS", "NOT_REVIEWED", "RETRACTED", "CORRECTED"]);
const REVIEW_KINDS = new Set(["NONE", "AUTOMATED", "AGENT_REVIEW", "HUMAN_REVIEW"]);
const RIGHTS_STATUSES = new Set(["CLEARED", "REFERENCE_ONLY", "UNKNOWN", "RESTRICTED"]);
const QUOTE_TYPES = new Set(["direct", "paraphrase", "secondary", "self", "data_or_visual", "formal_only"]);
const SOURCE_KINDS = new Set(["SCIENTIFIC_EVIDENCE", "LANGUAGE_RULE", "LINGUISTIC_WITNESS", "ACADEMIC_STYLE"]);
const VERIFICATION_STATUSES = new Set([
  "VERIFIED_LOCAL", "VERIFIED_DIGITALLY", "VERIFIED_OCR", "UNVERIFIABLE_AUTOMATICALLY",
  "LINK_ONLY", "METADATA_ONLY", "UNVERIFIED", "VERIFIED_MANUALLY"
]);

const nonblank = v => typeof v === "string" && v.trim().length > 0;
const sha256 = v => createHash("sha256").update(v).digest("hex");

function hasAnyLocator(loc) {
  if (!loc || typeof loc !== "object") return false;
  return ["physical_page", "printed_page", "section", "paragraph", "table", "figure"]
    .some(k => loc[k] !== null && loc[k] !== undefined && String(loc[k]).trim() !== "");
}

const CITATION_CARD_VERSIONS = new Set(["3.0", "4.0"]);
const DATE_PRECISIONS = new Set(["day", "month", "year", "circa", "unknown"]);
const CALENDARS = new Set(["gregorian", "hijri", "julian", "unknown"]);

/**
 * Validate Citation Card v3.0 / v4.0 with strictly separated verification axes (P03-R01 / P15.28).
 */
export function validateCitationCard(card) {
  if (!card || typeof card !== "object") throw Error("Citation card object required");
  if (!CITATION_CARD_VERSIONS.has(card.schema_version) || !nonblank(card.citation_id)) throw Error("Citation card schema_version 3.0 or 4.0 and citation_id required");
  if (!Array.isArray(card.claim_ids) || !card.claim_ids.length || card.claim_ids.some(id => !nonblank(id))) {
    throw Error("At least one claim_id required");
  }
  if (card.schema_version === "4.0") {
    if (!nonblank(card.work_id)) throw Error("Citation card v4.0 requires work_id");
    if (card.date_precision !== undefined && !DATE_PRECISIONS.has(card.date_precision)) throw Error("Invalid date_precision");
    if (card.calendar !== undefined && !CALENDARS.has(card.calendar)) throw Error("Invalid calendar");
    if (card.contributors !== undefined && !Array.isArray(card.contributors)) throw Error("contributors must be an array");
  }
  if (!QUOTE_TYPES.has(card.quote_type)) throw Error("Invalid quote_type");
  if (!card.source || !nonblank(card.source.source_id)) throw Error("Source identity required");
  if (card.source.sha256 !== null && card.source.sha256 !== undefined && !SHA256.test(card.source.sha256)) {
    throw Error("Invalid source SHA-256");
  }
  if (!IDENTITY_STATUSES.has(card.identity_status)) throw Error("Invalid identity_status");
  if (!ACCESS_STATUSES.has(card.access_status)) throw Error("Invalid access_status");
  if (!EXTRACTION_METHODS.has(card.extraction_method)) throw Error("Invalid extraction_method");
  if (!EDITION_MATCHES.has(card.edition_match)) throw Error("Invalid edition_match");
  if (!SUPPORT_STATUSES.has(card.support_status)) throw Error("Invalid support_status");
  if (!QUALITY_STATUSES.has(card.quality_status)) throw Error("Invalid quality_status");
  if (!REVIEW_KINDS.has(card.review_kind)) throw Error("Invalid review_kind");
  if (!RIGHTS_STATUSES.has(card.rights_status)) throw Error("Invalid rights_status");
  if (!VERIFICATION_STATUSES.has(card.verification_status)) throw Error("Invalid verification_status");
  if (typeof card.requires_manual_check !== "boolean") throw Error("Boolean requires_manual_check required");

  const sourceKind = card.source_kind ?? "SCIENTIFIC_EVIDENCE";
  if (!SOURCE_KINDS.has(sourceKind)) throw Error("Invalid source_kind");

  const violations = [];
  // DOI / metadata / link alone can NEVER establish full support (V10-T035 / P03-R01)
  if (["METADATA_ONLY", "LINK_ONLY", "UNAVAILABLE"].includes(card.access_status) && card.support_status === "SUPPORTS") {
    violations.push("METADATA_OR_UNAVAILABLE_CANNOT_SUPPORT");
  }
  // Abstract cannot establish full-text direct quotes or unstated detailed results
  if (card.access_status === "ABSTRACT_AVAILABLE" && card.quote_type === "direct" && !card.locator?.section?.toLowerCase?.().includes("abstract")) {
    violations.push("ABSTRACT_CANNOT_SUPPORT_NON_ABSTRACT_DIRECT_QUOTE");
  }
  // Retracted work cannot stand as clean SUPPORTS
  if (card.quality_status === "RETRACTED" && card.support_status === "SUPPORTS") {
    violations.push("RETRACTED_SOURCE_CANNOT_SUPPORT");
  }
  // Direct quote requires readable text extraction + locator + non-empty quote_text
  if (card.quote_type === "direct") {
    if (card.extraction_method === "NONE" || !hasAnyLocator(card.locator) || !nonblank(card.quote_text)) {
      violations.push("DIRECT_QUOTE_REQUIRES_EXTRACTED_TEXT_AND_LOCATOR");
    }
  }
  // Secondary citation must disclose intermediate source ("نقلًا عن")
  if (card.quote_type === "secondary" && !nonblank(card.secondary_source_note)) {
    violations.push("SECONDARY_CITATION_REQUIRES_INTERMEDIATE_DISCLOSURE");
  }
  // VERIFIED_LOCAL is a display label, NEVER overrides missing support or unverified identity
  if (card.verification_status === "VERIFIED_LOCAL" && (card.identity_status !== "MATCHED" || card.access_status !== "FULL_TEXT")) {
    violations.push("VERIFIED_LOCAL_REQUIRES_MATCHED_IDENTITY_AND_FULL_TEXT");
  }
  // Different edition cannot claim exact page match without manual check
  if (card.edition_match === "DIFFERENT" && card.requires_manual_check !== true) {
    violations.push("DIFFERENT_EDITION_REQUIRES_MANUAL_CHECK");
  }
  // Automated/agent review cannot claim VERIFIED_MANUALLY or HUMAN_REVIEW
  if (card.verification_status === "VERIFIED_MANUALLY" && card.review_kind !== "HUMAN_REVIEW") {
    violations.push("VERIFIED_MANUALLY_REQUIRES_HUMAN_REVIEW_KIND");
  }

  const displayColor = card.verification_status === "UNVERIFIABLE_AUTOMATICALLY"
    ? "BLUE_MANUAL_CHECK"
    : card.support_status === "CONTRADICTS" || card.verification_status === "UNVERIFIED"
      ? "RED_UNSUPPORTED"
      : card.verification_status === "METADATA_ONLY" || card.verification_status === "LINK_ONLY"
        ? "ORANGE_DISCOVERY_ONLY"
        : card.verification_status === "VERIFIED_OCR"
          ? "YELLOW_OCR_LIMITS"
          : "GREEN_VERIFIED_SCOPE";

  return {
    valid: violations.length === 0,
    citation_id: card.citation_id,
    source_kind: sourceKind,
    display_color: displayColor,
    violations,
    support_established: violations.length === 0 && card.support_status === "SUPPORTS" && card.access_status === "FULL_TEXT" && card.quality_status !== "RETRACTED" && sourceKind === "SCIENTIFIC_EVIDENCE"
  };
}

export function citationCardFromBibliography(reference, observed, context = {}) {
  const { citation_id, claim_ids, schema_version = "3.0", work_id, edition_id, digital_copy_id, passage_id, date_precision, calendar } = context ?? {};
  if (!nonblank(reference?.id ?? reference?.ref_id) || !observed || !Array.isArray(claim_ids) || !claim_ids.length) {
    throw Error("A reference, citation ID and affected claim IDs are required");
  }
  const matched = ["VERIFIED","RETRACTED","EXPRESSION_OF_CONCERN","UPDATE_RELATION_REVIEW_REQUIRED",
    "UPDATE_NOTICE_REVIEW_REQUIRED","WITHDRAWN"].includes(observed.status);
  const source = {source_id:reference.id ?? reference.ref_id,
    title:nonblank(reference.title) ? reference.title : null,
    year:Number.isInteger(reference.year) ? reference.year : null,
    doi:nonblank(reference.doi) ? reference.doi : null};
  const contributors = Array.isArray(reference.authors)
    ? reference.authors.map(a => ({ role: a?.role ?? "author", name: a?.literal ?? [a?.given, a?.family].filter(Boolean).join(" ") })).filter(c => c.name)
    : [];
  const baseCard = {schema_version, citation_id, claim_ids, quote_type:"formal_only", source,
    locator:{}, identity_status:matched ? "MATCHED" : observed.status === "NOT_FOUND" ? "NOT_FOUND" : "AMBIGUOUS",
    access_status:matched ? "METADATA_ONLY" : "UNAVAILABLE", extraction_method:"NONE", edition_match:"UNKNOWN",
    support_status:"NOT_CHECKED", quality_status:observed.status === "RETRACTED" ? "RETRACTED" : "NOT_REVIEWED",
    review_kind:"AUTOMATED", rights_status:"UNKNOWN", verification_status:matched ? "METADATA_ONLY" : "UNVERIFIED",
    requires_manual_check:true};
  const card = schema_version === "4.0" ? {
    ...baseCard,
    work_id: work_id ?? `work:${source.doi || source.source_id}`,
    edition_id: edition_id ?? null,
    digital_copy_id: digital_copy_id ?? null,
    passage_id: passage_id ?? null,
    contributors,
    date_precision: date_precision ?? (Number.isInteger(source.year) ? "year" : "unknown"),
    calendar: calendar ?? "gregorian",
    verification_axes: {
      identity_verification: baseCard.identity_status,
      publication_status: observed.status ?? "UNVERIFIED",
      claim_support: baseCard.support_status
    }
  } : baseCard;
  const audit = validateCitationCard(card);
  const matchedFields = new Set(observed.matched_fields ?? []);
  const field_provenance = Object.entries(source).filter(([key,value]) => key !== "source_id" && value !== null)
    .map(([field,value]) => ({field,value, origin:matchedFields.has(field) ? observed.provider : "SUPPLIED_REFERENCE",
      status:matchedFields.has(field) ? "MATCHED_METADATA" : "UNVERIFIED"}));
  return {card,audit,field_provenance,publication_signal:observed.status,
    ...(matched && observed.publication ? {publication: observed.publication} : {}),
    ...(matched && observed.publisher_notices ? {publisher_notices: observed.publisher_notices} : {}),
    scope:"BIBLIOGRAPHIC_METADATA"};
}

/**
 * Build Claim–Evidence Ledger separating retrieval from verification and linguistic from scientific evidence
 * (P03-R01, V5-R03, AW-R03, V10-R12, A05, A08).
 */
export function buildClaimEvidenceLedger(claims, citationCards = [], { retrievalTrace = [], methodRuns = [] } = {}) {
  if (!Array.isArray(claims)) throw Error("claims array required");
  if (!Array.isArray(citationCards)) throw Error("citationCards array required");
  const cardMap = new Map();
  const cardAudits = [];
  for (const c of citationCards) {
    if (cardMap.has(c?.citation_id)) throw Error("Duplicate citation_id: " + c.citation_id);
    const audit = validateCitationCard(c);
    cardMap.set(c.citation_id, { card: c, audit });
    cardAudits.push(audit);
  }
  const runMap = new Map();
  for (const r of methodRuns) {
    if (!nonblank(r?.run_id) || !SHA256.test(r?.artifact_sha256 ?? "") || !nonblank(r?.locator)) {
      throw Error("Method run requires run_id, artifact_sha256, and locator");
    }
    runMap.set(r.run_id, r);
  }

  const seenClaims = new Set();
  const ledger = [];
  let supportedCount = 0;
  let withheldCount = 0;
  let contradictedCount = 0;
  let manualQueueCount = 0;

  for (const cl of claims) {
    if (!cl || !nonblank(cl.claim_id) || seenClaims.has(cl.claim_id) || !nonblank(cl.exact_span) || !nonblank(cl.paragraph_id)) {
      throw Error("Unique claim_id, exact_span, and paragraph_id required");
    }
    seenClaims.add(cl.claim_id);
    const kind = cl.claim_type ?? "external-fact";
    if (kind === "transition") {
      ledger.push({ claim_id: cl.claim_id, claim_type: kind, status: "NOT_APPLICABLE_TRANSITION", decision: "KEEP" });
      continue;
    }

    const evIds = Array.isArray(cl.evidence_ids) ? cl.evidence_ids : [];
    const runIds = Array.isArray(cl.method_run_ids) ? cl.method_run_ids : [];
    const issues = [];
    let hasValidScientificSupport = false;
    let hasContradiction = false;
    let needsManual = false;

    if (kind === "own-result") {
      if (!runIds.length || runIds.some(id => !runMap.has(id) || runMap.get(id).status !== "PASS")) {
        issues.push("OWN_RESULT_REQUIRES_VERIFIED_METHOD_RUN");
      } else {
        hasValidScientificSupport = true;
      }
    } else {
      if (!evIds.length) issues.push("NO_EVIDENCE_ATTACHED");
      for (const id of evIds) {
        const entry = cardMap.get(id);
        if (!entry) {
          issues.push("MISSING_CITATION_CARD:" + id);
          continue;
        }
        const { card, audit } = entry;
        if (!audit.valid) issues.push(...audit.violations.map(v => `${id}:${v}`));
        // V5-R03 / AW-R03: Linguistic witness / AWIB stylistic card cannot substantiate scientific claim
        if (kind !== "linguistic-style" && audit.source_kind !== "SCIENTIFIC_EVIDENCE") {
          issues.push(`${id}:LINGUISTIC_OR_STYLE_SOURCE_CANNOT_SUPPORT_SCIENTIFIC_CLAIM`);
          continue;
        }
        if (card.support_status === "CONTRADICTS") {
          hasContradiction = true;
          issues.push(`${id}:SOURCE_CONTRADICTS_CLAIM`);
        } else if (card.requires_manual_check || card.verification_status === "UNVERIFIABLE_AUTOMATICALLY") {
          needsManual = true;
          issues.push(`${id}:BLUE_MANUAL_VERIFICATION_REQUIRED`);
        } else if (audit.support_established) {
          hasValidScientificSupport = true;
        } else if (kind === "linguistic-style" && audit.valid && card.support_status === "SUPPORTS" && card.access_status === "FULL_TEXT") {
          hasValidScientificSupport = true;
        } else {
          issues.push(`${id}:INSUFFICIENT_SUPPORT_OR_ACCESS`);
        }
      }
    }

    let status, decision;
    if (hasContradiction) {
      status = "CONTRADICTED";
      decision = "REJECT_OR_REVISE";
      contradictedCount++;
    } else if (needsManual && !hasValidScientificSupport) {
      status = "FLAGGED_BLUE_MANUAL_CHECK";
      decision = "MANUAL_VERIFICATION_REQUIRED";
      manualQueueCount++;
    } else if (hasValidScientificSupport && issues.length === 0) {
      status = "SUPPORTED_IN_REVIEWED_SCOPE";
      decision = "RETAIN_WITH_LIMITS";
      supportedCount++;
    } else {
      status = "WITHHELD_INSUFFICIENT_EVIDENCE";
      decision = "WITHHOLD_OR_DOWNGRADE";
      withheldCount++;
    }

    ledger.push({
      claim_id: cl.claim_id,
      paragraph_id: cl.paragraph_id,
      claim_type: kind,
      evidence_ids: evIds,
      method_run_ids: runIds,
      status,
      decision,
      issues
    });
  }

  return {
    schema_version: "1.0",
    retrieval_is_not_verification: true,
    retrieval_trace_count: Array.isArray(retrievalTrace) ? retrievalTrace.length : 0,
    total_claims: ledger.length,
    counts: {
      supported: supportedCount,
      withheld: withheldCount,
      contradicted: contradictedCount,
      manual_blue_queue: manualQueueCount
    },
    card_audits: cardAudits,
    ledger,
    human_independent_review: "NOT_RUN"
  };
}

/**
 * Auditable search_log builder with secret/private-data redaction (P03-R02 / A16).
 */
export function buildSearchLog(entries) {
  if (!Array.isArray(entries)) throw Error("Search log entries array required");
  const rows = [];
  for (const e of entries) {
    if (!e || !nonblank(e.timestamp_utc) || !nonblank(e.source) || !nonblank(e.query) || !nonblank(e.authorization_id)) {
      throw Error("Each search_log entry requires timestamp_utc, source, query, and authorization_id");
    }
    if (!Number.isFinite(Date.parse(e.timestamp_utc))) throw Error("Valid ISO UTC timestamp required");
    if (e.contains_private_data === true) throw Error("Private research data must not be sent in public search queries");
    if (/token=|api[_-]?key=|secret=|password=|bearer\s+/i.test(e.query)) {
      throw Error("Credentials or secrets forbidden in search_log");
    }
    if (!["COMPLETED", "FAILED", "BLOCKED", "PARTIAL"].includes(e.status)) throw Error("Invalid search status");
    if (!Number.isSafeInteger(e.hit_count) || e.hit_count < 0) throw Error("Non-negative integer hit_count required");
    rows.push({
      timestamp_utc: e.timestamp_utc,
      source: e.source.trim(),
      query_sha256: sha256(e.query),
      query_redacted: e.redact_query === true ? "[REDACTED_QUERY_SHA256_ONLY]" : e.query.slice(0, 300),
      authorization_id: e.authorization_id.trim(),
      status: e.status,
      hit_count: e.hit_count,
      selected_count: Number.isSafeInteger(e.selected_count) ? e.selected_count : 0,
      ignored_count: Number.isSafeInteger(e.ignored_count) ? e.ignored_count : 0,
      license: e.license ?? "UNVERIFIED",
      failure_reason: e.failure_reason ?? null,
      alternatives: Array.isArray(e.alternatives) ? e.alternatives : []
    });
  }
  return { schema_version: "1.0", total_searches: rows.length, entries: rows };
}

export function renderSearchLogMarkdown(log) {
  const lines = [
    "# Search Log",
    "",
    "| UTC | Source | Query SHA-256 | Auth ID | Status | Hits | Selected | License |",
    "|---|---|---|---|---|---:|---:|---|"
  ];
  for (const r of log.entries ?? []) {
    lines.push(`| ${r.timestamp_utc} | ${r.source} | \`${r.query_sha256.slice(0, 12)}\` | ${r.authorization_id} | ${r.status} | ${r.hit_count} | ${r.selected_count} | ${r.license} |`);
  }
  return lines.join("\n") + "\n";
}

/**
 * Functional role separation & conflict adjudication ledger (P03-R04, V10-R13, V10-G08, V10-T037..T039).
 * Reviewer rejection ALWAYS overrides writer confidence; conflicts preserve scope rather than voting.
 */
export function verifyRoleSeparationAndConflicts({ handoffs = [], conflicts = [] } = {}) {
  if (!Array.isArray(handoffs) || !handoffs.length) throw Error("Explicit role handoffs required");
  const seenRoles = new Set();
  const issues = [];
  let writerEndorsed = false;
  let reviewerRejected = false;

  for (const h of handoffs) {
    if (!h || !["discoverer", "verifier", "writer", "reviewer"].includes(h.role)) throw Error("Supported research role required");
    if (!nonblank(h.run_id) || !nonblank(h.output_locator) || !SHA256.test(h.output_sha256 ?? "")) {
      throw Error("Role handoff requires run_id, output_locator, and output_sha256");
    }
    if (h.claimed_human_review === true && h.executed_by_model === true) {
      throw Error("Automated model pass cannot claim independent human review (V10-T039)");
    }
    seenRoles.add(h.role);
    if (h.role === "writer" && h.decision === "ENDORSE") writerEndorsed = true;
    if (h.role === "reviewer" && h.decision === "REJECT") {
      reviewerRejected = true;
      if (!nonblank(h.reason)) throw Error("Reviewer rejection requires explicit reason");
      issues.push({ code: "REVIEWER_REJECTED_CLAIM", role: "reviewer", run_id: h.run_id, reason: h.reason });
    }
  }
  if (!seenRoles.has("verifier") || !seenRoles.has("reviewer")) {
    issues.push({ code: "INCOMPLETE_ROLE_SEPARATION", detail: "Both verifier and reviewer handoffs are required" });
  }

  const conflictLedger = [];
  for (const c of conflicts) {
    if (!c || !nonblank(c.conflict_id) || !Array.isArray(c.positions) || c.positions.length < 2) {
      throw Error("Conflict entry requires conflict_id and at least two evidence positions");
    }
    if (c.resolution_method === "MAJORITY_VOTE") {
      throw Error("Scientific evidence conflicts cannot be resolved by majority vote (V10-R13)");
    }
    for (const pos of c.positions) {
      if (!nonblank(pos.source_id) || !nonblank(pos.scope) || !nonblank(pos.finding) || !nonblank(pos.locator)) {
        throw Error("Each conflicting position must declare source_id, scope, finding, and locator");
      }
    }
    conflictLedger.push({
      conflict_id: c.conflict_id,
      status: "ADJUDICATION_OR_DUAL_DISCLOSURE_REQUIRED",
      resolution_method: c.resolution_method ?? "PRESERVE_BOTH_WITH_SCOPE",
      positions: c.positions
    });
  }

  const finalStatus = reviewerRejected
    ? "BLOCKED_BY_REVIEWER"
    : issues.length
      ? "PARTIAL_ROLE_SEPARATION"
      : conflictLedger.length
        ? "CONFLICTS_DISCLOSED_FOR_ADJUDICATION"
        : "FUNCTIONALLY_SEPARATED_AUTOMATED_PASS";

  return {
    status: finalStatus,
    writer_confidence_overridden: writerEndorsed && reviewerRejected,
    roles_present: [...seenRoles],
    issues,
    conflicts: conflictLedger,
    human_independent_review: "NOT_RUN"
  };
}

/**
 * Honest AI usage disclosure & integrity report builder (P03-R07 / A09).
 * Rejects false "no prose generated" claims and AI-detector bypass guarantees.
 */
export function buildDisclosureAndIntegrityReport({ operations = {}, disclosure_text = "", blue_queue = [], scope_summary = "" } = {}) {
  if (!nonblank(disclosure_text)) throw Error("Explicit disclosure_text required");
  const violations = [];
  const lower = disclosure_text.toLowerCase();

  // Reject contradictory disclosure: generated prose yet claiming none generated
  const claimsNoGeneration = /(?:لم\s+يُول[ّ]?د|لم\s+يتم\s+توليد|no\s+text\s+(?:was\s+)?generated|did\s+not\s+generate\s+(?:any\s+)?text|zero\s+ai\s+generation)/iu.test(disclosure_text);
  if (operations.generated_prose === true && claimsNoGeneration) {
    violations.push("CONTRADICTORY_DISCLOSURE_CLAIMS_NO_GENERATION_WHEN_PROSE_WAS_GENERATED");
  }
  const claimsNoEdits = /(?:لم\s+يتم\s+تعديل|no\s+edits?\s+made)/iu.test(disclosure_text);
  if (operations.edited_text === true && claimsNoEdits) {
    violations.push("CONTRADICTORY_DISCLOSURE_CLAIMS_NO_EDITS");
  }
  // Reject AI-detector bypass or global plagiarism-percentage guarantees
  if (/(?:guarantees?\s+(?:to\s+)?(?:pass|bypass)\s+ai\s+detect|يضمن\s+تجاوز\s+كاشف|0%\s+global\s+plagiarism|نسبة\s+انتحال\s+عالمية\s+مضمونة)/iu.test(disclosure_text) ||
      lower.includes("bypass turnitin") || lower.includes("undetectable by ai")) {
    violations.push("FORBIDDEN_AI_DETECTOR_OR_GLOBAL_PLAGIARISM_GUARANTEE");
  }

  const lines = [
    "# Integrity & Disclosure Report",
    "",
    `## Scope`,
    scope_summary || "Scoped task execution.",
    "",
    `## Actual Operations Executed`,
    `- Generated prose: ${Boolean(operations.generated_prose)}`,
    `- Edited text: ${Boolean(operations.edited_text)}`,
    `- Searched public sources: ${Boolean(operations.searched_sources)}`,
    `- Executed local analysis: ${Boolean(operations.ran_analysis)}`,
    `- Applied blue manual-check annotations: ${Boolean(operations.annotated_blue)}`,
    "",
    `## Disclosure Statement`,
    disclosure_text,
    "",
    `## Manual Verification Queue (Blue #DDEBFF)`,
    blue_queue.length
      ? blue_queue.map(b => `- \`${b.citation_id}\` (${b.locator || "unspecified"}): ${b.reason}`).join("\n")
      : "- None"
  ];

  return {
    status: violations.length ? "DISCLOSURE_REJECTED" : "DISCLOSURE_CONSISTENT_WITH_OPERATIONS",
    violations,
    manual_queue_count: blue_queue.length,
    markdown: lines.join("\n") + "\n"
  };
}

/**
 * Multi-study claim synthesis preserving contradictions, unit mismatches, and insufficient scopes (P15.27 / P15.30).
 */
export function synthesizeMultiStudyClaims(claimEntries) {
  if (!Array.isArray(claimEntries) || !claimEntries.length) throw Error("Non-empty claimEntries array required");
  const out = [];
  for (const item of claimEntries) {
    if (!nonblank(item?.claim_id) || !nonblank(item?.claim_text) || !Array.isArray(item.evidence)) {
      throw Error("Each claim entry requires claim_id, claim_text, and evidence array");
    }
    const buckets = { SUPPORTS: 0, PARTIALLY_SUPPORTED: 0, CONTRADICTS: 0, INSUFFICIENT: 0, CANNOT_VERIFY: 0 };
    const units = new Set(), designs = new Set(), scopes = [];
    for (const ev of item.evidence) {
      const verdict = ev?.support_status ?? "CANNOT_VERIFY";
      if (!Object.hasOwn(buckets, verdict)) throw Error(`Unsupported verdict '${verdict}'`);
      if (ev?.access_level === "METADATA_ONLY" || ev?.access_level === "LINK_ONLY") {
        buckets.CANNOT_VERIFY++;
      } else {
        buckets[verdict]++;
      }
      if (nonblank(ev?.unit)) units.add(ev.unit.trim());
      if (nonblank(ev?.design)) designs.add(ev.design.trim());
      if (nonblank(ev?.scope)) scopes.push(ev.scope.trim());
    }
    const unitConflict = units.size > 1;
    let synthesisStatus = "INSUFFICIENT";
    if (buckets.CONTRADICTS > 0 && (buckets.SUPPORTS > 0 || buckets.PARTIALLY_SUPPORTED > 0)) {
      synthesisStatus = "CONFLICTING_EVIDENCE_RETAIN_BOTH";
    } else if (buckets.CONTRADICTS > 0) {
      synthesisStatus = "CONTRADICTED_IN_REVIEWED_STUDIES";
    } else if (unitConflict) {
      synthesisStatus = "UNIT_OR_DENOMINATOR_MISMATCH_BLOCKED";
    } else if (buckets.SUPPORTS > 0 && buckets.CANNOT_VERIFY === 0 && buckets.INSUFFICIENT === 0) {
      synthesisStatus = "SUPPORTED_ACROSS_REVIEWED_STUDIES";
    } else if (buckets.SUPPORTS > 0 || buckets.PARTIALLY_SUPPORTED > 0) {
      synthesisStatus = "PARTIAL";
    } else if (buckets.CANNOT_VERIFY === item.evidence.length) {
      synthesisStatus = "CANNOT_VERIFY";
    }
    out.push({
      claim_id: item.claim_id,
      status: synthesisStatus,
      verdict_counts: buckets,
      unit_conflict_detected: unitConflict,
      observed_units: [...units],
      observed_designs: [...designs],
      scopes_count: scopes.length,
      majority_vote_forbidden: true
    });
  }
  return { schema_version: "1.0", total_claims: out.length, results: out };
}
