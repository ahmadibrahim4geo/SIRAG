// Evaluate the evidence gate against original, independently published abstract annotations.
// Restricted-source text stays in process memory. The evidence report contains only IDs and scores.
import {spawnSync} from 'node:child_process';
import {writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {auditEvidence} from '../../integrations/literature-review-assistant/scripts/evidence.mjs';
import {digest, fingerprint} from '../../integrations/literature-review-assistant/scripts/contracts.mjs';

const url = 'https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz';
if (process.argv[2] !== '--authorized-noncommercial-evaluation') throw new Error('Explicit, scoped archive evaluation approval required');
const response = await fetch(url,{redirect:'error',signal:AbortSignal.timeout(45000)});
if (!response.ok || response.headers.get('content-length') !== '3115079') throw new Error('Original SciFact snapshot unavailable');
const archive = Buffer.from(await response.arrayBuffer());
const sha = digest(archive);
const python = process.env.LRA_PYTHON ?? 'python';
const reader = fileURLToPath(new URL('./read_scifact_sample.py',import.meta.url));
const result = spawnSync(python,['-B',reader],{input:archive,maxBuffer:15_000_000,encoding:'utf8',windowsHide:true});
if (result.status !== 0) throw new Error(result.stderr || result.error?.message || 'Sample reader failed');
const sample = JSON.parse(result.stdout);
const labelToStance = {SUPPORT:'supports',CONTRADICT:'contradicts'};
const terms = text => new Set((text.toLowerCase().match(/[\p{L}\p{N}]+/gu) ?? []).filter(token => token.length > 2));
function rank(claim, abstract) {
  const query = terms(claim);
  const sentences = abstract.map(terms);
  const idf = new Map([...query].map(term=>[term,Math.log(1+sentences.length/(1+sentences.filter(words=>words.has(term)).length))]));
  return sentences.map((words,i)=>({i,score:[...query].reduce((sum,term)=>sum+(words.has(term)?idf.get(term):0),0)/Math.sqrt(words.size||1)}))
    .sort((a,b)=>b.score-a.score||a.i-b.i).map(row=>row.i);
}
const details=[];
for (const item of sample.sample) {
  const file_sha256=fingerprint(item.abstract), evidence=[];
  const file_id='sha256:'+file_sha256, report_id='scifact-report:'+item.document_id, study_id='scifact-study:'+item.document_id;
  const blocks=item.abstract.map((text,index)=>({locator:'abstract sentence '+(index+1),text}));
  const stance=labelToStance[item.label], knownEvidence=item.sentence_indexes;
  if (stance) {
    for (const index of knownEvidence) evidence.push({study_id,report_id,file_id,file_sha256,...{
      locator:blocks[index].locator,evidence_text:blocks[index].text,stance,access_level:'abstract',
      reviewed:true,verified_by_kind:'PUBLISHED_SCIFACT_ANNOTATION',support_summary:'Declared SciFact abstract rationale',
    }});
  }
  const claim_id=String(item.claim_id);
  const ledger={sections:['abstract'],reports:[{report_id,identity_status:'verified',update_status:'not_applicable',
    access_level:'abstract',file_ids:[file_id]}],studies:[{study_id,linked_report_ids:[report_id]}],
    assets:[{file_id,sha256:file_sha256,inspected_scope:'partial',blocks}],claims:[{claim_id,section_id:'abstract',
      scope:'abstract-statement',claim_text:item.claim,uncertainty:'Abstract-level benchmark',evidence}]};
  const inspected=auditEvidence(ledger);
  const ranked=rank(item.claim,item.abstract);
  let forgedCount=0;
  if (evidence.length) {
    const mismatch=structuredClone(ledger);
    for (const item of mismatch.claims[0].evidence) item.locator='abstract sentence '+(blocks.length+3);
    forgedCount=auditEvidence(mismatch).links.length;
  }
  const inspectedCorrect=inspected.links.length===knownEvidence.length &&
    inspected.links.every(link=>knownEvidence.includes(Number(link.locator.split(' ').at(-1))-1) && link.stance===stance);
  details.push({claim_id,document_id:item.document_id,label:item.label,annotated_sentences:knownEvidence,
    locator_match:inspectedCorrect,no_invalid_locator_admitted:forgedCount===0,
    support_decision_parity:(inspected.status==='PASS')===(item.label==='SUPPORT'),
    lexical_top1_hit:knownEvidence.length?knownEvidence.includes(ranked[0]):null,
    lexical_top3_hit:knownEvidence.length?ranked.slice(0,3).some(index=>knownEvidence.includes(index)):null});
}
const fraction=(items,key)=>({correct:items.filter(row=>row[key]===true).length,total:items.length});
const labeled=details.filter(row=>row.annotated_sentences.length);
const report={status:details.every(row=>row.locator_match&&row.no_invalid_locator_admitted&&row.support_decision_parity)?'PASS':'FAIL',
  source:'Wadden et al., Fact or Fiction: Verifying Scientific Claims (2020)',dataset:'SciFact',license:'CC BY-NC 2.0 (dataset card; noncommercial local evaluation)',
  paper_url:'https://aclanthology.org/2020.emnlp-main.609/',dataset_card:'https://huggingface.co/datasets/allenai/scifact',
  release_url:url,source_sha256:sha,split:'published development split held out from LRA construction; deterministic 150-pair sample',
  observed_at:new Date().toISOString(),sampling:'Order by SHA-256(lra-sf-v1:claim-id:document-id), 150 after explicit subject exclusion.',
  eligible_pairs:sample.eligible_pairs,excluded_outside_subject_scope:sample.excluded_outside_subject_scope,
  distinct_claims:new Set(details.map(row=>row.claim_id)).size,distinct_abstracts:new Set(details.map(row=>row.document_id)).size,
  claims_by_label:Object.fromEntries(['SUPPORT','CONTRADICT','NOINFO'].map(label=>[label,details.filter(row=>row.label===label).length])),
  locator_match:fraction(labeled,'locator_match'),adversarial_locator_rejection:fraction(labeled,'no_invalid_locator_admitted'),
  annotated_policy_parity:fraction(details,'support_decision_parity'), lexical_top1:fraction(labeled,'lexical_top1_hit'),lexical_top3:fraction(labeled,'lexical_top3_hit'),
  interpretation:'Existing published judgments are supplied to the gate. Scores test location integrity and disposition, not independent semantic classification. Lexical ranking is a separately reported baseline in supplied gold abstracts. Corpus text and claim text are not retained.',
  sample:details};
writeFileSync(new URL('./test-results/scifact-held-out.json',import.meta.url),JSON.stringify(report,null,2)+'\n','utf8');
const {sample:rows,...summary}=report;
console.log(JSON.stringify(summary,null,2));
if (report.status!=='PASS') process.exitCode=1;
