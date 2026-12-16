import {normalizeDoi,verifyReference} from "./research.mjs";
import {allowPublicOperation} from "./core.mjs";

export function crossrefPublicationUpdates(record) {
 return ["updated-by","update-to"].flatMap(relation=>{
  const entries=record?.[relation];
  return Array.isArray(entries)?entries.slice(0,100).map(item=>({
   relation,
   doi:normalizeDoi(item?.DOI),
   type:typeof item?.type==="string"?item.type.trim().toLowerCase().slice(0,100):null
  })):[];
 });
}

export function reportsCrossrefRetraction(updates) {
 return updates.some(update=>update.relation==="updated-by"&&update.type==="retraction");
}

function publicationStatus(updates, fallback) {
 const types = new Set(updates.filter(update => update.relation === "updated-by")
  .map(update => update.type?.replace(/[ _]+/g, "-")));
 if (types.has("reinstatement")) return "UPDATE_RELATION_REVIEW_REQUIRED";
 if (reportsCrossrefRetraction(updates)) return "RETRACTED_NOTICE";
 if (types.has("withdrawal")) return "WITHDRAWN";
 if (types.has("expression-of-concern")) return "EXPRESSION_OF_CONCERN";
 return fallback;
}

export async function fetchCrossref(expected,contract,{fetcher=fetch}={}){
 if(!allowPublicOperation(contract,"read_public"))return {status:"BLOCKED",reason:"Network not authorized"};
 const doi=normalizeDoi(expected?.doi);if(!doi)return {status:"UNVERIFIED",reason:"Invalid DOI syntax"};
 const url="https://api.crossref.org/works/"+encodeURIComponent(doi);
 try {
  const response=await fetcher(url,{headers:{Accept:"application/json"},redirect:"error",signal:AbortSignal.timeout(15000)});
  if(!response.ok)return {status:"UNVERIFIED",http_status:response.status,reason:"Crossref lookup failed; not proof of nonexistent DOI"};
  const raw=await response.json();
  const verified=verifyReference(expected,raw.message);
  const authorFamilies=Array.isArray(raw.message?.author)
   ?raw.message.author.slice(0,100).flatMap(author=>typeof author?.family==="string"?[author.family]:[]):[];
  const updates=crossrefPublicationUpdates(raw.message);
  return {...verified,publication_status:publicationStatus(updates,verified.publication_status),
   publication_updates:updates,author_families:authorFamilies,source_url:url,checked_at:new Date().toISOString()};
 }catch{return {status:"UNVERIFIED",reason:"Network, timeout or invalid response"}}
}
