import assert from 'node:assert/strict';
import test from 'node:test';
import {actions, authorize, fingerprint, isoDate, permits, planReview, reviewTypes} from '../scripts/contracts.mjs';
import {approvePublicQuery, discover, licensedRoute, planSearch, providerRegistry, resolveIdentity, resolveOpenAccess} from '../scripts/discovery.mjs';
import {local, publicContract, query} from './fixtures.mjs';

const capture = (spec = {}) => planSearch({query,language:'en',provider_ids:['crossref'],...spec})[0];
const response = (rows, cursor, total = rows.length) => Response.json({message:{items:rows,'next-cursor':cursor,'total-results':total}});
const rows = (count, offset=0) => Array.from({length:count},(_,i)=>({DOI:'10.0000/fixture'+(offset+i),title:['Synthetic record '+(offset+i)]}));
const noWait = async () => {};
const methodOutputs = {narrative:'thematic comparison',systematic:'reconcile records, reports and studies',scoping:'chart distributions',
  rapid:'bounded synthesis',integrative:'justify integration','evidence-map':'map observed coverage',umbrella:'avoid double counting',
  bibliometric:'use observed links only',qualitative:'retain contrary cases','meta-analysis':'justify model and sensitivity',
  chapter:'compare evidence without inventing primary results',audit:'report issues without editing',update:'show changed evidence and consequences'};
