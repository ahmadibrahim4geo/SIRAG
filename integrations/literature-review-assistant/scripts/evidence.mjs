import {fingerprint, isHash, isoDate, present, requireThat, stableId} from './contracts.mjs';
import {publicLink} from './records.mjs';

const typeMap = new Map([
  ['randomized-intervention', 'RoB 2'], ['nonrandomized-intervention', 'ROBINS-I'],
  ['diagnostic-accuracy', 'QUADAS-2'], ['qualitative', 'design-appropriate qualitative appraisal'],
  ['historical', 'source provenance and contextual criticism'], ['systematic-review', 'AMSTAR 2 when in scope'],
  ['cohort', 'design-appropriate cohort appraisal'], ['simulation', 'validation and reproducibility appraisal'],
]);
const disciplineFields = {
  geography: ['aoi','spatial_resolution','temporal_resolution','season','crs','vertical_datum','validation','sampling','spatial_leakage'],
  environment: ['baseline','scale','sampling','measurement','transportability'],
  health: ['population','intervention','comparator','outcome','follow_up','bias'],
  education: ['learners','institution','comparison','instrument','fidelity','transportability'],
  engineering: ['algorithm_version','dataset','baseline','runtime','metric','leakage','replication'],
  history: ['archive','edition','dating','primary_secondary','interpretive_context','counter_evidence'],
  'social-science': ['sampling','setting','measurement','reflexivity','context','transferability'],
  economics: ['identification','population','price_base','denominator','confounding','robustness'],
};
export function appraisalProfile(discipline, design) {
  const selected = Object.hasOwn(disciplineFields, discipline) ? disciplineFields[discipline] : [];
  return {discipline, design, instrument_candidate: typeMap.get(design) ?? 'justify a design-specific instrument',
    domains: ['selection','measurement','analysis','limitations','applicability'], extraction_fields: selected,
    status: 'NOT_RUN'};
}

function keyed(rows, id, label) {
  requireThat(Array.isArray(rows) && rows.length <= 10000, `Bounded ${label} required`);
  const map = new Map();
  for (const row of rows) {
    requireThat(present(row?.[id]) && !map.has(row[id]), `Distinct ${label} IDs required`);
    map.set(row[id], row);
  }
  return map;
}

function locate(link, file, {requireQuote = true} = {}) {
  if (!file || file.error || !isHash(link.file_sha256) || file.sha256 !== link.file_sha256 ||
      file.inspected_scope === 'uninspected' || file.inspected_scope === 'unavailable' || file.inspected_scope === 'metadata') return false;
  return (file.blocks ?? []).some(block => block.locator === link.locator && !block.unreviewed_ocr &&
    (!block.candidate_table || block.table_visually_verified === true) &&
    present(block.text) && (!requireQuote || present(link.evidence_text) && block.text.includes(link.evidence_text)));
}

function literalObserved(value, passage, locale) {
  if (!present(passage)) return false;
  if (typeof value === 'string') return present(value) && passage.normalize('NFC').includes(value.normalize('NFC'));
  if (typeof value !== 'number' || !Number.isFinite(value)) return false;
  const western = passage.normalize('NFKC').replace(/[٠-٩۰-۹]/gu, digit => String(digit.codePointAt(0) & 15))
    .replace(/\u066b/gu,'.').replace(/(?<=\d)\u066c(?=\d)/gu,'').replace(/\u2212/gu,'-');
  const numbers = western.match(/[-+]?\d+(?:[.,]\d+)*(?:[eE][-+]?\d+)?/gu) ?? [];
  return numbers.some(text => {
    if (text.includes(',')) {
      if (/^en(?:-|$)/iu.test(locale ?? '') && /^[-+]?\d{1,3}(?:,\d{3})+(?:\.\d+)?$/u.test(text)) text = text.replaceAll(',','');
      else if (/^(?:fr|es|de|pt|it)(?:-|$)/iu.test(locale ?? '') && /^[-+]?\d+,\d+$/u.test(text)) text = text.replace(',','.');
      else return false;
    }
    return Number(text) === value;
  });
}

