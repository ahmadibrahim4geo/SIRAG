import {spawn} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {createInterface} from 'node:readline';
import {authorize, fingerprint, hasSirag, present, requireThat, runtime, VERSION} from './contracts.mjs';
import {approvePublicQuery} from './discovery.mjs';
import {assembleChapter, auditEvidence} from './evidence.mjs';
import {exportReferences} from './records.mjs';

const toolFallbacks = {
  sirag_extract_task_contract: 'explicit LRA permission matrix',
  sirag_advisory_session: 'standalone project protocol',
  sirag_discover_literature: 'standalone authorized Crossref or Europe PMC',
  sirag_read_source_folder: 'local custody and bounded reader',
  sirag_verify_reference: 'local and supplied identity comparison',
  sirag_review_flow: 'packaged SIRAG flow engine',
  sirag_verify_claim_support: 'location gate and explicit review',
  sirag_audit_academic_evidence: 'LRA evidence audit and manual handoff',
  sirag_export_references: 'packaged SIRAG reference engine',
  sirag_review_reporting: 'design-specific reporting guidance',
  sirag_build_formatted_docx: 'Markdown draft with evidence and references',
  sirag_export_provenance: 'LRA fingerprints and run receipts',
};
const scopes = {sirag_read_source_folder: 'researcher-supplied folder and read approval',
  sirag_build_formatted_docx: 'latest session, approved section, content and output',
  sirag_discover_literature: 'latest session, exact public query and authorized provider',
  sirag_verify_reference: 'exact public DOI with separate host network approval'};

class StdioClient {
  #child;
  #next = 0;
  #pending = new Map();
  constructor() {
    this.#child = spawn(process.execPath, [runtime('scripts/sirag_mcp.mjs')], {stdio: ['pipe','pipe','ignore'], windowsHide: true});
    const fail = error => {
      for (const {reject, timer} of this.#pending.values()) { clearTimeout(timer); reject(error); }
      this.#pending.clear();
    };
    this.#child.on('error', fail);
    this.#child.stdin.on('error', fail);
    this.#child.on('exit', () => fail(new Error('SIRAG MCP process exited')));
    createInterface({input: this.#child.stdout, crlfDelay: Infinity}).on('line', line => {
      let message;
      try { message = JSON.parse(line); } catch { return; }
      const waiting = this.#pending.get(message.id);
      if (!waiting) return;
      this.#pending.delete(message.id);
      clearTimeout(waiting.timer);
      if (message.error) waiting.reject(new Error(message.error.message));
      else waiting.resolve(message.result);
    });
  }
  ask(method, params) {
    const id = ++this.#next;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.#pending.delete(id);
        this.close();
        reject(new Error('SIRAG MCP timeout'));
      }, 55_000);
      this.#pending.set(id, {resolve,reject,timer});
      this.#child.stdin.write(JSON.stringify({jsonrpc:'2.0', id, method, params}) + '\n');
    });
  }
  close() { this.#child.stdin.end(); this.#child.kill(); }
}

export async function connectSirag({inspectOnly = false} = {}) {
  requireThat(hasSirag, 'SIRAG runtime absent. Use standalone commands.');
  const client = new StdioClient();
  try {
    const init = await client.ask('initialize', {protocolVersion: '2024-11-05', capabilities: {}, clientInfo: {name:'lra',version:VERSION}});
    const {tools} = await client.ask('tools/list');
    const hashes = Object.fromEntries(tools.filter(tool => Object.hasOwn(toolFallbacks, tool.name))
      .map(tool => [tool.name, fingerprint(tool.inputSchema)]));
    const matrix = Object.entries(toolFallbacks).map(([tool,fallback]) => ({tool, version: init.serverInfo.version,
      available: Object.hasOwn(hashes, tool), schema_hash: hashes[tool] ?? null, permission: scopes[tool] ?? 'supplied scope and input',
      test_result: 'NOT_RUN', fallback}));
    const expected = inspectOnly ? null : JSON.parse(readFileSync(new URL('../schemas/sirag-mcp-lock.json', import.meta.url), 'utf8'));
    const call = async (name, args) => {
      requireThat(expected && expected[name] === hashes[name] && hashes[name], `Schema drift or unavailable tool: ${name}`);
      const result = await client.ask('tools/call', {name, arguments:args});
      const data = JSON.parse(result.content[0].text);
      if (result.isError) throw new Error(data.error ?? 'SIRAG tool failed');
      return data;
    };
    return {call, matrix, hashes, overall_tools: tools.length, server: init.serverInfo, close: () => client.close()};
  } catch (error) { client.close(); throw error; }
}

export function sessionBinding(state) {
  requireThat(state?.schema === 1 && present(state.id) && Number.isSafeInteger(state.revision) && state.contract && present(state.locale),
    'Current SIRAG session_state is required');
  return fingerprint(state);
}

