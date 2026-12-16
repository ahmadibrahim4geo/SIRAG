// Run only for the explicitly authorized public acceptance probes.
import {writeFileSync} from 'node:fs';
import {discover, planSearch, resolveIdentity, resolveOpenAccess} from '../../integrations/literature-review-assistant/scripts/discovery.mjs';
import {connectSirag, integratedDiscovery, sessionBinding} from '../../integrations/literature-review-assistant/scripts/sirag-adapter.mjs';

const query = 'systematic review reporting PRISMA';
const europeQuery = 'TITLE_ABS:"systematic review reporting"';
const doi = '10.1136/bmj.n71';
const auth = (text, provider) => ({
  source_policy: 'PUBLIC_DISCOVERY', mode: 'EXECUTE_AUTHORIZED_REMOTE', network_policy: 'ALLOW',
  permissions: {public_discovery:true,public_identity:true,send_query:true},
  query_contains_private_data:false, public_query:text, approved_providers:[provider],
});
const plan = (text, provider, limit, max_pages) =>
  planSearch({query:text,language:'en',provider_ids:[provider],limit,max_pages})[0];
const safeMetadata = ({record_id, title, year, doi, url, language, route}) => ({record_id,title,year,doi,url,language,route});
const result = {observed_at:new Date().toISOString(), scope:'public bibliographic metadata and access links; no source file transfer'};
async function record(name, run) {
  try { result[name] = await run(); }
  catch (error) { result[name] = {status:'BLOCKED_EXTERNAL',reason:error.message}; }
}

await record('crossref',async () => {
  const run=await discover(plan(query,'crossref',100,4),auth(query,'crossref'));
  return {...run,records:run.records.map(safeMetadata)};
});
await record('europe_pmc',async () => {
  const run=await discover(plan(europeQuery,'europe_pmc',40,2),auth(europeQuery,'europe_pmc'));
  return {...run,records:run.records.map(safeMetadata)};
});
await record('crossref_identity', () => resolveIdentity({doi},auth(doi,'crossref')));
await record('openaire_access', () => resolveOpenAccess(doi,auth(doi,'openaire')));
await record('sirag', async () => {
  const host=await connectSirag();
  try {
    const {session_state} = await host.call('sirag_advisory_session',{action:'start',payload:{id:'lra-public-probe',
      mode:'create',entry:'proposal',locale:'en',categories:['discovery','sources'],
      contract:{task_id:'lra-public-probe',allowed_actions:['read','analyze','network'],forbidden_actions:['publish','download','send'],
        network_policy:'ALLOW',data_policy:'SUGGEST_MISSING',action_approvals:['network'],
        approved_public_search_query:query,query_contains_private_data:false}}});
    const results={};
    for(const provider of ['crossref','openalex','doaj']) {
      await new Promise(resolve=>setTimeout(resolve,1100));
      try {
        const run=await integratedDiscovery(host.call,{session_state,session_sha256:sessionBinding(session_state),
          search:plan(query,provider,4,1),contract:auth(query,provider)});
        results[provider]={status:run.status,coverage:run.coverage,executed_at:run.executed_at,
          providers:run.result.providers,records:run.result.records?.map(safeMetadata)};
      } catch(error) {results[provider]={status:'BLOCKED_EXTERNAL',reason:error.message};}
    }
    return results;
  } finally { host.close(); }
});
writeFileSync(new URL('./test-results/public-provider-live.json',import.meta.url),JSON.stringify(result,null,2)+'\n','utf8');
console.log(JSON.stringify(Object.fromEntries(Object.entries(result).filter(([,value])=>value && typeof value==='object')
  .map(([name,value])=>[name,name==='sirag' ? value : {status:value.status,reason:value.failure_reason??value.reason,
    pages:value.pages?.length,records:value.records?.length,links:value.access_candidates?.length} ])),null,2));
