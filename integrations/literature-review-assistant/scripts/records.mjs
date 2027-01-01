import {pathToFileURL} from 'node:url';
import {fingerprint, isoDate, present, requireThat, runtime, stableId} from './contracts.mjs';

const {normalizeDoi, normalizeText, safeCsvCell} = await import(pathToFileURL(runtime('scripts/research.mjs')));
const {exportReferences, citationNetwork, restoreReferenceExport} = await import(pathToFileURL(runtime('scripts/references.mjs')));
const {reviewFlow} = await import(pathToFileURL(runtime('scripts/systematic_review_flow.mjs')));
export {citationNetwork, exportReferences, normalizeDoi, restoreReferenceExport};

export function publicLink(value) {
  try {
    const url = new URL(value);
    if (url.protocol !== 'https:' || url.username || url.password || url.port || !url.hostname.includes('.') ||
        /^(?:\d|localhost\.)/u.test(url.hostname) || /\.(?:local|internal|test|invalid|localhost)$/u.test(url.hostname) ||
        [...url.searchParams.keys()].some(key => /token|secret|key|session|signature|credential|cookie/iu.test(key))) return null;
    return url.href;
  } catch { return null; }
}

export function reconcileRecords(records) {
  const reports = new Map(), discoveries = new Map(), suggestions = new Map(), collisions = [];
  for (const entry of records) {
    requireThat(present(entry?.route) && present(entry.title), 'A provenance route and original title are required');
    const discovery_id = stableId('record', [entry.route, entry.search_id ?? null,
      entry.external_id ?? fingerprint(entry.original ?? entry)]);
    const doi = normalizeDoi(entry.doi), url = publicLink(entry.url);
    const observedMetadata = [normalizeText(entry.title), entry.year ?? null,
      (entry.authors ?? []).map(author => normalizeText(typeof author === 'string' ? author : author.literal ?? author.family))];
    // ISBN identifies an edition, not individual chapters. File equality establishes a digital copy only.
    const exact = doi ? ['doi', doi] : entry.pmid && /^\d+$/u.test(String(entry.pmid)) ? ['pmid', String(entry.pmid)] :
      entry.confirmed_report_id ? ['reviewed', entry.confirmed_report_id] : ['supplied-record', discovery_id];
    let report_id = stableId('report', exact);
    const previous = reports.get(report_id);
    if (previous && normalizeText(previous.title_original) !== observedMetadata[0]) {
      collisions.push({identifier: exact, previous_report_id: previous.report_id, discovery_id, reason: 'TITLE_CONFLICT'});
      report_id = stableId('report', ['conflicting-record', discovery_id]);
    }
    const report = reports.get(report_id) ?? {report_id, canonical_source_id: null, title_original: entry.title,
      authors: entry.authors ?? [], year: entry.year ?? null, venue: entry.venue ?? null,
      identifiers: {doi, pmid: entry.pmid ?? null, isbn: entry.isbn ?? null, local: entry.local_id ?? null},
      url, language: entry.language ?? null, type: entry.type ?? 'unknown', version: entry.version ?? null,
      identity_status: 'unverified', update_status: 'unknown', access_level: 'metadata', rights: 'unknown', discoveries: []};
    if (!report.discoveries.includes(discovery_id)) report.discoveries.push(discovery_id);
    reports.set(report_id, report);
    const original = entry.original ?? entry;
    const existing = discoveries.get(discovery_id);
    if (existing && fingerprint(existing.original_metadata) !== fingerprint(original)) {
      const versions = existing.observed_versions ??= [];
      if (!versions.some(version => fingerprint(version) === fingerprint(original))) versions.push(original);
    } else if (!existing) {
      discoveries.set(discovery_id, {record_id: discovery_id, search_id: entry.search_id ?? null,
        route: entry.route, report_candidate: report_id, original_metadata: original});
    }
    if (entry.year && observedMetadata[2].some(Boolean)) {
      const key = fingerprint(observedMetadata);
      const matches = suggestions.get(key) ?? new Set();
      matches.add(report_id);
      suggestions.set(key, matches);
    }
  }
  return {reports: [...reports.values()], discoveries: [...discoveries.values()], collisions,
    candidates: [...suggestions.values()].filter(matches => matches.size > 1).map(matches => [...matches])};
}

