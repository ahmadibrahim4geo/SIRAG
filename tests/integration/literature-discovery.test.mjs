import test from "node:test";import assert from "node:assert/strict";import {discoverLiterature,discoverOpenAlex,discoverDoaj,discoverLiteratureMulti,decodeAbstractInvertedIndex,normalizeScholarTitle,planDeepSearchStrategy} from "../../scripts/literature_discovery.mjs";
const q="geographical accessibility method comparison";
const contract={allowed_actions:["network"],forbidden_actions:[],action_approvals:["network"],network_policy:"ALLOW",approved_public_search_query:q,query_contains_private_data:false};
test("literature network and exact public query gates",async()=>{let calls=0;const fetcher=async()=>{calls++;throw Error("unexpected")};for(const c of [{...contract,network_policy:"DENY"},{...contract,approved_public_search_query:"another"},{...contract,query_contains_private_data:true}])assert.equal((await discoverLiterature(q,c,{fetcher})).status,"BLOCKED");assert.equal(calls,0)});
test("literature candidate normalization and duplicate handling",async()=>{const row={DOI:"10.1000/example",title:["Synthetic metadata"],author:[{family:"Test"}],issued:{"date-parts":[[2020]]},"update-to":[{}]};const fetcher=async(url,opts)=>{assert.equal(new URL(url).hostname,"api.crossref.org");assert.equal(new URL(url).searchParams.get("query.bibliographic"),q);assert.equal(opts.redirect,"error");return {ok:true,json:async()=>({message:{items:[row,row,{title:["No DOI"]}]}})}};const x=await discoverLiterature(q,contract,{fetcher});assert.equal(x.records.length,1);assert.equal(x.discarded,2);assert.equal(x.records[0].access_level,"METADATA_ONLY");assert.equal(x.records[0].claim_support,"UNVERIFIED");assert.equal(x.records[0].publication_status,"UPDATE_RELATION_REVIEW_REQUIRED");assert.equal(x.full_text_review,"NOT_RUN")});
test("literature failure is not absence of research",async()=>{const x=await discoverLiterature(q,contract,{fetcher:async()=>({ok:false,status:429})});assert.equal(x.status,"UNVERIFIED");assert.equal(x.http_status,429);assert.deepEqual(x.records,[])});
test("literature malformed response fails closed",async()=>{const x=await discoverLiterature(q,contract,{fetcher:async()=>({ok:true,json:async()=>({message:{items:null}})})});assert.equal(x.status,"UNVERIFIED");assert.deepEqual(x.records,[])});

test("OpenAlex abstract decoding, retraction guard, and DOAJ parsing",async()=>{
 const txt=decodeAbstractInvertedIndex({Spatial:[0],aviation:[1],accessibility:[2]});
 assert.equal(txt,"Spatial aviation accessibility");
 assert.equal(normalizeScholarTitle("الإشعاع الشمسي في مصر"),normalizeScholarTitle("الاشعاع الشمسي في مصر"));
 const oa=await discoverOpenAlex(q,contract,{fetcher:async(url)=>{
  assert.equal(new URL(url).hostname,"api.openalex.org");
  return {ok:true,json:async()=>({meta:{count:2},results:[
   {id:"https://openalex.org/W1",doi:"https://doi.org/10.1000/oa1",title:"Solar UV Study",publication_year:2024,authorships:[{author:{display_name:"A. Author"}}],primary_location:{source:{display_name:"Geo Journal"}},open_access:{is_oa:true,oa_url:"https://example.org/oa1.pdf"},cited_by_count:12,abstract_inverted_index:{Solar:[0],UV:[1]},is_retracted:false},
   {id:"https://openalex.org/W2",doi:"https://doi.org/10.1000/oa2",title:"Retracted Study",publication_year:2021,is_retracted:true}
  ]})};
 }});
 assert.equal(oa.status,"METADATA_CANDIDATES");
 assert.equal(oa.records[0].access_level,"ABSTRACT_AVAILABLE");
 assert.equal(oa.records[0].abstract,"Solar UV");
 assert.equal(oa.records[1].publication_status,"RETRACTED_NOTICE");

 const dj=await discoverDoaj(q,contract,{fetcher:async(url)=>{
  assert.equal(new URL(url).hostname,"doaj.org");
  return {ok:true,json:async()=>({total:1,results:[{id:"d1",bibjson:{title:"Solar UV Study",year:"2024",identifier:[{type:"doi",id:"10.1000/oa1"}],journal:{title:"Geo Journal",license:[{type:"CC BY"}]},link:[{type:"fulltext",url:"https://example.org/dj1"}]}}]})};
 }});
 assert.equal(dj.status,"METADATA_CANDIDATES");
 assert.equal(dj.records[0].license,"CC BY");
});

