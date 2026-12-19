/**
 * SIRAG Citation Expansion & Reading Map Engine (S2 + S3).
 *
 * Independent MIT implementation inside SIRAG integrating backward/forward
 * snowballing, co-citation foundations (A1/A2/B/C), multi-path provenance,
 * strict Arabic/regional academic preservation (academic_geo_arabic profile),
 * and bounded OpenAlex/Semantic Scholar expansion gated by TaskContract.
 */
import { createHash } from "node:crypto";
import { normalizeScholarTitle } from "./literature_discovery.mjs";
import { exportReferences } from "./references.mjs";

const ROLE_PRIORITY = {
  baseline: 7,
  benchmarked_model: 6,
  compared_dataset: 5,
  compared_benchmark: 4,
  related: 3,
  eval_dataset: 2,
  background: 1,
};

const PROFILES = {
  academic_geo_arabic: {
    name: "academic_geo_arabic",
    min_foundation_citations: 0,
    allow_stars_route: false,
    latest_months: 30,
    min_latest_share: 0.15,
    min_latest_support: 4,
    min_eligible_floor: 10,
    corpus_size_ref: 214_000_000,
    preserve_non_doi_theses: true,
  },
  cs_ml_velocity: {
    name: "cs_ml_velocity",
    min_foundation_citations: 100,
    allow_stars_route: true,
    latest_months: 30,
    min_latest_share: 0.15,
    min_latest_support: 4,
    min_eligible_floor: 10,
    corpus_size_ref: 214_000_000,
    preserve_non_doi_theses: true,
  },
};

function cleanStr(v, max = 500) {
  if (typeof v !== "string") return null;
  const s = v.replace(/\s+/g, " ").trim();
  return s ? s.slice(0, max) : null;
}

