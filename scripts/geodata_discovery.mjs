import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {allowPublicOperation} from "./core.mjs";
import {normalizeDataCite} from "./provider_adapters.mjs";
const registry=JSON.parse(readFileSync(new URL("../libraries/data-source-registry/discovery-candidates.json",import.meta.url),"utf8"));
const norm=s=>s.normalize("NFKC").toLowerCase().replace(/[أإآٱ]/g,"ا").replace(/[ى]/g,"ي").replace(/[\u064b-\u065f\u0670]/g,"").replace(/[^\p{L}\p{N}]+/gu," ").trim();
const synonymGroups=[
 "climate weather rainfall precipitation temperature arid drought desert heat uhi مناخ طقس امطار حرارة ارصاد جفاف قحولة تصحر جزيرة حرارية",
 "cryosphere snow permafrost glacier ice ndsi كرايوسفير جليد ثلوج تربة صقيعية انهار جليدية",
 "population settlement urban built census segregation equity الخدمات سكان عمران تعداد مباني كثافة عزل عدالة مكانية حضرية",
 "hydrology rivers watershed water drainage aquifer مياه انهار احواض تصريف ري مياه جوفية خزان جوفي",
 "terrain elevation dem dtm dsm lidar slope aspect تضاريس ارتفاعات ليدار كنتور انحدار جيومورفولوجيا",
 "remote sensing satellite imagery landsat sentinel sar insar spectral مرئيات اقمار لاندسات سنتينل استشعار رادار طيفي ستاب stac cog",
 "soil soils carbon salinity تربة كربون طين ملوحة التربة",
 "road transport roads poi gtfs traffic mobility طرق نقل خدمات معالم شبكة طرق مواصلات ايزوكرون لوجستيات",
 "aviation airport airports airspace routes flight adsb airac طيران مطار مطارات خطوط جوية مجال جوي رحلات مسارات ملاحة",
 "literature papers articles journals doi openalex doaj أبحاث دراسات مقالات دوريات مراجع",
 "marine bathymetry ocean coast shoreline epr lrr cvi lat msl بحار اعماق محيط ساحل خط الساحل باثيمتريا هشاشة ساحلية مد وجزر",
 "geology mineral rock fault stratigraphy lithology geochemistry geophysics جيولوجيا معادن صخور صدع طباقية رسوبيات جيوفيزياء جيوكيمياء حفريات زلازل براكين",
 "biodiversity species conservation sdm maxent protected areas تنوع حيوي انواع جغرافيا حيوية محميات تجزئة مواطن",
 "boundary boundaries administrative electoral maup gerrymandering eez حدود ادارية محافظات سياسية انتخابية دوائر جيوبوليتيك مياه اقليمية",
 "agriculture crops irrigation phenology aez vhi cwp زراعة محاصيل ري فينولوجيا غذاء اراضي زراعية",
 "medical health epidemiology hospital mortality smr 2sfca جغرافيا طبية صحية وبائيات امراض وفيات مستشفيات عدوى تطعيم رعاية صحية",
 "tourism heritage archaeology monument carrying capacity viewshed سياحة تراث اثار مواقع اثرية طاقة استيعابية ترويح",
 "historical hgis toponymy archive map evolution جغرافيا تاريخية خرائط تاريخية توبونيميا تطور الحدود",
 "egypt capmas sinai nile delta مصر محافظات النيل الدلتا سيناء",
 "economy development trade industrial energy solar wind gdp اقتصاد تنمية تجارة صناعة طاقة شمسية رياح ناتج محلي"
];
const synonyms=synonymGroups.map(x=>new Set(norm(x).split(" ")));
export function catalogCandidates(query,limit=20,options={}){
 if(typeof query!=="string"||!query.trim()||query.length>300||!Number.isInteger(limit)||limit<1||limit>100)throw Error("Bounded query and limit required");
 const tierFilter=options?.access_tier&&options.access_tier!=="ALL"?String(options.access_tier):null;
 const tokens=norm(query).split(" ").filter(Boolean);if(!tokens.length)throw Error("Search terms required");
 const out=registry.filter(row=>!tierFilter||row.access_tier===tierFilter).map(row=>{const fields=new Set(norm([row.title,row.theme,row.tags,row.note].join(" ")).split(" "));let score=0;for(const token of tokens){if(fields.has(token))score+=4;else if(synonyms.some(g=>g.has(token)&&[...g].some(v=>fields.has(v))))score++}return {...row,relevance_score:score}}).filter(x=>x.relevance_score>0).sort((a,b)=>b.relevance_score-a.relevance_score||a.id.localeCompare(b.id));
 return {status:"CANDIDATE_DIRECTORY_ONLY",matched:out.length,records:out.slice(0,limit),mandatory_indexes:registry.filter(x=>["user-master","user-skills","opengeos"].includes(x.id)),limitations:"Ranking is lexical and bilingual; no actual dataset, coverage, license, access or current availability inferred."};
}
const endpoints=Object.freeze({"earth-search":"https://earth-search.aws.element84.com/v1/search","planetary-computer":"https://planetarycomputer.microsoft.com/api/stac/v1/search","cdse":"https://stac.dataspace.copernicus.eu/v1/search"});
const isDate=s=>typeof s==="string"&&/^\d{4}-\d\d-\d\d$/.test(s)&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString().slice(0,10)===s;
const validBox=b=>Array.isArray(b)&&b.length===4&&b.every(Number.isFinite)&&b[0]>=-180&&b[2]<=180&&b[1]>=-90&&b[3]<=90&&b[0]<b[2]&&b[1]<b[3];
const safeString=(s,max=200)=>typeof s==="string"&&s.length>0&&s.length<=max;
export function requestPlan(q){
 if(!q||!Object.hasOwn(endpoints,q.provider)||!validBox(q.bbox)||!isDate(q.start)||!isDate(q.end)||q.start>q.end||!Array.isArray(q.collections)||!q.collections.length||q.collections.length>10||q.collections.some(x=>!safeString(x,150)||!/^[\w.-]+$/.test(x))||new Set(q.collections).size!==q.collections.length||!Number.isInteger(q.limit)||q.limit<1||q.limit>50)throw Error("Explicit provider, known collection IDs, WGS84 non-wrapping bbox, dates and limit required");
 const url=new URL(endpoints[q.provider]);url.searchParams.set("bbox",q.bbox.join(","));url.searchParams.set("datetime",q.start+"T00:00:00Z/"+q.end+"T23:59:59Z");url.searchParams.set("collections",q.collections.join(","));url.searchParams.set("limit",String(q.limit));
 return {provider:q.provider,metadata_url:url.toString(),query_sha256:createHash("sha256").update(url.toString()).digest("hex"),limit:q.limit,network_performed:false,download_performed:false};
}
async function boundedJson(response,max=8*1024*1024){
 if(!response.body?.getReader)throw Error("Bounded response stream unavailable");const reader=response.body.getReader();let total=0,chunks=[];
 try{while(true){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>max)throw Error("Metadata limit");chunks.push(value)}}finally{await reader.cancel().catch(()=>{});reader.releaseLock()}
 return JSON.parse(Buffer.concat(chunks).toString("utf8"));
}
export async function searchStac(q,contract,{fetcher=fetch}={}){
 const plan=requestPlan(q);
 if(!allowPublicOperation(contract,"search_public")||!["SUGGEST_MISSING","ALLOW_VERIFIED_EXTERNAL","APPROVE_EACH_SOURCE"].includes(contract.data_policy)||contract.approved_geodata_query_sha256!==plan.query_sha256||contract.query_contains_private_data!==false)return {...plan,status:"BLOCKED",reason:"Explicit exact public metadata query approval required; no local-only data search"};
 try{
 const res=await fetcher(plan.metadata_url,{headers:{Accept:"application/geo+json, application/json"},redirect:"error",signal:AbortSignal.timeout(15000)});
 const log={...plan,network_performed:true,checked_at:new Date().toISOString()};
 if(!res.ok)return {...log,status:"UNVERIFIED",http_status:res.status,records:[]};
 const data=await boundedJson(res);
 if(data?.type!=="FeatureCollection"||!Array.isArray(data.features)||data.features.length>q.limit)throw Error("Unexpected STAC response");
 const records=[],seen=new Set();let rejected=0;
 for(const f of data.features){
 if(!safeString(f?.id,500)||!q.collections.includes(f.collection)||f.type!=="Feature"||!validBox(f.bbox)){rejected++;continue}
 const b=f.bbox,overlap=b[0]<=q.bbox[2]&&b[2]>=q.bbox[0]&&b[1]<=q.bbox[3]&&b[3]>=q.bbox[1];
 const p=f.properties??{},start=p.datetime??p.start_datetime,end=p.datetime??p.end_datetime;
 if(!overlap||!safeString(start)||!safeString(end)||!Number.isFinite(Date.parse(start))||!Number.isFinite(Date.parse(end))||Date.parse(start)>Date.parse(end)||Date.parse(start)>Date.parse(q.end+"T23:59:59Z")||Date.parse(end)<Date.parse(q.start+"T00:00:00Z")){rejected++;continue}
 const key=f.collection+"|"+f.id;if(seen.has(key)){rejected++;continue}seen.add(key);
 // Never follow asset URLs, expose signed links, or treat provider metadata as instructions.
 const assets=Object.entries(f.assets??{}).slice(0,100).map(([key,v])=>({key:key.slice(0,150),media_type:safeString(v?.type)?v.type:null,roles:Array.isArray(v?.roles)?v.roles.filter(x=>safeString(x,80)).slice(0,10):[]}));
 records.push({id:f.id,collection:f.collection,bbox:b,start_datetime:start,end_datetime:end,declared_gsd_m:Number.isFinite(p.gsd)&&p.gsd>0?p.gsd:null,declared_cloud_cover:Number.isFinite(p["eo:cloud_cover"])&&p["eo:cloud_cover"]>=0&&p["eo:cloud_cover"]<=100?p["eo:cloud_cover"]:null,assets,access:"UNVERIFIED",rights:"UNVERIFIED",sample:"NOT_RUN",coverage:"BBOX_INTERSECTION_ONLY"});
 }
 return {...log,status:"METADATA_CANDIDATES",records,rejected,next_page_available:Array.isArray(data.links)&&data.links.some(x=>x?.rel==="next"),limitations:"One bounded metadata page, bbox/time intersection only; no proof of complete coverage, license, actual accuracy or download. No asset links followed."};
 }catch{return {...plan,network_performed:true,status:"UNVERIFIED",records:[],reason:"Network, timeout, size limit or malformed metadata"}}
}

