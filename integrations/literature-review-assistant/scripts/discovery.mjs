import {pathToFileURL} from 'node:url';
import {authorize, fingerprint, permits, present, requireThat, runtime, stableId} from './contracts.mjs';
import {publicLink} from './records.mjs';

const {normalizeDoi} = await import(pathToFileURL(runtime('scripts/research.mjs')));
const {crossrefPublicationUpdates, fetchCrossref, reportsCrossrefRetraction} = await import(pathToFileURL(runtime('scripts/crossref.mjs')));
const providers = {
  crossref: {base: 'https://api.crossref.org/works', disciplines: ['general'], capabilities: ['discover','resolve_identity'],
    docs: 'https://www.crossref.org/documentation/retrieve-metadata/rest-api/', authentication: 'none for public access'},
  europe_pmc: {base: 'https://www.ebi.ac.uk/europepmc/webservices/rest/search', disciplines: ['health','life sciences'],
    capabilities: ['discover','resolve_access'], docs: 'https://europepmc.org/RestfulWebService', authentication: 'none for public access'},
  openaire: {base: 'https://api.openaire.eu/graph/v4/research-products', disciplines: ['general'], capabilities: ['resolve_access'],
    docs: 'https://graph.openaire.eu/docs/apis/graph-api/filter-based-queries/research-products/', authentication: 'public API, subject to terms and rate limits'},
  openalex: {disciplines: ['general'], capabilities: ['discover'], docs: 'https://docs.openalex.org/', execution: 'SIRAG'},
  doaj: {disciplines: ['general'], capabilities: ['discover'], docs: 'https://doaj.org/api/guide', execution: 'SIRAG'},
  ekb: {disciplines: ['general'], languages: ['ar','en'], capabilities: ['provided_export'],
    docs: 'https://journals.ekb.eg/', execution: 'manual'},
  eric: {base: 'https://api.ies.ed.gov/eric/', disciplines: ['education'], languages: ['en','es','ar'],
    capabilities: ['discover','resolve_access'], docs: 'https://eric.ed.gov/', authentication: 'none for public access'},
  asjp: {disciplines: ['general'], languages: ['ar','fr','en'], capabilities: ['provided_export'],
    docs: 'https://asjp.cerist.dz/', execution: 'manual'},
  arxiv: {base: 'https://export.arxiv.org/api/query', disciplines: ['engineering','computer science','physics','mathematics'],
    capabilities: ['discover','resolve_access'], docs: 'https://info.arxiv.org/help/api/index.html', authentication: 'none for public access'},
  hal: {base: 'https://api.archives-ouvertes.fr/search/', disciplines: ['general'], languages: ['fr','en','es','de','ar'],
    capabilities: ['discover','resolve_etd','resolve_access'], docs: 'https://api.archives-ouvertes.fr/docs/search', authentication: 'none for public access'},
  zenodo: {base: 'https://zenodo.org/api/records', disciplines: ['general'], capabilities: ['discover','resolve_access'],
    docs: 'https://developers.zenodo.org/', authentication: 'none for public access'},
  consensus: {disciplines: ['general'], capabilities: ['provided_export'], docs: 'https://consensus.app/', execution: 'optional_host'},
  licensed_library: {disciplines: ['general'], capabilities: ['provided_export'], execution: 'optional_host'},
};
export const providerRegistry = Object.freeze(Object.fromEntries(Object.entries(providers).map(([id, provider]) =>
  [id, Object.freeze({id, languages: [], authentication: 'verify host terms and access', execution: 'standalone',
    rate_limit: 'Use response headers and institutional terms; local bound is 1 request per second',
    indexing: 'candidate metadata', rights: 'Evaluate per record; no automated text download',
    last_live_verification: null, fallback: 'Authorized RIS, BibTeX, CSL or CSV export', ...provider})])));

