import {normalizeDoi} from "./research.mjs";
const nonempty=x=>typeof x==="string"&&x.trim().length>0&&x.length<=200000;
const documentTypes=new Set(["research-paper","thesis","scientific-report","research-proposal","standalone-chapter","book","book-chapter","literature-review"]);
const expositionTypes=new Set(["book","book-chapter","literature-review"]);
const locationsExist=(ids,sections)=>Array.isArray(ids)&&ids.length>0&&ids.every(id=>sections.has(id));
function indexed(rows,label){if(!Array.isArray(rows)||rows.length>10000)throw Error("Explicit bounded "+label+" required");const m=new Map();for(const row of rows){if(!row||!nonempty(row.id)||m.has(row.id))throw Error("Unique "+label+" IDs required");m.set(row.id,row)}return m}
export function academicEvidenceAudit(spec){
 if(!spec||!documentTypes.has(spec.document_type))throw Error("Explicit document type required");
 const outline=indexed(spec.outline,"outline"),sections=indexed(spec.sections,"section"),sources=indexed(spec.sources,"source"),claims=indexed(spec.claims,"claim"),objectives=indexed(spec.objectives,"objective");
 if(!outline.size||!sections.size)throw Error("Approved outline and actual section inventory required");
 const issues=[];const add=(code,id,detail)=>issues.push({code,id,detail,severity:"BLOCKING_REVIEW"});
 const order=[...sections.keys()];if(JSON.stringify(order)!==JSON.stringify([...outline.keys()].filter(x=>sections.has(x))))add("OUTLINE_ORDER","document","Section order differs from approved outline");
 const cited=new Set(),linkedClaims=new Set(),linkedObjectives=new Set(),coverage=[];
 for(const [id,s] of sources){
  const localIdentity=typeof s.local_source_id==="string"&&/^local:[a-f0-9]{64}$/u.test(s.local_source_id);
  if(!nonempty(s.title)||!nonempty(s.creator)||!nonempty(s.publisher)||!nonempty(s.year)||(!nonempty(s.url)&&!normalizeDoi(s.doi)&&!localIdentity))add("SOURCE_METADATA",id,"Missing citation identity");
  if(s.doi&&!normalizeDoi(s.doi))add("INVALID_DOI",id,"Invalid DOI syntax");
  if(s.metadata_verified!==true||!["CURRENT_NO_KNOWN_NOTICE","NOT_APPLICABLE_REVIEWED"].includes(s.publication_status))add("SOURCE_STATUS",id,"Metadata or publication/update status not reviewed");
  if(s.type==="dataset"&&(!nonempty(s.version)||!nonempty(s.provenance_id)))add("DATASET_PROVENANCE",id,"Dataset version and provenance ID required");
 }
 for(const [id,e] of outline){if(!nonempty(e.title)||!Number.isInteger(e.level)||e.level<1||e.level>9)throw Error("Invalid approved heading");const s=sections.get(id);let before=issues.length;if(!s){add("MISSING_SECTION",id,"No content inventory");coverage.push({id,status:"MISSING"});continue}
 if(s.title!==e.title||s.level!==e.level)add("HEADING_MISMATCH",id,"Title/level differs");
 if(!Array.isArray(s.paragraphs)||!s.paragraphs.length||s.paragraphs.some(p=>!nonempty(p.text)||!nonempty(p.id)))add("EMPTY_OR_INVALID_SECTION",id,"Actual paragraphs required");
 if(s.content_reviewed!==true)add("CONTENT_NOT_REVIEWED",id,"Section content review missing");
 const paras=new Map();for(const p of s.paragraphs??[]){if(paras.has(p.id))throw Error("Duplicate paragraph ID");paras.set(p.id,p);if(!Array.isArray(p.claim_ids)||!Array.isArray(p.citation_ids)||p.claim_inventory_reviewed!==true){add("CLAIM_INVENTORY",id,"Paragraph claim/citation inventory missing");continue}for(const cid of p.citation_ids){cited.add(cid);if(!sources.has(cid))add("MISSING_REFERENCE",cid,"Citation has no bibliography record")}for(const k of p.claim_ids){linkedClaims.add(k);const cl=claims.get(k);if(!cl||cl.section_id!==id||cl.paragraph_id!==p.id||!nonempty(cl.text)||!p.text.includes(cl.text)){add("CLAIM_LOCATOR",k,"Claim missing or not present verbatim at declared paragraph");continue}
 if(!["external-fact","method","dataset","own-result","interpretation","research-question","proposal","transition"].includes(cl.kind)){add("CLAIM_TYPE",k,"Unknown claim kind");continue}
 if(cl.kind==="own-result"){if(spec.document_type==="research-proposal")add("PROPOSAL_RESULT",k,"Proposal must not present unperformed results");if(!nonempty(cl.run_id)||!nonempty(cl.result_locator)||cl.result_verified!==true)add("RESULT_EVIDENCE",k,"Actual validated research run and result locator required")}
 if(["external-fact","method","dataset","interpretation"].includes(cl.kind)){if(!Array.isArray(cl.evidence)||!cl.evidence.length){add("UNSUPPORTED_CLAIM",k,"No claim-specific support");continue}for(const v of cl.evidence){const source=sources.get(v.source_id);if(!source||!p.citation_ids.includes(v.source_id)||!nonempty(v.locator)||!nonempty(v.support_summary)||v.reviewed!==true||v.support!=="SUPPORTS"||!["FULL_TEXT","USER_PROVIDED","OFFICIAL_DATA_DOCUMENTATION"].includes(v.access))add("CLAIM_EVIDENCE",k,"Citation, locator, access and support review required");else if(cl.kind==="dataset"&&source.type!=="dataset")add("DATA_CITATION",k,"Dataset claim requires actual dataset source record")}}
 }}
 if(!Array.isArray(s.objective_ids))add("OBJECTIVE_LINKS",id,"Explicit objective IDs required");else for(const oid of s.objective_ids){linkedObjectives.add(oid);if(!objectives.has(oid))add("UNKNOWN_OBJECTIVE",oid,"Unknown objective")}
 coverage.push({id,status:issues.length===before?"DECLARED_EVIDENCE_COMPLETE":"PARTIAL"});}
 for(const id of sections.keys())if(!outline.has(id))add("UNAPPROVED_SECTION",id,"Not in approved outline");
 for(const id of claims.keys())if(!linkedClaims.has(id))add("ORPHAN_CLAIM",id,"Not linked to actual paragraph");
 for(const id of sources.keys())if(!cited.has(id))add("UNUSED_REFERENCE",id,"Not cited in paragraph inventory");
 for(const [id,o] of objectives){
  const exposition=expositionTypes.has(spec.document_type);
  const methodRequired=!exposition||spec.document_type==="literature-review";
  const outcomeRequired=spec.document_type!=="research-proposal";
  const outcomeIds=exposition?o.synthesis_section_ids??o.result_section_ids:o.result_section_ids;
  if(!nonempty(o.text)||!linkedObjectives.has(id)||
    ((methodRequired||o.method_section_ids!==undefined)&&!locationsExist(o.method_section_ids,sections))||
    (outcomeRequired&&!locationsExist(outcomeIds,sections)))add("OBJECTIVE_CHAIN",id,"Objective-to-method and result or synthesis chain incomplete");
 }
 return {status:issues.length?"BLOCKED_REVIEW":"DECLARATIONS_CONSISTENT",coverage,issues,scientific_acceptance:"NOT_RUN",publication_allowed:false,limitations:"Audits structured author/reviewer declarations and exact claim locators; cannot discover every uncatalogued claim or independently verify source content, actual scientific truth or publication readiness. Review full prose and source originals."};
}