export async function currentSession(call, state, expectedSha256) {
  requireThat(sessionBinding(state) === expectedSha256, 'Stale SIRAG session or changed scope');
  const checked = await call('sirag_advisory_session', {action:'summary', session_state:state});
  requireThat(sessionBinding(checked.session_state) === expectedSha256 && checked.summary.revision === state.revision,
    'Session changed during schema or scope resolution');
  return checked;
}

function hostAction(state, ...actions) {
  for (const action of actions) requireThat(state.contract.allowed_actions?.includes(action) &&
    !state.contract.forbidden_actions?.includes(action), `SIRAG task contract forbids ${action}`);
}

export async function integratedDiscovery(call, input) {
  const {summary, session_state} = await currentSession(call, input.session_state, input.session_sha256);
  const {search, contract} = input;
  approvePublicQuery(search, contract);
  const filterKeys = Object.keys(search.filters ?? {});
  requireThat(['crossref','openalex','doaj'].includes(search.provider_id) &&
    filterKeys.every(k => ['from_year','through_year'].includes(k)),
    'SIRAG discovery accepts crossref, openalex, or doaj with optional from_year/through_year filters.');
  requireThat(summary.academic_product?.source_policy !== 'provided-only' && session_state.contract.network_policy === 'ALLOW' &&
    session_state.contract.data_policy !== 'LOCAL_ONLY' && session_state.contract.action_approvals?.includes('network') &&
    session_state.contract.approved_public_search_query === search.exact_query && session_state.contract.query_contains_private_data === false,
    'SIRAG session does not authorize this exact public query');
  hostAction(session_state,'network');
  const executedAt = new Date().toISOString();
  const result = await call('sirag_discover_literature', {query:search.exact_query, providers:[search.provider_id],
    rows:Math.min(search.limit,20), approve_network:true, query_contains_private_data:false});
  const {from_year: fromYear, through_year: throughYear} = search.filters ?? {};
  let filteredResult = result;
  let yearFilterApplied = false;
  if ((fromYear || throughYear) && Array.isArray(result?.records)) {
    yearFilterApplied = true;
    const kept = result.records.filter(r => {
      const y = Number(r?.year);
      if (!Number.isSafeInteger(y)) return true;
      if (fromYear && y < fromYear) return false;
      if (throughYear && y > throughYear) return false;
      return true;
    });
    filteredResult = {...result, records: kept, filtered_out_by_year: result.records.length - kept.length};
  }
  return {status:'PARTIAL', search, result: filteredResult, executed_at:executedAt,
    year_filter_applied_post_fetch: yearFilterApplied, coverage:'SIRAG_BOUNDED_SINGLE_CALL'};
}

export function crosswalkEvidence(chapter, canonicalSources, objectiveIds, heading, documentType) {
  const local = assembleChapter(chapter);
  requireThat(local.status === 'PASS', 'LRA chapter audit blocked delivery');
  const reportMap = new Map(chapter.ledger.reports.map(report => [report.report_id, report]));
  const approved = new Map(canonicalSources.map(source => [source.id, source]));
  requireThat(approved.size === canonicalSources.length && canonicalSources.length === chapter.references.length &&
    chapter.references.every(ref => approved.get(ref.id)?.title === ref.title) &&
    Array.isArray(objectiveIds) && objectiveIds.length && objectiveIds.every(present), 'Canonical source and objective identities required');
  const audited = auditEvidence(chapter.ledger);
  const claims = chapter.ledger.claims.map(claim => {
    const paragraph = chapter.paragraphs.find(row => row.claim_ids.includes(claim.claim_id));
    requireThat(paragraph && paragraph.text.includes(claim.claim_text), 'Exact claim span required in approved paragraph');
    const supplied = audited.links.filter(link => link.claim_id === claim.claim_id);
    requireThat(supplied.every(link => link.access_level !== 'abstract'), 'The SIRAG production crosswalk requires inspected source text');
    const evidence = supplied.filter(link => link.stance === 'supports').map(link => {
      const id = reportMap.get(link.report_id)?.canonical_source_id;
      requireThat(present(id) && approved.has(id), 'Source must point to a governing SIRAG reference ID');
      return {source_id:id, locator:link.locator, support_summary:link.support_summary, access:link.access_level === 'full' ? 'FULL_TEXT' : 'USER_PROVIDED',
        reviewed:true, support:'SUPPORTS', report_id:link.report_id, study_id:link.study_id, document_sha256:link.file_sha256};
    });
    return {id:claim.claim_id, kind:claim.sirag_kind ?? 'external-fact', text:claim.claim_text,
      section_id:heading.id, paragraph_id:paragraph.id, evidence,
      lra_other_evidence:supplied.filter(link => link.stance !== 'supports').map(({report_id,study_id,locator,stance}) => ({report_id,study_id,locator,stance}))};
  });
  requireThat(claims.every(claim => ['external-fact','method','interpretation','dataset'].includes(claim.kind)),
    'This delivery contains literature claims only');
  const section = {...heading, paragraphs:chapter.paragraphs.map(paragraph => ({...paragraph, claim_inventory_reviewed:true})),
    content_reviewed:true, objective_ids:objectiveIds};
  return {document_type:documentType, outline:[heading], sections:[section], sources:canonicalSources, claims};
}