export function planSearch({query, language, provider_ids, limit = 50, max_pages = 3, filters = {}, protocol_sha256}) {
  requireThat(present(query) && query.length <= 1000 && !/[\u0000-\u001f\u007f]/u.test(query) && present(language),
    'Bounded exact query and language required');
  requireThat(Intl.getCanonicalLocales(language).length === 1, 'Invalid search language');
  requireThat(Array.isArray(provider_ids) && provider_ids.length && new Set(provider_ids).size === provider_ids.length &&
    provider_ids.every(id => Object.hasOwn(providerRegistry, id)), 'Distinct registered providers required');
  requireThat(Number.isSafeInteger(limit) && limit >= 1 && limit <= 500 && Number.isSafeInteger(max_pages) &&
    max_pages >= 1 && max_pages <= 10 && filters && typeof filters === 'object' && !Array.isArray(filters), 'Unsupported search bounds');
  requireThat(Object.keys(filters).every(key => ['from_year','through_year'].includes(key)) && Object.values(filters).every(year =>
    Number.isSafeInteger(year) && year >= 1000 && year <= 3000) && (filters.from_year ?? 1000) <= (filters.through_year ?? 3000),
    'Unsupported year filters');
  return provider_ids.map(provider_id => {
    const spec = {provider_id, exact_query: query, language, limit, max_pages, filters, protocol_sha256: protocol_sha256 ?? null};
    return {...spec, search_id: stableId('search', spec), request_digest: fingerprint(spec), status: 'NOT_RUN'};
  });
}

const isCursor = value => typeof value === 'string' && value.length > 0 && value.length <= 4096;
function buildRequest(spec, cursor) {
  const base = providerRegistry[spec.provider_id].base;
  const url = new URL(base);
  const {from_year: from, through_year: through} = spec.filters;
  const size = Math.min(spec.limit, 25);
  if (spec.provider_id === 'crossref') {
    url.searchParams.set('query.bibliographic', spec.exact_query);
    url.searchParams.set('rows', String(size));
    url.searchParams.set('cursor', cursor ?? '*');
    const filters = [from ? `from-pub-date:${from}-01-01` : null, through ? `until-pub-date:${through}-12-31` : null].filter(Boolean);
    if (filters.length) url.searchParams.set('filter', filters.join(','));
  } else if (spec.provider_id === 'europe_pmc') {
    const range = from || through ? ` AND FIRST_PDATE:[${from ?? 1000}-01-01 TO ${through ?? 3000}-12-31]` : '';
    url.searchParams.set('query', `(${spec.exact_query})${range}`);
    url.searchParams.set('format','json');
    url.searchParams.set('pageSize', String(size));
    url.searchParams.set('cursorMark', cursor ?? '*');
  }
  return {url, size};
}

function candidate(provider, row) {
  const doi = normalizeDoi(row.DOI ?? row.doi);
  const title = Array.isArray(row.title) ? row.title[0] : row.title;
  if (!present(title)) return null;
  const year = row.published?.['date-parts']?.[0]?.[0] ?? Number(row.pubYear);
  if (provider === 'crossref') {
    const updates = crossrefPublicationUpdates(row);
    return {route: provider, external_id: doi, title: title.trim(), doi, year: Number.isSafeInteger(year) ? year : null,
      authors: Array.isArray(row.author) ? row.author.map(author => ({family: author.family, given: author.given, literal: author.name})) : [],
      url: publicLink(row.URL), venue: row['container-title']?.[0], type: row.type, language: row.language,
      updates, update_status: reportsCrossrefRetraction(updates) ? 'retracted' : updates.length ? 'review_required' : 'unknown'};
  }
  return {route: provider, external_id: row.id ? `${row.source}:${row.id}` : doi, pmid: row.pmid, doi, title: title.trim(),
    year: Number.isSafeInteger(year) ? year : null, authors: row.authorString?.split(', ') ?? [],
    venue: row.journalTitle, url: row.pmcid && /^PMC\d+$/u.test(row.pmcid) ? `https://europepmc.org/articles/${row.pmcid}` :
      row.pmid && /^\d+$/u.test(String(row.pmid)) ? `https://europepmc.org/article/MED/${row.pmid}` : null,
    access_candidate: row.isOpenAccess === 'Y' ? 'provider_reports_open' : 'unknown'};
}

