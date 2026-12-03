import test from "node:test";import assert from "node:assert/strict";import {providerCatalogPlan,providerCatalogSearch,datasetSuitability} from "../../scripts/geodata_discovery.mjs";
import {dataSourceProduct,discoverDataSourceProduct} from "../../scripts/source_products.mjs";
const cmr={provider:"cmr",keyword:"precipitation",bbox:[29,29,32,32],start:"2020-01-01",end:"2020-12-31",limit:3},hdx={provider:"hdx",keyword:"Egypt population",limit:3};
const approval=q=>({allowed_actions:["network"],forbidden_actions:[],action_approvals:["network"],network_policy:"ALLOW",data_policy:"SUGGEST_MISSING",approved_geodata_query_sha256:providerCatalogPlan(q).query_sha256,query_contains_private_data:false});
test("CMR collection search returns metadata only",async()=>{const x=await providerCatalogSearch(cmr,approval(cmr),{fetcher:async(url)=>{assert.equal(new URL(url).hostname,"cmr.earthdata.nasa.gov");return new Response(JSON.stringify({feed:{entry:[{id:"C123-TEST",dataset_id:"Synthetic precipitation",short_name:"SYN",version_id:"1",links:[{href:"https://example.invalid/secret-link"}]}]}}))}});assert.equal(x.status,"METADATA_CANDIDATES");assert.equal(x.records[0].short_name,"SYN");assert.ok(!JSON.stringify(x).includes("secret-link"));assert.equal(x.records[0].rights,"UNVERIFIED")});
test("HDX package metadata not verified dataset access",async()=>{const x=await providerCatalogSearch(hdx,approval(hdx),{fetcher:async()=>new Response(JSON.stringify({success:true,result:{count:2,results:[{id:"a",title:"Public fixture",license_title:"Declared",resources:[{format:"CSV",url:"https://example.invalid/asset"}]},{id:"b",title:"Private",private:true}]}}))});assert.equal(x.records.length,1);assert.equal(x.records[0].coverage,"KEYWORD_MATCH_ONLY");assert.equal(x.records[0].declared_license,"Declared");assert.equal(x.records[0].rights,"UNVERIFIED");assert.throws(()=>providerCatalogPlan({...hdx,bbox:[0,0,1,1]}))});
test("CMR/HDX exact approval and failures",async()=>{let calls=0;const x=await providerCatalogSearch(cmr,{...approval(cmr),approved_geodata_query_sha256:"wrong"},{fetcher:async()=>{calls++}});assert.equal(x.status,"BLOCKED");assert.equal(calls,0);assert.equal((await providerCatalogSearch(hdx,approval(hdx),{fetcher:async()=>new Response("",{status:403})})).status,"UNVERIFIED")});

test("DataCite planning and topic routing produce catalog rows without granting access or use rights",async()=>{
 const request={provider:"datacite",keyword:"reading comprehension",limit:5};
 const topics=["قراءة", "تضاريس"];
 let calls=0;
 const search=(q,contract)=>providerCatalogSearch(q,contract,{fetcher:async(url,options)=>{
  calls++;
  const plan=new URL(url);
  assert.equal(plan.origin,"https://api.datacite.org");
  assert.equal(plan.searchParams.get("resource-type-id"),"Dataset");
  assert.equal(plan.searchParams.get("query"),request.keyword);
  assert.equal(plan.searchParams.get("page[size]"),"5");
  assert.equal(options.redirect,"error");
  const dataset={type:"dois",attributes:{doi:"10.1234/READING",titles:[{title:"Reading fixture"}],
   types:{resourceTypeGeneral:"Dataset"},publisher:"Example Archive",publicationYear:2023,
   rightsList:[{rights:"Declared license",rightsUri:"https://example.invalid/rights"}],url:"https://example.invalid/raw?token=abc"}};
  return new Response(JSON.stringify({meta:{total:23},data:[dataset,dataset,
   {...dataset,attributes:{...dataset.attributes,doi:"10.1234/other",types:{resourceTypeGeneral:"Text"}}},
   {...dataset,attributes:{...dataset.attributes,doi:"10.1234/.."}}]}));
 }});
 const plan=await discoverDataSourceProduct({topics,plan_only:true,provider_queries:[{topic:"قراءة",request}]},{search});
 assert.equal(plan.status,"PLAN_ONLY");
 assert.equal(plan.providers[0].topic,"قراءة");
 assert.equal(plan.providers[0].query_sha256,providerCatalogPlan(request).query_sha256);
 assert.equal(calls,0);
 const blocked=await discoverDataSourceProduct({topics,provider_queries:[{topic:"قراءة",request,contract:{...approval(request),query_contains_private_data:true}}]},{search});
 assert.equal(blocked.providers[0].status,"BLOCKED");
 assert.equal(calls,0);
 const live=await discoverDataSourceProduct({topics,provider_queries:[
  {topic:"قراءة",request,contract:approval(request)}, {topic:"غير معتمد",request,contract:approval(request)}
 ]},{search});
 assert.equal(calls,1);
 assert.equal(live.providers[0].reported_total,23);
 assert.equal(live.providers[0].rejected,3);
 assert.equal(live.providers[1].status,"INVALID_QUERY");
 assert.equal(live.providers[1].network_performed,false);
 assert.equal(live.providers[0].records[0].declared_rights[0],"Declared license");
 assert.ok(!JSON.stringify(live).includes("example.invalid"));
 const table=dataSourceProduct({mode:"table",locale:"ar",topic:"مجالات متعددة",sources:live.catalog_rows});
 assert.equal(table.status,"TABLE_READY");
 assert.equal(table.rows[0].url,"https://doi.org/10.1234/reading");
 assert.equal(table.rows[0].role,"CATALOG");
 assert.equal(table.rows[0].commercial_use,"UNKNOWN");
 assert.equal(table.rows[0].verification_status,"CATALOG_RECORD");
 assert.deepEqual(table.rows[0].catalog_refs,[{id:"10.1234/reading",query_sha256:plan.providers[0].query_sha256}]);
 assert.match(table.markdown,/قراءة.*سجل فهرسة/u);
 assert.throws(()=>providerCatalogPlan({...request,start:"2023-01-01"}),/spatial\/time/);
 const titlePlan=providerCatalogPlan({...request,query_scope:"title",keyword:'reading "skill"'});
 assert.equal(new URL(titlePlan.metadata_url).searchParams.get("query"),'titles.title:"reading \\"skill\\""');
 assert.notEqual(titlePlan.query_sha256,plan.providers[0].query_sha256);
});
test("essential source criteria fail closed; optional cannot compensate",()=>{const criteria=["coverage","time","license","access","source_type"].map(id=>({id,requirement:"review",essential:true}));criteria.push({id:"resolution",requirement:"fine",essential:false});const source={id:"a",title:"Synthetic",producer:"Fixture",official_url:"https://example.invalid/data",assessments:criteria.map(c=>({criterion:c.id,status:"MEETS",reviewed:true,evidence:"Synthetic evidence",locator:"fixture"}))};let x=datasetSuitability({criteria},[source]);assert.equal(x.records[0].status,"DECLARED_ESSENTIAL_CRITERIA_MET");source.assessments.find(x=>x.criterion==="license").reviewed=false;x=datasetSuitability({criteria},[source]);assert.equal(x.records[0].status,"REVIEW_REQUIRED");source.assessments.find(x=>x.criterion==="coverage").status="DOES_NOT_MEET";assert.equal(datasetSuitability({criteria},[source]).records[0].status,"UNSUITABLE")});
