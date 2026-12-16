// Evaluate a coverage-bound gap from the observed metadata sample, not from scientific fieldwork.
import {readFileSync,writeFileSync} from 'node:fs';
import {digest} from '../../integrations/literature-review-assistant/scripts/contracts.mjs';
import {checkExtractions, gapMatrix} from '../../integrations/literature-review-assistant/scripts/evidence.mjs';

const evidenceDirectory=new URL('./test-results/',import.meta.url);
const original=readFileSync(new URL('reference-cross-index.json',evidenceDirectory));
const summary=JSON.parse(original);
const search=JSON.parse(readFileSync(new URL('public-provider-live.json',evidenceDirectory),'utf8')).crossref;
const {verified,mismatches,missing_second_index:missing}=summary.verification_counts;
if(verified+mismatches+missing!==summary.sample_size) throw new Error('Unreconciled audit counts');
const bytes=digest(original), file_id='sha256:'+bytes;
const numbers=original.toString('utf8').match(/"verification_counts":\s*\{[^}]+\}/u)?.[0];
if(!numbers || summary.crossref_search_id!==search.search_id) throw new Error('Unbound source totals');
const claim_text='In the frozen public sample, '+missing+' of '+summary.sample_size+' Crossref reference records had no matching result in the second index.';
const locator='JSON Pointer /verification_counts', report_id='local:cross-index-report',study_id='local:cross-index-audit';
const link={study_id,report_id,file_id,file_sha256:bytes,locator,evidence_text:numbers,
  stance:'supports',access_level:'partial',reviewed:true,verified_by_kind:'AUTOMATED_LEDGER_COMPARISON',
  support_summary:'The counted DOI records are recorded per item; the sample size appears in the same local report.'};
const ledger={sections:['coverage'],claims:[{claim_id:'observed-coverage',section_id:'coverage',claim_text,evidence:[link]}],
  studies:[{study_id,design:'descriptive bibliographic audit',linked_report_ids:[report_id]}],
  reports:[{report_id,identity_status:'verified',update_status:'not_applicable',access_level:'partial',file_ids:[file_id]}],
  assets:[{file_id,sha256:bytes,inspected_scope:'partial',blocks:[{locator,text:numbers}]}]};
const extraction=checkExtractions([{...link,extraction_id:'second-index-records',field:'missing_second_index',value_status:'OBSERVED',
  value:missing,unit:'reference records',extraction_method:'Named audit count in bounded JSON record'}],ledger.studies,ledger.reports,ledger.assets);
const assessment=gapMatrix({ledger,searches:[search],gaps:[{gap_type:'coverage',scope_kind:'OBSERVED_SEARCH_WINDOW',
  statement:'A second index did not return every DOI in the fixed Crossref result window.',
  search_scope:'Frozen sample of 100 distinct DOI records from the exact approved Crossref query.',
  stop_boundary:'Four cursor pages, 100 candidates; second-index lookup restricted to these exact DOI identifiers.',
  limitations:'Search window and query specific. Missing second-index records may reflect index coverage or editions.',
  suggested_question:'Which missing second-index records can be reconciled against their primary publication records?',
  search_ids:[search.search_id],supporting_claim_ids:['observed-coverage']}]});
if(extraction.status!=='PASS'||assessment.status!=='PASS') throw new Error('Coverage diagnostic did not meet its source and search gates');
const output={status:'PASS',source_sha256:bytes,claim:claim_text,extraction,assessment};
writeFileSync(new URL('observed-coverage-gap.json',evidenceDirectory),JSON.stringify(output,null,2)+'\n','utf8');
console.log(JSON.stringify({status:output.status,sample:summary.sample_size,missing_second_index:missing,
  scope:assessment.gaps[0].coverage}));