const pause = milliseconds => new Promise(resolve => setTimeout(resolve, milliseconds));
async function requestJson(url, options, events) {
  const {fetcher, wait, now} = options;
  for (let attempt = 1; attempt <= 3; attempt++) {
    let response;
    const executed_at = new Date(now()).toISOString();
    try {
      response = await fetcher(url, {redirect: 'error', headers: {Accept: 'application/json'}, signal: AbortSignal.timeout(8000)});
    } catch (error) {
      const reason = ['TimeoutError', 'AbortError'].includes(error?.name) ? 'TIMEOUT' : 'NETWORK_FAILURE';
      events.push({executed_at, request_url: url.href, attempt, reason});
      if (attempt === 3) return {error: reason};
      await wait(attempt * 1000);
      continue;
    }
    events.push({executed_at, request_url: url.href, attempt, http_status: response.status});
    if (response.ok) {
      try {
        if (Number(response.headers.get('content-length')) > 5_000_000) return {error: 'RESPONSE_LIMIT'};
        const reader = response.body?.getReader();
        if (!reader) return {error: 'EMPTY_RESPONSE'};
        let total = 0;
        const chunks = [];
        for (;;) {
          const {value, done} = await reader.read();
          if (done) break;
          total += value.length;
          if (total > 5_000_000) { await reader.cancel(); return {error: 'RESPONSE_LIMIT'}; }
          chunks.push(Buffer.from(value));
        }
        return {json: JSON.parse(Buffer.concat(chunks).toString('utf8'))};
      } catch { return {error: 'INVALID_RESPONSE'}; }
    }
    await response.body?.cancel();
    if (![429,500,502,503,504].includes(response.status) || attempt === 3) return {error: `HTTP_${response.status}`};
    const retry = response.headers.get('retry-after');
    const delay = retry ? (/^\d+$/u.test(retry) ? Number(retry) * 1000 : Date.parse(retry) - now()) : attempt * 1000;
    if (delay > 15_000) return {error: `HTTP_${response.status}_RETRY_LATER`, retry_after: retry};
    await wait(Math.max(1000, Number.isFinite(delay) ? delay : 0));
  }
}

export function approvePublicQuery(spec, contract) {
  authorize(contract, 'public_discovery','send_query');
  requireThat(contract.public_query === spec.exact_query && contract.query_contains_private_data === false &&
    contract.approved_providers?.includes(spec.provider_id), 'Exact query, public classification and provider approval required');
}

export async function discover(spec, contract, {checkpoint = null, fetcher = fetch, wait = pause, now = Date.now} = {}) {
  const [validated] = planSearch({query: spec.exact_query, language: spec.language, provider_ids: [spec.provider_id],
    limit: spec.limit, max_pages: spec.max_pages, filters: spec.filters, protocol_sha256: spec.protocol_sha256});
  requireThat(validated.request_digest === spec.request_digest && validated.search_id === spec.search_id, 'Stale query plan');
  if (!['crossref','europe_pmc'].includes(spec.provider_id)) return {status: 'BLOCKED_EXTERNAL',
    search_id: spec.search_id, reason: 'Provider requires a supported host or researcher-provided export'};
  approvePublicQuery(spec, contract);
  const querySpec = Object.fromEntries(Object.keys(validated).map(key => [key, validated[key]]));
  if (checkpoint) {
    requireThat(checkpoint.request_digest === validated.request_digest && checkpoint.search_id === validated.search_id &&
      Array.isArray(checkpoint.pages) && Array.isArray(checkpoint.records) && Array.isArray(checkpoint.events) &&
      (checkpoint.next_cursor === null || isCursor(checkpoint.next_cursor)), 'Checkpoint belongs to a different or invalid query plan');
  }
  const run = checkpoint ? structuredClone(checkpoint) : {...querySpec, records: [], pages: [], events: [], next_cursor: null,
    reported_count: null, fetched_count: 0, dropped_without_title: 0, completed: false};
  if (run.completed) return run;
  run.failure_reason = null;
  const seen = new Set(run.records.map(row => row.record_id));
  for (let page = run.pages.length; page < spec.max_pages && run.fetched_count < spec.limit; page++) {
    if (page > 0) await wait(1000);
    const {url, size} = buildRequest(spec, run.next_cursor);
    const result = await requestJson(url, {fetcher, wait, now}, run.events);
    if (result.error) { run.failure_reason = result.error; run.retry_after = result.retry_after ?? null; break; }
    const body = result.json;
    const crossref = spec.provider_id === 'crossref';
    const rows = crossref ? body?.message?.items : body?.resultList?.result;
    const reported = crossref ? body?.message?.['total-results'] : body?.hitCount;
    const next = crossref ? body?.message?.['next-cursor'] : body?.nextCursorMark;
    if (!Array.isArray(rows) || rows.length > size || !rows.every(row => row && typeof row === 'object')) {
      run.failure_reason = 'INVALID_PROVIDER_RESPONSE'; break;
    }
    run.reported_count = Number.isSafeInteger(reported) && reported >= 0 ? reported : null;
    const bounded = rows.slice(0, spec.limit - run.fetched_count);
    for (const row of bounded) {
      const record = candidate(spec.provider_id, row);
      if (!record) { run.dropped_without_title++; continue; }
      const id = stableId('record', [spec.search_id, record.external_id ?? row]);
      if (seen.has(id)) continue;
      seen.add(id);
      run.records.push({...record, record_id: id, search_id: spec.search_id, captured_at: new Date(now()).toISOString()});
    }
    run.fetched_count += rows.length;
    run.pages.push({page: page + 1, requested_cursor: run.next_cursor, returned: rows.length});
    const exhausted = rows.length < size || run.reported_count !== null && run.fetched_count >= run.reported_count;
    if (exhausted) { run.completed = bounded.length === rows.length; run.next_cursor = null; break; }
    if (!isCursor(next)) { run.failure_reason = 'MISSING_CURSOR'; break; }
    if (next === run.next_cursor && !crossref) { run.failure_reason = 'STALLED_CURSOR'; break; }
    run.next_cursor = next;
  }
  run.coverage = run.completed ? 'PROVIDER_RESPONSE_EXHAUSTED' : 'BOUNDED_OR_INTERRUPTED';
  run.status = run.completed && !run.dropped_without_title ? 'PASS' : run.failure_reason && !run.pages.length ? 'BLOCKED_EXTERNAL' : 'PARTIAL';
  return run;
}