test("multi-provider discovery deduplicates across providers and tolerates partial failure",async()=>{
 const fetcher=async(url)=>{
  const host=new URL(url).hostname;
  if(host==="api.crossref.org")return {ok:false,status:503};
  if(host==="api.openalex.org")return {ok:true,json:async()=>({meta:{count:1},results:[{id:"W1",doi:"https://doi.org/10.1000/shared",title:"Shared Title",publication_year:2025,open_access:{is_oa:false}}]})};
  if(host==="doaj.org")return {ok:true,json:async()=>({total:2,results:[
   {id:"d1",bibjson:{title:"Shared Title",year:"2025",identifier:[{type:"doi",id:"10.1000/shared"}],abstract:"DOAJ abstract",journal:{title:"Open J",license:[{type:"CC BY"}]},link:[{type:"fulltext",url:"https://example.org/ft"}]}},
   {id:"d2",bibjson:{title:"دراسة الإشعاع في مصر",year:"2025",journal:{title:"Arab J"}}}
  ]})};
  throw Error("unexpected host");
 };
 const res=await discoverLiteratureMulti(q,contract,{providers:["crossref","openalex","doaj"],fetcher});
 assert.equal(res.status,"METADATA_CANDIDATES");
 assert.equal(res.deduplicated_count,2);
 assert.equal(res.providers.find(p=>p.provider==="crossref").status,"UNVERIFIED");
 const shared=res.records.find(r=>r.doi==="10.1000/shared");
 assert.deepEqual(shared.providers,["openalex","doaj"]);
 assert.equal(shared.access_level,"ABSTRACT_AVAILABLE");
 assert.equal(shared.license,"CC BY");
});

test("retraction takes precedence and DOI-less matches go to review", async () => {
 const fetcher = async url => new URL(url).hostname === "api.crossref.org"
  ? {ok:true,json:async()=>({message:{items:[{DOI:"10.1000/same",title:["Study"],issued:{"date-parts":[[2024]]},"update-to":[{}]}]}})}
  : {ok:true,json:async()=>({results:[
    {id:"W1",doi:"https://doi.org/10.1000/same",title:"Study",publication_year:2024,is_retracted:true},
    {id:"W2",title:"Study",publication_year:2024,authorships:[{author:{display_name:"Other author"}}]}
   ]})};
 const first = await discoverLiteratureMulti(q, contract, {fetcher, providers:["openalex","crossref"]});
 const reversed = await discoverLiteratureMulti(q, contract, {fetcher, providers:["crossref","openalex"]});
 for(const result of [first,reversed]){
  assert.equal(result.records[0].publication_status,"RETRACTED_NOTICE");
  assert.deepEqual(result.records[0].publication_signals.map(x=>x.status),["UPDATE_RELATION_REVIEW_REQUIRED","RETRACTED_NOTICE"]);
  assert.equal(result.records.length,2);
  assert.equal(result.possible_duplicates[0].status,"REVIEW_REQUIRED");
  assert.equal(result.possible_duplicates[0].candidates.length,2);
 }
});

