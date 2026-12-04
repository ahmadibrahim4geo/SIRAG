/**
 * Citation Integrity, Multi-Provider Lookup & Reporting Checklist Engine
 * SIRAG V4.1 Phase 15 (T5.2.6 N6, T5.2.7 N7, T5.2.8 N8).
 */

import { fetchCrossref } from "./crossref.mjs";
import { allowAction } from "./core.mjs";
import { normalizeDoi } from "./research.mjs";
import { discoverLiterature, discoverOpenAlex } from "./literature_discovery.mjs";
import { normalizeDataCite } from "./provider_adapters.mjs";

export const PROVIDER_CHAIN = ["crossref", "datacite", "openalex"];

async function lookupDataCite(doi, {fetcher = fetch} = {}) {
  try {
    const response = await fetcher(`https://api.datacite.org/dois/${encodeURIComponent(doi)}`, {
      headers: {Accept:"application/vnd.api+json"}, redirect:"error", signal:AbortSignal.timeout(15000)
    });
    if (!response.ok) return {http_status:response.status};
    const raw = await response.json();
    const normalized = normalizeDataCite(raw);
    const publication_status = normalized.related_identifiers.some(item => /^(IsObsoletedBy|IsVersionOf|IsNewVersionOf)$/u.test(item.relation))
      ? "UPDATE_RELATION_REVIEW_REQUIRED" : "UNVERIFIED";
    return { ...normalized, provider:"datacite", publication_status,
      author_families: raw.data.attributes.creators?.map(author => author.familyName || author.name).filter(Boolean) ?? [] };
  } catch {
    return {status:"UNVERIFIED"};
  }
}

export function normalizeArabicRefString(text) {
  return String(text || "")
    .normalize("NFKC")
    .replace(/[\u064b-\u065f\u0670]/gu, "")
    .replace(/[أإآ]/gu, "ا")
    .replace(/ة/gu, "ه")
    .replace(/ى/gu, "ي")
    .replace(/[^\p{L}\p{N}\s]/gu, " ")
    .replace(/\s+/gu, " ")
    .trim()
    .toLowerCase();
}

function titlesSimilar(a, b) {
  const na = normalizeArabicRefString(a);
  const nb = normalizeArabicRefString(b);
  if (!na || !nb) return false;
  if (na === nb || na.includes(nb) || nb.includes(na)) return true;
  const tokA = new Set(na.split(" ").filter(t => t.length > 2));
  const tokB = new Set(nb.split(" ").filter(t => t.length > 2));
  if (!tokA.size || !tokB.size) return false;
  const inter = [...tokA].filter(t => tokB.has(t)).length;
  return inter / Math.max(tokA.size, tokB.size) >= 0.7;
}

/**
 * Evaluate a single reference record against an indexed candidate (from Crossref/DataCite/OpenAlex/arXiv/OpenLibrary)
 * or classify honestly as NOT_INDEXED (regional Arabic / thesis / grey lit) / NOT_FOUND / UNCERTAIN without fabricating errors.
 */
