import {fingerprint, isHash, isoDate, present, requireThat, stableId} from './contracts.mjs';
import {checkIdentity, clusterSourceIndependence, normalizeDoi, publicLink} from './records.mjs';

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
    const doi = normalizeDoi(record.doi);
    const url = doi ? `https://doi.org/${encodeURI(doi)}` : publicLink(record.url);
    return `- ${authors.join('; ')} (${record.year ?? 'n.d.'}). ${record.title}${url ? ` <${url}>` : ''}`;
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
    let unmappedText = block.text.replace(/\[@([^\]\s]+)\]/gu, '');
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
      if (present(claim?.claim_text)) unmappedText = unmappedText.replace(claim.claim_text, '');
      if (claim?.section_id !== section_id || !present(claim.claim_text) || !block.text.includes(claim.claim_text) ||
          !links.some(link => link.stance === 'supports') || links.some(link => {
        const report = reports.get(link.report_id);
        return !citeIds.has(report.canonical_source_id ?? report.report_id);
      })) issues.push({id, claim_id: claimId, code: 'CLAIM_CITATION_MISMATCH'});
    }
    if (/[^\s.]/u.test(unmappedText)) issues.push({id, code: 'UNREGISTERED_PARAGRAPH_TEXT', text: unmappedText.trim()});
  }
  for (const id of refs.keys()) if (!used.has(id)) issues.push({id, code: 'UNUSED_REFERENCE'});
  for (const [id, claim] of claims) if (claim.section_id === section_id && !usedClaims.has(id)) issues.push({id, code: 'UNUSED_CLAIM'});
  if (audit.status !== 'PASS' || issues.length) return {status: 'PARTIAL', issues, markdown: null};
  const header = /^ar(?:-|$)/iu.test(locale) ? 'المراجع' : 'References';
  const markdown = `# ${title}\n\n${paragraphs.map(block => block.text).join('\n\n')}\n\n## ${header}\n\n${renderReferences(references)}\n`;
  return {status: 'PASS', section_id, markdown, input_sha256: fingerprint({section_id,paragraphs,references,ledger}),
    limitations: ['Structural parity and reviewed evidence links. Scientific and language judgment remain with the supplied reviews.']};
}

const themeDecisions = {
  'validate-locally': ['وبناءً على هذه الأدلة، يُقترح التحقق من النتيجة في نطاق الدراسة الحالية.', 'On this evidence, the current study should test whether the finding holds in its own setting.'],
  'compare-methods': ['وبناءً على هذه الأدلة، يُقترح مقارنة الطرق ضمن تصميم تحقق موحّد.', 'On this evidence, the current study should compare the methods using a common validation design.'],
  'build-on-finding': ['وبناءً على هذه الأدلة، يُقترح البناء على النتيجة مع مراعاة حدود تطبيقها.', 'On this evidence, the current study should build on the finding within its documented limits.'],
};
const inspectedThemeLevels = new Set(['full', 'partial']);
const qualifyingStances = new Set(['contradicts', 'qualifies', 'null']);