test("S1 planDeepSearchStrategy separates Arabic/English queries, tracks full query_plan_sha256, and defers untranslatable languages", () => {
 const baseEra5 = planDeepSearchStrategy({
  topic: "Urban heat",
  aoi: "Cairo",
  method_terms: ["ERA5"],
  languages: ["ar", "en"],
  local_corpus: [{ id: "p1", sha256: "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" }],
  finer: { feasible: 4, interesting: 5, novel: 4, ethical: 5, relevant: 5 },
  sub_questions: [{ question: "How does UHI vary across Cairo?", data_need: "ERA5 + stations", method: "trend", boundary: "Greater Cairo" }],
 });
 const baseEra5Repeat = planDeepSearchStrategy({
  topic: "Urban heat",
  aoi: "Cairo",
  method_terms: ["ERA5"],
  languages: ["ar", "en"],
  local_corpus: [{ id: "p1", sha256: "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" }],
  finer: { feasible: 4, interesting: 5, novel: 4, ethical: 5, relevant: 5 },
  sub_questions: [{ question: "How does UHI vary across Cairo?", data_need: "ERA5 + stations", method: "trend", boundary: "Greater Cairo" }],
 });
 const landsatPlan = planDeepSearchStrategy({
  topic: "Urban heat",
  aoi: "Cairo",
  method_terms: ["Landsat"],
  languages: ["ar", "en"],
  local_corpus: [{ id: "p1", sha256: "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" }],
 });
 const changedCorpusContent = planDeepSearchStrategy({
  topic: "Urban heat",
  aoi: "Cairo",
  method_terms: ["ERA5"],
  languages: ["ar", "en"],
  local_corpus: [{ id: "p1", sha256: "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb" }],
  finer: { feasible: 4, interesting: 5, novel: 4, ethical: 5, relevant: 5 },
  sub_questions: [{ question: "How does UHI vary across Cairo?", data_need: "ERA5 + stations", method: "trend", boundary: "Greater Cairo" }],
 });

 // Legacy strategy_id stays backward-compatible while query_plan_sha256 catches term and file-content changes
 assert.equal(baseEra5.strategy_id, landsatPlan.strategy_id);
 assert.equal(baseEra5.query_plan_sha256, baseEra5Repeat.query_plan_sha256);
 assert.notEqual(baseEra5.query_plan_sha256, landsatPlan.query_plan_sha256);
 assert.notEqual(baseEra5.query_plan_sha256, changedCorpusContent.query_plan_sha256);

 // Arabic and English queries are genuinely localized while preserving invariant tokens like ERA5
 const arQ = baseEra5.planned_queries.find(x => x.language === "ar");
 const enQ = baseEra5.planned_queries.find(x => x.language === "en");
 assert.equal(arQ.query_status, "PLANNED_READY");
 assert.match(arQ.query_template, /الحرارة الحضرية/);
 assert.match(arQ.query_template, /القاهرة/);
 assert.match(arQ.query_template, /ERA5/);
 assert.match(enQ.query_template, /Urban heat/);
 assert.notEqual(arQ.query_template, enQ.query_template);
 assert.equal(arQ.executed, false);
 assert.equal(baseEra5.query_execution_ledger.network_steps_disabled, true);
 assert.equal(baseEra5.query_execution_ledger.executed.length, 0);
 assert.equal(baseEra5.finer_assessment.status, "EVALUATED");

 // Untranslatable language is deferred rather than falsely emitted as English
 const deferred = planDeepSearchStrategy({ topic: "Hypothetical unmapped topic", languages: ["fr", "en"] });
 const frQ = deferred.planned_queries.find(x => x.language === "fr");
 assert.equal(frQ.query_status, "DEFERRED_TRANSLATION_REQUIRED");
 assert.equal(frQ.query_template, null);
 assert.equal(deferred.deferred_language_coverage.some(x => x.language === "fr"), true);
});
