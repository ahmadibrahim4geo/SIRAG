/* V5/AWIB structural policy; explicit declared spans and evidence, not linguistic adjudication. */
import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
const cardSchema=JSON.parse(readFileSync(new URL("./awib-card.schema.json",import.meta.url),"utf8"));
const nonblank=x=>typeof x==="string"&&x.trim().length>0;
const sha=/^[a-f0-9]{64}$/;
export function assessLanguageSource(source,use){
 const e=source?.language_evidence_v5;
 if(!e||!nonblank(source.source_id)||!nonblank(e.version)||!nonblank(e.locator)||e.actually_read!==true||!["FULL_TEXT","USER_PROVIDED"].includes(source.access_level))return {status:"UNVERIFIED",reason:"NO_ACTUAL_PASSAGE"};
 if(!["CLEARED","REFERENCE_ONLY"].includes(e.rights_status))return {status:"BLOCKED",reason:"RIGHTS_UNVERIFIED"};
 if(use==="redistribute"&&e.rights_status!=="CLEARED")return {status:"BLOCKED",reason:"NO_DISTRIBUTION_RIGHT"};
 if(use==="modern_academic_style"&&(e.register!=="MODERN_ACADEMIC"||e.source_kind!=="ACADEMIC_STYLE"))return {status:"BLOCKED",reason:"REGISTER_MISMATCH"};
 if(use==="scientific_claim")return {status:"UNVERIFIED",reason:"LANGUAGE_EVIDENCE_NOT_CLAIM_SUPPORT"};
 if(!["redistribute","modern_academic_style","linguistic_witness","language_rule"].includes(use))return {status:"BLOCKED",reason:"UNKNOWN_USE"};
 if(use==="language_rule"&&e.source_kind!=="LANGUAGE_RULE")return {status:"BLOCKED",reason:"RULE_SOURCE_MISMATCH"};
 if(use==="linguistic_witness"&&!["LANGUAGE_RULE","LINGUISTIC_WITNESS"].includes(e.source_kind))return {status:"BLOCKED",reason:"WITNESS_SOURCE_MISMATCH"};
 return {status:"CANDIDATE_REQUIRES_REVIEW",reason:"DECLARED_SOURCE_NOT_INDEPENDENTLY_VERIFIED"};
}
export function verifyProtectedEdits(before,after,spans){
 if(typeof before!=="string"||typeof after!=="string"||!Array.isArray(spans))throw Error("Explicit texts and protected spans required");
 let last=0,afterEnd=0;
 for(const s of spans){
  if(!Number.isInteger(s.start)||!Number.isInteger(s.end)||s.start<last||s.end<=s.start||s.end>before.length||!["SACRED_TEXT","NUMBER","UNIT","EQUATION","CITATION","QUOTE","IDENTIFIER","NEGATION"].includes(s.kind))throw Error("Invalid protected span");
  const exact=before.slice(s.start,s.end);
  const found=after.indexOf(exact,afterEnd);
  // Exact occurrence counts prevent a copied protected value from hiding a deletion.
  const occurrences=(text,value)=>{let count=0,pos=0;while((pos=text.indexOf(value,pos))>=0){count++;pos+=value.length}return count};
  if(found<0||occurrences(before,exact)!==occurrences(after,exact))return {status:"BLOCKED",reason:"PROTECTED_SPAN_CHANGED",kind:s.kind};
  last=s.end;afterEnd=found+exact.length;
 }
 return {status:"PASS_DECLARED_SPANS_ONLY",checked:spans.length,limitation:"Not detection of all protected spans or semantic fidelity"};
}
export function awibHash(card){const {hash,...body}=card;const canonical=v=>Array.isArray(v)?v.map(canonical):v&&typeof v==="object"?Object.fromEntries(Object.keys(v).sort().map(k=>[k,canonical(v[k])])):v;return createHash("sha256").update(JSON.stringify(canonical(body))).digest("hex")}
export function validateAwibCards(cards,sourceIds){
 if(!Array.isArray(cards)||!Array.isArray(sourceIds))throw Error("Card and source inventories required");
 const ids=new Set(),families=new Map(),textKeys=new Set(),known=new Set(sourceIds);
 for(const c of cards){
  if(!c||cardSchema.required.some(k=>!Object.hasOwn(c,k)))throw Error("Missing AWIB field");
  for(const [k,p] of Object.entries(cardSchema.properties)){
   const v=c[k];if(p.const!==undefined&&v!==p.const||p.enum&&!p.enum.includes(v)||p.type==="array"&&!Array.isArray(v)||p.type==="string"&&!nonblank(v)||Array.isArray(p.type)&&v!==null&&typeof v!=="string")throw Error("Invalid AWIB field "+k);
  }
  if(ids.has(c.id)||!sha.test(c.hash)||c.hash!==awibHash(c)||!c.domain_ids.length||!c.domain_ids.every(nonblank)||!c.source_ids.every(x=>known.has(x))||c.source_ids.length!==c.source_locators.length||!c.source_locators.every(nonblank))throw Error("Invalid AWIB identity, hash or source linkage");
  ids.add(c.id);
  const key=c.locale+"\u0000"+c.text_original.normalize("NFC").replace(/\s+/gu," ").trim();if(textKeys.has(key))throw Error("Duplicate normalized card");textKeys.add(key);
  for(const family of ["family:"+c.family_id,...(c.parallel_family_id?["parallel:"+c.parallel_family_id]:[])]){
   if(families.has(family)&&families.get(family)!==c.split)throw Error("Family leakage across splits");families.set(family,c.split);
  }
  if(c.review_status==="APPROVED"&&(c.license_status!=="CLEARED"||!c.source_ids.length||!c.test_ids.length||c.private_content!==false||!nonblank(c.independent_review_id)))throw Error("Approval evidence incomplete");
 }
 const byId=new Map(cards.map(c=>[c.id,c]));
 for(const c of cards){
  const visited=new Set([c.id]);let p=c;
  while(p.parent_id!==null){
   const parent=byId.get(p.parent_id);
   if(!parent||visited.has(parent.id))throw Error("Invalid or cyclic parent reference");
   if(parent.split!==c.split)throw Error("Parent lineage leakage across splits");
   visited.add(parent.id);p=parent;
  }
 }
 return {status:"STRUCTURAL_VALIDATION_ONLY",records:ids.size,approved_claims:cards.filter(c=>c.review_status==="APPROVED").length,verified_approved:null};
}
export function awibUseDecision(card,contract,action,allowAction){
 if(action==="scientific_claim")return "DENY_STYLE_NOT_SCIENTIFIC_EVIDENCE";
 if(action==="search_public"||action==="download"||action==="upload")return allowAction(contract,action)?"AUTHORIZED_OPERATION_NOT_EXECUTED":"DENY_PERMISSION";
 if(action==="apply_style")return card?.review_status==="APPROVED"&&card.license_status==="CLEARED"?"CANDIDATE_REQUIRES_CONTEXT_REVIEW":"DRAFT_OR_UNCLEARED";
 return "DENY_UNKNOWN_OPERATION";
}
