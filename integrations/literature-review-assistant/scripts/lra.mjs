#!/usr/bin/env node
import {spawnSync} from 'node:child_process';
import {closeSync, existsSync, fsyncSync, linkSync, lstatSync, mkdtempSync, openSync, readFileSync, realpathSync, rmSync, rmdirSync, writeFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {authorize, DEPTH_PROFILES, detectPromptInjection, evaluateStoppingPolicy, fingerprint, permits, planReview, present, requireThat, validateCheckpointScope, VERSION} from './contracts.mjs';
import {buildArabicQueryVariants, discover, licensedRoute, normalizeAccessTier, planSearch, providerRegistry, providerStatus, resolveIdentity, resolveOpenAccess} from './discovery.mjs';
import {checkIdentity, citationNetwork, clusterSourceIndependence, exportReferences, importReferences, matrixCsv, migrateCsv, publicLink,
  reconcileRecords, restoreReferenceExport, screening} from './records.mjs';
import {analyzeContradictions, appraisalProfile, assembleChapter, auditDeepResearchClaims, auditEvidence, buildSubQuestionMatrix, checkAppraisals, checkExtractions, compareReviews,
  deepComparativeSynthesis, fixedEffect, gapMatrix, planCounterEvidencePass, thematicSynthesis} from './evidence.mjs';
import {connectSirag, currentSession, integratedChapter, integratedDiscovery, integratedRoleReceipt, sessionBinding} from './sirag-adapter.mjs';
import {completeLiteratureTheme} from './research-package.mjs';

const script = name => fileURLToPath(new URL(name, import.meta.url));
const maximumInput = 30_000_000;
function localPath(supplied, mayNotExist = false) {
  requireThat(typeof supplied === 'string' && path.isAbsolute(supplied) && !supplied.startsWith('\\\\') &&
    !supplied.split(/[\\/]+/u).includes('..') && !supplied.slice(path.parse(supplied).root.length).includes(':'),
  'Use an absolute local path with no traversal, UNC or alternate stream');
  const abs = path.resolve(supplied);
  let probe = abs;
  for (;;) {
    if (existsSync(probe) || probe !== abs || !mayNotExist) {
      requireThat(!lstatSync(probe).isSymbolicLink() && path.relative(probe, realpathSync(probe)) === '', 'Linked local paths are refused');
    }
    const parent = path.dirname(probe);
    if (parent === probe) break;
    probe = parent;
  }
  return abs;
}

function readInput(file) {
  if (file !== '-') {
    const actual = localPath(path.resolve(file));
    const info = lstatSync(actual);
    requireThat(info.isFile() && info.size <= maximumInput, 'Bounded, regular JSON input required');
    return readFileSync(actual, 'utf8');
  }
  return readFileSync(0, 'utf8');
}

function publishJson(target, value, contract) {
  authorize(contract, 'write');
  const name = localPath(target, true);
  requireThat(localPath(contract.output_path, true) === name, 'Exact output path approval required');
  const dir = mkdtempSync(path.join(path.dirname(name), '.lra-'));
  const temp = path.join(dir, 'result.json');
  try {
    const fd = openSync(temp, 'wx', 0o600);
    try { writeFileSync(fd, JSON.stringify(value, null, 2) + '\n', 'utf8'); fsyncSync(fd); }
    finally { closeSync(fd); }
    linkSync(temp, name);
  } finally { rmSync(temp, {force:true}); rmdirSync(dir); }
  return {status:value.status ?? 'PASS', output_path:name, output_sha256:fingerprint(value)};
}

function python(command, input) {
  const executable = process.env.LRA_PYTHON ?? process.env.SIRAG_PYTHON ?? 'python';
  if (process.env.LRA_PYTHON || process.env.SIRAG_PYTHON) requireThat(path.isAbsolute(executable), 'Python override must be an absolute executable path');
  const proc = spawnSync(executable, ['-B', script('library.py'), command], {input: JSON.stringify(input),
    encoding:'utf8', maxBuffer:maximumInput, timeout:55_000, windowsHide:true});
  if (proc.error?.code === 'ENOENT') return {status:'BLOCKED_EXTERNAL', reason:'Python is unavailable on this host'};
  if (proc.error) throw proc.error;
  const output = proc.stdout ? JSON.parse(proc.stdout) : null;
  if (!output) throw new Error('The local reader exited without a result');
  if (proc.status !== 0) throw new Error(output.error ?? 'Local reader failed');
  return output;
}

function inventory(input) {
  const {contract, spec} = input;
  authorize(contract, 'read');
  requireThat(contract.source_root === spec.root, 'Source root differs from the authorized folder');
  if (!existsSync(spec.root)) return {status:'BLOCKED_EXTERNAL', reason:'Authorized source folder is not visible on this host'};
  if (spec.include_text || spec.ocr) authorize(contract,'extract');
  if (spec.ocr) requireThat(contract.ocr_approved === true && spec.include_text === true, 'Explicit OCR approval and extraction required');
  if (spec.copies) {
    authorize(contract,'copy','write');
    requireThat(spec.copies === contract.copies_root, 'Copy target differs from the authorized destination');
  }
  return python('inventory',spec);
}

function localIndex(input, command) {
  const {contract, spec} = input;
  authorize(contract,'read');
  if (['index','rebuild-index','memory-upsert','memory-invalidate','checkpoint-save'].includes(command)) authorize(contract,'index','write');
  requireThat(spec.database === contract.index_path && present(spec.database), 'Exact index path approval required');
  return python(command, spec);
}

function sharedReferences({contract, records}) {
  authorize(contract, 'export','share');
  const permitted = [], withheld = [];
  for (const [index, record] of records.entries()) {
    if (record.rights?.share_metadata !== true || record.privacy !== 'public' || !present(record.title_original)) {
      withheld.push({row:index + 1,reason:'PUBLIC_METADATA_RIGHTS_REQUIRED'}); continue;
    }
    permitted.push({title:record.title_original, authors:(record.authors ?? []).map(author => typeof author === 'string' ? author :
      {family:author.family, given:author.given, literal:author.literal}), year:record.year ?? null, url:publicLink(record.url),
      retrieval_status:record.retrieval_status ?? 'link_only'});
  }
  return {status:withheld.length ? 'PARTIAL' : 'PASS', records:permitted, withheld, includes_files:false};
}

function packageSources({contract, spec}) {
  authorize(contract,'write','export');
  requireThat(spec.destination === contract.archive_path && present(spec.destination), 'Approve the exact archive destination');
  if (spec.kind === 'share') {
    const projected = sharedReferences({contract,records:spec.references ?? []});
    return python('package',{kind:'share',destination:spec.destination,references:projected.records,withheld:projected.withheld});
  }
  authorize(contract,'read');
  requireThat(spec.kind === 'private' && present(contract.copies_root) && spec.copies_root === contract.copies_root,
    'Approve the exact source-copy directory for private packaging');
  const references = (spec.references ?? []).map(({id,title,doi,url}) => ({id,title,doi,url:publicLink(url)}));
  return python('package',{kind:'private',destination:spec.destination,copies_root:spec.copies_root,files:spec.files,references});
}

const operations = {
  init: input => planReview(input.spec),
  inventory,
  index: input => localIndex(input,'index'),
  'rebuild-index': input => localIndex(input,'rebuild-index'),
  query: input => localIndex(input,'query'),
  'memory-upsert': input => localIndex(input,'memory-upsert'),
  'memory-query': input => localIndex(input,'memory-query'),
  'memory-invalidate': input => localIndex(input,'memory-invalidate'),
  'checkpoint-save': input => localIndex(input,'checkpoint-save'),
  'checkpoint-load': input => localIndex(input,'checkpoint-load'),
  providers: () => providerRegistry,
  'provider-status': input => input?.provider_id ? providerStatus(input.provider_id) : Object.fromEntries(Object.keys(providerRegistry).map(id => [id, providerStatus(id)])),
  'arabic-variants': input => buildArabicQueryVariants(input.query),
  'depth-profiles': () => DEPTH_PROFILES,
  'stopping-policy': input => evaluateStoppingPolicy(input),
  'validate-checkpoint': input => validateCheckpointScope(input.checkpoint, input.current),
  'scan-untrusted': input => detectPromptInjection(input.text),
  'access-tier': input => ({access_tier: normalizeAccessTier(input.record)}),
  discover: input => ({status:'NOT_RUN', searches:planSearch(input.spec)}),
  search: input => discover(input.search,input.contract),
  resume: input => discover(input.search,input.contract,{checkpoint:input.checkpoint}),
  'open-access': input => resolveOpenAccess(input.doi,input.contract,{sources: input.sources ?? ['openaire']}),
  'resolve-identity': input => resolveIdentity(input.expected,input.contract),
  'licensed-route': input => licensedRoute(input.provider,input.contract,input.host),
  import: input => { authorize(input.contract, 'read'); return importReferences(input.format,input.text); },
  migrate: input => { authorize(input.contract, 'read'); return migrateCsv(input.text,input.kind); },
  reconcile: input => reconcileRecords(input.records),
  'cluster-independence': input => clusterSourceIndependence(input.records),
  verify: input => checkIdentity(input.expected,input.observed),
  screen: input => screening(input.spec),
  extract: input => checkExtractions(input.extractions,input.studies,input.reports,input.assets),
  appraisal: input => input.appraisals ? checkAppraisals(input.appraisals,input.ledger) : appraisalProfile(input.discipline,input.design),
  audit: input => auditEvidence(input.ledger),
  'audit-claims': input => auditDeepResearchClaims(input),
  synthesize: input => thematicSynthesis(input.ledger),
  'sub-questions': input => buildSubQuestionMatrix(input),
  contradictions: input => analyzeContradictions(input),
  'counter-evidence': input => planCounterEvidencePass(input),
  'deep-synthesis': input => deepComparativeSynthesis(input),
  gaps: input => gapMatrix(input.spec),
  bibliometrics: input => citationNetwork(input.records),
  'meta-analysis': input => fixedEffect(input.spec),
  update: input => compareReviews(input.before,input.after),
  chapter: input => assembleChapter(input.spec),
  theme: input => completeLiteratureTheme(input.spec,input.package),
  export: input => { authorize(input.contract,'export'); return exportReferences(input.records,input.options); },
  restore: input => { authorize(input.contract,'read'); return restoreReferenceExport(input.spec); },
  csv: input => { authorize(input.contract,'export'); return {csv:matrixCsv(input.rows,input.columns)}; },
  share: sharedReferences,
  'package-sources': packageSources,
  validate: input => python('validate',input),
  'session-binding': input => ({session_sha256:sessionBinding(input.session_state)}),
  'sirag-inspect': async () => {
    const sirag = await connectSirag({inspectOnly:true});
    try { return {server:sirag.server, overall_tools:sirag.overall_tools, capabilities:sirag.matrix, hashes:sirag.hashes}; }
    finally { sirag.close(); }
  },
  'sirag-search': input => runWithSirag(call => integratedDiscovery(call,input)),
  'sirag-chapter': input => runWithSirag(call => integratedChapter(call,input)),
  'sirag-role-receipt': input => runWithSirag(call => integratedRoleReceipt(call,input)),
  'sirag-inventory': input => runWithSirag(async call => {
    authorize(input.contract,'read');
    if (input.include_text === true) authorize(input.contract,'extract');
    requireThat(input.folder === input.contract.source_root, 'Folder must match LRA permission');
    const {session_state} = await currentSession(call,input.session_state,input.session_sha256);
    return call('sirag_read_source_folder',{folder:input.folder,session_state,read_authorized:true,include_text:input.include_text === true});
  }),
  'sirag-reporting': input => runWithSirag(call => call('sirag_review_reporting',{spec:input.spec})),
};

async function runWithSirag(callback) {
  const sirag = await connectSirag();
  try { return await callback(sirag.call); }
  finally { sirag.close(); }
}

export async function main(args) {
  if (!args.length || args.includes('--help') || args.includes('-h')) {
    console.log(`Literature Review Assistant ${VERSION}\nUsage: node lra.mjs <command> [input.json|-]\nCommands: ${Object.keys(operations).join(', ')}\nJSON goes to stdout. An exact write-approved save_result path writes a fresh checkpoint.\nTheme delivery can retrieve exact rights-reviewed PDFs after separate network, download and save permissions.`);
    return;
  }
  const [command, file, ...extra] = args;
  requireThat(Object.hasOwn(operations, command) && !extra.length, 'Unsupported command or arguments. See --help.');
  const text = file ? readInput(file) : '{}';
  requireThat(Buffer.byteLength(text) <= maximumInput, 'Input limit exceeded');
  const input = JSON.parse(text.replace(/^\uFEFF/u,''));
  if (input.save_result) {
    requireThat(permits(input.contract, 'write') && input.save_result === input.contract.output_path, 'Checkpoint write is not approved');
    localPath(input.save_result, true);
    requireThat(!existsSync(input.save_result), 'Checkpoint path already exists');
  }
  const result = await operations[command](input);
  const response = input.save_result ? publishJson(input.save_result, result, input.contract) : result;
  console.log(JSON.stringify(response,null,2));
  if (response.status === 'FAIL') process.exitCode = 1;
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  main(process.argv.slice(2)).catch(error => {
    console.error(JSON.stringify({status:'FAIL',reason:error.message}));
    process.exitCode = 1;
  });
}