export function clusterSourceIndependence(records) {
  requireThat(Array.isArray(records) && records.length <= 10000, 'Bounded records array required');
  const clusters = new Map();
  const annotated = [];
  for (let i = 0; i < records.length; i++) {
    const entry = records[i];
    requireThat(entry && typeof entry === 'object' && present(entry.title ?? entry.title_original ?? entry.report_id ?? entry.study_id),
      'Each record requires a title or stable ID');
    const id = entry.report_id ?? entry.study_id ?? entry.id ?? stableId('work', [entry.title ?? entry.title_original, i]);
    const doi = normalizeDoi(entry.doi ?? entry.identifiers?.doi);
    const pmid = entry.pmid ?? entry.identifiers?.pmid ?? null;
    const derivedFrom = present(entry.derived_from_study_id) ? entry.derived_from_study_id.trim()
      : present(entry.original_study_id) ? entry.original_study_id.trim()
      : present(entry.derived_from_report_id) ? entry.derived_from_report_id.trim() : null;
    const sharedDataset = present(entry.shared_dataset_id) ? entry.shared_dataset_id.trim() : null;
    const titleNorm = normalizeText(entry.title ?? entry.title_original ?? '');

    let clusterBasis, status;
    if (derivedFrom) {
      clusterBasis = ['derived', derivedFrom];
      status = 'derivative';
    } else if (sharedDataset) {
      clusterBasis = ['dataset', sharedDataset];
      status = 'shared_dataset';
    } else if (doi) {
      clusterBasis = ['doi', doi];
      status = 'independent';
    } else if (pmid && /^\d+$/u.test(String(pmid))) {
      clusterBasis = ['pmid', String(pmid)];
      status = 'independent';
    } else if (entry.independence_uncertain === true) {
      clusterBasis = ['uncertain', id];
      status = 'uncertain';
    } else {
      clusterBasis = ['work', entry.study_id ?? id];
      status = 'independent';
    }
    const clusterId = stableId('cluster', clusterBasis);
    const existing = clusters.get(clusterId);
    if (existing) {
      if (status === 'independent') {
        status = existing.title_norm && titleNorm && existing.title_norm === titleNorm ? 'duplicate_version' : 'derivative';
      }
      existing.member_ids.push(id);
      if (derivedFrom && !existing.root_study_id) existing.root_study_id = derivedFrom;
    } else {
      clusters.set(clusterId, {
        independence_cluster_id: clusterId,
        basis: clusterBasis[0],
        root_study_id: derivedFrom ?? entry.study_id ?? id,
        shared_dataset_id: sharedDataset,
        title_norm: titleNorm,
        member_ids: [id],
      });
    }
    annotated.push({
      id,
      title: entry.title ?? entry.title_original ?? null,
      independence_cluster_id: clusterId,
      independence_status: status,
      derived_from_study_id: derivedFrom,
      shared_dataset_id: sharedDataset,
    });
  }
  const clusterList = [...clusters.values()].map(({title_norm: _ignore, ...rest}) => ({
    ...rest,
    member_count: rest.member_ids.length,
    contains_derivatives: rest.member_ids.length > 1 || rest.basis === 'derived' || rest.basis === 'dataset',
  }));
  const uncertainCount = annotated.filter(r => r.independence_status === 'uncertain').length;
  return {
    status: 'PASS',
    total_records: records.length,
    independent_evidence_clusters_count: clusterList.length,
    derivative_or_duplicate_count: records.length - clusterList.length,
    uncertain_independence_count: uncertainCount,
    clusters: clusterList,
    records: annotated,
    limitations: ['Independence clustering relies on observed identifiers, shared dataset tags, and declared provenance; undeclared reuse stays uncertain.'],
  };
}