export async function integratedChapter(call, input) {
  authorize(input.contract, 'write');
  requireThat(input.content_reviewed === true && present(input.target_path) && input.target_path === input.contract.docx_path,
    'Approved chapter content and exact DOCX destination required');
  const {summary, session_state} = await currentSession(call, input.session_state, input.session_sha256);
  hostAction(session_state,'draft','create_output');
  const product = summary.academic_product;
  const scoped = product?.production_scope;
  requireThat(summary.mode === 'create' && scoped?.status === 'READY' && scoped.outline.length === 1 &&
    scoped.outline[0].id === input.chapter.section_id && scoped.outline[0].title === input.chapter.title,
    'The exact literature section must be authorized in the latest approved outline');
  requireThat(!input.chapter.locale || input.chapter.locale === session_state.locale, 'Chapter locale differs from the session');
  const heading = scoped.outline[0];
  const genre = product.kind, documentType = input.document_type;
  const evidence = crosswalkEvidence(input.chapter,input.canonical_sources,input.objectives.map(objective => objective.id),heading,documentType);
  evidence.objectives = input.objectives;
  const source_ids = evidence.sources.map(source => source.id);
  const orderedIds = [...new Set(input.chapter.paragraphs.flatMap(paragraph =>
    [...paragraph.text.matchAll(/\[@([^\]\s]+)\]/gu)].map(match => match[1])))];
  const byId = new Map(input.chapter.references.map(source => [source.id,source]));
  const formatted = exportReferences(orderedIds.map(id => byId.get(id)),{csl_style:'ieee'}).rendered_bibliography;
  requireThat(formatted.entries.length === source_ids.length, 'Every canonical cited reference must be eligible to render');
  const citationNumbers = new Map(orderedIds.map((id,index) => [id,index+1]));
  const display = value => value.replace(/\[@([^\]\s]+)\]/gu, (_, id) => {
    requireThat(citationNumbers.has(id), 'Reference numbering lost an approved citation');
    return '[' + citationNumbers.get(id) + ']';
  });
  const content = evidence.sections[0].paragraphs;
  for (const paragraph of content) paragraph.text = display(paragraph.text);
  for (const claim of evidence.claims) claim.text = display(claim.text);
  const includeBibliography = input.include_bibliography === true;
  const blocks = content.map(({text}) => ({kind:'paragraph',text}));
  if (includeBibliography) {
    const label = session_state.locale.startsWith('ar') ? 'المراجع' : 'References';
    const references = orderedIds.map((source_id,index) => ({kind:'reference',source_id,text:formatted.entries[index]}));
    const textById = new Map(references.map(({source_id,text}) => [source_id,text]));
    evidence.sources = evidence.sources.map(source => {
      const text = textById.get(source.id);
      requireThat(source.reference_text === undefined || source.reference_text === text,
        'Rendered bibliography differs from the reviewed reference text');
      return {...source,reference_text:text};
    });
    blocks.push({kind:'ref_heading',text:label},...references);
  }
  const spec = {creation_approved:true, content_approved:true, genre, title:input.document_title ?? heading.title,
    language:session_state.locale.split('-')[0], delivery_mode:includeBibliography ? 'final' : 'draft', title_page:false, toc:false,
    show_document_title:present(input.document_title) && input.document_title !== heading.title,
    page_number_footer:input.page_number_footer === true, ...(input.numbering ? {numbering:input.numbering} : {}),
    source_ids, sections:[{id:heading.id,heading:heading.title,level:heading.level,content_reviewed:true,blocks}], evidence};
  const report = await call('sirag_build_formatted_docx', {spec, session_state, target_path:input.target_path, write_approved:true});
  return {status:report.output_sha256 && report.evidence_gate?.status === 'DECLARATIONS_CONSISTENT' ? 'PASS' : 'PARTIAL',
    document:report,bibliography:formatted.entries,citation_number_to_source:orderedIds,
    bibliography_sidecar_markdown:assembleChapter(input.chapter).markdown, evidence_sha256:fingerprint(evidence),
    scope_sha256:input.session_sha256, rendering:'NOT_RUN'};
}

export async function integratedRoleReceipt(call, input) {
  authorize(input.contract,'read');
  const {summary,session_state} = await currentSession(call,input.session_state,input.session_sha256);
  hostAction(session_state,'read');
  const role = summary.research_board.find(row => row.id === input.role_id);
  requireThat(role && input.evidence?.path === input.contract.receipt_path &&
    input.evidence?.input_sha256 === role.input_sha256, 'Role receipt must be approved and bound to current role input');
  return call('sirag_advisory_session',{action:'record_role',session_state,
    payload:{id:role.id,status:'PASS',evidence:input.evidence}});
}
