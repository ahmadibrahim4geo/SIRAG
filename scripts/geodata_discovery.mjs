import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {allowAction} from "./core.mjs";
const registry=JSON.parse(readFileSync(new URL("../libraries/data-source-registry/discovery-candidates.json",import.meta.url),"utf8"));
const norm=s=>s.normalize("NFKC").toLowerCase().replace(/[أإآٱ]/g,"ا").replace(/[ى]/g,"ي").replace(/[\u064b-\u065f\u0670]/g,"").replace(/[^\p{L}\p{N}]+/gu," ").trim();
const synonymGroups=["climate weather rainfall precipitation temperature مناخ طقس امطار حرارة ارصاد","population settlement urban built census سكان عمران تعداد مباني كثافة","hydrology rivers watershed water drainage مياه انهار احواض تصريف ري","terrain elevation dem lidar تضاريس ارتفاعات ليدار كنتور","remote sensing satellite imagery landsat sentinel مرئيات اقمار لاندسات سنتينل استشعار","soil soils carbon تربة كربون طين","road transport roads poi طرق نقل خدمات معالم","marine bathymetry ocean بحار اعماق محيط","geology mineral جيولوجيا معادن","biodiversity species تنوع حيوي انواع","boundary boundaries administrative حدود ادارية محافظات","agriculture crops زراعة محاصيل","egypt مصر","economy development اقتصاد تنمية"];
const synonyms=synonymGroups.map(x=>new Set(norm(x).split(" ")));
export function catalogCandidates(query,limit=20){
 if(typeof query!=="string"||!query.trim()||query.length>300||!Number.isInteger(limit)||limit<1||limit>100)throw Error("Bounded query and limit required");
 const tokens=norm(query).split(" ").filter(Boolean);if(!tokens.length)throw Error("Search terms required");
 const out=registry.map(row=>{const fields=new Set(norm([row.title,row.theme,row.tags,row.note].join(" ")).split(" "));let score=0;for(const token of tokens){if(fields.has(token))score+=4;else if(synonyms.some(g=>g.has(token)&&[...g].some(v=>fields.has(v))))score++}return {...row,relevance_score:score}}).filter(x=>x.relevance_score>0).sort((a,b)=>b.relevance_score-a.relevance_score||a.id.localeCompare(b.id));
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
 if(!allowAction(contract,"network")||!["SUGGEST_MISSING","ALLOW_VERIFIED_EXTERNAL","APPROVE_EACH_SOURCE"].includes(contract.data_policy)||contract.approved_geodata_query_sha256!==plan.query_sha256||contract.query_contains_private_data!==false)return {...plan,status:"BLOCKED",reason:"Explicit exact public metadata query approval required; no local-only data search"};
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
