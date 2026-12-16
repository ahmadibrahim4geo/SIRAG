// Cross-index agreement on a frozen public sample, not an adjudication of article content.
import {readFileSync,writeFileSync} from 'node:fs';
import {fingerprint} from '../../integrations/literature-review-assistant/scripts/contracts.mjs';
import {checkIdentity,importReferences,reconcileRecords} from '../../integrations/literature-review-assistant/scripts/records.mjs';

if(process.argv[2]!=='--authorized-public-metadata') throw new Error('Explicit approval for public identifier requests required');
const results=new URL('./test-results/',import.meta.url);
const inputs=JSON.parse(readFileSync(new URL('public-provider-live.json',results),'utf8')).crossref;
const sample=[...new Map(inputs.records.filter(row=>row.doi).map(row=>[row.doi,row])).values()];
if(sample.length!==100) throw new Error('The frozen live input must contain 100 distinct DOI references');
const crosswalks=new Map(),attempts=[];
for(let offset=0;offset<sample.length;offset+=15){
  const group=sample.slice(offset,offset+15);
  const endpoint=new URL('https://api.openalex.org/works');
  endpoint.search=new URLSearchParams({filter:'doi:'+group.map(row=>'https://doi.org/'+row.doi).join('|'),
    per_page:String(group.length),select:'doi,display_name,publication_year,id'});
  try {
    const response=await fetch(endpoint,{redirect:'error',signal:AbortSignal.timeout(18000)});
    attempts.push({offset,status:response.status,at:new Date().toISOString(),doi_count:group.length});
    if(response.ok) {
      const data=await response.json();
      if(!Array.isArray(data.results)) throw new Error('Malformed OpenAlex response');
      for(const candidate of data.results){
        if(typeof candidate.doi!=='string') continue;
        crosswalks.set(candidate.doi.replace(/^https:\/\/doi\.org\//iu,'').toLowerCase(),candidate);
      }
    }
  } catch(error){attempts.push({offset,error:error.name,at:new Date().toISOString()});}
  if(offset+15<sample.length) await new Promise(resolve=>setTimeout(resolve,1300));
}
const checked_at=new Date().toISOString().slice(0,10);
const comparisons=sample.map(record=>{
  const doi=record.doi.toLowerCase(), remote=crosswalks.get(doi);
  if(!remote?.display_name) return {doi,state:'MISSING_SECOND_INDEX'};
  const observation=checkIdentity(record,{title:remote.display_name,year:remote.publication_year,doi,locator:remote.id,checked_at});
  return {doi,state:observation.identity_status,conflicts:observation.conflicts,second_index_id:remote.id};
});
const risCandidates=inputs.records.filter(row=>row.year && row.title && row.doi).slice(0,4);
const transfer=risCandidates.map(row=>['TY  - JOUR','TI  - '+row.title.replace(/[\r\n]/gu,' '),'DO  - '+row.doi,'PY  - '+row.year,'ER  - '].join('\n')).join('\n\n');
const provided=importReferences('ris',transfer).records;
const live=inputs.records.map(row=>({...row,route:'live:crossref',search_id:inputs.search_id,external_id:row.record_id}));
const mixed=reconcileRecords([...live,...provided]);
const verified=comparisons.filter(row=>row.state==='verified').length,
  mismatches=comparisons.filter(row=>row.state==='mismatch').length,
  missing=comparisons.length-verified-mismatches;
const report={status:attempts.every(row=>row.status===200)?'PASS':'PARTIAL',sample_size:sample.length,
  frozen_doi_order_sha256:fingerprint(sample.map(row=>row.doi)),crossref_search_id:inputs.search_id,
  source_date:checked_at,cross_index:'Crossref bibliographic metadata compared to keyless OpenAlex metadata',
  verification_counts:{verified,mismatches,missing_second_index:missing},attempts,comparisons,
  hybrid_import:{provided:provided.length,live:live.length,discoveries:mixed.discoveries.length,
    distinct_reports:mixed.reports.length,review_candidates:mixed.candidates.length,conflicts:mixed.collisions.length},
  limitation:'Title and year differences and absent index records remain explicit. Both indexes may derive metadata from the same publisher.',};
writeFileSync(new URL('reference-cross-index.json',results),JSON.stringify(report,null,2)+'\n','utf8');
console.log(JSON.stringify({status:report.status,sample:report.sample_size,verification:report.verification_counts,hybrid_import:report.hybrid_import}));