for (const kind of Object.keys(reviewTypes)) test('protocol profile '+kind, () => {
  const result = planReview({question:'What happens in the sample?',discipline:'education',review_type:kind});
  assert.ok(result.method.includes(methodOutputs[kind])); assert.equal(result.protocol_sha256.length,64);
  if (['systematic','scoping','evidence-map','umbrella','meta-analysis'].includes(kind)) assert.ok(result.missing.includes('stop_rule'));
});
for (const action of actions) test('explicit contract denies omitted '+action, () => {
  assert.equal(permits({...local,permissions:{}},action),false);
});
test('E01 Quick educational task keeps open framework', () => {
  const run=planReview({question:'Feedback in algebra?',discipline:'education'});
  assert.equal(run.project.framework,'OPEN'); assert.equal(run.project.interaction,'Quick'); assert.equal(run.status,'PASS');
});
test('E02 broad Arabic question preserves two alternatives and independent languages', () => {
  const run=planReview({question:'كيف ندرس التاريخ؟',discipline:'history',broad:true,interaction:'Guided',
    locales:{output:'ar-EG',search:['ar','fr'],sources:['ar','fr','en']}, alternatives:[
      {question:'ما دور الأرشيف؟',rationale:'المصادر الأولية'},{question:'كيف نقارن الكتب؟',rationale:'حدود المكان'}]});
  assert.equal(run.status,'PASS'); assert.deepEqual(run.project.locales.search,['ar','fr']); assert.equal(run.project.alternatives.length,2);
});
test('Guided raises one consequential decision', () => {
  const run=planReview({question:'واسع',discipline:'history',broad:true,interaction:'Guided'});
  assert.equal(run.next_decision,'two or three narrower questions with rationales');
});
test('a broad Arabic question drafts only alternatives supported by the declared dimensions', () => {
  const scope={population:'طلبة المدارس الثانوية',outcome:'الفهم المفاهيمي',time:'2020–2025'};
  const run=planReview({question:'كيف نراجع تعليم الرياضيات؟',discipline:'education',broad:true,interaction:'Guided',
    scope,locales:{output:'ar',search:['ar','en'],sources:['ar','en']}});
  assert.deepEqual(run.project.alternatives.map(row=>row.axis),['population','outcome','time']);
  assert.match(run.project.alternatives[0].question,/طلبة المدارس الثانوية/);
  assert.equal(run.project.understanding_card.review_required,true);
});
test('Expert formal protocol has all required fields', () => {
  const protocol=Object.fromEntries(['inclusion','exclusion','screening','extraction','appraisal','synthesis','stop_rule'].map(key=>[key,'explicit rule']));
  assert.equal(planReview({question:'Scope',discipline:'history',interaction:'Expert',review_type:'systematic',protocol}).status,'PASS');
});
test('malformed locale rejected', () => assert.throws(()=>planReview({question:'Q',discipline:'D',locales:{output:'en_XX',search:['en'],sources:['en']}})));
test('date validation checks real leap day', () => {assert.equal(isoDate('2026-02-29'),false);assert.equal(isoDate('2028-02-29'),true);});
test('canonical fingerprint independent of property insertion order', () => assert.equal(fingerprint({b:1,a:2}),fingerprint({a:2,b:1})));
test('PROVIDED_ONLY rejects network ALLOW', () => assert.throws(()=>permits({...local,network_policy:'ALLOW'},'read'),/requires network DENY/));
test('mode is mandatory', () => assert.throws(()=>permits({...local,mode:null},'read'),/execution/));
test('ADVISE_ONLY does not authorize writes', () => assert.equal(permits({...local,mode:'ADVISE_ONLY'},'write'),false));
test('write grant cannot imply copy grant', () => assert.throws(()=>authorize({...local,permissions:{write:true}},'copy'),/copy/));
test('E03 provided-only sends zero network calls', async () => {
  let tries=0;
  await assert.rejects(discover(capture(),local,{fetcher:async()=>{tries++;}}),/Permission denied/);
  assert.equal(tries,0);
});
test('exact public query and provider gates', () => {
  for (const patch of [{query_contains_private_data:true},{public_query:query+' '},{approved_providers:['doaj']}]) {
    assert.throws(()=>approvePublicQuery(capture(),{...publicContract,...patch}),/Exact query/);
  }
});
test('plan preserves Boolean punctuation', () => assert.equal(capture({query:'(تعليم OR تربية) AND "رياضيات"'}).exact_query,'(تعليم OR تربية) AND "رياضيات"'));
test('reject provider URL as a provider ID', () => assert.throws(()=>capture({provider_ids:['https://127.0.0.1/']}),/registered/));
test('reject unsupported search filters', () => assert.throws(()=>capture({filters:{library:'a'}}),/filters/));
test('reject inverted year filters', () => assert.throws(()=>capture({filters:{from_year:2031,through_year:2020}}),/filters/));
test('plan digest invalidates a changed limit', async () => {
  await assert.rejects(discover({...capture(),limit:12},publicContract,{fetcher:assert.fail}),/Stale/);
});
test('E05 retrieves two cursor pages in fixture and records raw provider count', async () => {
  const run=await discover(capture({limit:100}),publicContract,{wait:noWait,fetcher:async url=>{
    assert.equal(url.searchParams.get('query.bibliographic'),query);
    return url.searchParams.get('cursor')==='*' ? response(rows(25),'next',27) : response(rows(2,25),'last',27);
  }});
  assert.equal(run.status,'PASS'); assert.equal(run.fetched_count,27); assert.equal(run.pages.length,2);
});
test('Europe PMC honors the publication range and preserves OA hint', async () => {
  const spec=capture({provider_ids:['europe_pmc'],filters:{through_year:2020}});
  const run=await discover(spec,publicContract,{fetcher:async url=>{
    assert.match(url.searchParams.get('query'),/ TO 2020-12-31/);
    return Response.json({hitCount:1,resultList:{result:[{source:'MED',id:'42',pmid:'42',pmcid:'PMC42',isOpenAccess:'Y',title:'Fixture'}]}});
  }});
  assert.equal(run.records[0].access_candidate,'provider_reports_open'); assert.match(run.records[0].url,/PMC42/);
});
test('valid zero-hit response is distinguished from failure', async () => {
  const run=await discover(capture(),publicContract,{fetcher:async()=>response([])});
  assert.equal(run.status,'PASS'); assert.equal(run.reported_count,0);
});
test('body parsing fails closed', async () => {
  const run=await discover(capture(),publicContract,{fetcher:async()=>new Response('<html>')});
  assert.equal(run.reported_count,null); assert.equal(run.failure_reason,'INVALID_RESPONSE');
});
test('provider must return a record list', async () => {
  const run=await discover(capture(),publicContract,{fetcher:async()=>Response.json({message:{items:{}}})});
  assert.equal(run.failure_reason,'INVALID_PROVIDER_RESPONSE');
});
test('full page without next cursor reports a failure', async () => {
  const run=await discover(capture(),publicContract,{fetcher:async()=>response(rows(25),undefined,100)});
  assert.equal(run.failure_reason,'MISSING_CURSOR');
});
test('page cap is partial', async () => {
  const run=await discover(capture({max_pages:1}),publicContract,{fetcher:async()=>response(rows(25),'cursor',100)});
  assert.equal(run.status,'PARTIAL'); assert.equal(run.coverage,'BOUNDED_OR_INTERRUPTED');
});
test('retry-after longer than budget defers', async () => {
  const run=await discover(capture(),publicContract,{fetcher:async()=>new Response('',{status:429,headers:{'retry-after':'120'}}),wait:assert.fail});
  assert.match(run.failure_reason,/RETRY_LATER/); assert.equal(run.events.length,1);
});
for (const status of [401,403,429,502]) test('E09 HTTP '+status+' records failure without fake zero', async () => {
  const run=await discover(capture(),publicContract,{wait:noWait,fetcher:async()=>new Response('',{status})});
  assert.equal(run.failure_reason,'HTTP_'+status); assert.equal(run.reported_count,null); assert.equal(run.events.length,status>=429?3:1);
});
test('E09 timeouts are bounded', async () => {
  const run=await discover(capture(),publicContract,{wait:noWait,fetcher:async()=>{throw new DOMException('timeout','TimeoutError');}});
  assert.equal(run.failure_reason,'TIMEOUT'); assert.equal(run.events.length,3);
});
test('E28 resumes after a second-page failure', async () => {
  const spec=capture(); let request=0;
  const first=await discover(spec,publicContract,{wait:noWait,fetcher:async()=>++request===1?response(rows(25),'x',26):new Response('',{status:403})});
  const later=await discover(spec,publicContract,{wait:noWait,checkpoint:first,fetcher:async url=>{
    assert.equal(url.searchParams.get('cursor'),'x'); return response(rows(1,25),'y',26);
  }});
  assert.equal(first.fetched_count,25); assert.equal(later.records.length,26); assert.equal(later.pages.length,2);
});
test('checkpoint is bound to protocol and language', async () => {
  await assert.rejects(discover(capture(),publicContract,{checkpoint:capture({language:'ar'}),fetcher:assert.fail}),/Checkpoint/);
});
test('duplicate provider record keeps one discovery', async () => {
  let n=0;
  const run=await discover(capture(),publicContract,{wait:noWait,fetcher:async()=>++n===1?response(rows(25),'x',26):response(rows(1),'y',26)});
  assert.equal(run.fetched_count,26);assert.equal(run.records.length,25);
});
test('Arabic provider is registered without automation', () => {
  assert.deepEqual(providerRegistry.ekb.languages,['ar','en']);assert.equal(providerRegistry.ekb.execution,'manual');
  assert.match(providerRegistry.hal.base,/archives-ouvertes\.fr/);
  assert.match(providerRegistry.arxiv.base,/arxiv\.org/);
  assert.match(providerRegistry.eric.base,/api\.ies\.ed\.gov/);
  assert.match(providerRegistry.zenodo.base,/zenodo\.org/);
});
test('OpenAIRE filters access candidates by exact DOI and open flag', async () => {
  const make=(doi,access,url)=>({id:'test-product',pids:[{scheme:'doi',value:doi}],instances:[{accessRight:{label:access},urls:[url]}]});
  const run=await resolveOpenAccess('10.0000/a',{...publicContract,public_query:'10.0000/a',approved_providers:['openaire']},{
    fetcher:async url=>{
      assert.equal(url.searchParams.get('filter'),'type:publication,ids.doi:10.0000/a');
      return Response.json({results:[make('10.0000/a','OPEN','https://archive.org/a'),make('10.0000/b','OPEN','https://archive.org/b'),make('10.0000/a','CLOSED','https://archive.org/c')]});
    }});
  assert.deepEqual(run.access_candidates,['https://archive.org/a']); assert.equal(run.downloaded,false);
});
test('E06 Consensus absent uses export path', () => assert.equal(licensedRoute('consensus',local).path,'PROVIDED_EXPORT'));
test('E08 host prohibition overrides a connected account flag', () => {
  const contract={...publicContract,source_policy:'HYBRID',permissions:{account:true,send_query:true}};
  assert.equal(licensedRoute('consensus',contract,{host_connected:true}).status,'BLOCKED_EXTERNAL');
});
test('E07 simulated connected account is a handoff with separate download and save grants', () => {
  const contract={...publicContract,source_policy:'HYBRID',permissions:{account:true,send_query:true,download:true}};
  const route=licensedRoute('licensed_library',contract,{host_connected:true,host_policy:'ALLOW'});
  assert.equal(route.path,'AUTHORIZED_HOST_HANDOFF');assert.equal(route.can_download,true);assert.equal(route.can_save,false);
  assert.equal(route.external_invoked,false);
});
test('public identity uses a separate grant and sends only the DOI', async () => {
  const expected={doi:'10.0000/a',title:'Private comparison annotation',year:2025,family:'Fixture'};
  const contract={...publicContract,public_query:expected.doi};
  await assert.rejects(resolveIdentity(expected,contract,{fetcher:assert.fail}),/public_identity/);
  const result=await resolveIdentity(expected,{...contract,permissions:{public_identity:true,send_query:true}},{
    fetcher:async request=>{
      assert.match(request,/10\.0000%2Fa$/);
      assert.doesNotMatch(request,/Private|Fixture/);
      return Response.json({message:{DOI:expected.doi,title:[expected.title],published:{'date-parts':[[2025]]},author:[{family:'Fixture'}]}});
    }});
  assert.equal(result.status,'METADATA_MATCH');
});