export function checkExtractions(extractions, studies, reports, assets) {
  const items = keyed(extractions, 'extraction_id', 'extraction'), studyMap = keyed(studies, 'study_id', 'study');
  const reportMap = keyed(reports, 'report_id', 'report'), fileMap = keyed(assets, 'file_id', 'file');
  const issues = [];
  for (const [id, entry] of items) {
    if (!studyMap.get(entry.study_id)?.linked_report_ids?.includes(entry.report_id) ||
        !reportMap.get(entry.report_id)?.file_ids?.includes(entry.file_id)) issues.push({id, issue: 'UNBOUND_SOURCE'});
    if (!['OBSERVED','NR','NA','UNKNOWN'].includes(entry.value_status) || !present(entry.field) || !present(entry.extraction_method)) {
      issues.push({id, issue: 'INVALID_EXTRACTION'}); continue;
    }
    if (entry.value_status !== 'OBSERVED') {
      if (entry.value != null || !present(entry.uncertainty)) issues.push({id, issue: 'MISSING_VALUE_STATE'});
      continue;
    }
    if (entry.value == null || !locate(entry, fileMap.get(entry.file_id)) ||
        typeof entry.value === 'number' && (!Number.isFinite(entry.value) || !present(entry.unit))) issues.push({id, issue: 'UNVERIFIED_LOCATOR_OR_VALUE'});
    if (entry.transformation && (entry.original_value == null || !present(entry.transformation.method)))
      issues.push({id, issue: 'UNTRACEABLE_TRANSFORMATION'});
    const sourceValue = entry.transformation ? entry.original_value : entry.value;
    if ((typeof sourceValue === 'string' || typeof sourceValue === 'number') &&
        !literalObserved(sourceValue,entry.evidence_text,entry.value_locale) &&
        !(typeof sourceValue === 'string' && entry.coding_reviewed === true && present(entry.coding_rationale))) {
      issues.push({id,issue:'VALUE_NOT_OBSERVED_AT_LOCATOR'});
    }
  }
  return {status: issues.length ? 'PARTIAL' : 'PASS', issues, checked: items.size};
}

export function checkAppraisals(appraisals, {studies, assets, reports}) {
  const items = keyed(appraisals, 'appraisal_id', 'appraisal');
  const studyMap = keyed(studies, 'study_id', 'study'), fileMap = keyed(assets, 'file_id', 'file');
  const reportMap = reports ? keyed(reports,'report_id','report') : null;
  const issues = [], observations = new Set();
  for (const [id, entry] of items) {
    const study = studyMap.get(entry.study_id), expected = typeMap.get(study?.design);
    if (!study || !present(entry.judgment) || !present(entry.reason) || !present(entry.domain) || !present(entry.instrument) ||
        !present(entry.instrument_version) || !present(entry.assessor_kind) ||
        !locate(entry, fileMap.get(entry.file_id), {requireQuote: false})) issues.push({id, issue: 'APPRAISAL_REVIEW_REQUIRED'});
    if (expected && expected !== entry.instrument && !present(entry.instrument_justification) ||
        study?.design !== 'randomized-intervention' && entry.instrument === 'RoB 2') issues.push({id, issue: 'DESIGN_MISMATCH'});
    if (reportMap && (!study?.linked_report_ids?.includes(entry.report_id) ||
        !reportMap.get(entry.report_id)?.file_ids?.includes(entry.file_id))) issues.push({id,issue:'APPRAISAL_SOURCE_UNBOUND'});
    const scope = fingerprint([entry.study_id,entry.instrument,entry.instrument_version,entry.domain,entry.target_outcome ?? null,entry.assessor_id ?? null]);
    if (observations.has(scope)) issues.push({id,issue:'APPRAISAL_DOMAIN_DUPLICATE'});
    observations.add(scope);
  }
  return {status: issues.length ? 'PARTIAL' : 'PASS', issues, checked: items.size};
}

