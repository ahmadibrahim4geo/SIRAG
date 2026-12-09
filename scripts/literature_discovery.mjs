import {allowPublicOperation} from "./core.mjs";
import {normalizeDoi} from "./research.mjs";
import {crossrefPublicationUpdates,reportsCrossrefRetraction} from "./crossref.mjs";
import {createHash} from "node:crypto";

const clean=(v,n=500)=>typeof v==="string"?v.trim().slice(0,n):null;
const safeUrl=u=>{if(typeof u!=="string")return null;const s=u.trim();if(!/^https?:\/\/\S+$/i.test(s))return null;try{new URL(s);return s.slice(0,1000)}catch{return null}};

export function normalizeScholarTitle(title){
 if(typeof title!=="string")return "";
 return title.normalize("NFKC").toLowerCase()
  .replace(/[أإآٱ]/g,"ا").replace(/[ى]/g,"ي").replace(/ة/g,"ه")
  .replace(/[\u064b-\u065f\u0670]/g,"")
  .replace(/\b(?:al|el)-/g,"")
  .replace(/[^\p{L}\p{N}]+/gu," ")
  .trim();
}

export function decodeAbstractInvertedIndex(inv,maxTokens=1200){
 if(!inv||typeof inv!=="object"||Array.isArray(inv))return null;
 const pairs=[];
 for(const [word,positions] of Object.entries(inv)){
  if(typeof word!=="string"||!Array.isArray(positions))continue;
  for(const pos of positions){
   if(Number.isInteger(pos)&&pos>=0&&pos<maxTokens)pairs.push([pos,word]);
  }
 }
 if(!pairs.length)return null;
 pairs.sort((a,b)=>a[0]-b[0]);
 return pairs.map(x=>x[1]).join(" ").slice(0,4000);
}

function checkSearchGate(query,contract,rows,maxRows=50){
 if(!allowPublicOperation(contract,"search_public"))return {status:"BLOCKED",reason:"Network not approved"};
 if(typeof query!=="string"||query.trim().length<3||query.length>300||contract.approved_public_search_query!==query||contract.query_contains_private_data!==false)
  return {status:"BLOCKED",reason:"Explicit exact public query and privacy confirmation required"};
 if(!Number.isInteger(rows)||rows<1||rows>maxRows)throw Error("rows must be 1–"+maxRows);
 return null;
}

export async function discoverLiterature(query,contract,{fetcher=fetch,rows=10}={}){
 const gate=checkSearchGate(query,contract,rows,50);
 if(gate)return gate;
 const url=new URL("https://api.crossref.org/works");
 url.searchParams.set("query.bibliographic",query);url.searchParams.set("rows",String(rows));
 const ledger={provider:"Crossref",query_sha256:createHash("sha256").update(query).digest("hex"),requested_rows:rows,checked_at:new Date().toISOString(),coverage:"bounded metadata search, not systematic review"};
 try{
  const response=await fetcher(url.toString(),{headers:{Accept:"application/json"},redirect:"error",signal:AbortSignal.timeout(15000)});
  if(!response.ok)return {status:"UNVERIFIED",http_status:response.status,ledger,records:[]};
  const raw=await response.json();if(!Array.isArray(raw?.message?.items)||raw.message.items.length>rows)throw Error("Invalid result set");
  const seen=new Set(),records=[];
  for(const item of raw.message.items){const doi=normalizeDoi(item?.DOI),title=clean(item?.title?.[0]);if(!doi||!title||seen.has(doi))continue;seen.add(doi);
   const year=item.published?.["date-parts"]?.[0]?.[0]??item.issued?.["date-parts"]?.[0]?.[0];
   const hasRetraction=reportsCrossrefRetraction(crossrefPublicationUpdates(item));
   const authors = Array.isArray(item.author) ? item.author.slice(0,50) : [];
   const relation = item["update-to"]?.length ? "NOTICE_UPDATES_OTHER_WORK"
     : item["updated-by"]?.length ? "WORK_HAS_UPDATE_NOTICE" : null;
   records.push({doi,title,year:Number.isInteger(year)?year:null,authors:authors.map(a=>[clean(a?.given,100),clean(a?.family,100)].filter(Boolean).join(" ")).filter(Boolean),author_families:authors.map(a=>clean(a?.family,100)).filter(Boolean),type:clean(item.type,100),journal:clean(item["container-title"]?.[0]),source_url:"https://doi.org/"+encodeURI(doi),access_level:"METADATA_ONLY",claim_support:"UNVERIFIED",peer_review:"UNVERIFIED",publication_status:hasRetraction?"RETRACTED_NOTICE":relation?"UPDATE_RELATION_REVIEW_REQUIRED":"UNVERIFIED",publication_relation:relation,screening_decision:"PENDING"});
  }
  return {status:"METADATA_CANDIDATES",ledger,records,discarded:raw.message.items.length-records.length,full_text_review:"NOT_RUN",completeness:"NOT_ESTABLISHED"};
 }catch{return {status:"UNVERIFIED",reason:"Network, timeout or malformed provider response",ledger,records:[]}}
}