export function evaluateCitationRecord(expected, indexedCandidate = null, { providerTried = [], lookupStatus = null } = {}) {
  const refId = expected.ref_id || expected.id || "ref-unknown";
  const isRegionalOrThesis = Boolean(
    expected.is_thesis ||
    expected.type === "thesis" ||
    expected.type === "technical-report" ||
    (/[\u0600-\u06FF]/u.test(expected.title || "") && !expected.doi)
  );

  if (!indexedCandidate) {
    return {
      ref_id: refId,
      status: lookupStatus === "PROVIDER_NOT_FOUND" ? "NOT_FOUND" : "UNCERTAIN",
      providers_attempted: providerTried,
      locator: expected.locator || "references",
      is_fabricated_proof: false,
      note: lookupStatus === "PROVIDER_NOT_FOUND" ? "The queried provider returned a 404 for this identifier."
        : isRegionalOrThesis ? "No matched record. Try the relevant institutional or regional catalogue."
          : "No usable indexed match was supplied or retrieved."
    };
  }

  // Compare metadata fields deterministically
  const mismatches = [];
  const expectedDoi = normalizeDoi(expected.doi);
  const candidateDoi = normalizeDoi(indexedCandidate.doi);
  if (expected.doi && (!expectedDoi || candidateDoi && expectedDoi !== candidateDoi)) mismatches.push("doi");
  if (expected.year && indexedCandidate.year && Number(expected.year) !== Number(indexedCandidate.year)) {
    mismatches.push("year");
  }
  const expectedAuthor = normalizeArabicRefString(expected.family || expected.author);
  const candidateAuthors = (indexedCandidate.author_families ??
    [indexedCandidate.family || indexedCandidate.author]).map(normalizeArabicRefString).filter(Boolean);
  const authorMatched = Boolean(expectedAuthor && candidateAuthors.some(author =>
    author === expectedAuthor || author.split(" ").includes(expectedAuthor)));
  if (expectedAuthor && candidateAuthors.length && !authorMatched) mismatches.push("author");
  if (expected.title && indexedCandidate.title && !titlesSimilar(expected.title, indexedCandidate.title)) {
    mismatches.push("title");
  }

  if (mismatches.length > 0) {
    return {
      ref_id: refId,
      status: `MISMATCH(${mismatches.join(",")})`,
      mismatched_fields: mismatches,
      provider: indexedCandidate.provider || "indexed_record",
      locator: expected.locator || "references",
      is_fabricated_proof: false,
      note: `Metadata discrepancy in [${mismatches.join(", ")}] compared to indexed record; inspect primary citation.`
    };
  }

  const exactTitle = expected.title && normalizeArabicRefString(expected.title) === normalizeArabicRefString(indexedCandidate.title);
  const metadataMatch = exactTitle && expected.year && indexedCandidate.year && authorMatched;
  const identityMatched = Boolean(expectedDoi && candidateDoi === expectedDoi || metadataMatch);
  let status = identityMatched ? "VERIFIED" : "UNCERTAIN";
  if (identityMatched && (indexedCandidate.retracted === true || ["RETRACTED", "RETRACTED_NOTICE"].includes(indexedCandidate.publication_status ?? indexedCandidate.status))) {
    status = "RETRACTED";
  } else if (identityMatched && (indexedCandidate.expression_of_concern === true || (indexedCandidate.publication_status ?? indexedCandidate.status) === "EXPRESSION_OF_CONCERN")) {
    status = "EXPRESSION_OF_CONCERN";
  } else if (identityMatched && ["UPDATE_NOTICE_REVIEW_REQUIRED", "UPDATE_RELATION_REVIEW_REQUIRED", "WITHDRAWN"].includes(indexedCandidate.publication_status)) {
    status = indexedCandidate.publication_status;
  }
  return {
    ref_id: refId,
    status,
    provider: indexedCandidate.provider || "indexed_record",
    locator: expected.locator || "references",
    access_level: "METADATA_ONLY",
    verified_scope: metadataMatch ? "TITLE_AUTHOR_YEAR" : identityMatched ? "DOI" : null,
    is_fabricated_proof: false,
    title_matched: exactTitle ? indexedCandidate.title : null,
    year_matched: expected.year && indexedCandidate.year ? indexedCandidate.year : null
  };
}

/**
 * Batch N6 pipeline supporting local indexed fixtures + optional authorized live Crossref lookup.
 */
export async function verifyBibliographyBatch(references, { indexed_records = {}, contract = { network_policy: "DENY", allowed_actions: ["read"], forbidden_actions: [] }, annotate = false } = {}, { lookupCrossref = fetchCrossref, fetcher = fetch } = {}) {
  if (!Array.isArray(references)) throw new Error("references array required");
  const report = [];
  const counts = {};

  for (const ref of references) {
    const doi = normalizeDoi(ref.doi);
    const keys = [doi, ref.doi, ref.isbn, ref.ref_id, ref.id, normalizeArabicRefString(ref.title)];
    const key = keys.find(value => value && Object.hasOwn(indexed_records, value));
    let candidate = key ? indexed_records[key] : null;
    const providersAttempted = [];
    let lookupStatus = null;
    if (!candidate && doi && allowAction(contract, "network")) {
      const cr = await lookupCrossref(ref, contract, {fetcher});
      providersAttempted.push("crossref");
      if (cr.doi) {
        candidate = {
          doi: cr.doi, title: cr.title, year: cr.year, provider: "crossref", author_families: cr.author_families,
          publication_status: cr.publication_status
        };
        if (cr.mismatches?.length) {
          const fields = cr.mismatches.map(field => field === "DOI" ? "doi" : field);
          const status = `MISMATCH(${fields.join(",")})`;
          counts[status] = (counts[status] || 0) + 1;
          report.push({ ref_id: ref.ref_id || ref.id || "ref-unknown", status, mismatched_fields: fields,
            provider: "crossref", locator: ref.locator || "references", is_fabricated_proof: false });
          continue;
        }
      } else {
        const dc = await lookupDataCite(doi, {fetcher});
        providersAttempted.push("datacite");
        if (dc.doi) candidate = dc;
        else if (cr.http_status === 404 && dc.http_status === 404) lookupStatus = "PROVIDER_NOT_FOUND";
      }
    }
    if (!candidate && !ref.doi && ref.title && contract.approved_public_search_query === ref.title &&
        contract.query_contains_private_data === false && allowAction(contract, "network")) {
      for (const [provider, search] of [["crossref", discoverLiterature], ["openalex", discoverOpenAlex]]) {
        const discovery = await search(ref.title, contract, {rows:8, fetcher});
        providersAttempted.push(provider);
        const matches = (discovery.records ?? []).map(record => ({...record, provider, author_families:record.author_families ?? record.authors}))
          .filter(record => evaluateCitationRecord(ref, record).verified_scope === "TITLE_AUTHOR_YEAR");
        if (matches.length === 1) {
          candidate = matches[0];
          break;
        }
        if (matches.length > 1) break;
      }
    }
    const res = evaluateCitationRecord(ref, candidate, { providerTried: providersAttempted, lookupStatus });
    counts[res.status] = (counts[res.status] || 0) + 1;
    report.push(res);
  }

  return {
    status: "CITATION_AUDIT_COMPLETE",
    total: references.length,
    status_counts: counts,
    planned_provider_chain: PROVIDER_CHAIN,
    annotate_copy_requested: Boolean(annotate),
    results: report
  };
}