const stances = new Set(['supports','qualifies','contradicts','context','null']);
const usableEditions = new Set(['current_no_known_notice','current_reviewed','not_applicable_reviewed','not_applicable','corrected_reviewed']);
export function auditEvidence({claims, reports, studies, assets = [], sections, allow_attested_external = false}) {
  const claimMap = keyed(claims, 'claim_id', 'claim'), byReport = keyed(reports, 'report_id', 'report');
  const byStudy = keyed(studies, 'study_id', 'study'), byFile = keyed(assets, 'file_id', 'file');
  requireThat(Array.isArray(sections) && sections.every(present), 'An explicit section scope is required');
  const issues = [], links = [];
  for (const [id, claim] of claimMap) {
    if (!present(claim.claim_text) || !sections.includes(claim.section_id)) issues.push({claim_id: id, code: 'CLAIM_SCOPE'});
    if (!Array.isArray(claim.evidence)) { issues.push({claim_id: id, code: 'MISSING_EVIDENCE'}); continue; }
    let supporting = 0, conflicting = false;
    const used = new Set();
    for (const item of claim.evidence) {
      const report = byReport.get(item.report_id), study = byStudy.get(item.study_id);
      const key = fingerprint([item.report_id,item.study_id,item.file_sha256,item.locator,item.stance]);
      if (used.has(key)) { issues.push({claim_id: id, code: 'DUPLICATE_EVIDENCE'}); continue; }
      used.add(key);
      const common = report?.identity_status === 'verified' && study?.linked_report_ids?.includes(item.report_id) &&
        present(item.locator) && present(item.support_summary) && present(item.verified_by_kind) && item.reviewed === true &&
        stances.has(item.stance) && usableEditions.has(String(report.update_status).toLowerCase());
      const local = report?.file_ids?.includes(item.file_id) && locate(item, byFile.get(item.file_id));
      const external = allow_attested_external && isHash(item.file_sha256) && present(item.evidence_text) &&
        publicLink(item.external_locator) && item.independent_locator_review === true && !item.file_id;
      if (!common || !['full','partial','abstract'].includes(item.access_level) || !local && !external ||
          ['metadata','unavailable','uninspected'].includes(report?.access_level) ||
          item.access_level === 'abstract' && (claim.scope !== 'abstract-statement' || claim.claim_kind === 'numeric-detail')) {
        issues.push({claim_id: id, report_id: item.report_id, code: 'UNVERIFIED_EVIDENCE'}); continue;
      }
      links.push({...item, claim_id: id, locator_basis: local ? 'REREAD_FROM_EXTRACTED_BLOCK' : 'ATTESTED_EXTERNAL'});
      if (item.stance === 'supports') supporting++;
      if (['contradicts','null','qualifies'].includes(item.stance)) conflicting = true;
    }
    if (!supporting) issues.push({claim_id: id, code: 'NO_SUPPORTING_EVIDENCE'});
    if (conflicting && !present(claim.uncertainty)) issues.push({claim_id: id, code: 'CONFLICT_REQUIRES_QUALIFICATION'});
  }
  return {status: issues.length || !claimMap.size ? 'PARTIAL' : 'PASS', issues, links, claims_checked: claimMap.size};
}

export function thematicSynthesis(ledger) {
  const audit = auditEvidence(ledger);
  const themes = new Map();
  for (const claim of ledger.claims) {
    const theme = claim.theme ?? claim.section_id;
    if (!themes.has(theme)) themes.set(theme, []);
    const entries = audit.links.filter(link => link.claim_id === claim.claim_id);
    const byStance = Object.fromEntries([...stances].map(stance => [stance, entries.filter(link => link.stance === stance)
      .map(({study_id,report_id,locator,support_summary}) => ({study_id,report_id,locator,support_summary}))]));
    themes.get(theme).push({claim_id: claim.claim_id, claim_text: claim.claim_text, by_stance: byStance,
      uncertainty: claim.uncertainty ?? null, issues: audit.issues.filter(issue => issue.claim_id === claim.claim_id)});
  }
  return {status: audit.status, themes: Object.fromEntries(themes), limitations: ['Supplied and reviewed evidence only. Direction counts do not express certainty.']};
}

