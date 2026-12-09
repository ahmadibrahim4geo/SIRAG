/**
 * Citation Integrity, Multi-Provider Lookup & Reporting Checklist Engine
 * SIRAG V4.1 Phase 15 (T5.2.6 N6, T5.2.7 N7, T5.2.8 N8).
 */

import { fetchCrossref } from "./crossref.mjs";
import { allowPublicOperation } from "./core.mjs";
import { normalizeDoi } from "./research.mjs";
import { discoverLiterature, discoverOpenAlex } from "./literature_discovery.mjs";
import { normalizeDataCite } from "./provider_adapters.mjs";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";

const reportingGuides = JSON.parse(readFileSync(new URL("../knowledge/arabic-academic/sources/reporting-checklists.json", import.meta.url), "utf8"));

export const PROVIDER_CHAIN = ["crossref", "datacite", "openalex", "arxiv", "openlibrary"];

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

async function lookupOpenAlexDoi(doi, fetcher) {
  const url = new URL("https://api.openalex.org/works");
  url.pathname += "/https://doi.org/" + encodeURIComponent(doi);
  url.searchParams.set("select", "doi,title,publication_year,authorships,is_retracted");
  try {
    const response = await fetcher(url.toString(), {headers:{Accept:"application/json"}, redirect:"error", signal:AbortSignal.timeout(15000)});
    if (!response.ok) return {http_status:response.status};
    const work = await response.json();
    if (normalizeDoi(work.doi) !== doi) return {};
    const authors = Array.isArray(work.authorships) ? work.authorships : [];
    return {doi, provider:"openalex", title:work.title, year:work.publication_year,
      author_families:authors.map(entry=>entry.author?.display_name).filter(name=>typeof name === "string"),
      publication_status:work.is_retracted === true ? "RETRACTED_NOTICE" : "UNVERIFIED"};
  } catch {
    return {};
  }
}

function normalizeIsbn(input) {
  if (typeof input !== "string") return null;
  const value = input.toUpperCase().replace(/[\s-]/gu, "");
  if (!/^(?:\d{9}[\dX]|97[89]\d{10})$/u.test(value)) return null;
  const total = [...value].reduce((sum, digit, i) =>
    sum + (digit === "X" ? 10 : Number(digit)) * (value.length === 10 ? 10 - i : i % 2 ? 3 : 1), 0);
  return total % (value.length === 10 ? 11 : 10) === 0 ? value : null;
}

function normalizeArxivId(input) {
  if (typeof input !== "string") return null;
  const id = input.trim().replace(/^(?:arxiv:\s*|https?:\/\/(?:www\.)?arxiv\.org\/abs\/|10\.48550\/arxiv\.)/iu,"");
  return /^(?:\d{4}\.\d{4,5}|[a-z][a-z0-9.-]*\/\d{7})(?:v[1-9]\d*)?$/iu.test(id)
    ? id.toLowerCase() : null;
}

function arxivIdentity(ref) {
  return normalizeArxivId(ref.arxiv_id) ||
    (/^10\.48550\/arxiv\./u.test(normalizeDoi(ref.doi) ?? "") ? normalizeArxivId(normalizeDoi(ref.doi)) : null);
}

function arxivMatches(requested, returned) {
  return Boolean(requested && returned && (requested === returned ||
    requested === returned.replace(/v\d+$/u,"")));
}

