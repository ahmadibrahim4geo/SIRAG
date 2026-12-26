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

export async function discoverOpenAlex(query,contract,{fetcher=fetch,rows=10,workType}={}){
 const gate=checkSearchGate(query,contract,rows,50);
 if(gate)return gate;
 const url=new URL("https://api.openalex.org/works");
 url.searchParams.set("search",query);
 url.searchParams.set("per-page",String(rows));
 const projection = "id,doi,title,publication_year,type,authorships,primary_location,open_access,cited_by_count,abstract_inverted_index,is_retracted";
 if (workType !== undefined && workType !== "dissertation") throw Error("Unsupported OpenAlex work type filter");
 if (workType === "dissertation") url.searchParams.set("filter", "type:dissertation");
 url.searchParams.set("select", workType ? projection + ",locations,language" : projection);
 const ledger={provider:"OpenAlex",query_sha256:createHash("sha256").update(query).digest("hex"),requested_rows:rows,checked_at:new Date().toISOString(),coverage:"bounded open scholarly index search, not exhaustive systematic review"};
 try{
  const response=await fetcher(url.toString(),{headers:{Accept:"application/json"},redirect:"error",signal:AbortSignal.timeout(15000)});
  if(!response.ok)return {status:"UNVERIFIED",http_status:response.status,ledger,records:[]};
  const raw=await response.json();
  if(!Array.isArray(raw?.results)||raw.results.length>rows)throw Error("Invalid OpenAlex result set");
  const seen=new Set(),records=[];
  for(const item of raw.results){
   if (workType && item?.type !== workType) continue;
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
    ...(workType ? {metadata_language:clean(item?.language,25), degree:null,
      institutional_version_verification:"NOT_RUN",
      repository_candidates:(Array.isArray(item?.locations)?item.locations:[])
        .filter(location=>location?.source?.type==="repository" && safeUrl(location.landing_page_url))
        .slice(0,25).map(location=>({name:clean(location.source.display_name,250),
          url:safeUrl(location.landing_page_url), reported_license:clean(location.license,100),
          reported_version:clean(location.version,100), access_status:"LINK_ONLY"}))} : {}),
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

export const MOS_DISCOVERY_PROVIDERS=Object.freeze(["crossref","openalex","doaj","arxiv","hal","zenodo","datacite","openaire","eric","europe_pmc"]);
export const DISSERTATION_CAPABLE_PROVIDERS=new Set(["openalex","hal","eric"]);

function parseAtomFeedRecords(xml,rows){
 if(typeof xml!=="string"||xml.length>2_000_000||/<!DOCTYPE|<!ENTITY/iu.test(xml)||!/<feed\b[^>]*xmlns=["']http:\/\/www\.w3\.org\/2005\/Atom["']/iu.test(xml)){
  throw Error("Invalid Atom feed");
 }
 const decodeXml=s=>String(s??"").replace(/&(amp|lt|gt|quot|apos);/gu,(_,e)=>({amp:"&",lt:"<",gt:">",quot:'"',apos:"'"}[e])).replace(/\s+/gu," ").trim();
 const tag=(block,name)=>{const m=block.match(new RegExp(`<${name}\\b[^>]*>([\\s\\S]*?)</${name}>`,"u"));return m?decodeXml(m[1]):null};
 const records=[],seen=new Set();
 for(const [,entry] of xml.matchAll(/<entry\b[^>]*>([\s\S]*?)<\/entry>/gu)){
  const rawId=tag(entry,"id"),title=clean(tag(entry,"title"));
  if(!rawId||!title||!/^https?:\/\/arxiv\.org\/abs\//iu.test(rawId))continue;
  const arxivId=rawId.replace(/^https?:\/\/arxiv\.org\/abs\//iu,"");
  if(seen.has(arxivId))continue;seen.add(arxivId);
  const authors=[...entry.matchAll(/<author\b[^>]*>[\s\S]*?<name>([^<]+)<\/name>[\s\S]*?<\/author>/gu)].slice(0,50).map(m=>clean(decodeXml(m[1]),150)).filter(Boolean);
  const pub=tag(entry,"published");const year=pub&&/^\d{4}/.test(pub)?Number(pub.slice(0,4)):null;
  const abs=clean(tag(entry,"summary"),4000);
  records.push({doi:null,arxiv_id:arxivId,title,year,authors,type:"preprint",journal:"arXiv",source_url:safeUrl(rawId),oa_url:safeUrl(rawId.replace("/abs/","/pdf/")),is_oa:true,abstract:abs,access_level:abs?"ABSTRACT_AVAILABLE":"METADATA_ONLY",claim_support:"UNVERIFIED",peer_review:"PREPRINT_NOT_PEER_REVIEWED",publication_status:"UNVERIFIED",screening_decision:"PENDING"});
  if(records.length>=rows)break;
 }
 return records;
}

export async function discoverProtocolProvider(provider,query,contract,{fetcher=fetch,rows=10,workType}={}){
 const gate=checkSearchGate(query,contract,rows,50);
 if(gate)return gate;
 const ledger={provider,query_sha256:createHash("sha256").update(query).digest("hex"),requested_rows:rows,checked_at:new Date().toISOString(),coverage:"bounded multilingual MOS metadata search"};
 const specs={
  arxiv:()=>{const u=new URL("https://export.arxiv.org/api/query");u.search=new URLSearchParams({search_query:`all:${query}`,start:"0",max_results:String(rows)});return {url:u,accept:"application/atom+xml",format:"atom"};},
  hal:()=>{const u=new URL("https://api.archives-ouvertes.fr/search/");u.search=new URLSearchParams({q:query,rows:String(rows),wt:"json",fl:"halId_s,doiId_s,title_s,authFullName_s,producedDateY_i,docType_s,language_s,uri_s,licence_s,abstract_s"});if(workType==="dissertation")u.searchParams.set("fq","docType_s:THESE");return {url:u,accept:"application/json",format:"json"};},
  zenodo:()=>{const u=new URL("https://zenodo.org/api/records");u.search=new URLSearchParams({q:query,size:String(rows)});return {url:u,accept:"application/json",format:"json"};},
  datacite:()=>{const u=new URL("https://api.datacite.org/dois");u.search=new URLSearchParams({query,"page[size]":String(rows)});return {url:u,accept:"application/vnd.api+json, application/json",format:"json"};},
  openaire:()=>{const u=new URL("https://api.openaire.eu/graph/v4/research-products");u.search=new URLSearchParams({search:query,pageSize:String(rows)});return {url:u,accept:"application/json",format:"json"};},
  eric:()=>{const u=new URL("https://api.ies.ed.gov/eric/");u.search=new URLSearchParams({search:workType==="dissertation"?`(${query}) AND publicationtype:"Dissertations/Theses"`:query,rows:String(rows),format:"json"});return {url:u,accept:"application/json",format:"json"};},
  europe_pmc:()=>{const u=new URL("https://www.ebi.ac.uk/europepmc/webservices/rest/search");u.search=new URLSearchParams({query,format:"json",pageSize:String(rows),resultType:"lite"});return {url:u,accept:"application/json",format:"json"};}
 };
 if(!Object.hasOwn(specs,provider))throw Error("Unsupported protocol provider: "+provider);
 const {url,accept,format}=specs[provider]();
 try{
  const response=await fetcher(url.toString(),{headers:{Accept:accept},redirect:"error",signal:AbortSignal.timeout(15000)});
  if(!response.ok)return {status:"UNVERIFIED",http_status:response.status,ledger,records:[]};
  if(format==="atom"){
   const records=parseAtomFeedRecords(await response.text(),rows);
   return {status:"METADATA_CANDIDATES",ledger,records,discarded:0,reported_total:null,full_text_review:"NOT_RUN",completeness:"NOT_ESTABLISHED"};
  }
  const raw=await response.json();
  const records=[];let reported=null;
  if(provider==="hal"){
   const docs=raw?.response?.docs;if(!Array.isArray(docs))throw Error("Invalid HAL payload");
   reported=Number.isInteger(raw?.response?.numFound)?raw.response.numFound:null;
   for(const d of docs.slice(0,rows)){
    const title=clean(Array.isArray(d?.title_s)?d.title_s[0]:d?.title_s);if(!title)continue;
    const doi=normalizeDoi(d?.doiId_s),abs=clean(Array.isArray(d?.abstract_s)?d.abstract_s[0]:d?.abstract_s,4000);
    records.push({doi,hal_id:clean(d?.halId_s,80),title,year:Number.isInteger(d?.producedDateY_i)?d.producedDateY_i:null,authors:Array.isArray(d?.authFullName_s)?d.authFullName_s.slice(0,50).map(a=>clean(a,150)).filter(Boolean):[],type:d?.docType_s==="THESE"?"dissertation":clean(d?.docType_s,60),journal:clean(d?.docType_s==="THESE"?"HAL / TEL Theses":"HAL Open Archive"),metadata_language:Array.isArray(d?.language_s)?clean(d.language_s[0],25):clean(d?.language_s,25),license:Array.isArray(d?.licence_s)?clean(d.licence_s[0],120):clean(d?.licence_s,120),source_url:safeUrl(d?.uri_s)??(doi?"https://doi.org/"+encodeURI(doi):null),oa_url:safeUrl(d?.uri_s),is_oa:true,abstract:abs,access_level:abs?"ABSTRACT_AVAILABLE":"METADATA_ONLY",claim_support:"UNVERIFIED",peer_review:"UNVERIFIED",publication_status:"UNVERIFIED",screening_decision:"PENDING"});
   }
  }else if(provider==="zenodo"){
   const hits=raw?.hits?.hits;if(!Array.isArray(hits))throw Error("Invalid Zenodo payload");
   reported=Number.isInteger(raw?.hits?.total)?raw.hits.total:null;
   for(const h of hits.slice(0,rows)){
    const m=h?.metadata??{};const title=clean(h?.title??m?.title);if(!title)continue;
    const doi=normalizeDoi(h?.doi??m?.doi);const yStr=String(m?.publication_date??"").slice(0,4);const year=/^\d{4}$/.test(yStr)?Number(yStr):null;
    const abs=clean(m?.description,4000);const lic=clean(typeof m?.license==="object"?m.license?.id:m?.license,100);
    records.push({doi,zenodo_id:clean(String(h?.id??""),60),title,year,authors:Array.isArray(m?.creators)?m.creators.slice(0,50).map(c=>clean(c?.name,150)).filter(Boolean):[],type:clean(m?.resource_type?.type??"record",80),journal:"Zenodo",license:lic,source_url:safeUrl(h?.links?.self_html)??(doi?"https://doi.org/"+encodeURI(doi):null),oa_url:safeUrl(h?.links?.self_html),is_oa:m?.access_right==="open",abstract:abs,access_level:abs?"ABSTRACT_AVAILABLE":"METADATA_ONLY",claim_support:"UNVERIFIED",peer_review:"UNVERIFIED",publication_status:"UNVERIFIED",screening_decision:"PENDING"});
   }
  }else if(provider==="datacite"){
   const items=raw?.data;if(!Array.isArray(items))throw Error("Invalid DataCite payload");
   reported=Number.isInteger(raw?.meta?.total)?raw.meta.total:null;
   for(const item of items.slice(0,rows)){
    const a=item?.attributes??{};const title=clean(a?.titles?.[0]?.title);if(!title)continue;
    const doi=normalizeDoi(a?.doi);const abs=clean(a?.descriptions?.[0]?.description,4000);
    records.push({doi,title,year:Number.isInteger(a?.publicationYear)?a.publicationYear:null,authors:Array.isArray(a?.creators)?a.creators.slice(0,50).map(c=>clean(c?.name,150)).filter(Boolean):[],type:clean(a?.types?.resourceTypeGeneral,80),journal:clean(a?.publisher,200),metadata_language:clean(a?.language,25),license:clean(a?.rightsList?.[0]?.rightsUri??a?.rightsList?.[0]?.rights,150),source_url:doi?"https://doi.org/"+encodeURI(doi):safeUrl(a?.url),oa_url:null,is_oa:false,abstract:abs,access_level:abs?"ABSTRACT_AVAILABLE":"METADATA_ONLY",claim_support:"UNVERIFIED",peer_review:"UNVERIFIED",publication_status:"UNVERIFIED",screening_decision:"PENDING"});
   }
  }else if(provider==="openaire"){
   const items=raw?.results;if(!Array.isArray(items))throw Error("Invalid OpenAIRE payload");
   reported=Number.isInteger(raw?.header?.numFound)?raw.header.numFound:null;
   for(const item of items.slice(0,rows)){
    const title=clean(item?.mainTitle??item?.title);if(!title)continue;
    const doi=normalizeDoi((item?.pids??[]).find(p=>String(p?.scheme).toLowerCase()==="doi")?.value);
    const urls=(item?.instances??[]).flatMap(i=>i?.urls??[]).map(safeUrl).filter(Boolean);
    const yStr=String(item?.publicationDate??"").slice(0,4);
    records.push({doi,openaire_id:clean(item?.id,120),title,year:/^\d{4}$/.test(yStr)?Number(yStr):null,authors:Array.isArray(item?.authors)?item.authors.slice(0,50).map(a=>clean(a?.fullName??a?.name,150)).filter(Boolean):[],type:clean(item?.type,80),journal:"OpenAIRE Graph",metadata_language:clean(item?.language?.code,25),source_url:doi?"https://doi.org/"+encodeURI(doi):(urls[0]??null),oa_url:urls[0]??null,is_oa:Boolean(urls.length),abstract:clean(Array.isArray(item?.descriptions)?item.descriptions[0]:null,4000),access_level:"METADATA_ONLY",claim_support:"UNVERIFIED",peer_review:"UNVERIFIED",publication_status:"UNVERIFIED",screening_decision:"PENDING"});
   }
  }else if(provider==="eric"){
   const docs=raw?.response?.docs;if(!Array.isArray(docs))throw Error("Invalid ERIC payload");
   reported=Number.isInteger(raw?.response?.numFound)?raw.response.numFound:null;
   for(const d of docs.slice(0,rows)){
    const title=clean(d?.title);if(!title)continue;
    const eid=clean(d?.id,40),abs=clean(d?.description,4000);
    records.push({doi:null,eric_id:eid,title,year:Number.isInteger(d?.publicationdateyear)?d.publicationdateyear:null,authors:Array.isArray(d?.author)?d.author.slice(0,50).map(a=>clean(a,150)).filter(Boolean):[],type:workType==="dissertation"?"dissertation":"eric-record",journal:clean(d?.source??"ERIC"),source_url:safeUrl(d?.url)??(eid?`https://eric.ed.gov/?id=${encodeURIComponent(eid)}`:null),oa_url:safeUrl(d?.url),is_oa:Boolean(d?.url),abstract:abs,access_level:abs?"ABSTRACT_AVAILABLE":"METADATA_ONLY",claim_support:"UNVERIFIED",peer_review:"UNVERIFIED",publication_status:"UNVERIFIED",screening_decision:"PENDING"});
   }
  }else if(provider==="europe_pmc"){
   const docs=raw?.resultList?.result;if(!Array.isArray(docs))throw Error("Invalid Europe PMC payload");
   reported=Number.isInteger(raw?.hitCount)?raw.hitCount:null;
   for(const r of docs.slice(0,rows)){
    const title=clean(r?.title);if(!title)continue;
    const doi=normalizeDoi(r?.doi),pmcid=clean(r?.pmcid,40);
    const oaUrl=pmcid&&/^PMC\d+$/u.test(pmcid)?`https://europepmc.org/articles/${pmcid}`:null;
    const y=Number.parseInt(String(r?.pubYear??""),10);
    records.push({doi,pmcid,title,year:Number.isInteger(y)?y:null,authors:typeof r?.authorString==="string"?r.authorString.split(", ").slice(0,50).filter(Boolean):[],type:clean(r?.pubType??"journal-article",80),journal:clean(r?.journalTitle,200),source_url:doi?"https://doi.org/"+encodeURI(doi):oaUrl,oa_url:oaUrl,is_oa:r?.isOpenAccess==="Y",abstract:null,access_level:"METADATA_ONLY",claim_support:"UNVERIFIED",peer_review:"UNVERIFIED",publication_status:"UNVERIFIED",screening_decision:"PENDING"});
   }
  }
  return {status:"METADATA_CANDIDATES",ledger,records,discarded:0,reported_total:reported,full_text_review:"NOT_RUN",completeness:"NOT_ESTABLISHED"};
 }catch{return {status:"UNVERIFIED",reason:`Network, timeout or malformed ${provider} response`,ledger,records:[]}}
}

export async function discoverLiteratureMulti(query,contract,{providers,rows=10,fetcher=fetch,workType}={}){
 providers ??= workType === "dissertation" ? ["openalex"] : ["crossref", "openalex", "doaj"];
 const allowed=new Set(MOS_DISCOVERY_PROVIDERS);
 if(!Array.isArray(providers)||!providers.length||providers.some(p=>!allowed.has(p))||new Set(providers).size!==providers.length)
  throw Error(`Unique valid providers (${MOS_DISCOVERY_PROVIDERS.join(", ")}) required`);
 if (workType !== undefined && (workType !== "dissertation" || providers.some(p=>!DISSERTATION_CAPABLE_PROVIDERS.has(p))))
  throw Error("Dissertation filtering currently supports openalex, hal, or eric");
 const gate=checkSearchGate(query,contract,rows,50);
 if(gate)return gate;
 const runners={
  crossref:discoverLiterature,
  openalex:discoverOpenAlex,
  doaj:discoverDoaj,
  arxiv:(q,c,o)=>discoverProtocolProvider("arxiv",q,c,o),
  hal:(q,c,o)=>discoverProtocolProvider("hal",q,c,o),
  zenodo:(q,c,o)=>discoverProtocolProvider("zenodo",q,c,o),
  datacite:(q,c,o)=>discoverProtocolProvider("datacite",q,c,o),
  openaire:(q,c,o)=>discoverProtocolProvider("openaire",q,c,o),
  eric:(q,c,o)=>discoverProtocolProvider("eric",q,c,o),
  europe_pmc:(q,c,o)=>discoverProtocolProvider("europe_pmc",q,c,o),
 };
 const providerResults=[];
 const merged=new Map();
 const identities=new Map();
 let totalRaw=0;
 for(const p of Object.keys(runners).filter(name=>providers.includes(name))){
  const res=await runners[p](query,contract,{fetcher,rows,workType});
  providerResults.push({provider:p,status:res.status,http_status:res.http_status??null,returned:res.records?.length??0,reported_total:res.reported_total??null,reason:res.reason??null,ledger:res.ledger??null});
  for(const rec of res.records??[]){
   totalRaw++;
   const title=normalizeScholarTitle(rec.title);
   const workKey=title&&rec.year?JSON.stringify([title,rec.year]):null;
   const key=rec.doi?"doi:"+rec.doi:JSON.stringify([p,rec.openalex_id??rec.doaj_id??rec.arxiv_id??rec.hal_id??rec.zenodo_id??rec.openaire_id??rec.eric_id??rec.pmcid??totalRaw]);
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

const DEEP_SEARCH_MODES=new Set(["quick_brief","three_way_scan","socratic","full_synthesis"]);
const ALLOWED_SCAN_ACCESS=new Set(["FULL_TEXT","ABSTRACT_ONLY","ABSTRACT_AVAILABLE","METADATA_ONLY","UNAVAILABLE"]);

const INVARIANT_TECHNICAL_TERMS=new Set([
 "ERA5","ERA5-LAND","NDVI","NDWI","NDMI","NDBI","NBR","EVI","DNBR",
 "LANDSAT","SENTINEL-2","SENTINEL-1","MODIS","CAMS","CDS","ADS","DEM",
 "SRTM","ALOS","GIS","GEOAI","PRISMA","STAC","SAR","IPCC","WMO","ECMWF",
 "CARRA","CERRA","IFS","AIFS","SYNOP","METAR","DOI","ORCID","EPSG","WGS84",
 "UTM","GPKG","GEOTIFF","NETCDF","GRIB","GRIB2","ZARR","SWMM","PHREEQC","MODFLOW"
]);

const BILINGUAL_GEO_RESEARCH_GLOSSARY=[
 ["urban heat island","الجزر الحرارية الحضرية"],
 ["urban heat","الحرارة الحضرية"],
 ["heat island","الجزيرة الحرارية"],
 ["nile delta","دلتا النيل"],
 ["cairo","القاهرة"],
 ["egypt","مصر"],
 ["alexandria","الإسكندرية"],
 ["red sea","البحر الأحمر"],
 ["sinai","سيناء"],
 ["air temperature","حرارة الهواء"],
 ["surface temperature","حرارة السطح"],
 ["land surface temperature","درجة حرارة سطح الأرض"],
 ["vegetation greenness","اخضرار الغطاء النباتي"],
 ["vegetation cover","الغطاء النباتي"],
 ["vegetation","الغطاء النباتي"],
 ["land cover","الغطاء الأرضي"],
 ["land use","استخدامات الأراضي"],
 ["climate change","التغير المناخي"],
 ["climate","المناخ"],
 ["precipitation","الهطول المطري"],
 ["rainfall","الأمطار"],
 ["drought","الجفاف"],
 ["flood","الفيضانات"],
 ["groundwater","المياه الجوفية"],
 ["water resources","الموارد المائية"],
 ["hydrology","الهيدرولوجيا"],
 ["soil erosion","تعرية التربة"],
 ["soil","التربة"],
 ["remote sensing","الاستشعار عن بعد"],
 ["object detection","كشف الأجسام"],
 ["tree crown","تيجان الأشجار"],
 ["urban growth","النمو العمراني"],
 ["accessibility","إمكانية الوصول"],
 ["spatial analysis","التحليل المكاني"],
 ["systematic review","المراجعة المنهجية"],
 ["air quality","جودة الهواء"],
 ["coastal erosion","تآكل السواحل"],
 ["sea level rise","ارتفاع مستوى سطح البحر"],
];

function hasArabicScript(s){return /[\u0600-\u06FF]/.test(String(s??""));}
function hasLatinScript(s){return /[A-Za-z]/.test(String(s??""));}
function isInvariantToken(term){
 const up=String(term??"").trim().toUpperCase();
 return INVARIANT_TECHNICAL_TERMS.has(up) || /^[A-Z]{2,}[0-9-]*$/.test(String(term??"").trim()) || /^\d{4}(?:[-–]\d{4})?$/.test(String(term??"").trim());
}

function canonicalizeForHash(value){
 if(Array.isArray(value))return value.map(canonicalizeForHash);
 if(value&&typeof value==="object"){
  return Object.fromEntries(Object.keys(value).sort().map(k=>[k,canonicalizeForHash(value[k])]));
 }
 return value;
}

function localizeTermForLanguage(term,targetLang){
 const trimmed=String(term??"").trim();
 if(!trimmed)return {term:null,status:"EMPTY"};
 if(isInvariantToken(trimmed))return {term:trimmed,status:"INVARIANT"};
 const lower=trimmed.toLowerCase();
 if(targetLang==="ar"){
  if(hasArabicScript(trimmed))return {term:trimmed,status:"NATIVE"};
  for(const [en,ar] of BILINGUAL_GEO_RESEARCH_GLOSSARY){
   if(lower===en)return {term:ar,status:"GLOSSARY_MAPPED"};
  }
  let replaced=trimmed, matched=false;
  for(const [en,ar] of BILINGUAL_GEO_RESEARCH_GLOSSARY){
   const re=new RegExp(`\\b${en.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")}\\b`,"ig");
   if(re.test(replaced)){replaced=replaced.replace(re,ar);matched=true;}
  }
  if(matched&&hasArabicScript(replaced)&&!/[A-Za-z]{4,}/.test(replaced.replace(/\b(?:ERA5|NDVI|NDWI|Landsat|Sentinel-2|MODIS|CAMS|GIS|GeoAI|DEM|SAR|STAC|PRISMA)\b/gi,""))){
   return {term:replaced.trim(),status:"GLOSSARY_MAPPED"};
  }
  return {term:null,status:"DEFERRED_TRANSLATION_REQUIRED"};
 }
 if(targetLang==="en"){
  if(hasLatinScript(trimmed)&&!hasArabicScript(trimmed))return {term:trimmed,status:"NATIVE"};
  const normAr=normalizeScholarTitle(trimmed);
  for(const [en,ar] of BILINGUAL_GEO_RESEARCH_GLOSSARY){
   if(normAr===normalizeScholarTitle(ar))return {term:en,status:"GLOSSARY_MAPPED"};
  }
  return {term:null,status:"DEFERRED_TRANSLATION_REQUIRED"};
 }
 return {term:null,status:"DEFERRED_TRANSLATION_REQUIRED"};
}

function adaptProviderQuery(provider,terms){
 const cleanTerms=terms.filter(Boolean);
 const joined=cleanTerms.join(" AND ");
 if(provider==="openalex")return cleanTerms.map(t=>/\s/.test(t)?`"${t}"`:t).join(" ");
 if(provider==="crossref")return cleanTerms.join(" ");
 if(provider==="doaj")return joined;
 if(provider==="hal"||provider==="openaire")return cleanTerms.map(t=>/\s/.test(t)?`"${t}"`:t).join(" AND ");
 return joined;
}

function fingerprintLocalCorpus(corpusList){
 return corpusList.map((entry,idx)=>{
  if(typeof entry==="string"){
   return {index:idx,ref:entry,sha256:createHash("sha256").update(`path:${entry}`).digest("hex")};
  }
  if(entry&&typeof entry==="object"){
   const ref=clean(entry.id??entry.path??entry.title??`item_${idx}`,300);
   const sha=typeof entry.sha256==="string"&&/^[a-f0-9]{16,64}$/i.test(entry.sha256.trim())
    ? entry.sha256.trim().toLowerCase()
    : createHash("sha256").update(JSON.stringify(canonicalizeForHash({
       ref,
       content:entry.content??null,
       version:entry.version??null,
       size:entry.size??null,
      }))).digest("hex");
   return {index:idx,ref,sha256:sha};
  }
  return {index:idx,ref:`item_${idx}`,sha256:createHash("sha256").update(String(entry)).digest("hex")};
 });
}

function buildFinerAssessment(finer,subQuestions){
 const keys=["feasible","interesting","novel","ethical","relevant"];
 const subList=(Array.isArray(subQuestions)?subQuestions:[]).map((sq,i)=>
  typeof sq==="string"
   ? {id:`SQ-${i+1}`,question:clean(sq,400),data_need:null,method:null,boundary:null}
   : {
      id:clean(sq?.id,40)||`SQ-${i+1}`,
      question:clean(sq?.question,400),
      data_need:clean(sq?.data_need,300),
      method:clean(sq?.method,300),
      boundary:clean(sq?.boundary,300),
     }
 ).filter(x=>x.question);
 if(!finer||typeof finer!=="object"){
  return {
   status:"UNSCORED_TEMPLATE",
   criteria:Object.fromEntries(keys.map(k=>[k,{score:null,rationale:null,status:"PENDING_RESEARCHER_REVIEW"}])),
   sub_questions:subList,
  };
 }
 const criteria={};
 for(const k of keys){
  const v=finer[k];
  if(v&&typeof v==="object"){
   criteria[k]={score:typeof v.score==="number"?v.score:null,rationale:clean(v.rationale,400),status:v.status??"EVALUATED"};
  }else if(typeof v==="string"){
   criteria[k]={score:null,rationale:clean(v,400),status:"EVALUATED"};
  }else if(typeof v==="number"){
   criteria[k]={score:v,rationale:null,status:"EVALUATED"};
  }else{
   criteria[k]={score:null,rationale:null,status:"PENDING_RESEARCHER_REVIEW"};
  }
 }
 const allScored=keys.every(k=>criteria[k].status==="EVALUATED");
 return {status:allScored?"EVALUATED":"PARTIAL",criteria,sub_questions:subList};
}

/**
 * Deep Research — Plan a corpus-first, bilingual (Arabic/English + spatial/method) search strategy
 * strictly within SIRAG's authorized geographic/academic scope.
 */
export function planDeepSearchStrategy({
 topic,
 aoi=null,
 period=null,
 deep_search_mode="three_way_scan",
 local_corpus=[],
 languages=["ar","en"],
 response_language=null,
 language_term_groups=null,
 method_terms=[],
 criteria_version=null,
 measurement_method=null,
 finer=null,
 sub_questions=[],
 network_approved=false,
 execution_mode=null,
 providers=null,
}={}){
 if(typeof topic!=="string"||topic.trim().length<3)throw Error("Explicit topic (>= 3 chars) required for deep search strategy");
 if(!DEEP_SEARCH_MODES.has(deep_search_mode))throw Error(`Unsupported deep_search_mode: ${deep_search_mode}`);
 const cleanTopic=topic.trim();
 const cleanAoi=clean(aoi,200);
 const cleanPeriod=clean(period,80);
 const cleanCriteriaVersion=clean(criteria_version,80);
 const cleanMeasurement=clean(measurement_method,200);
 const langs=[...new Set((Array.isArray(languages)&&languages.length?languages:["ar","en"]).map(l=>String(l).toLowerCase().split("-")[0]))];
 const respLang=clean(response_language,20)?.toLowerCase().split("-")[0]??(hasArabicScript(cleanTopic)?"ar":"en");
 const selectedProviders=Array.isArray(providers)&&providers.length
  ? providers.filter(p=>MOS_DISCOVERY_PROVIDERS.includes(p))
  : ["openalex","crossref","doaj","hal","openaire"];
 const corpusList=Array.isArray(local_corpus)?local_corpus.filter(Boolean):[];
 const corpusFingerprints=fingerprintLocalCorpus(corpusList);
 const mTerms=(Array.isArray(method_terms)?method_terms:[]).map(t=>clean(t,80)).filter(Boolean);
 const explicitGroups=language_term_groups&&typeof language_term_groups==="object"&&!Array.isArray(language_term_groups)
  ? language_term_groups : {};
 const localOnly=execution_mode==="LOCAL_ONLY"||network_approved!==true;

 const rawFacets=[cleanTopic,...(cleanAoi?[cleanAoi]:[]),...(cleanPeriod?[cleanPeriod]:[]),...mTerms];
 const deferredLanguageCoverage=[];
 const plannedQueries=langs.map(lang=>{
  const customTerms=Array.isArray(explicitGroups[lang])
   ? explicitGroups[lang].map(t=>clean(t,120)).filter(Boolean)
   : null;
  let terms=[], unresolved=[], origin="AUTO_LOCALIZED";
  if(customTerms&&customTerms.length){
   origin="USER_SUPPLIED_TERM_GROUP";
   const invariantTerms=mTerms.filter(isInvariantToken);
   terms=[...new Set([...customTerms,...(cleanPeriod?[cleanPeriod]:[]),...invariantTerms])];
  }else{
   for(const facet of rawFacets){
    const loc=localizeTermForLanguage(facet,lang);
    if(loc.term)terms.push(loc.term);
    else unresolved.push(facet);
   }
  }
  const hasLocalizedCore=terms.some(t=>!isInvariantToken(t));
  const queryStatus=(unresolved.length>0&&!hasLocalizedCore)||terms.length===0
   ? "DEFERRED_TRANSLATION_REQUIRED"
   : unresolved.length>0 ? "PARTIAL_LOCALIZATION" : "PLANNED_READY";
  if(queryStatus!=="PLANNED_READY"){
   deferredLanguageCoverage.push({language:lang,status:queryStatus,unresolved_facets:unresolved});
  }
  const providerQueries=queryStatus==="DEFERRED_TRANSLATION_REQUIRED"
   ? {}
   : Object.fromEntries(selectedProviders.map(p=>[p,adaptProviderQuery(p,terms)]));
  return {
   language:lang,
   query_status:queryStatus,
   term_origin:origin,
   terms,
   unresolved_facets:unresolved,
   query_template:queryStatus==="DEFERRED_TRANSLATION_REQUIRED"?null:terms.join(" AND "),
   provider_queries:providerQueries,
   executed:false,
   scope_notes:lang==="ar"
    ? "Include Arabic institutional theses/repositories and non-DOI regional records alongside international indexes."
    : "Query open metadata indexes; treat abstracts as ABSTRACT_ONLY and check retraction notices.",
  };
 });

 // Preserve legacy strategy_id for strict backward compatibility with existing callers
 const strategyCore={
  topic:cleanTopic,
  aoi:cleanAoi,
  period:cleanPeriod,
  deep_search_mode,
  languages:langs,
  providers:selectedProviders,
  local_corpus_count:corpusList.length,
 };
 const strategyId="DS-"+createHash("sha256").update(JSON.stringify(strategyCore)).digest("hex").slice(0,12);

 // Full deterministic request fingerprint (S1): changes on any term, language, provider, criteria, or corpus-content change
 const fullPlanCore=canonicalizeForHash({
  topic:cleanTopic,
  aoi:cleanAoi,
  period:cleanPeriod,
  measurement_method:cleanMeasurement,
  deep_search_mode,
  response_language:respLang,
  languages:langs,
  providers:selectedProviders,
  method_terms:mTerms,
  criteria_version:cleanCriteriaVersion,
  local_corpus_fingerprints:corpusFingerprints.map(x=>x.sha256),
  planned_queries:plannedQueries.map(q=>({
   language:q.language,
   query_status:q.query_status,
   terms:q.terms,
   provider_queries:q.provider_queries,
  })),
  finer:finer??null,
  sub_questions:sub_questions??[],
 });
 const queryPlanSha256=createHash("sha256").update(JSON.stringify(fullPlanCore)).digest("hex");
 const finerAssessment=buildFinerAssessment(finer,sub_questions);

 const queryExecutionLedger={
  execution_mode:localOnly?"LOCAL_ONLY":"AUTHORIZED_NETWORK_READY",
  network_steps_disabled:localOnly,
  planned:plannedQueries.filter(q=>q.query_status!=="DEFERRED_TRANSLATION_REQUIRED").map(q=>({
   language:q.language,
   query_template:q.query_template,
   providers:selectedProviders,
   status:localOnly?"PLANNED_NETWORK_DISABLED":"PLANNED_AWAITING_EXECUTION",
  })),
  executed:[],
  failed:[],
  deferred:deferredLanguageCoverage,
 };

 return {
  schema_version:"1.1",
  strategy_id:strategyId,
  query_plan_sha256:queryPlanSha256,
  deep_search_mode,
  response_language:respLang,
  search_languages:langs,
  criteria_version:cleanCriteriaVersion,
  measurement_method:cleanMeasurement,
  corpus_first_enforced:true,
  local_corpus_count:corpusList.length,
  local_corpus_fingerprints:corpusFingerprints,
  phase_order:[
   "1_inventory_authorized_local_corpus",
   "2_execute_authorized_multilingual_queries",
   "3_verify_identity_and_retraction_notices",
   deep_search_mode==="quick_brief"?"4_compile_bounded_quick_brief_500_1500_words"
    :deep_search_mode==="three_way_scan"?"4_build_why_how_what_three_way_scan"
    :deep_search_mode==="socratic"?"4_socratic_question_refinement_and_insights"
    :"4_comparative_synthesis_and_corpus_handoff",
  ],
  network_expansion_status:localOnly?"BLOCKED_REQUIRES_EXPLICIT_APPROVAL":"AUTHORIZED_READY",
  providers:selectedProviders,
  planned_queries:plannedQueries,
  deferred_language_coverage:deferredLanguageCoverage,
  query_execution_ledger:queryExecutionLedger,
  finer_assessment:finerAssessment,
  ...(deep_search_mode==="quick_brief"?{brief_word_budget:{min:500,max:1500,strict_evidence_disclosure:true}}:{}),
  limitations:"Strategy plan only; network searches never run without explicit per-query authorization, planned queries are not executed coverage, and absence of hits never proves global novelty.",
 };
}

/**
 * Deep Research — Comparative Three-Way Literature Scan (WHY / HOW / WHAT) tailored to SIRAG's
 * geographic, spatial, and academic research workflows, paired with cross-paper synthesis and coverage-qualified gaps.
 */
export function buildThreeWayLiteratureScan(papers=[],{
 topic=null,
 search_coverage=null,
 locale="ar",
 counter_evidence_checked=null,
 contradiction_pairs=null,
}={}){
 if(!Array.isArray(papers)||papers.length===0)throw Error("Non-empty reviewed papers array required for three-way scan");
 const seen=new Set();
 const accessBreakdown={};
 const retractedIds=[];
 const rows=[];
 const methodsSet=new Set();
 const regionsSet=new Set();
 const scalesSet=new Set();
 const gaps=[];

 for(const p of papers){
  const id=clean(p?.id||p?.work_id||p?.doi,160);
  const title=clean(p?.title,400);
  if(!id||!title||seen.has(id))throw Error("Each paper in three-way scan requires unique id and title");
  seen.add(id);
  const access=ALLOWED_SCAN_ACCESS.has(p?.access_level)?p.access_level:"METADATA_ONLY";
  accessBreakdown[access]=(accessBreakdown[access]||0)+1;
  const retracted=p?.publication_status==="RETRACTED"||p?.publication_status==="RETRACTED_NOTICE"||p?.is_retracted===true;
  if(retracted)retractedIds.push(id);

  const method=clean(p?.how?.method||p?.method,200);
  const aoi=clean(p?.how?.aoi||p?.aoi,160);
  const scale=clean(p?.how?.scale||p?.scale,120);
  const crs=clean(p?.how?.crs||p?.crs,80);
  const period=clean(p?.how?.period||p?.period,80);
  const dataSource=clean(p?.how?.data_source||p?.data_source,200);
  if(method)methodsSet.add(method);
  if(aoi)regionsSet.add(aoi);
  if(scale)scalesSet.add(scale);

  const paperGaps=Array.isArray(p?.unresolved_gaps)?p.unresolved_gaps.map(g=>clean(g,300)).filter(Boolean):[];
  for(const g of paperGaps)gaps.push({source_id:id,gap:g});

  rows.push({
   id,
   title,
   year:Number.isInteger(p?.year)?p.year:null,
   language:clean(p?.language,20)||"unknown",
   access_level:access,
   retracted_excluded_from_strongest:retracted,
   why:{
    problem_or_motivation:clean(p?.why?.problem||p?.why||p?.problem,500)||"NOT_EXTRACTED",
   },
   how:{
    method:method||"NOT_INSPECTED",
    data_source:dataSource||"NOT_INSPECTED",
    aoi:aoi||"UNSPECIFIED",
    period:period||"UNSPECIFIED",
    scale:scale||"UNSPECIFIED",
    crs:crs||"UNKNOWN",
   },
   what:{
    scoped_finding:clean(p?.what?.finding||p?.what||p?.finding,600)||"NOT_EXTRACTED",
    limitations:Array.isArray(p?.what?.limitations)?p.what.limitations:(Array.isArray(p?.limitations)?p.limitations:[]),
    locator:clean(p?.locator,200)||null,
   },
  });
 }

 const strongestCandidates=rows.filter(r=>!r.retracted_excluded_from_strongest&&r.access_level==="FULL_TEXT"&&r.what.scoped_finding!=="NOT_EXTRACTED");
 const clusterKeys=new Set(papers.map(p=>clean(p?.independence_cluster_id||p?.derived_from_study_id||p?.shared_dataset_id||p?.id||p?.work_id||p?.doi,160)).filter(Boolean));
 const coverageNote=clean(search_coverage,400)||"UNSPECIFIED_COVERAGE_NO_GLOBAL_NOVELTY_CLAIM";
 const isAr=String(locale||"ar").toLowerCase().startsWith("ar");

 return {
  schema_version:"1.0",
  scan_type:"THREE_WAY_WHY_HOW_WHAT",
  topic:clean(topic,300),
  total_papers:rows.length,
  independent_cluster_count:clusterKeys.size,
  access_breakdown:accessBreakdown,
  retracted_flagged_ids:retractedIds,
  papers:rows,
  cross_paper_synthesis:{
   common_why_count:rows.filter(r=>r.why.problem_or_motivation!=="NOT_EXTRACTED").length,
   distinct_methods:[...methodsSet],
   distinct_regions:[...regionsSet],
   distinct_scales:[...scalesSet],
   independent_cluster_count:clusterKeys.size,
   counter_evidence_checked:counter_evidence_checked===true,
   contradiction_pairs:Array.isArray(contradiction_pairs)?contradiction_pairs:[],
   strongest_full_text_findings:strongestCandidates.map(r=>({id:r.id,title:r.title,finding:r.what.scoped_finding,locator:r.what.locator})),
   unresolved_gaps:gaps,
   search_coverage_qualifier:coverageNote,
   novelty_claim_allowed:false,
   summary_note:isAr
    ? "مقارنة منظمة وفق WHY/HOW/WHAT مع ربط كل فجوة بحدود تغطية البحث ومستوى الوصول الفعلي للنص وتجميع استقلالية المصادر."
    : "Structured WHY/HOW/WHAT comparison binding every gap strictly to actual search coverage, text access level, and source independence.",
  },
 };
}

/**
 * Deep Research — Build a SHA-256-bound Corpus Handoff package to feed directly into `Plan` & `Research`
 * without losing source provenance, access tier, or retraction exclusions.
 */
export function buildCorpusHandoff({
 strategy_id,
 criteria_version="1.0",
 local_corpus=[],
 verified_records=[],
 excluded_records=[],
}={}){
 if(typeof strategy_id!=="string"||!strategy_id.trim())throw Error("strategy_id required for corpus handoff");
 const included=[];
 const retractedBlocked=[];
 for(const rec of [...(Array.isArray(local_corpus)?local_corpus:[]),...(Array.isArray(verified_records)?verified_records:[])]){
  if(!rec||typeof rec.id!=="string"||!rec.id.trim())continue;
  if(rec.publication_status==="RETRACTED"||rec.publication_status==="RETRACTED_NOTICE"||rec.is_retracted===true){
   retractedBlocked.push(rec.id);
   continue;
  }
  included.push({
   id:rec.id.trim(),
   title:clean(rec.title,400),
   origin:rec.origin||"local_or_verified",
   access_level:ALLOWED_SCAN_ACCESS.has(rec.access_level)?rec.access_level:"METADATA_ONLY",
   locator:clean(rec.locator||rec.source_url,300),
   sha256:typeof rec.sha256==="string"?rec.sha256:null,
  });
 }
 const payload={strategy_id:strategy_id.trim(),criteria_version,included,excluded_count:Array.isArray(excluded_records)?excluded_records.length:0,retracted_blocked:retractedBlocked};
 const corpusSha=createHash("sha256").update(JSON.stringify(payload)).digest("hex");
 return {
  schema_version:"1.0",
  corpus_sha256:corpusSha,
  ...payload,
  included_count:included.length,
  ready_for_plan_and_research:included.length>0,
  limitations:"Only records with FULL_TEXT or USER_PROVIDED access may support empirical claims during drafting; retracted items are excluded from synthesis.",
 };
}