export function providerCatalogPlan(q){
 if(!q||!["cmr","hdx","datacite"].includes(q.provider)||!safeString(q.keyword,200)||q.keyword.trim().length<2||/[\r\n\x00-\x1f]/.test(q.keyword)||!Number.isInteger(q.limit)||q.limit<1||q.limit>50)throw Error("Provider, bounded keyword and limit required");
 if(q.query_scope!==undefined&&(q.provider!=="datacite"||q.query_scope!=="title"))throw Error("Title phrase search is available through DataCite");
 let url;
 if(q.provider==="cmr"){
  url=new URL("https://cmr.earthdata.nasa.gov/search/collections.json");url.searchParams.set("keyword",q.keyword);url.searchParams.set("page_size",String(q.limit));
  if(q.bbox!==undefined){if(!validBox(q.bbox))throw Error("Explicit WGS84 bbox required");url.searchParams.set("bounding_box",q.bbox.join(","))}
  if(q.start!==undefined||q.end!==undefined){if(!isDate(q.start)||!isDate(q.end)||q.start>q.end)throw Error("Both valid dates required");url.searchParams.set("temporal",q.start+"T00:00:00Z,"+q.end+"T23:59:59Z")}
 }else if(q.provider==="hdx"){
  if(q.bbox!==undefined||q.start!==undefined||q.end!==undefined)throw Error("HDX keyword search does not verify spatial/time overlap");
  url=new URL("https://data.humdata.org/api/3/action/package_search");url.searchParams.set("q",q.keyword);url.searchParams.set("rows",String(q.limit));
 }else{
  if(q.bbox!==undefined||q.start!==undefined||q.end!==undefined)throw Error("DataCite keyword search does not verify spatial/time overlap");
  url=new URL("https://api.datacite.org/dois");
  const query=q.query_scope==="title"?'titles.title:"'+q.keyword.trim().replace(/["\\]/g,"\\$&")+'"':q.keyword;
  url.searchParams.set("query",query);
  url.searchParams.set("resource-type-id","Dataset");
  url.searchParams.set("page[size]",String(q.limit));
  url.searchParams.set("fields[dois]","doi,titles,types,publicationYear,publisher,rightsList");
 }
 return {provider:q.provider,metadata_url:url.toString(),query_sha256:createHash("sha256").update(url.toString()).digest("hex"),network_performed:false,download_performed:false,limit:q.limit};
}

function dataCiteCatalogEntry(row,clean){
 if(row?.type!=="dois"||row.attributes?.types?.resourceTypeGeneral!=="Dataset")return null;
 let record;
 try{record=normalizeDataCite({data:row});}catch{return null;}
 if(!clean(record.title)||!clean(record.doi,300)||record.doi.split("/").some(part=>[".",".."].includes(part)))return null;
 const doiUrl="https://doi.org/"+record.doi.split("/").map(encodeURIComponent).join("/");
 return {id:record.doi,title:record.title,record_url:doiUrl,publisher:clean(record.publisher?.name??record.publisher),
  publication_year:record.year,declared_rights:record.rights.slice(0,20).map(item=>clean(item.name)).filter(Boolean),
  coverage:"DOI_METADATA_ONLY",rights:"UNVERIFIED",access:"UNVERIFIED",sample:"NOT_RUN"};
}

export async function providerCatalogSearch(q,contract,{fetcher=fetch}={}){
 const plan=providerCatalogPlan(q);
 if(!allowPublicOperation(contract,"search_public")||!["SUGGEST_MISSING","ALLOW_VERIFIED_EXTERNAL","APPROVE_EACH_SOURCE"].includes(contract.data_policy)||contract.approved_geodata_query_sha256!==plan.query_sha256||contract.query_contains_private_data!==false)return {...plan,status:"BLOCKED"};
 const clean=(x,n=500)=>safeString(x,n)?x.replace(/[\x00-\x1f\x7f]/gu," ").trim()||null:null;
 try{
 const response=await fetcher(plan.metadata_url,{headers:{Accept:"application/json"},redirect:"error",signal:AbortSignal.timeout(15000)});
 const log={...plan,network_performed:true,checked_at:new Date().toISOString()};
 if(!response.ok)return {...log,status:"UNVERIFIED",http_status:response.status,records:[]};
 const data=await boundedJson(response);
 const raw=q.provider==="cmr"?data?.feed?.entry:q.provider==="datacite"?data?.data:data?.success===true?data.result?.results:null;
 if(!Array.isArray(raw)||raw.length>q.limit)throw Error("Unexpected provider response");
 const records=[],seen=new Set();
 for(const row of raw){
  if(q.provider==="datacite"){
   const record=dataCiteCatalogEntry(row,clean);
   if(record&&!seen.has(record.id)){records.push(record);seen.add(record.id);}
   continue;
  }
  if(!safeString(row?.id,300)||/[\x00-\x1f\x7f]/u.test(row.id)||seen.has(row.id))continue;
  if(q.provider==="cmr"){
   if(!/^C\d+-[A-Za-z0-9_-]+$/.test(row.id)||!clean(row.dataset_id??row.title))continue;
   const recordUrl=new URL("https://cmr.earthdata.nasa.gov/search/collections.json");
   recordUrl.searchParams.set("concept_id",row.id);
   records.push({id:row.id,title:clean(row.dataset_id??row.title),record_url:recordUrl.href,short_name:clean(row.short_name),version:clean(row.version_id),producer_or_archive:clean(row.archive_center),start_datetime:clean(row.time_start),end_datetime:clean(row.time_end),coverage:"PROVIDER_COLLECTION_METADATA_ONLY",rights:"UNVERIFIED",access:"UNVERIFIED",sample:"NOT_RUN"});
  }else{
   if(!clean(row.title)||row.private===true||row.state&&row.state!=="active")continue;
   const uuid=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/iu;
   const slug=typeof row.name==="string"&&/^[a-z0-9][a-z0-9_-]{0,200}$/.test(row.name)?row.name:null;
   const recordKey=uuid.test(row.id)?row.id:slug;
   const recordUrl=recordKey?"https://data.humdata.org/dataset/"+recordKey:null;
   records.push({id:row.id,title:clean(row.title),record_url:recordUrl,name:clean(row.name),publisher:clean(row.organization?.title),metadata_modified:clean(row.metadata_modified),declared_license:clean(row.license_title??row.license_id),resource_formats:Array.isArray(row.resources)?[...new Set(row.resources.slice(0,100).map(x=>clean(x?.format,80)).filter(Boolean))]:[],coverage:"KEYWORD_MATCH_ONLY",rights:"UNVERIFIED",access:"UNVERIFIED",sample:"NOT_RUN"});
  }
  seen.add(row.id)
 }
 const total=q.provider==="hdx"?data.result?.count:q.provider==="datacite"?data.meta?.total:null;
 return {...log,status:"METADATA_CANDIDATES",records,rejected:raw.length-records.length,reported_total:Number.isSafeInteger(total)&&total>=0?total:null,limitations:"One page of catalog metadata. Data access, geographic/time coverage, quality and rights require direct provider review. No resource links followed or assets downloaded."};
 }catch{return {...plan,network_performed:true,checked_at:new Date().toISOString(),status:"UNVERIFIED",records:[],reason:"Network, timeout, size limit or malformed metadata"}}
}

export function datasetSuitability(requirements,candidates){
 if(!requirements||!Array.isArray(requirements.criteria)||!requirements.criteria.length||requirements.criteria.length>30||!Array.isArray(candidates)||candidates.length>200)throw Error("Explicit research criteria and candidate cards required");
 const allowed=new Set(["coverage","time","resolution","accuracy","crs","units","format","source_type","license","access","sample","citation","uncertainty","cost"]);
 const ids=new Set();for(const c of requirements.criteria){if(!c||!allowed.has(c.id)||ids.has(c.id)||typeof c.requirement!=="string"||!c.requirement.trim()||typeof c.essential!=="boolean")throw Error("Unique explicit criteria required");ids.add(c.id)}
 if(!["coverage","time","license","access","source_type"].every(x=>requirements.criteria.some(c=>c.id===x&&c.essential)))throw Error("Coverage, time, license, access and source type must be explicit essential gates");
 const seen=new Set(),records=[];
 for(const x of candidates){
  if(!x||!safeString(x.id,200)||seen.has(x.id)||!safeString(x.title,500)||!safeString(x.producer,500)||!safeString(x.official_url,1000)||!/^https:\/\//i.test(x.official_url)||!Array.isArray(x.assessments))throw Error("Unique dataset identity and official source required");
  seen.add(x.id);const a=new Map();for(const item of x.assessments){if(!item||!ids.has(item.criterion)||a.has(item.criterion)||!["MEETS","DOES_NOT_MEET","UNKNOWN"].includes(item.status))throw Error("Invalid criterion assessment");a.set(item.criterion,item)}
  const checks=requirements.criteria.map(c=>{const v=a.get(c.id);let status=v?.status??"UNKNOWN";if(status!=="UNKNOWN"&&(!safeString(v?.evidence,2000)||!safeString(v?.locator,1000)||v.reviewed!==true))status="UNKNOWN";return {criterion:c.id,essential:c.essential,status,evidence:status==="UNKNOWN"?null:v.evidence,locator:status==="UNKNOWN"?null:v.locator}});
  const blocked=checks.filter(c=>c.essential&&c.status==="DOES_NOT_MEET"),unknown=checks.filter(c=>c.essential&&c.status==="UNKNOWN");
  records.push({id:x.id,title:x.title,checks,status:blocked.length?"UNSUITABLE":unknown.length?"REVIEW_REQUIRED":"DECLARED_ESSENTIAL_CRITERIA_MET",known_optional_met:checks.filter(c=>!c.essential&&c.status==="MEETS").length,unknown_essential:unknown.map(c=>c.criterion),blocked_essential:blocked.map(c=>c.criterion)});
 }
 return {status:"ASSESSMENT_ONLY",records,download_authorized:false,limitations:"Comparative declared evidence gate, not independent legal/scientific validation. Unknown essential criteria cannot pass; metadata and sample verification remain distinct."};
}

/**
 * P16.11: Unify candidate catalogs (SIRAG, GIS Dev APIs/Repos, Owner Catalog) with URL alias deduplication
 * while strictly separating catalog, provider, dataset, product, collection, asset, and license tiers.
 */
export function unifyGeospatialCatalogs(externalEntries = [], { includeLocal = true } = {}) {
  const unified = new Map();
  const addEntry = (row, originLayer) => {
    const rawUrl = String(row.url || row.service_url || row.official_url || "").trim();
    const normUrl = rawUrl.replace(/\/+$/, "").toLowerCase();
    const key = normUrl || `${originLayer}:${row.id || row.name || row.title}`;
    if (!unified.has(key)) {
      unified.set(key, {
        catalog_record_id: createHash("sha256").update(key).digest("hex").slice(0, 12),
        name: row.name || row.title || row.id,
        canonical_url: rawUrl || null,
        origin_layers: [originLayer],
        aliases: row.id ? [row.id] : [],
        access_tier: row.access_tier || row.access || "UNKNOWN",
        license_status: row.license || row.license_spdx || "UNVERIFIED",
        metadata_only: true,
        asset_verified: false,
      });
    } else {
      const existing = unified.get(key);
      if (!existing.origin_layers.includes(originLayer)) existing.origin_layers.push(originLayer);
      if (row.id && !existing.aliases.includes(row.id)) existing.aliases.push(row.id);
    }
  };
  if (includeLocal) {
    for (const r of registry) addEntry(r, "SIRAG_REGISTRY");
  }
  for (const r of externalEntries) {
    addEntry(r, r.origin_layer || "EXTERNAL_CATALOG");
  }
  return {
    status: "UNIFIED_METADATA_DIRECTORY",
    total_unique_sources: unified.size,
    records: [...unified.values()],
    note: "Directory deduplication does not verify dataset download access, coverage, or license.",
  };
}