export function gapMatrix({gaps, ledger, searches}) {
  const claims = keyed(ledger.claims, 'claim_id', 'claim'), runs = keyed(searches, 'search_id', 'search');
  const audit = auditEvidence(ledger);
  const types = new Set(['knowledge','method','population','geography','time','theory','data','conflicting_results','coverage','quality']);
  const results = gaps.map(gap => {
    requireThat(types.has(gap.gap_type) && present(gap.statement) && present(gap.suggested_question) && present(gap.limitations) &&
      present(gap.search_scope) && !/\b(?:no stud(?:y|ies) exist|first ever)\b|لا توجد أي دراسة|أول دراسة على الإطلاق/iu.test(gap.statement),
    'Use a bounded gap statement, explicit scope and limitations');
    const covered = Array.isArray(gap.search_ids) && gap.search_ids.length && gap.search_ids.every(id => {
      const run = runs.get(id);
      if (!run?.events?.some(event=>present(event.executed_at) && event.http_status>=200 && event.http_status<300)) return false;
      return run.status === 'PASS' || gap.scope_kind === 'OBSERVED_SEARCH_WINDOW' && run.status === 'PARTIAL' &&
        !run.failure_reason && run.coverage === 'BOUNDED_OR_INTERRUPTED' && run.fetched_count > 0 && present(gap.stop_boundary);
    });
    const supported = Array.isArray(gap.supporting_claim_ids) && gap.supporting_claim_ids.length && gap.supporting_claim_ids.every(id =>
      claims.has(id) && !audit.issues.some(issue => issue.claim_id === id));
    return {...gap, gap_id: gap.gap_id ?? stableId('gap', [gap.gap_type,gap.statement,gap.search_scope]),
      status: covered && supported ? 'PASS' : 'PARTIAL', coverage: 'BOUND_TO_SEARCHED_CORPUS'};
  });
  return {status: results.length && results.every(row => row.status === 'PASS') ? 'PASS' : 'PARTIAL', gaps: results};
}

export function fixedEffect(spec) {
  const rows = spec?.effects ?? [];
  const refuse = reason => ({status: 'PARTIAL', reason, fallback: 'NARRATIVE_SYNTHESIS', pooled: null});
  if (spec?.model !== 'fixed-effect' || !present(spec?.rationale) || spec.compatibility_reviewed !== true || rows.length < 2)
    return refuse('COMMON_EFFECT_MODEL_AND_COMPATIBILITY_REVIEW_REQUIRED');
  const fields = ['effect_measure','outcome','contrast','unit','design','timepoint'];
  const first = rows[0];
  const seen = new Set();
  for (const row of rows) {
    if (!fields.every(field => present(first[field]) && row[field] === first[field]) || row.dependence_reviewed !== true ||
        !present(row.study_id) || !present(row.independent_group_id) || !present(row.locator) || !isHash(row.file_sha256) ||
        seen.has(row.study_id) || seen.has('group:' + row.independent_group_id) || !Number.isFinite(row.estimate) ||
        !Number.isFinite(row.variance) || row.variance <= 0) return refuse('INCOMPATIBLE_OR_MISSING_EFFECT_DATA');
    seen.add(row.study_id); seen.add('group:' + row.independent_group_id);
  }
  const combine = items => {
    const weight = items.reduce((acc, row) => acc + 1 / row.variance, 0);
    return {estimate: items.reduce((acc, row) => acc + row.estimate / row.variance, 0) / weight, standard_error: Math.sqrt(1 / weight)};
  };
  const pooled = combine(rows), Q = rows.reduce((acc, row) => acc + (row.estimate - pooled.estimate) ** 2 / row.variance, 0);
  if (!Number.isFinite(pooled.estimate) || !Number.isFinite(Q) || !Number.isFinite(pooled.standard_error) || pooled.standard_error <= 0)
    return refuse('NUMERIC_RANGE');
  const half = 1.959963984540054 * pooled.standard_error;
  return {status: 'PASS', model: spec.model, estimate: pooled.estimate, standard_error: pooled.standard_error,
    confidence_95: [pooled.estimate - half, pooled.estimate + half], Q, df: rows.length - 1,
    I2_percent: Q > 0 ? 100 * Math.max(0, (Q - rows.length + 1) / Q) : 0,
    leave_one_out: rows.length <= 100 ? rows.map((row, index) => ({excluded: row.study_id, ...combine(rows.filter((_, i) => i !== index))})) : null,
    input_sha256: fingerprint(rows), limitations: ['Common-effect inverse variance on the supplied scale, without automatic transformation or scientific certification.']};
}

