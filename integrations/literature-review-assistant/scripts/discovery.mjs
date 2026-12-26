import {pathToFileURL} from 'node:url';
import {authorize, fingerprint, permits, present, requireThat, runtime, stableId, validateRemoteUrl} from './contracts.mjs';
import {publicLink} from './records.mjs';

const {normalizeDoi} = await import(pathToFileURL(runtime('scripts/research.mjs')));
const {crossrefPublicationUpdates, fetchCrossref, reportsCrossrefRetraction} = await import(pathToFileURL(runtime('scripts/crossref.mjs')));
const STANDALONE_PROVIDERS = new Set(['crossref', 'europe_pmc', 'openalex', 'doaj', 'arxiv', 'hal', 'zenodo', 'eric']);
const providers = {
  crossref: {base: 'https://api.crossref.org/works', disciplines: ['general'], capabilities: ['discover','resolve_identity'],
    docs: 'https://www.crossref.org/documentation/retrieve-metadata/rest-api/', authentication: 'none for public access'},
  europe_pmc: {base: 'https://www.ebi.ac.uk/europepmc/webservices/rest/search', disciplines: ['health','life sciences'],
    capabilities: ['discover','resolve_access'], docs: 'https://europepmc.org/RestfulWebService', authentication: 'none for public access'},
  openaire: {base: 'https://api.openaire.eu/graph/v4/research-products', disciplines: ['general'], capabilities: ['resolve_access'],
    docs: 'https://graph.openaire.eu/docs/apis/graph-api/filter-based-queries/research-products/', authentication: 'public API, subject to terms and rate limits'},
  unpaywall: {base: 'https://api.unpaywall.org/v2', disciplines: ['general'], capabilities: ['resolve_access'],
    docs: 'https://unpaywall.org/products/api', authentication: 'email via UNPAYWALL_EMAIL environment variable'},
  core: {base: 'https://api.core.ac.uk/v3/search/works', disciplines: ['general'], capabilities: ['resolve_access'],
    docs: 'https://core.ac.uk/services/api', authentication: 'API key via CORE_API_KEY environment variable'},
  openalex: {base: 'https://api.openalex.org/works', disciplines: ['general'], capabilities: ['discover','resolve_access'],
    docs: 'https://docs.openalex.org/', execution: 'standalone', authentication: 'none for public access (optional polite mailto via OPENALEX_EMAIL)'},
  doaj: {base: 'https://doaj.org/api/search/articles', disciplines: ['general'], capabilities: ['discover','resolve_access'],
    docs: 'https://doaj.org/api/guide', execution: 'standalone', authentication: 'none for public access'},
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

export function providerStatus(providerId) {
  if (!Object.hasOwn(providerRegistry, providerId)) return {provider_id: providerId, registered: false, status: 'NOT_APPLICABLE'};
  const p = providerRegistry[providerId];
  const needsUnpaywallEmail = providerId === 'unpaywall' && !present(process.env.UNPAYWALL_EMAIL);
  const needsCoreKey = providerId === 'core' && !present(process.env.CORE_API_KEY);
  return {
    provider_id: providerId, registered: true, execution: p.execution,
    capabilities: p.capabilities, languages: p.languages,
    automated_discover: STANDALONE_PROVIDERS.has(providerId),
    credentials_ready: !(needsUnpaywallEmail || needsCoreKey),
    missing_env: needsUnpaywallEmail ? 'UNPAYWALL_EMAIL' : needsCoreKey ? 'CORE_API_KEY' : null,
    status: p.execution === 'manual' || p.execution === 'optional_host' ? 'MANUAL_OR_HOST_REQUIRED'
      : (needsUnpaywallEmail || needsCoreKey) ? 'BLOCKED_EXTERNAL' : 'READY',
  };
}

export function normalizeAccessTier(record = {}) {
  const raw = String(record.access_level ?? record.inspected_scope ?? '').toLowerCase();
  if (raw === 'full' || raw === 'full_text' || raw === 'partial') return 'FULL_TEXT';
  if (raw === 'abstract' || raw === 'abstract_available' || present(record.abstract)) return 'ABSTRACT_AVAILABLE';
  if (raw === 'unavailable' || raw === 'uninspected') return 'UNAVAILABLE';
  return 'METADATA_ONLY';
}

export function buildArabicQueryVariants(query) {
  requireThat(present(query), 'Non-empty query required');
  const original = query.trim();
  const normalized = original
    .replace(/[\u0640\u064B-\u065F\u0670]/gu, '')
    .replace(/[أإآٱ]/gu, 'ا')
    .replace(/ى/gu, 'ي')
    .replace(/ة\b/gu, 'ه');
  const variants = [original];
  if (normalized && normalized !== original) variants.push(normalized);
  const taMarbutaVariant = normalized.replace(/ه\b/gu, 'ة');
  if (taMarbutaVariant && !variants.includes(taMarbutaVariant)) variants.push(taMarbutaVariant);
  return {original, normalized, variants};
}

function decodeAbstractInvertedIndex(inv, maxTokens = 1200) {
  if (!inv || typeof inv !== 'object' || Array.isArray(inv)) return null;
  const pairs = [];
  for (const [word, positions] of Object.entries(inv)) {
    if (typeof word !== 'string' || !Array.isArray(positions)) continue;
    for (const pos of positions) {
      if (Number.isInteger(pos) && pos >= 0 && pos < maxTokens) pairs.push([pos, word]);
    }
  }
  if (!pairs.length) return null;
  pairs.sort((a, b) => a[0] - b[0]);
  return pairs.map(entry => entry[1]).join(' ').slice(0, 4000);
}

function decodeXmlEntities(text) {
  return String(text ?? '')
    .replaceAll('&amp;', '&').replaceAll('&lt;', '<').replaceAll('&gt;', '>')
    .replaceAll('&quot;', '"').replaceAll('&apos;', "'").replace(/\s+/gu, ' ').trim();
}

function parseArxivAtom(xml) {
  const totalMatch = /<opensearch:totalResults[^>]*>(\d+)<\/opensearch:totalResults>/iu.exec(xml);
  const reported = totalMatch ? Number(totalMatch[1]) : null;
  const entries = [];
  for (const match of xml.matchAll(/<entry\b[^>]*>([\s\S]*?)<\/entry>/giu)) {
    const block = match[1];
    const tag = name => {
      const m = new RegExp(`<${name}[^>]*>([\\s\\S]*?)<\\/${name}>`, 'iu').exec(block);
      return m ? decodeXmlEntities(m[1]) : null;
    };
    const authors = [...block.matchAll(/<author\b[^>]*>[\s\S]*?<name[^>]*>([\s\S]*?)<\/name>[\s\S]*?<\/author>/giu)]
      .map(m => decodeXmlEntities(m[1])).filter(Boolean);
    const pdfMatch = /<link\b[^>]*title=["']pdf["'][^>]*href=["']([^"']+)["']/iu.exec(block)
      ?? /<link\b[^>]*href=["']([^"']+)["'][^>]*title=["']pdf["']/iu.exec(block);
    const published = tag('published');
    const year = published && /^\d{4}/u.test(published) ? Number(published.slice(0, 4)) : null;
    entries.push({
      id: tag('id'), title: tag('title'), summary: tag('summary'),
      authors, year, doi: tag('arxiv:doi'), pdf_url: pdfMatch ? decodeXmlEntities(pdfMatch[1]) : null,
    });
  }
  return {entries, reported};
}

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
  const {from_year: from, through_year: through} = spec.filters;
  const size = Math.min(spec.limit, 25);
  let url = new URL(base);
  let accept = 'application/json';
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
  } else if (spec.provider_id === 'openalex') {
    url.searchParams.set('search', spec.exact_query);
    url.searchParams.set('per-page', String(size));
    url.searchParams.set('cursor', cursor ?? '*');
    const filters = [];
    if (from || through) filters.push(`publication_year:${from ?? 1000}-${through ?? 3000}`);
    if (filters.length) url.searchParams.set('filter', filters.join(','));
    url.searchParams.set('select', 'id,doi,title,publication_year,type,authorships,primary_location,open_access,cited_by_count,abstract_inverted_index,is_retracted,language');
  } else if (spec.provider_id === 'doaj') {
    const page = cursor ? Number(cursor) : 1;
    const range = from || through ? ` AND bibjson.year:[${from ?? 1000} TO ${through ?? 3000}]` : '';
    url = new URL(`${base}/${encodeURIComponent(spec.exact_query + range)}`);
    url.searchParams.set('page', String(page));
    url.searchParams.set('pageSize', String(size));
  } else if (spec.provider_id === 'arxiv') {
    const start = cursor ? Number(cursor) : 0;
    url.searchParams.set('search_query', `all:${spec.exact_query}`);
    url.searchParams.set('start', String(start));
    url.searchParams.set('max_results', String(size));
    accept = 'application/atom+xml, application/xml, text/xml';
  } else if (spec.provider_id === 'hal') {
    const start = cursor ? Number(cursor) : 0;
    url.searchParams.set('q', spec.exact_query);
    url.searchParams.set('wt', 'json');
    url.searchParams.set('rows', String(size));
    url.searchParams.set('start', String(start));
    url.searchParams.set('fl', 'docid,halId_s,title_s,authFullName_s,producedDateY_i,doiId_s,uri_s,fileMain_s,docType_s,language_s,abstract_s');
    if (from || through) url.searchParams.set('fq', `producedDateY_i:[${from ?? 1000} TO ${through ?? 3000}]`);
  } else if (spec.provider_id === 'zenodo') {
    const page = cursor ? Number(cursor) : 1;
    url.searchParams.set('q', spec.exact_query);
    url.searchParams.set('page', String(page));
    url.searchParams.set('size', String(size));
  } else if (spec.provider_id === 'eric') {
    const start = cursor ? Number(cursor) : 0;
    const range = from || through ? ` AND publicationdateyear:[${from ?? 1000} TO ${through ?? 3000}]` : '';
    url.searchParams.set('search', `(${spec.exact_query})${range}`);
    url.searchParams.set('format', 'json');
    url.searchParams.set('rows', String(size));
    url.searchParams.set('start', String(start));
  }
  return {url, size, accept};
}

function candidate(provider, row) {
  if (provider === 'crossref') {
    const doi = normalizeDoi(row.DOI ?? row.doi);
    const title = Array.isArray(row.title) ? row.title[0] : row.title;
    if (!present(title)) return null;
    const year = row.published?.['date-parts']?.[0]?.[0] ?? Number(row.pubYear);
    const updates = crossrefPublicationUpdates(row);
    return {route: provider, external_id: doi, title: title.trim(), doi, year: Number.isSafeInteger(year) ? year : null,
      authors: Array.isArray(row.author) ? row.author.map(author => ({family: author.family, given: author.given, literal: author.name})) : [],
      url: publicLink(row.URL), venue: row['container-title']?.[0], type: row.type, language: row.language,
      access_level: 'metadata',
      updates, update_status: reportsCrossrefRetraction(updates) ? 'retracted' : updates.length ? 'review_required' : 'unknown'};
  }
  if (provider === 'europe_pmc') {
    const doi = normalizeDoi(row.DOI ?? row.doi);
    const title = Array.isArray(row.title) ? row.title[0] : row.title;
    if (!present(title)) return null;
    const year = Number(row.pubYear);
    return {route: provider, external_id: row.id ? `${row.source}:${row.id}` : doi, pmid: row.pmid, pmcid: row.pmcid ?? null, doi, title: title.trim(),
      year: Number.isSafeInteger(year) ? year : null, authors: row.authorString?.split(', ') ?? [],
      venue: row.journalTitle, url: row.pmcid && /^PMC\d+$/u.test(row.pmcid) ? `https://europepmc.org/articles/${row.pmcid}` :
        row.pmid && /^\d+$/u.test(String(row.pmid)) ? `https://europepmc.org/article/MED/${row.pmid}` : null,
      abstract: present(row.abstractText) ? row.abstractText.slice(0, 4000) : null,
      access_level: present(row.abstractText) ? 'abstract' : 'metadata',
      access_candidate: row.isOpenAccess === 'Y' ? 'provider_reports_open' : 'unknown'};
  }
  if (provider === 'openalex') {
    const title = row.title;
    if (!present(title)) return null;
    const doi = normalizeDoi(row.doi);
    const abstract = decodeAbstractInvertedIndex(row.abstract_inverted_index);
    const year = Number.isInteger(row.publication_year) ? row.publication_year : null;
    return {route: provider, external_id: row.id ?? doi, doi, title: title.trim(), year,
      authors: Array.isArray(row.authorships) ? row.authorships.map(a => a?.author?.display_name).filter(Boolean) : [],
      venue: row.primary_location?.source?.display_name ?? null, type: row.type ?? null, language: row.language ?? null,
      url: doi ? `https://doi.org/${encodeURI(doi)}` : publicLink(row.id),
      oa_url: publicLink(row.open_access?.oa_url),
      abstract, access_level: abstract ? 'abstract' : 'metadata',
      access_candidate: row.open_access?.is_oa === true ? 'provider_reports_open' : 'unknown',
      update_status: row.is_retracted === true ? 'retracted' : 'unknown'};
  }
  if (provider === 'doaj') {
    const bib = row.bibjson ?? row;
    const title = bib.title;
    if (!present(title)) return null;
    const doi = normalizeDoi((bib.identifier ?? []).find(i => i?.type?.toLowerCase() === 'doi')?.id ?? bib.doi);
    const year = Number(bib.year);
    const link = (bib.link ?? []).find(l => l?.type === 'fulltext')?.url ?? bib.link?.[0]?.url;
    return {route: provider, external_id: row.id ?? doi, doi, title: title.trim(),
      year: Number.isSafeInteger(year) ? year : null,
      authors: Array.isArray(bib.author) ? bib.author.map(a => a?.name).filter(Boolean) : [],
      venue: bib.journal?.title ?? null, language: bib.journal?.language?.[0] ?? null,
      url: publicLink(link), abstract: present(bib.abstract) ? bib.abstract.slice(0, 4000) : null,
      access_level: present(bib.abstract) ? 'abstract' : 'metadata',
      access_candidate: publicLink(link) ? 'provider_reports_open' : 'unknown', update_status: 'unknown'};
  }
  if (provider === 'arxiv') {
    if (!present(row.title)) return null;
    const doi = normalizeDoi(row.doi);
    return {route: provider, external_id: row.id, doi, title: row.title.trim(),
      year: Number.isSafeInteger(row.year) ? row.year : null,
      authors: row.authors ?? [], venue: 'arXiv', type: 'preprint', version: 'preprint',
      url: publicLink(row.id), oa_url: publicLink(row.pdf_url),
      abstract: present(row.summary) ? row.summary.slice(0, 4000) : null,
      access_level: present(row.summary) ? 'abstract' : 'metadata',
      access_candidate: publicLink(row.pdf_url) ? 'provider_reports_open' : 'unknown', update_status: 'unknown'};
  }
  if (provider === 'hal') {
    const title = Array.isArray(row.title_s) ? row.title_s[0] : row.title_s;
    if (!present(title)) return null;
    const doi = normalizeDoi(row.doiId_s);
    const abstract = Array.isArray(row.abstract_s) ? row.abstract_s[0] : row.abstract_s;
    const year = Number(row.producedDateY_i);
    return {route: provider, external_id: row.halId_s ?? String(row.docid ?? ''), doi, title: title.trim(),
      year: Number.isSafeInteger(year) ? year : null,
      authors: Array.isArray(row.authFullName_s) ? row.authFullName_s : [],
      type: row.docType_s ?? null, language: Array.isArray(row.language_s) ? row.language_s[0] : row.language_s ?? null,
      url: publicLink(row.uri_s), oa_url: publicLink(row.fileMain_s),
      abstract: present(abstract) ? abstract.slice(0, 4000) : null,
      access_level: present(abstract) ? 'abstract' : 'metadata',
      access_candidate: publicLink(row.fileMain_s) ? 'provider_reports_open' : 'unknown', update_status: 'unknown'};
  }
  if (provider === 'zenodo') {
    const meta = row.metadata ?? row;
    const title = meta.title;
    if (!present(title)) return null;
    const doi = normalizeDoi(row.doi ?? meta.doi);
    const year = meta.publication_date && /^\d{4}/u.test(meta.publication_date) ? Number(meta.publication_date.slice(0, 4)) : null;
    return {route: provider, external_id: String(row.id ?? doi ?? ''), doi, title: title.trim(), year,
      authors: Array.isArray(meta.creators) ? meta.creators.map(c => c?.name).filter(Boolean) : [],
      type: meta.resource_type?.type ?? null, url: publicLink(row.links?.self_html ?? row.links?.html),
      access_level: present(meta.description) ? 'abstract' : 'metadata',
      access_candidate: meta.access_right === 'open' ? 'provider_reports_open' : 'unknown',
      declared_license: meta.license?.id ?? null, update_status: 'unknown'};
  }
  if (provider === 'eric') {
    const title = row.title;
    if (!present(title)) return null;
    const year = Number(row.publicationdateyear);
    const url = publicLink(row.url) ?? (row.id && /^E[DJ]\d+$/u.test(row.id) ? `https://eric.ed.gov/?id=${row.id}` : null);
    return {route: provider, external_id: row.id ?? null, doi: null, title: title.trim(),
      year: Number.isSafeInteger(year) ? year : null,
      authors: Array.isArray(row.author) ? row.author : [],
      venue: row.source ?? null, abstract: present(row.description) ? row.description.slice(0, 4000) : null,
      url, access_level: present(row.description) ? 'abstract' : 'metadata',
      access_candidate: row.e_fulltextauth === 1 ? 'provider_reports_open' : 'unknown', update_status: 'unknown'};
  }
  return null;
}

const pause = milliseconds => new Promise(resolve => setTimeout(resolve, milliseconds));
async function requestPayload(url, options, events, {accept = 'application/json', parse = 'json', headers: extraHeaders = {}} = {}) {
  const {fetcher, wait, now} = options;
  const checked = validateRemoteUrl(url.href);
  if (!checked.valid) return {error: `BLOCKED_URL_${checked.reason}`};
  for (let attempt = 1; attempt <= 3; attempt++) {
    let response;
    const executed_at = new Date(now()).toISOString();
    try {
      response = await fetcher(url, {redirect: 'error', headers: {Accept: accept, ...extraHeaders}, signal: AbortSignal.timeout(8000)});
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
        const text = Buffer.concat(chunks).toString('utf8');
        return parse === 'text' ? {text} : {json: JSON.parse(text)};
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
const requestJson = (url, options, events, extraHeaders = {}) => requestPayload(url, options, events, {accept: 'application/json', parse: 'json', headers: extraHeaders});

export function approvePublicQuery(spec, contract) {
  authorize(contract, 'public_discovery','send_query');
  requireThat(contract.public_query === spec.exact_query && contract.query_contains_private_data === false &&
    contract.approved_providers?.includes(spec.provider_id), 'Exact query, public classification and provider approval required');
}

function extractPagePayload(providerId, payload, currentCursor, size, fetchedBefore) {
  if (providerId === 'crossref') {
    const body = payload.json;
    return {rows: body?.message?.items, reported: body?.message?.['total-results'], next: body?.message?.['next-cursor'], cursorRequired: true};
  }
  if (providerId === 'europe_pmc') {
    const body = payload.json;
    return {rows: body?.resultList?.result, reported: body?.hitCount, next: body?.nextCursorMark, cursorRequired: true};
  }
  if (providerId === 'openalex') {
    const body = payload.json;
    return {rows: body?.results, reported: body?.meta?.count, next: body?.meta?.next_cursor ?? null, cursorRequired: true};
  }
  if (providerId === 'doaj') {
    const body = payload.json;
    const page = currentCursor ? Number(currentCursor) : 1;
    return {rows: body?.results, reported: body?.total, next: String(page + 1), cursorRequired: false};
  }
  if (providerId === 'arxiv') {
    const {entries, reported} = parseArxivAtom(payload.text ?? '');
    return {rows: entries, reported, next: String(fetchedBefore + entries.length), cursorRequired: false};
  }
  if (providerId === 'hal') {
    const body = payload.json?.response;
    return {rows: body?.docs, reported: body?.numFound, next: String(fetchedBefore + (body?.docs?.length ?? 0)), cursorRequired: false};
  }
  if (providerId === 'zenodo') {
    const body = payload.json;
    const page = currentCursor ? Number(currentCursor) : 1;
    return {rows: body?.hits?.hits, reported: body?.hits?.total, next: String(page + 1), cursorRequired: false};
  }
  if (providerId === 'eric') {
    const body = payload.json?.response;
    return {rows: body?.docs, reported: body?.numFound, next: String(fetchedBefore + (body?.docs?.length ?? 0)), cursorRequired: false};
  }
  return {rows: null, reported: null, next: null, cursorRequired: true};
}

export async function discover(spec, contract, {checkpoint = null, fetcher = fetch, wait = pause, now = Date.now} = {}) {
  const [validated] = planSearch({query: spec.exact_query, language: spec.language, provider_ids: [spec.provider_id],
    limit: spec.limit, max_pages: spec.max_pages, filters: spec.filters, protocol_sha256: spec.protocol_sha256});
  requireThat(validated.request_digest === spec.request_digest && validated.search_id === spec.search_id, 'Stale query plan');
  if (!STANDALONE_PROVIDERS.has(spec.provider_id)) return {status: 'BLOCKED_EXTERNAL',
    search_id: spec.search_id, reason: 'Provider requires a supported host or researcher-provided export'};
  approvePublicQuery(spec, contract);
  const querySpec = Object.fromEntries(Object.keys(validated).map(key => [key, validated[key]]));
  if (checkpoint) {
    requireThat(checkpoint.request_digest === validated.request_digest && checkpoint.search_id === validated.search_id &&
      Array.isArray(checkpoint.pages) && Array.isArray(checkpoint.records) && Array.isArray(checkpoint.events) &&
      (checkpoint.next_cursor === null || isCursor(checkpoint.next_cursor)), 'Checkpoint belongs to a different or invalid query plan');
  }
  const run = checkpoint ? structuredClone(checkpoint) : {...querySpec, records: [], pages: [], events: [], next_cursor: null,
    reported_count: null, fetched_count: 0, dropped_without_title: 0, dropped_by_filter: 0, completed: false};
  if (run.completed) return run;
  run.failure_reason = null;
  const seen = new Set(run.records.map(row => row.record_id));
  const {from_year: fromYear, through_year: throughYear} = spec.filters ?? {};
  for (let page = run.pages.length; page < spec.max_pages && run.fetched_count < spec.limit; page++) {
    if (page > 0) await wait(1000);
    const {url, size, accept} = buildRequest(spec, run.next_cursor);
    const result = await requestPayload(url, {fetcher, wait, now}, run.events, {
      accept, parse: spec.provider_id === 'arxiv' ? 'text' : 'json',
    });
    if (result.error) { run.failure_reason = result.error; run.retry_after = result.retry_after ?? null; break; }
    const {rows, reported, next, cursorRequired} = extractPagePayload(spec.provider_id, result, run.next_cursor, size, run.fetched_count);
    if (!Array.isArray(rows) || rows.length > size || !rows.every(row => row && typeof row === 'object')) {
      run.failure_reason = 'INVALID_PROVIDER_RESPONSE'; break;
    }
    run.reported_count = Number.isSafeInteger(reported) && reported >= 0 ? reported : null;
    const bounded = rows.slice(0, spec.limit - run.fetched_count);
    for (const row of bounded) {
      const record = candidate(spec.provider_id, row);
      if (!record) { run.dropped_without_title++; continue; }
      if ((fromYear && record.year !== null && record.year < fromYear) || (throughYear && record.year !== null && record.year > throughYear)) {
        run.dropped_by_filter = (run.dropped_by_filter ?? 0) + 1; continue;
      }
      const id = stableId('record', [spec.search_id, record.external_id ?? row]);
      if (seen.has(id)) continue;
      seen.add(id);
      run.records.push({...record, record_id: id, search_id: spec.search_id, captured_at: new Date(now()).toISOString()});
    }
    run.fetched_count += rows.length;
    run.pages.push({page: page + 1, requested_cursor: run.next_cursor, returned: rows.length});
    const exhausted = rows.length < size || run.reported_count !== null && run.fetched_count >= run.reported_count;
    if (exhausted) { run.completed = bounded.length === rows.length; run.next_cursor = null; break; }
    if (cursorRequired && !isCursor(next)) { run.failure_reason = 'MISSING_CURSOR'; break; }
    if (cursorRequired && next === run.next_cursor && !['crossref'].includes(spec.provider_id)) { run.failure_reason = 'STALLED_CURSOR'; break; }
    run.next_cursor = next;
  }
  run.coverage = run.completed ? 'PROVIDER_RESPONSE_EXHAUSTED' : 'BOUNDED_OR_INTERRUPTED';
  run.status = run.completed && !run.dropped_without_title ? 'PASS' : run.failure_reason && !run.pages.length ? 'BLOCKED_EXTERNAL' : 'PARTIAL';
  return run;
}

export async function resolveOpenAccess(doi, contract, {fetcher = fetch, wait = pause, now = Date.now, sources = ['openaire']} = {}) {
  const id = normalizeDoi(doi);
  requireThat(id && id === contract.public_query && !/[,|!<>]/u.test(id), 'Approve an exact DOI supported by the provider filter');
  requireThat(Array.isArray(sources) && sources.length > 0 && sources.every(s => ['openaire','europe_pmc','unpaywall','core'].includes(s)),
    'Supported OA sources: openaire, europe_pmc, unpaywall, core');
  const publisherUrl = `https://doi.org/${encodeURI(id)}`;
  const events = [], candidates = new Map(), skippedSources = [];
  let matchedProducts = 0, anySuccess = false, lastError = null;
  const list = value => Array.isArray(value) ? value : [];

  for (const source of sources) {
    if (!contract.approved_providers?.includes(source)) {
      if (sources.length === 1) approvePublicQuery({exact_query: id, provider_id: source}, contract);
      skippedSources.push({source, reason: 'PROVIDER_NOT_APPROVED'});
      continue;
    }
    approvePublicQuery({exact_query: id, provider_id: source}, contract);
    if (source === 'openaire') {
      const url = new URL(providerRegistry.openaire.base);
      url.search = new URLSearchParams({filter:'type:publication,ids.doi:'+id, page_size:'5', select:'id,pids,instances'});
      const response = await requestJson(url, {fetcher, wait, now}, events);
      if (response.error) { lastError = response.error; continue; }
      const rows = response.json?.results;
      if (!Array.isArray(rows)) {
        if (sources.length === 1) return {status: 'PARTIAL', failure_reason: 'UNRECOGNIZED_ACCESS_RESPONSE', events};
        lastError = 'UNRECOGNIZED_ACCESS_RESPONSE'; continue;
      }
      anySuccess = true;
      matchedProducts += rows.length;
      for (const row of rows) {
        if (!list(row?.pids).some(pid => pid?.scheme?.toLowerCase() === 'doi' && normalizeDoi(pid?.value) === id)) continue;
        for (const instance of list(row.instances)) {
          if (instance?.accessRight?.code !== 'c_abf2' &&
              !['open','open access'].includes(String(instance?.accessRight?.label).toLowerCase())) continue;
          for (const value of list(instance.urls)) {
            const link = publicLink(value);
            if (link && !candidates.has(link)) {
              candidates.set(link, {
                url: link, actual_read_url: link, publisher_url: publisherUrl,
                provider: 'openaire', provider_record_id: row.id ?? null,
                manuscript_version: instance.type ?? 'unknown',
                declared_license: instance.license ?? null,
                differs_from_publisher_doi: link !== publisherUrl,
              });
            }
          }
        }
      }
    } else if (source === 'europe_pmc') {
      const url = new URL(providerRegistry.europe_pmc.base);
      url.search = new URLSearchParams({query: `DOI:"${id}"`, format: 'json', pageSize: '5', resultType: 'core'});
      const response = await requestJson(url, {fetcher, wait, now}, events);
      if (response.error) { lastError = response.error; continue; }
      const rows = response.json?.resultList?.result;
      if (!Array.isArray(rows)) { lastError = 'UNRECOGNIZED_ACCESS_RESPONSE'; continue; }
      anySuccess = true;
      matchedProducts += rows.length;
      for (const row of rows) {
        if (normalizeDoi(row.doi) !== id || row.isOpenAccess !== 'Y') continue;
        const link = row.pmcid && /^PMC\d+$/u.test(row.pmcid) ? `https://europepmc.org/articles/${row.pmcid}` : null;
        if (link && !candidates.has(link)) {
          candidates.set(link, {
            url: link, actual_read_url: link, publisher_url: publisherUrl,
            provider: 'europe_pmc', provider_record_id: row.pmcid,
            manuscript_version: 'published_or_accepted_repository',
            declared_license: row.license ?? null,
            differs_from_publisher_doi: link !== publisherUrl,
          });
        }
      }
    } else if (source === 'unpaywall') {
      const email = process.env.UNPAYWALL_EMAIL;
      if (!present(email)) { skippedSources.push({source, reason: 'MISSING_UNPAYWALL_EMAIL_ENV'}); continue; }
      const url = new URL(`${providerRegistry.unpaywall.base}/${encodeURIComponent(id)}`);
      url.searchParams.set('email', email);
      const response = await requestJson(url, {fetcher, wait, now}, events);
      if (response.error) { lastError = response.error; continue; }
      const body = response.json;
      if (!body || normalizeDoi(body.doi) !== id) { lastError = 'UNRECOGNIZED_ACCESS_RESPONSE'; continue; }
      anySuccess = true; matchedProducts += 1;
      for (const loc of list(body.oa_locations)) {
        const link = publicLink(loc?.url_for_pdf ?? loc?.url);
        if (link && !candidates.has(link)) {
          candidates.set(link, {
            url: link, actual_read_url: link, publisher_url: publisherUrl,
            provider: 'unpaywall', provider_record_id: id,
            manuscript_version: loc.version ?? 'unknown',
            declared_license: loc.license ?? null,
            differs_from_publisher_doi: link !== publisherUrl,
          });
        }
      }
    } else if (source === 'core') {
      const apiKey = process.env.CORE_API_KEY;
      if (!present(apiKey)) { skippedSources.push({source, reason: 'MISSING_CORE_API_KEY_ENV'}); continue; }
      const url = new URL(providerRegistry.core.base);
      url.searchParams.set('q', `doi:"${id}"`);
      url.searchParams.set('limit', '5');
      const response = await requestJson(url, {fetcher, wait, now}, events, {Authorization: `Bearer ${apiKey}`});
      if (response.error) { lastError = response.error; continue; }
      const rows = response.json?.results;
      if (!Array.isArray(rows)) { lastError = 'UNRECOGNIZED_ACCESS_RESPONSE'; continue; }
      anySuccess = true; matchedProducts += rows.length;
      for (const row of rows) {
        if (normalizeDoi(row.doi) !== id) continue;
        const link = publicLink(row.downloadUrl ?? row.sourceFulltextUrls?.[0]);
        if (link && !candidates.has(link)) {
          candidates.set(link, {
            url: link, actual_read_url: link, publisher_url: publisherUrl,
            provider: 'core', provider_record_id: String(row.id ?? id),
            manuscript_version: 'repository_copy',
            declared_license: row.license ?? null,
            differs_from_publisher_doi: link !== publisherUrl,
          });
        }
      }
    }
  }
  if (!anySuccess) return {status: 'BLOCKED_EXTERNAL', failure_reason: lastError ?? 'NO_OA_SOURCE_AVAILABLE', skipped_sources: skippedSources, events};
  return {status: skippedSources.length ? 'PARTIAL' : 'PASS', publisher_url: publisherUrl,
    access_candidates: [...candidates.keys()], provenance: [...candidates.values()],
    matched_products: matchedProducts, skipped_sources: skippedSources,
    rights: 'UNVERIFIED', downloaded: false, events};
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