export async function resolveOpenAccess(doi, contract, {fetcher = fetch, wait = pause, now = Date.now} = {}) {
  const id = normalizeDoi(doi);
  requireThat(id && id === contract.public_query && !/[,|!<>]/u.test(id), 'Approve an exact DOI supported by the provider filter');
  const spec = {exact_query: id, provider_id: 'openaire'};
  approvePublicQuery(spec, contract);
  const url = new URL(providerRegistry.openaire.base);
  url.search = new URLSearchParams({filter:'type:publication,ids.doi:'+id, page_size:'5', select:'id,pids,instances'});
  const events = [], response = await requestJson(url, {fetcher, wait, now}, events);
  if (response.error) return {status: 'BLOCKED_EXTERNAL', failure_reason: response.error, events};
  const rows = response.json?.results;
  if (!Array.isArray(rows)) return {status: 'PARTIAL', failure_reason: 'UNRECOGNIZED_ACCESS_RESPONSE', events};
  const candidates = new Map();
  const list = value => Array.isArray(value) ? value : [];
  for (const row of rows) {
    if (!list(row?.pids).some(pid => pid?.scheme?.toLowerCase() === 'doi' && normalizeDoi(pid?.value) === id)) continue;
    for (const instance of list(row.instances)) {
      if (instance?.accessRight?.code !== 'c_abf2' &&
          !['open','open access'].includes(String(instance?.accessRight?.label).toLowerCase())) continue;
      for (const value of list(instance.urls)) {
        const link = publicLink(value);
        if (link) candidates.set(link, {url:link, provider_record_id:row.id ?? null, declared_license:instance.license ?? null});
      }
    }
  }
  return {status: 'PASS', access_candidates: [...candidates.keys()], provenance: [...candidates.values()],
    matched_products:rows.length, rights: 'UNVERIFIED', downloaded: false, events};
}

export async function resolveIdentity(expected, contract, {fetcher = fetch} = {}) {
  authorize(contract,'public_identity','send_query');
  const doi = normalizeDoi(expected?.doi);
  requireThat(doi && doi === contract.public_query && contract.query_contains_private_data === false &&
    contract.approved_providers?.includes('crossref'), 'Approve the exact public DOI and Crossref first');
  // SIRAG receives the comparison metadata locally and submits only the DOI to Crossref.
  return fetchCrossref({...expected,doi}, {network_policy:'ALLOW',allowed_actions:['network'],forbidden_actions:[],
    action_approvals:['network']}, {fetcher});
}

export function licensedRoute(provider, contract, {host_connected = false, host_policy = 'DENY'} = {}) {
  requireThat(['consensus','licensed_library'].includes(provider), 'Unknown licensed route');
  const allowed = host_policy === 'ALLOW' && permits(contract, 'account') && permits(contract, 'send_query');
  return {status: allowed && host_connected ? 'NOT_RUN' : 'BLOCKED_EXTERNAL',
    path: allowed && host_connected ? 'AUTHORIZED_HOST_HANDOFF' : 'PROVIDED_EXPORT',
    can_download: allowed && host_connected && permits(contract, 'download'),
    can_save: allowed && host_connected && permits(contract, 'download') && permits(contract, 'save_retrieved'),
    can_share: false, external_invoked: false};
}