async function lookupArxivBatch(ids, fetcher) {
  const entries = new Map();
  const url = new URL("https://export.arxiv.org/api/query");
  url.search = new URLSearchParams({id_list:ids.join(","), max_results:String(ids.length)});
  const recordText = (entry, tag) => {
    const item = entry.match(new RegExp("<"+tag+">([^<]*)</"+tag+">","u"))?.[1];
    const entities = {amp:"&",lt:"<",gt:">",quot:'"',apos:"'"};
    return item?.replace(/&(amp|lt|gt|quot|apos);/gu,(_,entity)=>entities[entity]).replace(/\s+/gu," ").trim();
  };
  try {
    const response = await fetcher(url.toString(), {headers:{Accept:"application/atom+xml"},
      redirect:"error",signal:AbortSignal.timeout(15000)});
    if (!response.ok) return entries;
    const xml = await response.text();
    if (xml.length > 500000 || /<!DOCTYPE|<!ENTITY/iu.test(xml) ||
        !/<feed\b[^>]*\bxmlns=["']http:\/\/www\.w3\.org\/2005\/Atom["']/u.test(xml)) return entries;
    for (const [,entry] of xml.matchAll(/<entry\b[^>]*>([\s\S]*?)<\/entry>/gu)) {
      const link = recordText(entry,"id") ?? "";
      if (!/^https?:\/\/(?:www\.)?arxiv\.org\/abs\//iu.test(link)) continue;
      const arxiv_id = normalizeArxivId(link);
      const title = recordText(entry,"title");
      if (!arxiv_id || !title) continue;
      const record = {arxiv_id,title,provider:"arxiv",
        year:Number(recordText(entry,"published")?.slice(0,4)) || null,
        author_families:[...entry.matchAll(/<author\b[^>]*>([\s\S]*?)<\/author>/gu)]
          .map(match=>recordText(match[1],"name")).filter(Boolean),
        publication_status:"UNVERIFIED"};
      for (const id of ids.filter(id=>arxivMatches(id,arxiv_id))) entries.set(id,record);
    }
  } catch {
    return entries;
  }
  return entries;
}

async function lookupOpenLibraryIsbn(isbn, fetcher) {
  const url = new URL("https://openlibrary.org/api/books");
  const key = "ISBN:" + isbn;
  url.search = new URLSearchParams({bibkeys:key, format:"json", jscmd:"data"});
  try {
    const response = await fetcher(url.toString(), {headers:{Accept:"application/json"}, redirect:"error", signal:AbortSignal.timeout(15000)});
    if (!response.ok) return null;
    const edition = (await response.json())?.[key];
    const identifiers = edition?.identifiers;
    if (![identifiers?.isbn_10, identifiers?.isbn_13].flatMap(values =>
      Array.isArray(values) ? values.map(normalizeIsbn) : []).includes(isbn)) return null;
    const authors = Array.isArray(edition.authors) ? edition.authors : [];
    const year = String(edition.publish_date ?? "").match(/\b(\d{4})\b/u);
    return {isbn, provider:"openlibrary", title:edition.title, year:year ? Number(year[1]) : null,
      author_families:authors.map(author=>author.name).filter(name=>typeof name === "string")};
  } catch {
    return null;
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
  const expectedIsbn = normalizeIsbn(expected.isbn);
  const candidateIsbn = normalizeIsbn(indexedCandidate.isbn);
  const arxivMatched = arxivMatches(arxivIdentity(expected), normalizeArxivId(indexedCandidate.arxiv_id));
  if (expected.doi && (!expectedDoi || candidateDoi && expectedDoi !== candidateDoi)) mismatches.push("doi");
  if (expectedIsbn && candidateIsbn && expectedIsbn !== candidateIsbn) mismatches.push("isbn");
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
  const doiMatched = Boolean(expectedDoi && candidateDoi === expectedDoi);
  const isbnMatched = Boolean(expectedIsbn && candidateIsbn === expectedIsbn);
  const identityMatched = doiMatched || isbnMatched || arxivMatched || Boolean(metadataMatch);
  let status = identityMatched ? "VERIFIED" : "UNCERTAIN";
  if (identityMatched && (indexedCandidate.retracted === true || ["RETRACTED", "RETRACTED_NOTICE"].includes(indexedCandidate.publication_status ?? indexedCandidate.status))) {
    status = "RETRACTED";
  } else if (identityMatched && (indexedCandidate.expression_of_concern === true || (indexedCandidate.publication_status ?? indexedCandidate.status) === "EXPRESSION_OF_CONCERN")) {
    status = "EXPRESSION_OF_CONCERN";
  } else if (identityMatched && ["UPDATE_NOTICE_REVIEW_REQUIRED", "UPDATE_RELATION_REVIEW_REQUIRED", "WITHDRAWN"].includes(indexedCandidate.publication_status)) {
    status = indexedCandidate.publication_relation === "NOTICE_UPDATES_OTHER_WORK"
      ? "UPDATE_NOTICE_REVIEW_REQUIRED" : indexedCandidate.publication_status;
  }
  return {
    ref_id: refId,
    status,
    provider: indexedCandidate.provider || "indexed_record",
    locator: expected.locator || "references",
    access_level: "METADATA_ONLY",
    verified_scope: metadataMatch ? "TITLE_AUTHOR_YEAR" : doiMatched ? "DOI" : isbnMatched ? "ISBN_EDITION"
      : arxivMatched ? "ARXIV_RECORD" : null,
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
  const publicArxiv = contract?.query_contains_private_data === false && allowPublicOperation(contract, "read_public");
  const arxivIds = publicArxiv ? [...new Set(references.map(arxivIdentity).filter(Boolean))].slice(0,20) : [];
  let arxivRecords;

  for (const ref of references) {
    const doi = normalizeDoi(ref.doi);
    const isbn = normalizeIsbn(ref.isbn);
    const arxivId = arxivIdentity(ref);
    const keys = [doi, ref.doi, isbn, ref.isbn, arxivId, ref.ref_id, ref.id, normalizeArabicRefString(ref.title)];
    const key = keys.find(value => value && Object.hasOwn(indexed_records, value));
    let candidate = key ? indexed_records[key] : null;
    const providersAttempted = [];
    let lookupStatus = null;
    if (!candidate && doi && allowPublicOperation(contract, "read_public")) {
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
            provider: "crossref", providers_attempted:providersAttempted, locator: ref.locator || "references", is_fabricated_proof: false });
          continue;
        }
      } else {
        const dc = await lookupDataCite(doi, {fetcher});
        providersAttempted.push("datacite");
        if (dc.doi) {
          candidate = dc;
        } else {
          const oa = await lookupOpenAlexDoi(doi, fetcher);
          providersAttempted.push("openalex");
          if (oa.doi) candidate = oa;
          else if ([cr, dc, oa].every(record => record.http_status === 404)) lookupStatus = "PROVIDER_NOT_FOUND";
        }
      }
    }
    if (!candidate && arxivIds.includes(arxivId)) {
      arxivRecords ??= await lookupArxivBatch(arxivIds,fetcher);
      providersAttempted.push("arxiv");
      candidate = arxivRecords.get(arxivId) ?? null;
      lookupStatus = null;
    }
    if (!candidate && !doi && isbn && contract?.query_contains_private_data === false && allowPublicOperation(contract, "read_public")) {
      providersAttempted.push("openlibrary");
      candidate = await lookupOpenLibraryIsbn(isbn, fetcher);
    }
    if (!candidate && !ref.doi && ref.title && contract?.approved_public_search_query === ref.title &&
        contract.query_contains_private_data === false && allowPublicOperation(contract, "search_public")) {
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
    res.providers_attempted = providersAttempted;
    counts[res.status] = (counts[res.status] || 0) + 1;
    report.push(res);
  }

  return {
    status: "CITATION_AUDIT_COMPLETE",
    total: references.length,
    status_counts: counts,
    planned_provider_chain: PROVIDER_CHAIN,
    annotate_copy_requested: Boolean(annotate),
    ...(annotate && { annotated_references: references.map((ref, i) => ({
      reference:structuredClone(ref), verification:structuredClone(report[i])
    })) }),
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
    || !["FULL_TEXT", "SECTION_REVIEWED", "USER_PROVIDED", "ABSTRACT_ONLY"].includes(access) || !reviewed) {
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
  if (type !== "SPATIAL_REPRODUCIBILITY" && studyMetadata.research_design) {
    const baseGuide = reportingGuides[type];
    const design = studyMetadata.research_design;
    if (!baseGuide.designs.includes(design)) {
      return {status:"DESIGN_NOT_COVERED", checklist_type:type, research_design:design, enabled:false,
        supported_designs:baseGuide.designs};
    }
    const variant = baseGuide.variants?.[design];
    const guide = variant ? {...baseGuide, ...variant} : baseGuide;
    const variantItems = new Map(baseGuide.items.map(item=>[item.id,item]));
    for (const item of variant?.items ?? []) variantItems.set(item.id,item);
    const guideItems = variant
      ? [...variantItems.values()].sort((a,b)=>a.id.localeCompare(b.id,"en",{numeric:true}))
      : baseGuide.items;
    const sections = studyMetadata.sections ?? [];
    const reviews = studyMetadata.reviews ?? [];
    if (!Array.isArray(sections) || !Array.isArray(reviews)) throw new Error("Expected manuscript sections and item reviews");
    const sectionTexts = new Map();
    for (const section of sections) {
      if (typeof section?.id !== "string" || !section.id.trim() || typeof section.text !== "string" ||
          !section.text.trim() || sectionTexts.has(section.id)) throw new Error("Unique section IDs and exact section text required");
      sectionTexts.set(section.id, section.text);
    }
    const manuscriptSha = sectionTexts.size ? createHash("sha256").update(JSON.stringify([...sectionTexts])).digest("hex") : null;
    if (reviews.length && (!manuscriptSha || studyMetadata.reviewed_manuscript_sha256 !== manuscriptSha)) {
      throw new Error("Item reviews must match the current manuscript SHA-256");
    }
    const itemReviews = new Map();
    const validIds = new Set(guideItems.map(item => item.id));
    for (const review of reviews) {
      if (!validIds.has(review?.item_id) || itemReviews.has(review.item_id) || typeof review.reason !== "string" || !review.reason.trim()) {
        throw new Error("A unique known item and documented rationale are required");
      }
      const text = sectionTexts.get(review.section_id);
      if (text === undefined) throw new Error("Unknown reviewed section");
      const decision = review.status;
      if (!["REPORTED", "PARTLY_REPORTED", "MISSING_IN_REVIEWED_SCOPE", "NOT_APPLICABLE"].includes(decision)) throw new Error("Invalid reporting decision");
      const excerpt = review.excerpt;
      const needsExcerpt = decision === "REPORTED" || decision === "PARTLY_REPORTED";
      if (needsExcerpt && (typeof excerpt !== "string" || !excerpt.trim() || !text.includes(excerpt))) {
        throw new Error("Reporting evidence must quote the reviewed section exactly");
      }
      itemReviews.set(review.item_id, {status:decision, section_id:review.section_id,
        reason:review.reason, ...(needsExcerpt && {excerpt})});
    }
    const items = guideItems.map(item => ({...item, status:"NOT_REVIEWED", ...itemReviews.get(item.id)}));
    const status_counts = {};
    for (const item of items) status_counts[item.status] = (status_counts[item.status] ?? 0) + 1;
    return {status:status_counts.NOT_REVIEWED ? "ITEM_REVIEW_INCOMPLETE" : "ITEM_REVIEW_COMPLETE",
      enabled:true, checklist_type:type, research_design:design,
      guide:{url:guide.url, reference:guide.reference, rights:guide.rights}, manuscript_sha256:manuscriptSha,
      items, status_counts, scientific_validity:"NOT_ASSESSED"};
  }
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