export async function discoverOpenAlex(query,contract,{fetcher=fetch,rows=10}={}){
 const gate=checkSearchGate(query,contract,rows,50);
 if(gate)return gate;
 const url=new URL("https://api.openalex.org/works");
 url.searchParams.set("search",query);
 url.searchParams.set("per-page",String(rows));
 url.searchParams.set("select","id,doi,title,publication_year,type,authorships,primary_location,open_access,cited_by_count,abstract_inverted_index,is_retracted");
 const ledger={provider:"OpenAlex",query_sha256:createHash("sha256").update(query).digest("hex"),requested_rows:rows,checked_at:new Date().toISOString(),coverage:"bounded open scholarly index search, not exhaustive systematic review"};
 try{
  const response=await fetcher(url.toString(),{headers:{Accept:"application/json"},redirect:"error",signal:AbortSignal.timeout(15000)});
  if(!response.ok)return {status:"UNVERIFIED",http_status:response.status,ledger,records:[]};
  const raw=await response.json();
  if(!Array.isArray(raw?.results)||raw.results.length>rows)throw Error("Invalid OpenAlex result set");
  const seen=new Set(),records=[];
  for(const item of raw.results){
   const title=clean(item?.title);
   const doi=normalizeDoi(item?.doi);
   const oid=clean(item?.id,200);
   const key=doi??oid??normalizeScholarTitle(title??"");
   if(!title||!key||seen.has(key))continue;
   seen.add(key);
   const abstract=decodeAbstractInvertedIndex(item?.abstract_inverted_index);
   const oaUrl=safeUrl(item?.open_access?.oa_url);
   const year=Number.isInteger(item?.publication_year)?item.publication_year:null;
   records.push({
    doi,
    openalex_id:oid,
    title,
    year,
    authors:Array.isArray(item?.authorships)?item.authorships.slice(0,50).map(a=>clean(a?.author?.display_name,150)).filter(Boolean):[],
    type:clean(item?.type,100),
    journal:clean(item?.primary_location?.source?.display_name,250),
    source_url:doi?"https://doi.org/"+encodeURI(doi):safeUrl(oid),
    oa_url:oaUrl,
    is_oa:item?.open_access?.is_oa===true,
    cited_by_count:Number.isInteger(item?.cited_by_count)?item.cited_by_count:null,
    abstract,
    access_level:abstract?"ABSTRACT_AVAILABLE":"METADATA_ONLY",
    claim_support:"UNVERIFIED",
    peer_review:"UNVERIFIED",
    publication_status:item?.is_retracted===true?"RETRACTED_NOTICE":"UNVERIFIED",
    screening_decision:"PENDING"
   });
  }
  return {status:"METADATA_CANDIDATES",ledger,records,discarded:raw.results.length-records.length,reported_total:Number.isInteger(raw?.meta?.count)?raw.meta.count:null,full_text_review:"NOT_RUN",completeness:"NOT_ESTABLISHED"};
 }catch{return {status:"UNVERIFIED",reason:"Network, timeout or malformed OpenAlex response",ledger,records:[]}}
}

export async function discoverDoaj(query,contract,{fetcher=fetch,rows=10}={}){
 const gate=checkSearchGate(query,contract,rows,50);
 if(gate)return gate;
 const url=new URL("https://doaj.org/api/search/articles/"+encodeURIComponent(query));
 url.searchParams.set("pageSize",String(rows));
 const ledger={provider:"DOAJ",query_sha256:createHash("sha256").update(query).digest("hex"),requested_rows:rows,checked_at:new Date().toISOString(),coverage:"open-access journal index capped at 1000 results per query"};
 try{
  const response=await fetcher(url.toString(),{headers:{Accept:"application/json"},redirect:"error",signal:AbortSignal.timeout(15000)});
  if(!response.ok)return {status:"UNVERIFIED",http_status:response.status,ledger,records:[]};
  const raw=await response.json();
  if(!Array.isArray(raw?.results)||raw.results.length>rows)throw Error("Invalid DOAJ result set");
  const seen=new Set(),records=[];
  for(const item of raw.results){
   const b=item?.bibjson;
   const title=clean(b?.title);
   if(!title)continue;
   const doiRaw=Array.isArray(b?.identifier)?b.identifier.find(x=>x?.type==="doi")?.id:null;
   const doi=normalizeDoi(doiRaw);
   const yearNum=Number.parseInt(String(b?.year??""),10);
   const year=Number.isInteger(yearNum)&&yearNum>=1800&&yearNum<=2100?yearNum:null;
   const key=doi??(normalizeScholarTitle(title)+"|"+(year??""));
   if(seen.has(key))continue;
   seen.add(key);
   const fullLink=Array.isArray(b?.link)?b.link.find(x=>x?.type==="fulltext")?.url:null;
   const abstract=clean(b?.abstract,4000);
   records.push({
    doi,
    doaj_id:clean(item?.id,120),
    title,
    year,
    authors:Array.isArray(b?.author)?b.author.slice(0,50).map(a=>clean(a?.name,150)).filter(Boolean):[],
    type:"journal-article",
    journal:clean(b?.journal?.title,250),
    license:Array.isArray(b?.journal?.license)?clean(b.journal.license[0]?.type,100):null,
    source_url:doi?"https://doi.org/"+encodeURI(doi):safeUrl(fullLink),
    oa_url:safeUrl(fullLink),
    is_oa:true,
    abstract,
    access_level:abstract?"ABSTRACT_AVAILABLE":"METADATA_ONLY",
    claim_support:"UNVERIFIED",
    peer_review:"UNVERIFIED",
    publication_status:"UNVERIFIED",
    screening_decision:"PENDING"
   });
  }
  return {status:"METADATA_CANDIDATES",ledger,records,discarded:raw.results.length-records.length,reported_total:Number.isInteger(raw?.total)?raw.total:null,full_text_review:"NOT_RUN",completeness:"NOT_ESTABLISHED"};
 }catch{return {status:"UNVERIFIED",reason:"Network, timeout or malformed DOAJ response",ledger,records:[]}}
}