export function compareReviews(before, after) {
  requireThat(before.project_id === after.project_id && present(before.project_id) && isoDate(before.cutoff) && isoDate(after.cutoff) &&
    before.cutoff < after.cutoff, 'Compare dated versions of the same project');
  const original = keyed(before.reports, 'report_id', 'report'), revised = keyed(after.reports, 'report_id', 'report');
  const added = [...revised.keys()].filter(id => !original.has(id));
  const absent_in_current = [...original.keys()].filter(id => !revised.has(id));
  const changed = [...revised.keys()].filter(id => original.has(id) && fingerprint(original.get(id)) !== fingerprint(revised.get(id)));
  const changedIds = new Set([...changed, ...absent_in_current]);
  const review_claim_ids = (before.claims ?? []).filter(claim => claim.evidence?.some(link => changedIds.has(link.report_id))).map(claim => claim.claim_id);
  return {status: review_claim_ids.length ? 'PARTIAL' : 'PASS', before_sha256: fingerprint(before), after_sha256: fingerprint(after),
    old_cutoff: before.cutoff, new_cutoff: after.cutoff, added, absent_in_current, changed, review_claim_ids};
}

function renderReferences(records) {
  return records.map(record => {
    const authors = (record.authors ?? []).map(author => typeof author === 'string' ? author : author.literal ?? [author.family,author.given].filter(Boolean).join(', '));
    return `- ${authors.join('; ')} (${record.year ?? 'n.d.'}). ${record.title}`;
  }).join('\n');
}
export function assembleChapter({section_id, title, paragraphs, references, ledger, locale = 'en'}) {
  const audit = auditEvidence(ledger);
  const refs = keyed(references, 'id', 'reference'), blocks = keyed(paragraphs, 'id', 'paragraph');
  const used = new Set(), usedClaims = new Set(), issues = [...audit.issues];
  const claims = new Map(ledger.claims.map(claim => [claim.claim_id, claim]));
  const reports = new Map(ledger.reports.map(report => [report.report_id, report]));
  if (!ledger.sections.includes(section_id) || !present(title) || !blocks.size || !refs.size) issues.push({code: 'CHAPTER_INPUT'});
  for (const [id, block] of blocks) {
    if (!Array.isArray(block.claim_ids) || !block.claim_ids.length || !Array.isArray(block.citation_ids) || !present(block.text)) {
      issues.push({id, code: 'UNMAPPED_PARAGRAPH'}); continue;
    }
    const inline = [...block.text.matchAll(/\[@([^\]\s]+)\]/gu)].map(match => match[1]);
    const citeIds = new Set(block.citation_ids);
    if (citeIds.size !== block.citation_ids.length || new Set(inline).size !== citeIds.size ||
        inline.some(id => !citeIds.has(id))) issues.push({id, code: 'INLINE_CITATION_MISMATCH'});
    for (const citation of citeIds) {
      if (!refs.has(citation)) issues.push({id, code: 'MISSING_REFERENCE', citation});
      used.add(citation);
    }
    for (const claimId of block.claim_ids) {
      usedClaims.add(claimId);
      const claim = claims.get(claimId), links = audit.links.filter(link => link.claim_id === claimId);
      if (claim?.section_id !== section_id || !present(claim.claim_text) || !block.text.includes(claim.claim_text) ||
          !links.some(link => link.stance === 'supports') || links.some(link => {
        const report = reports.get(link.report_id);
        return !citeIds.has(report.canonical_source_id ?? report.report_id);
      })) issues.push({id, claim_id: claimId, code: 'CLAIM_CITATION_MISMATCH'});
    }
  }
  for (const id of refs.keys()) if (!used.has(id)) issues.push({id, code: 'UNUSED_REFERENCE'});
  for (const [id, claim] of claims) if (claim.section_id === section_id && !usedClaims.has(id)) issues.push({id, code: 'UNUSED_CLAIM'});
  if (audit.status !== 'PASS' || issues.length) return {status: 'PARTIAL', issues, markdown: null};
  const header = /^ar(?:-|$)/iu.test(locale) ? 'المراجع' : 'References';
  const markdown = `# ${title}\n\n${paragraphs.map(block => block.text).join('\n\n')}\n\n## ${header}\n\n${renderReferences(references)}\n`;
  return {status: 'PASS', section_id, markdown, input_sha256: fingerprint({section_id,paragraphs,references,ledger}),
    limitations: ['Structural parity and reviewed evidence links. Scientific and language judgment remain with the supplied reviews.']};
}