export function buildLiteratureTheme({question, objective_id, section_id, title, locale = 'en', ledger,
  references, identity_observations, appraisals, decision_kind, draft_text} = {}) {
  requireThat([question, objective_id, section_id, title, locale].every(present) &&
    Object.hasOwn(themeDecisions, decision_kind), 'Theme question, objective, section, title, locale and decision kind required');
  const refs = keyed(references, 'id', 'theme reference');
  const observations = keyed(identity_observations, 'report_id', 'identity observation');
  const studies = keyed(ledger.studies, 'study_id', 'theme study');
  const reports = keyed(ledger.reports, 'report_id', 'theme report');
  const files = keyed(ledger.assets, 'file_id', 'theme source file');
  const appraisal = checkAppraisals(appraisals, ledger);
  const audit = auditEvidence(ledger);
  const issues = [...audit.issues, ...appraisal.issues];
  if (ledger.sections.length !== 1 || ledger.sections[0] !== section_id) issues.push({code: 'THEME_SECTION_SCOPE'});

  const evidence = audit.links.map(link => {
    const report = reports.get(link.report_id);
    const ref = refs.get(report.canonical_source_id);
    const observation = observations.get(link.report_id);
    const doi = normalizeDoi(ref?.doi);
    const url = doi ? `https://doi.org/${encodeURI(doi)}` : publicLink(ref?.url);
    const author = ref?.authors?.[0];
    const identity = present(observation?.title) && present(observation.locator) && isoDate(observation.checked_at) && ref
      ? checkIdentity({...ref, author: typeof author === 'string' ? author : author?.family ?? author?.literal}, observation)
      : null;
    if (!url || (ref.doi && !doi) || ref.title !== report.title_original || identity?.identity_status !== 'verified' ||
        identity.update_status !== report.update_status || (!doi && publicLink(observation?.url) !== url)) {
      issues.push({code: 'THEME_REFERENCE_IDENTITY', report_id: link.report_id});
    }
    const levels = [link.access_level, report.access_level, files.get(link.file_id)?.inspected_scope];
    if (!levels.every(level => inspectedThemeLevels.has(level)) ||
        (link.access_level === 'full' && !levels.every(level => level === 'full'))) {
      issues.push({code: 'THEME_INSPECTED_TEXT_REQUIRED', claim_id: link.claim_id, report_id: link.report_id});
    }
    return {claim_id: link.claim_id, study_id: link.study_id, report_id: link.report_id, source_id: ref?.id ?? null,
      doi, url, locator: link.locator, file_sha256: link.file_sha256, access_level: link.access_level, stance: link.stance,
      identity_checked_at: identity?.checked_at ?? null, identity_locator: identity?.locator ?? null, summary: link.support_summary};
  });

  const study_rows = [...studies.values()].map(study => {
    const studyEvidence = evidence.filter(link => link.study_id === study.study_id);
    const judgments = appraisals.filter(row => row.study_id === study.study_id);
    if (studyEvidence.length && (!judgments.length || !present(study.relevance_reason))) {
      issues.push({code: 'THEME_APPRAISAL_REQUIRED', study_id: study.study_id});
    }
    return {study_id: study.study_id, design: study.design, relevance_reason: study.relevance_reason ?? null,
      status: studyEvidence.length ? 'CONTRIBUTING' : 'NO_REVIEWED_CLAIM_LINK',
      sources: study.linked_report_ids.map(id => ({report_id: id, title: reports.get(id)?.title_original ?? null,
        access_level: reports.get(id)?.access_level ?? 'unavailable'})),
      appraisal: judgments, evidence: studyEvidence};
  });
  const claimViews = ledger.claims.map(claim => {
    const links = evidence.filter(link => link.claim_id === claim.claim_id);
    for (const link of claim.evidence ?? []) {
      if (link.reviewed_claim_text !== claim.claim_text) {
        issues.push({code: 'THEME_EXACT_CLAIM_REVIEW_REQUIRED', claim_id: claim.claim_id, report_id: link.report_id});
      }
    }
    if (/\[@|[\r\n]/u.test(claim.claim_text)) issues.push({code: 'THEME_INLINE_CLAIM_REQUIRED', claim_id: claim.claim_id});
    return {claim_id: claim.claim_id, text: claim.claim_text, uncertainty: claim.uncertainty ?? null, evidence: links};
  });
  for (const link of evidence.filter(link => qualifyingStances.has(link.stance))) {
    if (!evidence.some(other => other.stance === 'supports' && other.claim_id !== link.claim_id &&
        other.report_id === link.report_id && other.locator === link.locator && other.file_sha256 === link.file_sha256)) {
      issues.push({code: 'THEME_COUNTER_FINDING_NOT_WRITTEN', claim_id: link.claim_id, report_id: link.report_id});
    }
  }

  const result = {question, objective_id, section_id, title, study_rows, claims: claimViews};
  const blocked = () => ({...result, status: 'PARTIAL', issues, decision: null, paragraph: null, markdown: null});
  if (issues.length || audit.status !== 'PASS') return blocked();

  const arabic = /^ar(?:-|$)/iu.test(locale);
  const decision = {kind: decision_kind, status: 'PROPOSED', objective_id, claim_ids: claimViews.map(claim => claim.claim_id),
    text: themeDecisions[decision_kind][arabic ? 0 : 1]};
  const sentences = claimViews.map(claim => {
    const citations = [...new Set(claim.evidence.map(link => link.source_id))].map(id => `[@${id}]`).join(' ');
    const text = /[.!?؟。！？]$/u.test(claim.text.trimEnd()) ? claim.text : `${claim.text}.`;
    return `${text} ${citations}`;
  });
  const citation_ids = [...new Set(evidence.map(link => link.source_id))];
  const claimText = sentences.join(' ');
  const qualified = evidence.some(link => qualifyingStances.has(link.stance));
  const caution = qualified ? (arabic ? 'وتبقى النتيجة مقيدة باختلاف الأدلة المعروضة.' : 'The finding is qualified by differences in the reviewed evidence.') : '';
  const text = [claimText, caution, decision.text].filter(Boolean).join(' ');
  if (draft_text !== undefined && draft_text !== text) {
    issues.push({code: 'THEME_DRAFT_DOES_NOT_MATCH_REVIEWED_TEXT'});
    return blocked();
  }
  const paragraph = {id: `${section_id}-theme`, text, claim_ids: decision.claim_ids, citation_ids};
  const bibliography = citation_ids.map(id => refs.get(id));
  const chapter = assembleChapter({section_id, title, locale, ledger, references: bibliography,
    paragraphs: [{...paragraph, text: claimText}]});
  if (chapter.status !== 'PASS') {
    issues.push(...chapter.issues);
    return blocked();
  }
  const header = arabic ? 'المراجع' : 'References';
  return {...result, status: 'PASS', issues, decision, paragraph, references: bibliography,
    markdown: `# ${title}\n\n${text}\n\n## ${header}\n\n${renderReferences(bibliography)}\n`,
    input_sha256: fingerprint({question, objective_id, section_id, title, locale, ledger, references, identity_observations, appraisals, decision_kind}),
    limitations: ['Appraisals and semantic claim judgments come from the supplied reviews. This theme does not establish field-wide novelty.']};
}

export function buildSubQuestionMatrix({question, sub_questions = [], searches = [], studies = [], claims = []}) {
  requireThat(present(question) && Array.isArray(sub_questions) && sub_questions.length > 0 && sub_questions.length <= 50,
    'Question and bounded sub_questions required');
  const rows = sub_questions.map((sq, index) => {
    requireThat(present(sq?.id) && present(sq?.text), `Sub-question ${index + 1} requires id and text`);
    const linkedSearches = searches.filter(s => sq.search_ids?.includes(s.search_id));
    const linkedStudies = studies.filter(st => sq.study_ids?.includes(st.study_id));
    const linkedClaims = claims.filter(c => sq.claim_ids?.includes(c.claim_id) || c.sub_question_id === sq.id);
    const supporting = linkedClaims.reduce((n, c) => n + (c.evidence ?? []).filter(e => e.stance === 'supports').length, 0);
    const counter = linkedClaims.reduce((n, c) => n + (c.evidence ?? []).filter(e => ['contradicts','qualifies','null'].includes(e.stance)).length, 0);
    const gaps = [];
    if (!linkedSearches.length) gaps.push('NO_EXECUTED_SEARCH');
    if (!linkedStudies.length) gaps.push('NO_RETRIEVED_STUDIES');
    if (supporting > 0 && counter === 0 && sq.counter_evidence_checked !== true) gaps.push('COUNTER_EVIDENCE_NOT_SEARCHED');
    return {
      sub_question_id: sq.id,
      sub_question: sq.text,
      queries_executed: linkedSearches.length,
      studies_retrieved: linkedStudies.length,
      supporting_evidence_links: supporting,
      counter_or_qualifying_links: counter,
      counter_evidence_checked: sq.counter_evidence_checked === true,
      gaps,
      coverage_status: gaps.length === 0 ? 'COVERED' : linkedStudies.length > 0 ? 'PARTIAL' : 'GAP',
    };
  });
  return {
    status: rows.every(r => r.coverage_status === 'COVERED') ? 'PASS' : 'PARTIAL',
    question,
    sub_questions: rows,
    covered_count: rows.filter(r => r.coverage_status === 'COVERED').length,
    partial_or_gap_count: rows.filter(r => r.coverage_status !== 'COVERED').length,
  };
}

const COMPARE_DIMENSIONS = ['aoi', 'period', 'spatial_resolution', 'method', 'sample_size', 'metric', 'unit', 'assumptions'];
export function analyzeContradictions({studies = [], pairs = []}) {
  requireThat(Array.isArray(studies) && Array.isArray(pairs), 'studies and pairs arrays required');
  const byId = new Map(studies.map(s => [s.study_id ?? s.id, s]));
  const analyzed = pairs.map((pair, idx) => {
    const a = byId.get(pair.study_a_id), b = byId.get(pair.study_b_id);
    requireThat(a && b, `Contradiction pair ${idx + 1} references unknown study_id`);
    const differences = [];
    for (const dim of COMPARE_DIMENSIONS) {
      const va = a.context?.[dim] ?? a[dim] ?? null;
      const vb = b.context?.[dim] ?? b[dim] ?? null;
      if (va !== null && vb !== null && String(va).trim().toLowerCase() !== String(vb).trim().toLowerCase()) {
        differences.push({dimension: dim, study_a: va, study_b: vb});
      }
    }
    const structuralDims = new Set(['aoi', 'period', 'spatial_resolution', 'metric', 'unit', 'method']);
    const structuralDiffs = differences.filter(d => structuralDims.has(d.dimension));
    const classification = structuralDiffs.length > 0 ? 'NON_COMPARABLE' : 'TRUE_CONFLICT_CANDIDATE';
    return {
      pair_id: pair.pair_id ?? stableId('contradiction', [pair.study_a_id, pair.study_b_id, pair.claim_topic ?? idx]),
      study_a_id: pair.study_a_id,
      study_b_id: pair.study_b_id,
      claim_topic: pair.claim_topic ?? null,
      classification,
      pooling_or_averaging_allowed: false,
      differing_dimensions: differences,
      explanation: classification === 'NON_COMPARABLE'
        ? `Findings differ across structural dimensions (${structuralDiffs.map(d => d.dimension).join(', ')}); cannot be pooled or generalized causally.`
        : 'Contexts align on declared dimensions; treat as genuine empirical conflict requiring methodological appraisal.',
    };
  });
  return {
    status: 'PASS',
    total_pairs: analyzed.length,
    non_comparable_count: analyzed.filter(p => p.classification === 'NON_COMPARABLE').length,
    true_conflict_count: analyzed.filter(p => p.classification === 'TRUE_CONFLICT_CANDIDATE').length,
    pairs: analyzed,
  };
}

export function planCounterEvidencePass({claim_text, topic, locale = 'ar', executed_counter_queries = [], counter_hits_found = 0}) {
  requireThat(present(claim_text ?? topic), 'claim_text or topic required');
  const core = (topic ?? claim_text).trim();
  const isAr = String(locale).toLowerCase().startsWith('ar');
  const suggested = isAr
    ? [
        `${core} AND (قيود OR تناقض OR عدم ثبات OR لا أثر)`,
        `${core} AND (limitations OR null result OR no effect OR confounding OR counter-evidence)`,
      ]
    : [
        `${core} AND (limitations OR "no significant effect" OR "null result" OR conflicting OR confounding)`,
        `${core} AND (critique OR replication failure OR sensitivity OR alternative explanation)`,
      ];
  const searched = Array.isArray(executed_counter_queries) && executed_counter_queries.length > 0;
  return {
    status: searched ? 'PASS' : 'NOT_RUN',
    counter_evidence_checked: searched,
    suggested_queries: suggested,
    executed_counter_queries,
    counter_hits_found: Number.isSafeInteger(counter_hits_found) ? counter_hits_found : 0,
    epistemic_warning: searched && counter_hits_found === 0
      ? 'Zero counter-evidence hits in the executed queries does NOT establish absence of contrary evidence.'
      : !searched
        ? 'Counter-evidence pass has not yet been executed; strong conclusions must remain provisional.'
        : 'Counter-evidence observed and must be reflected via explicit qualification or hedging.',
  };
}

export function deepComparativeSynthesis({question, sub_questions = [], studies = [], reports = [], claims = [], assets = [], sections = [], searches = [], contradiction_pairs = [], counter_pass = null, locale = 'ar'}) {
  const clustering = clusterSourceIndependence(reports.length ? reports : studies);
  const matrix = sub_questions.length ? buildSubQuestionMatrix({question, sub_questions, searches, studies, claims}) : null;
  const contradictions = analyzeContradictions({studies, pairs: contradiction_pairs});
  const audit = claims.length ? auditEvidence({claims, reports, studies, assets, sections}) : {status: 'NOT_RUN', issues: [], links: [], claims_checked: 0};
  const counterAudit = counter_pass ? planCounterEvidencePass({...counter_pass, locale}) : planCounterEvidencePass({topic: question, locale});
  const whyHowWhat = studies.map(st => ({
    study_id: st.study_id ?? st.id,
    why: st.why ?? st.objective ?? 'NOT_EXTRACTED',
    how: {
      method: st.method ?? st.context?.method ?? 'NOT_INSPECTED',
      aoi: st.aoi ?? st.context?.aoi ?? 'UNSPECIFIED',
      period: st.period ?? st.context?.period ?? 'UNSPECIFIED',
      crs: st.crs ?? st.context?.crs ?? 'UNKNOWN',
      spatial_resolution: st.spatial_resolution ?? st.context?.spatial_resolution ?? 'UNSPECIFIED',
      unit: st.unit ?? st.context?.unit ?? 'UNSPECIFIED',
    },
    what: st.what ?? st.finding ?? 'NOT_EXTRACTED',
    limitations: st.limitations ?? [],
  }));
  return {
    status: audit.status === 'PASS' && (!matrix || matrix.status === 'PASS') && counterAudit.counter_evidence_checked ? 'PASS' : 'PARTIAL',
    question,
    unique_works_count: clustering.total_records,
    independent_evidence_clusters_count: clustering.independent_evidence_clusters_count,
    independence: clustering,
    sub_question_matrix: matrix,
    why_how_what: whyHowWhat,
    contradictions,
    counter_evidence: counterAudit,
    evidence_audit: audit,
    limitations: ['Counts of papers or links never establish certainty; unverified or non-comparable claims stay explicitly flagged.'],
  };
}

const OVERCLAIM_PATTERNS = Object.freeze([
  {code: 'UNIVERSAL_RARITY_OR_FIRST', re: /(?:نادرة\s+جدًا|نادر\s+جدًا|أول\s+دراسة|لا\s+توجد\s+أي\s+دراسة|\bfirst\s+ever\b|\bno\s+stud(?:y|ies)\s+exist\b|\bvery\s+rare\b)/iu,
    hedge_ar: 'في حدود الاستعلامات وقواعد البيانات والفترة المحددة في هذه المراجعة، أمكن تحديد عدد محدود من الدراسات المطابقة لمعايير الإدراج.',
    hedge_en: 'Within the executed queries, databases, and time window of this review, a limited number of eligible studies were identified.'},
  {code: 'ABSOLUTE_CERTAINTY_OR_CAUSAL', re: /(?:يثبت\s+قطعًا|ثبت\s+قطعًا|السبب\s+الوحيد|دائمًا\s+يؤدي|جميع\s+الدراسات\s+تؤكد|\bproves?\s+conclusively\b|\bsole\s+cause\b|\ball\s+studies\s+confirm\b)/iu,
    hedge_ar: 'تشير الأدلة المستعرضة ضمن نطاق العينة والمنهجية المعلنة إلى علاقة مرجّحة مع بقاء القيود المنهجية قائمة.',
    hedge_en: 'Reviewed evidence within the stated sample and design indicates a plausible association subject to methodological limitations.'},
]);

export function auditDeepResearchClaims({ledger, word_review_stage = 'stage1_red_comments', locale = 'ar', review_actions = []}) {
  const audit = auditEvidence(ledger);
  const isAr = String(locale).toLowerCase().startsWith('ar');
  const hedgingFindings = [];
  for (const claim of ledger.claims ?? []) {
    for (const pat of OVERCLAIM_PATTERNS) {
      const m = pat.re.exec(claim.claim_text ?? '');
      if (m) {
        hedgingFindings.push({
          claim_id: claim.claim_id,
          code: pat.code,
          matched_phrase: m[0],
          hedge_proposal: isAr ? pat.hedge_ar : pat.hedge_en,
          auto_apply: false,
          word_anchor_mode: 'COMMENT_ONLY',
        });
      }
    }
    if (claim.counter_evidence_checked === false) {
      hedgingFindings.push({
        claim_id: claim.claim_id,
        code: 'COUNTER_EVIDENCE_UNCHECKED',
        matched_phrase: null,
        hedge_proposal: isAr ? 'استكمل جولة البحث المضاد قبل اعتماد صيغة جازمة.' : 'Complete counter-evidence pass before finalizing strong wording.',
        auto_apply: false,
        word_anchor_mode: 'COMMENT_ONLY',
      });
    }
  }
  const decisionLog = (review_actions ?? []).map(act => {
    const action = String(act?.action ?? 'resolve').toLowerCase();
    requireThat(['resolve', 'apply', 'defer', 'reject'].includes(action), 'Unsupported review action');
    const authorized = act.authorized === true;
    return {
      claim_id: act.claim_id,
      action,
      modifies_manuscript_text: action === 'apply' && authorized,
      status: action === 'apply' && !authorized ? 'BLOCKED_AUTHORIZATION_REQUIRED' : 'RECORDED',
      note: action === 'resolve'
        ? 'Resolve closes comment status only and never edits manuscript text.'
        : action === 'apply' && authorized
          ? 'Authorized edit queued for post-edit H07 verification.'
          : 'No text edit executed.',
    };
  });
  const blockedActions = decisionLog.filter(d => d.status === 'BLOCKED_AUTHORIZATION_REQUIRED');
  return {
    status: audit.status === 'PASS' && hedgingFindings.length === 0 && blockedActions.length === 0 ? 'PASS' : 'PARTIAL',
    evidence_audit: audit,
    hedging_findings: hedgingFindings,
    word_review_contract: {
      stage: word_review_stage,
      stage1_preserves_original_text: true,
      scientific_notes_as_comments_only: true,
      resolve_never_edits_text: true,
      apply_requires_explicit_authorization: true,
      post_edit_h07_verification_required: true,
    },
    review_decisions: decisionLog,
  };
}