export async function discoverLiteratureMulti(query,contract,{providers=["crossref","openalex","doaj"],rows=10,fetcher=fetch}={}){
 const allowed=new Set(["crossref","openalex","doaj"]);
 if(!Array.isArray(providers)||!providers.length||providers.some(p=>!allowed.has(p))||new Set(providers).size!==providers.length)
  throw Error("Unique valid providers (crossref, openalex, doaj) required");
 const gate=checkSearchGate(query,contract,rows,50);
 if(gate)return gate;
 const runners={crossref:discoverLiterature,openalex:discoverOpenAlex,doaj:discoverDoaj};
 const providerResults=[];
 const merged=new Map();
 const identities=new Map();
 let totalRaw=0;
 for(const p of Object.keys(runners).filter(name=>providers.includes(name))){
  const res=await runners[p](query,contract,{fetcher,rows});
  providerResults.push({provider:p,status:res.status,http_status:res.http_status??null,returned:res.records?.length??0,reported_total:res.reported_total??null,reason:res.reason??null,ledger:res.ledger??null});
  for(const rec of res.records??[]){
   totalRaw++;
   const title=normalizeScholarTitle(rec.title);
   const workKey=title&&rec.year?JSON.stringify([title,rec.year]):null;
   const key=rec.doi?"doi:"+rec.doi:JSON.stringify([p,rec.openalex_id??rec.doaj_id??totalRaw]);
   if(workKey){
    if(!identities.has(workKey))identities.set(workKey,new Set());
    identities.get(workKey).add(key);
   }
   const signals=rec.publication_status==="UNVERIFIED"?[]:[{provider:p,status:rec.publication_status,source_url:rec.source_url,checked_at:res.ledger?.checked_at??null}];
   if(!merged.has(key)){
    merged.set(key,{...rec,providers:[p],publication_signals:signals});
   }else{
    const ex=merged.get(key);
    if(!ex.providers.includes(p))ex.providers.push(p);
    if(!ex.abstract&&rec.abstract){ex.abstract=rec.abstract;ex.access_level="ABSTRACT_AVAILABLE";}
    if(!ex.oa_url&&rec.oa_url)ex.oa_url=rec.oa_url;
    if(rec.is_oa===true)ex.is_oa=true;
    if(!ex.license&&rec.license)ex.license=rec.license;
    if(ex.cited_by_count==null&&rec.cited_by_count!=null)ex.cited_by_count=rec.cited_by_count;
    ex.publication_signals.push(...signals);
   }
  }
 }
 for(const rec of merged.values()){
  rec.publication_status=["RETRACTED_NOTICE","UPDATE_RELATION_REVIEW_REQUIRED"].find(status=>rec.publication_signals.some(signal=>signal.status===status))??"UNVERIFIED";
 }
 const possibleDuplicates=[...identities.values()]
  .filter(keys=>keys.size>1)
  .map(keys=>[...keys].map(key=>merged.get(key)))
  .filter(records=>records.some(record=>!record.doi))
  .map(records=>({status:"REVIEW_REQUIRED",candidates:records.map(({doi,title,year,authors,source_url,providers})=>({doi,title,year,authors,source_url,providers}))}));
 const anyOk=providerResults.some(x=>x.status==="METADATA_CANDIDATES");
 return {
  status:anyOk?"METADATA_CANDIDATES":"UNVERIFIED",
  approved_public_query:query,
  query_sha256:createHash("sha256").update(query).digest("hex"),
  checked_at:new Date().toISOString(),
  providers:providerResults,
  coverage_status:providerResults.every(x=>x.status==="METADATA_CANDIDATES")?"ALL_REQUESTED_PROVIDERS_RESPONDED":anyOk?"PARTIAL":"UNAVAILABLE",
  possible_duplicates:possibleDuplicates,
  total_raw_candidates:totalRaw,
  deduplicated_count:merged.size,
  records:[...merged.values()],
  full_text_review:"NOT_RUN",
  completeness:"NOT_ESTABLISHED",
  limitations:"Multi-provider open metadata synthesis only; failed providers do not establish absence; abstracts do not prove full-text claim support."
 };
}