/**
 * N7: Claim-to-passage support check strictly refusing unverified full-text endorsement.
 */
export function verifyClaimSupport(claimText, sourceRecord = null) {
  if (typeof claimText !== "string" || !claimText.trim()) throw new Error("claimText required");
  const locator = sourceRecord?.source_locator || sourceRecord?.locator || null;
  const access = sourceRecord?.access_level || sourceRecord?.access;
  const reviewed = sourceRecord?.reviewed === true && sourceRecord.exact_claim === claimText
    && typeof sourceRecord.evidence_summary === "string" && sourceRecord.evidence_summary.trim();
  if (!locator || typeof sourceRecord?.passage !== "string" || !sourceRecord.passage.trim()
    || !["FULL_TEXT", "USER_PROVIDED", "ABSTRACT_ONLY"].includes(access) || !reviewed) {
    return {
      status: "CANNOT_VERIFY",
      locator,
      reason: "Claim-specific review of an identified passage is required. Metadata and word overlap do not establish support."
    };
  }
  const status = sourceRecord.support_status;
  if (status === "PARTIALLY_SUPPORTED" || (access === "ABSTRACT_ONLY" && status === "SUPPORTED")) {
    return {
      status: "PARTIALLY_SUPPORTED",
      locator,
      reason: sourceRecord.evidence_summary,
      access_level: access
    };
  }
  if (access !== "ABSTRACT_ONLY" && ["SUPPORTED", "CONTRADICTED"].includes(status)) {
    return { status: status === "CONTRADICTED" ? "NOT_SUPPORTED" : "SUPPORTED",
      locator, reason: sourceRecord.evidence_summary, access_level: access };
  }
  return { status: "CANNOT_VERIFY", locator, reason: "The reviewed passage has no supported adjudication within its access limits." };
}

/**
 * N8: Load & apply authoritative reporting checklists (never fabricates items if checklist text absent).
 */
export function checkReportingChecklist(type, loadedChecklistText = null, studyMetadata = {}) {
  const SUPPORTED = new Set(["PRISMA_2020", "STROBE", "COREQ", "SRQR", "SPATIAL_REPRODUCIBILITY"]);
  if (!SUPPORTED.has(type)) throw new Error(`Unsupported reporting checklist type: ${type}`);
  if (!loadedChecklistText || typeof loadedChecklistText !== "string" || !loadedChecklistText.trim()) {
    return {
      status: "SOURCE_REQUIRED",
      checklist_type: type,
      enabled: false,
      reason: `Authoritative reference text for ${type} was not loaded in this session; checklist evaluation disabled.`
    };
  }

  if (type !== "SPATIAL_REPRODUCIBILITY") {
    return { status: "PARTIAL", checklist_type: type, enabled: false,
      reason: "Checklist text was supplied. Applying it requires a reviewed, source-located item map." };
  }
  const requiredGeoKeys = ["crs", "spatial_resolution", "data_source", "software_versions", "random_seed", "units"];
  const missing = requiredGeoKeys.filter(k => studyMetadata[k] == null
    || typeof studyMetadata[k] === "string" && !studyMetadata[k].trim());

  return {
    status: missing.length ? "CHECKLIST_GAPS" : "CHECKLIST_SATISFIED",
    checklist_type: type,
    enabled: true,
    coverage: "SIRAG_SPATIAL_METADATA_PRESENCE_ONLY",
    checked_fields: requiredGeoKeys,
    missing_fields: missing
  };
}
