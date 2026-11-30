import {normalizeDoi,verifyReference} from "./research.mjs";
import {allowAction} from "./core.mjs";
export async function fetchCrossref(expected,contract,{fetcher=fetch}={}){
 if(!allowAction(contract,"network"))return {status:"BLOCKED",reason:"Network not authorized"};
 const doi=normalizeDoi(expected?.doi);if(!doi)return {status:"UNVERIFIED",reason:"Invalid DOI syntax"};
 const url="https://api.crossref.org/works/"+encodeURIComponent(doi);
 try {
  const response=await fetcher(url,{headers:{Accept:"application/json"},redirect:"error",signal:AbortSignal.timeout(15000)});
  if(!response.ok)return {status:"UNVERIFIED",http_status:response.status,reason:"Crossref lookup failed; not proof of nonexistent DOI"};
  const raw=await response.json();
  return {...verifyReference(expected,raw.message),source_url:url,checked_at:new Date().toISOString()};
 }catch{return {status:"UNVERIFIED",reason:"Network, timeout or invalid response"}}
}