export function checkIdentity(expected, observation) {
  requireThat(present(expected?.title) && present(observation?.title) && present(observation.locator) &&
    isoDate(observation.checked_at), 'Compared original, locator and actual check date required');
  const conflicts = [];
  if (normalizeText(expected.title) !== normalizeText(observation.title)) conflicts.push('title');
  if (expected.year != null && observation.year != null && expected.year !== observation.year) conflicts.push('year');
  if (expected.doi && (!normalizeDoi(expected.doi) || normalizeDoi(expected.doi) !== normalizeDoi(observation.doi))) conflicts.push('doi');
  const identity = expected.doi ? !!normalizeDoi(expected.doi) : present(expected.local_id) && expected.local_id === observation.local_id ||
    present(expected.author) && normalizeText(expected.author) === normalizeText(observation.author) && expected.year === observation.year && expected.year != null;
  return {identity_status: conflicts.length ? 'mismatch' : identity ? 'verified' : 'unverified', conflicts,
    verification_scope: observation.kind === 'local' ? 'LOCAL_DOCUMENT_ONLY' : 'EXTERNAL_RECORD',
    update_status: observation.update_status ?? 'unknown', checked_at: observation.checked_at, locator: observation.locator,
    claim_support: 'unreviewed', peer_review: observation.peer_review ?? 'unknown'};
}

export function parseCsv(input) {
  const rows = [], text = input.replace(/^\uFEFF/u, '');
  let row = [], field = '', quoted = false, closed = false;
  for (let i = 0; i < text.length; i++) {
    const char = text[i];
    if (quoted) {
      if (char !== '"') field += char;
      else if (text[i + 1] === '"') { field += '"'; i++; }
      else { quoted = false; closed = true; }
    } else if (char === ',' || char === '\r' || char === '\n') {
      row.push(field); field = ''; closed = false;
      if (char !== ',') { rows.push(row); row = []; if (char === '\r' && text[i + 1] === '\n') i++; }
    } else if (closed || char === '"' && field) throw new Error('Malformed CSV quoting');
    else if (char === '"') quoted = true;
    else field += char;
  }
  requireThat(!quoted, 'Unclosed CSV field');
  if (row.length || field || closed) rows.push([...row, field]);
  const columns = rows.shift() ?? [];
  requireThat(columns.length && columns.every(present) && new Set(columns).size === columns.length, 'Distinct CSV headers required');
  return rows.filter(values => values.some(value => value !== '')).map(values => {
    requireThat(values.length === columns.length, 'CSV column count mismatch');
    return Object.fromEntries(columns.map((name, index) => [name, values[index]]));
  });
}

export function migrateCsv(input, kind = 'studies') {
  requireThat(['studies','evidence','screening','manifest','search'].includes(kind), 'Unknown migration kind');
  const aliases = {studies: {id: ['study_id','id'], title: ['title','title_original','reference_title']},
    evidence: {id: ['evidence_id','id'], claim: ['claim','claim_text'], locator: ['locator','page']},
    screening: {id: ['decision_id','id'], decision: ['decision'], stage: ['stage']},
    manifest: {id: ['file_id','id'], sha256: ['sha256','hash']}, search: {id: ['search_id','id'], query: ['exact_query','query']}};
  const rows = parseCsv(input).map((original, index) => {
    const mapped = Object.fromEntries(Object.entries(aliases[kind]).map(([field, names]) =>
      [field, names.map(name => original[name]).find(present) ?? null]));
    const missing = Object.keys(mapped).filter(key => mapped[key] === null);
    return {row: index + 2, original, mapped, missing};
  });
  return {status: rows.some(row => row.missing.length) ? 'PARTIAL' : 'PASS', kind, rows};
}

