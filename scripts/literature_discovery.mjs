import {allowAction} from "./core.mjs";
import {normalizeDoi} from "./research.mjs";
import {createHash} from "node:crypto";
const clean=(v,n=500)=>typeof v==="string"?v.trim().slice(0,n):null;
export async function discoverLiterature(query,contract,{fetcher=fetch,rows=10}={}){
 if(!allowAction(contract,"network"))return {status:"BLOCKED",reason:"Network not approved"};
 if(typeof query!=="string"||query.trim().length<3||query.length>300||contract.approved_public_search_query!==query||contract.query_contains_private_data!==false)return {status:"BLOCKED",reason:"Explicit exact public query and privacy confirmation required"};
 if(!Number.isInteger(rows)||rows<1||rows>50)throw Error("rows must be 1–50");
 const url=new URL("https://api.crossref.org/works");
 url.searchParams.set("query.bibliographic",query);url.searchParams.set("rows",String(rows));
 url.searchParams.set("select","DOI,title,author,published,issued,type,container-title,update-to,updated-by");
 const ledger={provider:"Crossref",query_sha256:createHash("sha256").update(query).digest("hex"),requested_rows:rows,checked_at:new Date().toISOString(),coverage:"bounded metadata search, not systematic review"};
 try{
  const response=await fetcher(url.toString(),{headers:{Accept:"application/json"},redirect:"error",signal:AbortSignal.timeout(15000)});
  if(!response.ok)return {status:"UNVERIFIED",http_status:response.status,ledger,records:[]};
  const raw=await response.json();if(!Array.isArray(raw?.message?.items)||raw.message.items.length>rows)throw Error("Invalid result set");
  const seen=new Set(),records=[];
  for(const item of raw.message.items){const doi=normalizeDoi(item?.DOI),title=clean(item?.title?.[0]);if(!doi||!title||seen.has(doi))continue;seen.add(doi);
   const year=item.published?.["date-parts"]?.[0]?.[0]??item.issued?.["date-parts"]?.[0]?.[0];
   records.push({doi,title,year:Number.isInteger(year)?year:null,authors:Array.isArray(item.author)?item.author.slice(0,50).map(a=>[clean(a?.given,100),clean(a?.family,100)].filter(Boolean).join(" ")).filter(Boolean):[],type:clean(item.type,100),journal:clean(item["container-title"]?.[0]),source_url:"https://doi.org/"+encodeURI(doi),access_level:"METADATA_ONLY",claim_support:"UNVERIFIED",peer_review:"UNVERIFIED",publication_status:item["update-to"]?.length||item["updated-by"]?.length?"UPDATE_RELATION_REVIEW_REQUIRED":"UNVERIFIED",screening_decision:"PENDING"});
  }
  return {status:"METADATA_CANDIDATES",ledger,records,discarded:raw.message.items.length-records.length,full_text_review:"NOT_RUN",completeness:"NOT_ESTABLISHED"};
 }catch{return {status:"UNVERIFIED",reason:"Network, timeout or malformed provider response",ledger,records:[]}}
}