export function normalizeDoi(doi) {
  const s = cleanStr(doi, 200);
  if (!s) return null;
  const stripped = s.replace(/^https?:\/\/(?:dx\.)?doi\.org\//i, "").replace(/^doi:\s*/i, "").trim().toLowerCase();
  return /^10\.\d{4,9}\/\S+$/.test(stripped) ? stripped : null;
}

export function normalizeWorkIdentity(raw = {}) {
  if (!raw || typeof raw !== "object") throw new Error("Work record object required");
  const doi = normalizeDoi(raw.doi);
  const openalexId = cleanStr(raw.openalex_id, 120)?.replace(/^https?:\/\/openalex\.org\//i, "") ?? null;
  const arxivId = cleanStr(raw.arxiv_id, 60)?.replace(/^arxiv:/i, "") ?? null;
  const universityRepo = cleanStr(raw.university_repo, 300);
  const localSourceId = cleanStr(raw.local_source_id, 200);
  const explicitId = cleanStr(raw.id, 200);
  const title = cleanStr(raw.title ?? raw.original_title, 500) ?? "Untitled work";
  const normTitle = normalizeScholarTitle(title);
  const year = Number.isInteger(raw.year) ? raw.year : (/^\d{4}$/.test(String(raw.year ?? "")) ? Number(raw.year) : null);

  let canonicalId = explicitId;
  let identityKind = "local_id";
  if (doi) {
    canonicalId = explicitId ?? `doi:${doi}`;
    identityKind = "doi";
  } else if (openalexId) {
    canonicalId = explicitId ?? `oa:${openalexId}`;
    identityKind = "openalex";
  } else if (arxivId) {
    canonicalId = explicitId ?? `arxiv:${arxivId}`;
    identityKind = "arxiv";
  } else if (universityRepo) {
    canonicalId = explicitId ?? `repo:${createHash("sha256").update(universityRepo).digest("hex").slice(0, 12)}`;
    identityKind = "university_repo";
  } else if (localSourceId) {
    canonicalId = explicitId ?? `local:${localSourceId}`;
    identityKind = "local_source_id";
  } else if (!canonicalId) {
    canonicalId = `unverified:${createHash("sha256").update(`${normTitle}|${year ?? ""}`).digest("hex").slice(0, 12)}`;
    identityKind = "title_year_provisional";
  }

  const authors = Array.isArray(raw.authors)
    ? raw.authors.map(a => (typeof a === "string" ? cleanStr(a, 160) : cleanStr(a?.name ?? a?.display_name, 160))).filter(Boolean)
    : [];

  const hasReferenceList = Array.isArray(raw.references) || Array.isArray(raw.cites) || Array.isArray(raw.referenced_works);
  const references = hasReferenceList
    ? [...new Set([...(raw.references ?? []), ...(raw.cites ?? []), ...(raw.referenced_works ?? [])].map(x => cleanStr(typeof x === "string" ? x : x?.id ?? x?.doi, 200)).filter(Boolean))]
    : null;

  return {
    id: canonicalId,
    identity_kind: identityKind,
    doi,
    openalex_id: openalexId,
    arxiv_id: arxivId,
    university_repo: universityRepo,
    local_source_id: localSourceId,
    title,
    normalized_title: normTitle,
    year,
    authors,
    language: cleanStr(raw.language, 20) ?? (/[\u0600-\u06FF]/.test(title) ? "ar" : "en"),
    version_kind: cleanStr(raw.version_kind, 60) ?? "published_article",
    work_kind: cleanStr(raw.work_kind, 40) ?? "method",
    is_survey: raw.is_survey === true,
    citations: typeof raw.citations === "number" ? raw.citations : (typeof raw.cited_by_count === "number" ? raw.cited_by_count : null),
    months_old: typeof raw.months_old === "number" ? raw.months_old : null,
    code_repo: raw.code_repo && typeof raw.code_repo === "object"
      ? {
          url: cleanStr(raw.code_repo.url, 400),
          verified: raw.code_repo.verified === true,
          stars: typeof raw.code_repo.stars === "number" ? raw.code_repo.stars : null,
          repo_months: typeof raw.code_repo.repo_months === "number" ? raw.code_repo.repo_months : null,
          docs_score: typeof raw.code_repo.docs_score === "number" ? raw.code_repo.docs_score : null,
          executed: false,
        }
      : null,
    references,
    reference_list_available: hasReferenceList,
    reference_roles: raw.reference_roles && typeof raw.reference_roles === "object" ? raw.reference_roles : {},
    publication_status: cleanStr(raw.publication_status, 60) ?? "UNVERIFIED",
    verification_status: cleanStr(raw.verification_status, 60) ?? "UNVERIFIED",
    source_url: cleanStr(raw.source_url, 500),
    locator: cleanStr(raw.locator, 200),
  };
}

export function inferReferenceRole(evidence = {}) {
  const kind = String(evidence.citation_context_kind ?? "").toLowerCase();
  const text = String(evidence.sentence ?? evidence.context ?? "").toLowerCase();
  const tableKind = String(evidence.table_kind ?? "results").toLowerCase();
  const topicOverlap = typeof evidence.topic_overlap === "number" ? evidence.topic_overlap : 0;

  if (evidence.spans_multiple_rows === true) return "background";
  if (kind === "table_row" || kind === "table_row_label") {
    if (tableKind === "dataset" || /dataset|benchmark\s+statistics/i.test(tableKind)) return "compared_dataset";
    return evidence.seed_type === "benchmark" ? "benchmarked_model" : "baseline";
  }
  if (kind === "table_header") {
    return evidence.seed_type === "dataset" ? "compared_dataset" : "eval_dataset";
  }
  if (kind === "comparison_sentence" || /\b(compared with|outperforms|baseline|versus|vs\.|unlike|مقارنة بـ|يتفوق على)\b/i.test(text)) {
    if (/\b(we use|we adopt|we follow|build on|built on|using|backbone|نستخدم|نعتمد على)\b/i.test(text)) {
      return "background";
    }
    return "baseline";
  }
  if (kind === "related_work" || topicOverlap >= 0.2) return "related";
  return "background";
}

export function computeVelocityScore(work, { recent_months = 12, allow_stars_route = false } = {}) {
  const cites = Math.max(0, Number(work.citations ?? 0));
  const months = Math.max(1, Number(work.months_old ?? 12));
  let score = Math.log10(1 + cites / months);
  if (allow_stars_route && work.code_repo?.verified === true && typeof work.code_repo.stars === "number") {
    const docsOk = (work.code_repo.docs_score ?? 0) >= 4;
    const effStars = docsOk ? work.code_repo.stars : work.code_repo.stars / 2;
    const rMonths = Math.max(1, Number(work.code_repo.repo_months ?? months));
    score += 0.5 * Math.log10(1 + effStars / rMonths);
  }
  if (typeof work.months_old === "number" && work.months_old <= recent_months) score += 0.5;
  if (work.is_survey === true) score -= 0.5;
  return Number(score.toFixed(4));
}

/**
 * Build a deterministic, cycle-safe local reading map from one or more seeds
 * and a local corpus of works, preserving every discovery path and exact
 * reference-list coverage denominators.
 */
export function buildLocalReadingMap({
  seeds = [],
  works = [],
  profile = "academic_geo_arabic",
  max_foundations = 6,
  max_followups = 15,
  max_latest = 8,
  allow_unverified_export = false,
} = {}) {
  if (!PROFILES[profile]) throw new Error(`Unsupported citation expansion profile: ${profile}`);
  const cfg = PROFILES[profile];
  if (!Array.isArray(seeds) || !seeds.length) throw new Error("At least one seed ID or record is required");
  if (!Array.isArray(works) || !works.length) throw new Error("At least one work record is required");

  const normalizedWorks = works.map(normalizeWorkIdentity);
  const workById = new Map();
  const titleBuckets = new Map();
  const ambiguousMatches = [];

  for (const w of normalizedWorks) {
    if (workById.has(w.id)) {
      throw new Error(`Duplicate canonical work ID: ${w.id}`);
    }
    workById.set(w.id, w);
    if (w.normalized_title) {
      if (!titleBuckets.has(w.normalized_title)) titleBuckets.set(w.normalized_title, []);
      titleBuckets.get(w.normalized_title).push(w);
    }
  }

  // Flag title-only collisions for human review — never silently merge by title alone!
  for (const [normTitle, bucket] of titleBuckets.entries()) {
    if (bucket.length > 1) {
      const distinctIds = bucket.map(x => x.id);
      const distinctDois = new Set(bucket.map(x => x.doi).filter(Boolean));
      if (distinctDois.size !== 1 || bucket.some(x => !x.doi)) {
        ambiguousMatches.push({
          normalized_title: normTitle,
          status: "REVIEW_REQUIRED",
          reason: "Same normalized title across distinct records without single shared DOI; never merged automatically.",
          candidate_ids: distinctIds,
        });
      }
    }
  }

  const seedIds = seeds.map(s => (typeof s === "string" ? cleanStr(s, 200) : normalizeWorkIdentity(s).id)).filter(Boolean);
  const seedSet = new Set(seedIds);
  for (const sid of seedIds) {
    if (!workById.has(sid)) throw new Error(`Seed work not found in supplied works: ${sid}`);
  }

  // Record every directed edge (citing -> cited) and preserve all discovery paths without cycles
  const edges = [];
  const incomingPaths = new Map(); // targetId -> array of path descriptors
  const forwardCiters = new Map(); // seedId -> array of citing works
  const visitedExpansion = new Set();

  let seedRefListsPresent = 0;
  const seedsMissingRefs = [];

  for (const sid of seedIds) {
    const sw = workById.get(sid);
    visitedExpansion.add(sid);
    if (!sw.reference_list_available) {
      seedsMissingRefs.push(sid);
      continue;
    }
    seedRefListsPresent++;
    for (const targetId of sw.references) {
      if (targetId === sid) continue; // ignore self-citation cycle
      const roleSpec = sw.reference_roles[targetId];
      const role = typeof roleSpec === "string"
        ? roleSpec
        : (roleSpec && typeof roleSpec === "object" ? inferReferenceRole(roleSpec) : "related");
      const edge = {
        citing_id: sid,
        cited_id: targetId,
        seed_id: sid,
        depth: 1,
        discovery_direction: "backward",
        source: "local_corpus",
        locator: (roleSpec && typeof roleSpec === "object" ? cleanStr(roleSpec.locator, 120) : null) ?? sw.locator ?? "references",
        role,
        known_in_corpus: workById.has(targetId),
      };
      edges.push(edge);
      if (!incomingPaths.has(targetId)) incomingPaths.set(targetId, []);
      incomingPaths.get(targetId).push({
        seed_id: sid,
        via_id: sid,
        direction: "backward",
        depth: 1,
        role,
        locator: edge.locator,
      });
    }
  }

  // Forward links from supplied works citing any seed (cycle-safe)
  for (const w of normalizedWorks) {
    if (!w.reference_list_available) continue;
    for (const targetId of w.references) {
      if (targetId === w.id) continue;
      if (seedSet.has(targetId) && !seedSet.has(w.id)) {
        const edge = {
          citing_id: w.id,
          cited_id: targetId,
          seed_id: targetId,
          depth: 1,
          discovery_direction: "forward",
          source: "local_corpus",
          locator: w.locator ?? "references",
          role: "follow_up",
          known_in_corpus: true,
        };
        edges.push(edge);
        if (!forwardCiters.has(w.id)) forwardCiters.set(w.id, []);
        forwardCiters.get(w.id).push({ seed_id: targetId, direction: "forward", depth: 1, locator: edge.locator });
      }
    }
  }

  // Backward co-citation from seeds + A1 compared works (depth <= 2, strictly cycle-safe via visitedExpansion)
  const a1Ids = new Set();
  for (const [targetId, paths] of incomingPaths.entries()) {
    if (seedSet.has(targetId)) continue;
    const bestRole = paths.reduce((best, p) => ((ROLE_PRIORITY[p.role] ?? 0) > (ROLE_PRIORITY[best] ?? 0) ? p.role : best), "background");
    if (["baseline", "benchmarked_model", "compared_dataset", "compared_benchmark"].includes(bestRole) || paths.length >= 2) {
      a1Ids.add(targetId);
    }
  }

  const cociteSources = [...seedIds, ...[...a1Ids].filter(id => workById.has(id) && !visitedExpansion.has(id))];
  let cociteRefListsInspected = 0;
  const backwardCociteCounts = new Map(); // refId -> Set of citing works among seeds + A1

  for (const srcId of new Set(cociteSources)) {
    const srcWork = workById.get(srcId);
    if (!srcWork?.reference_list_available) continue;
    cociteRefListsInspected++;
    for (const refId of srcWork.references) {
      if (refId === srcId || seedSet.has(refId)) continue;
      if (!backwardCociteCounts.has(refId)) backwardCociteCounts.set(refId, new Set());
      backwardCociteCounts.get(refId).add(srcId);
      if (!seedSet.has(srcId)) {
        if (!incomingPaths.has(refId)) incomingPaths.set(refId, []);
        incomingPaths.get(refId).push({
          seed_id: [...seedIds][0],
          via_id: srcId,
          direction: "cocitation_backward",
          depth: 2,
          role: "foundation_candidate",
          locator: srcWork.locator ?? "references",
        });
      }
    }
  }

  // Build section A1 (compared & direct backward recommendations, deduplicated with all discovery paths)
  const sectionA1 = [];
  for (const [targetId, paths] of incomingPaths.entries()) {
    if (seedSet.has(targetId)) continue;
    const backwardPaths = paths.filter(p => p.direction === "backward");
    if (!backwardPaths.length) continue;
    const work = workById.get(targetId);
    const bestRole = backwardPaths.reduce((b, p) => ((ROLE_PRIORITY[p.role] ?? 0) > (ROLE_PRIORITY[b] ?? 0) ? p.role : b), "background");
    sectionA1.push({
      id: targetId,
      title: work?.title ?? null,
      year: work?.year ?? null,
      doi: work?.doi ?? null,
      university_repo: work?.university_repo ?? null,
      known_in_corpus: Boolean(work),
      role: bestRole,
      discovery_paths: backwardPaths,
      path_count: backwardPaths.length,
      code_repo: work?.code_repo ?? null,
      recommendation_reason: backwardPaths.length > 1
        ? `Cited by ${backwardPaths.length} of ${seedRefListsPresent} inspected seed reference lists (role: ${bestRole}).`
        : `Direct backward reference from ${backwardPaths[0].seed_id} (role: ${bestRole}).`,
      limitation: !work
        ? "External cited ID not yet retrieved in local corpus; identity and content unverified."
        : (seedsMissingRefs.length > 0 ? `Reference lists missing for ${seedsMissingRefs.length} seed(s); co-citation count is partial.` : null),
    });
  }
  sectionA1.sort((x, y) => (y.path_count - x.path_count) || ((ROLE_PRIORITY[y.role] ?? 0) - (ROLE_PRIORITY[x.role] ?? 0)) || x.id.localeCompare(y.id));

  // Build section A2 (co-cited foundations beyond seeds and direct A1 table baselines)
  const sectionA2 = [];
  const nb = Math.max(1, cociteRefListsInspected);
  for (const [refId, citers] of backwardCociteCounts.entries()) {
    if (seedSet.has(refId)) continue;
    const kb = citers.size;
    if (kb < 2) continue;
    const work = workById.get(refId);
    const citesCount = work?.citations ?? 1;
    if (citesCount < cfg.min_foundation_citations) continue;
    const idf = Math.log(cfg.corpus_size_ref / Math.max(1, citesCount));
    const score = Number(((kb / nb) * idf).toFixed(4));
    sectionA2.push({
      id: refId,
      title: work?.title ?? null,
      year: work?.year ?? null,
      work_kind: work?.work_kind ?? "unknown",
      k_b: kb,
      n_b: cociteRefListsInspected,
      cocited_by: [...citers].sort(),
      specificity_score: score,
      discovery_paths: incomingPaths.get(refId) ?? [],
      recommendation_reason: `Co-cited by ${kb}/${cociteRefListsInspected} inspected seed/core reference lists.`,
    });
  }
  sectionA2.sort((x, y) => (y.k_b - x.k_b) || (y.specificity_score - x.specificity_score) || x.id.localeCompare(y.id));

  // Build section B (follow-ups citing any seed)
  const sectionB = [];
  for (const [citerId, paths] of forwardCiters.entries()) {
    const work = workById.get(citerId);
    sectionB.push({
      id: citerId,
      title: work.title,
      year: work.year,
      doi: work.doi,
      university_repo: work.university_repo,
      cites_seeds: paths.map(p => p.seed_id),
      discovery_paths: paths,
      velocity_score: computeVelocityScore(work, { allow_stars_route: cfg.allow_stars_route }),
      code_repo: work.code_repo,
      recommendation_reason: `Follow-up work citing seed(s): ${paths.map(p => p.seed_id).join(", ")}.`,
    });
  }
  sectionB.sort((x, y) => (y.velocity_score - x.velocity_score) || x.id.localeCompare(y.id));

  // Build section C (latest works cited by >=15% of later area works with support >= 4 & eligible >= 10)
  const recentWorks = normalizedWorks.filter(w => !seedSet.has(w.id) && w.reference_list_available && (w.months_old == null || w.months_old <= cfg.latest_months));
  const forwardCocite = new Map();
  for (const rw of recentWorks) {
    for (const refId of rw.references) {
      if (seedSet.has(refId)) continue;
      if (!forwardCocite.has(refId)) forwardCocite.set(refId, []);
      forwardCocite.get(refId).push(rw);
    }
  }
  const sectionC = [];
  for (const [refId, citers] of forwardCocite.entries()) {
    const work = workById.get(refId);
    if (!work || (work.months_old != null && work.months_old > cfg.latest_months)) continue;
    const eligible = Math.max(cfg.min_eligible_floor, recentWorks.filter(rw => (rw.year ?? 9999) >= (work.year ?? 0)).length);
    const support = citers.length;
    const share = support / eligible;
    if (support >= cfg.min_latest_support && share >= cfg.min_latest_share) {
      sectionC.push({
        id: refId,
        title: work.title,
        year: work.year,
        support,
        eligible,
        share: Number(share.toFixed(4)),
        recommendation_reason: `Cited by ${Math.round(share * 100)}% (${support}/${eligible}) of eligible recent area works.`,
      });
    }
  }
  sectionC.sort((x, y) => (y.share - x.share) || x.id.localeCompare(y.id));

  // Build exportable references for accepted verified corpus items
  const verifiedForExport = normalizedWorks
    .filter(w => ["VERIFIED_METADATA", "REVIEWED_SOURCE"].includes(w.verification_status))
    .map(w => ({
      id: w.id,
      title: w.title,
      authors: (w.authors.length ? w.authors : ["Unknown"]).map(a => (typeof a === "string" ? { literal: a } : a)),
      year: w.year ?? 2026,
      doi: w.doi ?? undefined,
      url: w.source_url ?? undefined,
      verification_status: w.verification_status,
      publication_status: w.publication_status,
    }));
  const referenceExport = verifiedForExport.length
    ? exportReferences(verifiedForExport, { allowUnverified: allow_unverified_export })
    : { status: "NO_VERIFIED_RECORDS", accepted_count: 0, excluded_count: 0 };

  return {
    schema_version: "1.0",
    profile: cfg.name,
    coverage_mode: "LOCAL_SUPPLIED_CORPUS",
    seeds: seedIds,
    coverage: {
      seeds_total: seedIds.length,
      seed_reference_lists_inspected: seedRefListsPresent,
      seeds_missing_reference_lists: seedsMissingRefs,
      cocitation_reference_lists_inspected: cociteRefListsInspected,
      coverage_statement: seedsMissingRefs.length
        ? `Inspected ${seedRefListsPresent} of ${seedIds.length} seed reference lists; missing lists (${seedsMissingRefs.join(", ")}) prevent claiming unique citation.`
        : `Inspected all ${seedIds.length} of ${seedIds.length} supplied seed reference lists.`,
    },
    reading_map: {
      A1_compared_and_backward: sectionA1,
      A2_cocited_foundations: sectionA2.slice(0, max_foundations * 2),
      B_follow_ups: sectionB.slice(0, max_followups),
      C_latest_models_or_works: sectionC.slice(0, max_latest),
    },
    edges,
    external_cited_ids: [...new Set(edges.filter(e => !e.known_in_corpus).map(e => e.cited_id))].sort(),
    ambiguous_matches: ambiguousMatches,
    code_links: normalizedWorks.filter(w => w.code_repo?.url).map(w => ({ work_id: w.id, ...w.code_repo })),
    reference_export: referenceExport,
    reading_priority_separate_from_inclusion: true,
    limitations: "Reading priority is strictly separate from systematic review inclusion and evidence strength. Code repositories are metadata links only and are never executed.",
  };
}

/**
 * S3: Bounded, resumable OpenAlex citation expansion gated by explicit TaskContract.
 * Separates HTTP 429 / network failures / missing reference lists from genuine 0-hit responses.
 */
export async function expandCitationNetworkBounded({
  seeds = [],
  contract = null,
  fetcher = fetch,
  directions = ["backward", "forward"],
  max_depth = 1,
  max_per_seed_direction = 20,
  max_requests = 10,
  resume_state = null,
  profile = "academic_geo_arabic",
} = {}) {
  if (!Array.isArray(seeds) || !seeds.length) throw new Error("At least one seed work with openalex_id or doi required");
  if (max_depth < 1 || max_depth > 2) throw new Error("max_depth must be 1 or 2");
  if (!contract || contract.network_policy !== "ALLOW" || !Array.isArray(contract.action_approvals) || !contract.action_approvals.includes("network") || contract.query_contains_private_data !== false) {
    return {
      status: "BLOCKED",
      reason: "Explicit network authorization (network_policy=ALLOW, action_approvals=['network'], query_contains_private_data=false) required before citation expansion.",
      requests_used: 0,
      edges: [],
      works: [],
    };
  }

  let requestsUsed = 0;
  const completedKeys = new Set(Array.isArray(resume_state?.completed_keys) ? resume_state.completed_keys : []);
  const collectedWorks = new Map();
  const collectedEdges = [];
  const errors = [];
  const providerStatus = [];
  let budgetExhausted = false;

  const normalizedSeeds = seeds.map(s => (typeof s === "string" ? normalizeWorkIdentity({ id: s, openalex_id: s }) : normalizeWorkIdentity(s)));
  for (const s of normalizedSeeds) collectedWorks.set(s.id, s);

  const safeFetchJson = async (url, meta) => {
    if (requestsUsed >= max_requests) {
      budgetExhausted = true;
      return { ok: false, status: "BUDGET_EXHAUSTED", http_status: null };
    }
    requestsUsed++;
    try {
      const res = await fetcher(url, { headers: { Accept: "application/json" }, redirect: "error" });
      if (!res || !res.ok) {
        const code = res?.status ?? null;
        const kind = code === 429 ? "RATE_LIMITED_429" : "HTTP_ERROR";
        errors.push({ ...meta, kind, http_status: code, url });
        providerStatus.push({ ...meta, status: kind, http_status: code });
        return { ok: false, status: kind, http_status: code };
      }
      const json = await res.json();
      providerStatus.push({ ...meta, status: "OK", http_status: res.status ?? 200 });
      return { ok: true, status: "OK", json };
    } catch (err) {
      errors.push({ ...meta, kind: "NETWORK_OR_PARSE_ERROR", message: String(err?.message ?? err), url });
      providerStatus.push({ ...meta, status: "NETWORK_OR_PARSE_ERROR", http_status: null });
      return { ok: false, status: "NETWORK_OR_PARSE_ERROR", http_status: null };
    }
  };

  for (const seed of normalizedSeeds) {
    const oaId = seed.openalex_id;
    if (!oaId) {
      errors.push({ seed_id: seed.id, direction: "all", kind: "MISSING_OPENALEX_ID" });
      continue;
    }
    if (directions.includes("backward")) {
      const key = `${oaId}:backward`;
      if (!completedKeys.has(key)) {
        const url = `https://api.openalex.org/works/${encodeURIComponent(oaId)}`;
        const r = await safeFetchJson(url, { seed_id: seed.id, openalex_id: oaId, direction: "backward" });
        if (r.status === "BUDGET_EXHAUSTED") break;
        if (r.ok) {
          const refs = Array.isArray(r.json?.referenced_works) ? r.json.referenced_works : null;
          if (!refs) {
            errors.push({ seed_id: seed.id, direction: "backward", kind: "REFERENCE_LIST_UNAVAILABLE" });
          } else {
            const trimmed = refs.slice(0, max_per_seed_direction).map(x => String(x).replace(/^https?:\/\/openalex\.org\//i, ""));
            seed.references = trimmed;
            seed.reference_list_available = true;
            for (const targetOa of trimmed) {
              collectedEdges.push({
                citing_id: seed.id,
                cited_id: `oa:${targetOa}`,
                seed_id: seed.id,
                depth: 1,
                discovery_direction: "backward",
                source: "openalex",
                locator: `openalex:${oaId}#referenced_works`,
              });
            }
          }
          completedKeys.add(key);
        }
      }
    }
    if (directions.includes("forward") && !budgetExhausted) {
      const key = `${oaId}:forward`;
      if (!completedKeys.has(key)) {
        const url = `https://api.openalex.org/works?filter=cites:${encodeURIComponent(oaId)}&per-page=${Math.min(50, max_per_seed_direction)}`;
        const r = await safeFetchJson(url, { seed_id: seed.id, openalex_id: oaId, direction: "forward" });
        if (r.status === "BUDGET_EXHAUSTED") break;
        if (r.ok) {
          const results = Array.isArray(r.json?.results) ? r.json.results.slice(0, max_per_seed_direction) : [];
          for (const item of results) {
            const citerOa = String(item.id ?? "").replace(/^https?:\/\/openalex\.org\//i, "");
            if (!citerOa || citerOa === oaId) continue;
            const citerWork = normalizeWorkIdentity({
              id: `oa:${citerOa}`,
              openalex_id: citerOa,
              doi: item.doi ?? null,
              title: item.title ?? "Untitled",
              year: item.publication_year ?? null,
              cited_by_count: item.cited_by_count ?? null,
              references: [seed.id],
              publication_status: item.is_retracted ? "RETRACTED_NOTICE" : "UNVERIFIED",
            });
            if (!collectedWorks.has(citerWork.id)) collectedWorks.set(citerWork.id, citerWork);
            collectedEdges.push({
              citing_id: citerWork.id,
              cited_id: seed.id,
              seed_id: seed.id,
              depth: 1,
              discovery_direction: "forward",
              source: "openalex",
              locator: `openalex:cites:${oaId}`,
            });
          }
          completedKeys.add(key);
        }
      }
    }
  }

  const mapResult = buildLocalReadingMap({
    seeds: normalizedSeeds.map(s => s.id),
    works: [...collectedWorks.values()],
    profile,
  });

  const status = errors.length === 0 && !budgetExhausted
    ? "COMPLETE_WITHIN_BUDGET"
    : (collectedEdges.length > 0 || completedKeys.size > 0 ? "PARTIAL" : "UNVERIFIED");

  return {
    schema_version: "1.0",
    status,
    provider: "openalex",
    checked_at: new Date().toISOString(),
    budget: { max_requests, requests_used: requestsUsed, max_per_seed_direction, max_depth, budget_exhausted: budgetExhausted },
    resume_state: { completed_keys: [...completedKeys].sort() },
    provider_status: providerStatus,
    errors,
    reading_map: mapResult.reading_map,
    coverage: mapResult.coverage,
    edges: collectedEdges,
    works_count: collectedWorks.size,
    limitations: "Bounded OpenAlex citation traversal only; 429/network errors/budget caps are explicitly disclosed and never treated as zero citations.",
  };
}