function readRis(text) {
  const records = [], fields = new Map();
  let last = null;
  for (const line of text.replace(/^\uFEFF/u, '').split(/\r?\n/u)) {
    const match = /^([A-Z0-9]{2})\s{2}-\s?(.*)$/u.exec(line);
    if (!match) {
      if (line.trim()) { requireThat(last, 'Unexpected RIS continuation'); fields.get(last).at(-1).push(line); }
      continue;
    }
    const [, tag, value] = match;
    if (tag === 'ER') { requireThat(fields.has('TY'), 'RIS record requires TY'); records.push(Object.fromEntries(
      [...fields].map(([key, values]) => [key, values.map(parts => parts.join('\n'))]))); fields.clear(); last = null; continue; }
    requireThat(tag !== 'TY' || fields.size === 0, 'New RIS record before ER');
    if (!fields.has(tag)) fields.set(tag, []);
    fields.get(tag).push([value]); last = tag;
  }
  requireThat(!fields.size && records.length, 'Unterminated or empty RIS');
  return records;
}

// Parse literal BibTeX values and balanced braces, with raw entries preserved. Macros remain unexpanded.
function readBib(text) {
  const records = [];
  let cursor = 0;
  while (cursor < text.length) {
    const whitespace = /^[\s\uFEFF]*(?:%[^\n]*\n[\s\uFEFF]*)*/u.exec(text.slice(cursor));
    cursor += whitespace[0].length;
    if (cursor === text.length) break;
    const start = cursor;
    const entry = /^@([a-z]+)\s*([({])/iu.exec(text.slice(cursor));
    requireThat(entry, 'Expected a BibTeX entry');
    cursor += entry[0].length;
    const bodyStart = cursor, close = entry[2] === '{' ? '}' : ')';
    const quoted = () => {
      const mark = text[cursor++], end = mark === '{' ? '}' : '"';
      let depth = 0;
      const from = cursor;
      for (; cursor < text.length; cursor++) {
        const char = text[cursor];
        if (char === '\\') { cursor++; continue; }
        if (char === end && depth === 0) return text.slice(from, cursor++);
        if (char === '{') depth++;
        else if (char === '}') depth--;
      }
      throw new Error('Unterminated BibTeX value');
    };
    const type = entry[1].toLowerCase();
    const space = () => { while (/\s/u.test(text[cursor] ?? '')) cursor++; };
    if (['comment','preamble','string'].includes(type)) {
      if (entry[2] === '{') { cursor--; quoted(); }
      else {
        for (; cursor < text.length && text[cursor] !== close;) {
          if ('{"'.includes(text[cursor])) quoted(); else cursor++;
        }
        requireThat(text[cursor++] === close, 'Unterminated BibTeX directive');
      }
      records.push({type, directive: true, raw: text.slice(start, cursor)});
      continue;
    }
    const key = /^[^,\s{}()]+\s*,/u.exec(text.slice(bodyStart));
    requireThat(key, 'BibTeX citation key required');
    cursor += key[0].length;
    const fields = Object.create(null);
    for (;;) {
      space();
      if (text[cursor] === close) { cursor++; break; }
      const field = /^([\w-]+)\s*=\s*/u.exec(text.slice(cursor));
      requireThat(field, 'Malformed BibTeX field');
      cursor += field[0].length;
      const parts = [];
      for (;;) {
        space();
        if (text[cursor] === '{' || text[cursor] === '"') parts.push(quoted());
        else {
          const bare = /^[^\s,#{}()]+/u.exec(text.slice(cursor));
          requireThat(bare, 'Malformed BibTeX value');
          parts.push(bare[0]); cursor += bare[0].length;
        }
        space();
        if (text[cursor] !== '#') break;
        cursor++;
      }
      const name = field[1].toLowerCase();
      requireThat(!Object.hasOwn(fields, name), 'Duplicate BibTeX field');
      fields[name] = parts.join('');
      if (text[cursor] === ',') cursor++;
      else requireThat(text[cursor] === close, 'Malformed BibTeX field separator');
    }
    records.push({type, key: key[0].slice(0, -1).trim(), fields, raw: text.slice(start, cursor)});
  }
  requireThat(records.some(record => !record.directive), 'No BibTeX references');
  return records;
}

export function importReferences(format, text) {
  requireThat(present(text) && Buffer.byteLength(text) <= 10_000_000, 'Expected a bounded reference export');
  const parsers = {ris: readRis, bibtex: readBib, csl: value => JSON.parse(value.replace(/^\uFEFF/u, '')), csv: parseCsv};
  requireThat(Object.hasOwn(parsers, format), 'Unsupported reference format');
  const original = parsers[format](text);
  requireThat(Array.isArray(original) && original.length <= 10000 && original.every(item => item && typeof item === 'object' && !Array.isArray(item)),
    'Expected a bounded list of reference objects');
  const records = original.filter(item => !item.directive).map(item => {
    const fields = item.fields ?? item;
    const title = fields.title ?? fields.title_original ?? fields.TI?.[0] ?? fields.T1?.[0];
    const authors = fields.author ?? fields.AU ?? fields.A1 ?? fields.authors ?? [];
    return {route: `import:${format}`, external_id: item.id ?? item.key ?? fields.ID?.[0] ?? null,
      title, authors: Array.isArray(authors) ? authors : String(authors).split(format === 'bibtex' ? /\s+and\s+/iu : /\s*;\s*/u),
      year: Number(fields.issued?.['date-parts']?.[0]?.[0] ?? String(fields.year ?? fields.PY?.[0] ?? fields.Y1?.[0] ?? '').match(/^\d{4}/u)?.[0]) || null,
      doi: fields.DOI ?? fields.doi ?? fields.DO?.[0], url: fields.URL ?? fields.url ?? fields.UR?.[0],
      isbn: fields.ISBN ?? fields.isbn, language: fields.language ?? fields.LA?.[0], original: item};
  });
  return {original, records: records.filter(record => present(record.title)),
    issues: records.filter(record => !present(record.title)).map(record => ({id: record.external_id, reason: 'MISSING_TITLE'}))};
}

export function matrixCsv(rows, columns) {
  const quote = value => `"${safeCsvCell(typeof value === 'object' && value !== null ? JSON.stringify(value) : value).replaceAll('"','""')}"`;
  return [columns.map(quote), ...rows.map(row => columns.map(key => quote(row[key])))].map(cells => cells.join(',')).join('\r\n') + '\r\n';
}

export function screening(spec) {
  requireThat(Array.isArray(spec.searches) && Array.isArray(spec.records) && Array.isArray(spec.reports) && Array.isArray(spec.studies),
    'Send all record, report, study and search inventories');
  const unknown = spec.searches.filter(search => search.retrieved_count == null).map(search => search.id);
  for (const report of spec.reports) {
    if (report.status !== 'included') continue;
    const ids = report.study_ids ?? [report.study_id];
    requireThat(Array.isArray(ids) && ids.length && new Set(ids).size === ids.length && ids.every(id =>
      spec.studies.some(study => study.id === id && present(study.identity_basis))), 'Included report needs explicit study identities');
  }
  const queue = [...spec.records.filter(row => row.decision === 'pending'),
    ...spec.reports.filter(row => ['eligibility_pending','retrieval_pending'].includes(row.status))].map(row => row.id);
  if (unknown.length) return {status: 'PARTIAL', counts: null, unknown_search_counts: unknown, queue};
  const reports = spec.reports.map(row => ({...row, study_id: row.study_ids?.[0] ?? row.study_id}));
  const firstStudyIds = new Set(reports.filter(row => row.status === 'included').map(row => row.study_id));
  const allStudyIds = new Set(spec.reports.filter(row => row.status === 'included').flatMap(row => row.study_ids ?? [row.study_id]));
  requireThat(spec.studies.length === allStudyIds.size && new Set(spec.studies.map(row => row.id)).size === allStudyIds.size,
    'Unlinked included studies');
  const flow = reviewFlow({...spec, reports, studies: spec.studies.filter(row => firstStudyIds.has(row.id))});
  return {...flow, counts: {...flow.counts, studies_included: allStudyIds.size}, queue,
    flow_status: flow.status, status: queue.length ? 'PARTIAL' : 'PASS'};
}
