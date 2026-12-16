import {normalizeDoi} from "./research.mjs";
import {gapPreflight} from "../core/scientific-reasoning/advanced-research.mjs";
const nonempty=x=>typeof x==="string"&&x.trim().length>0&&x.length<=200000;
const documentTypes=new Set(["research-paper","thesis","scientific-report","research-proposal","standalone-chapter","book","book-chapter","literature-review"]);
const expositionTypes=new Set(["book","book-chapter","literature-review"]);
const locationsExist=(ids,hasSection)=>Array.isArray(ids)&&ids.length>0&&ids.every(hasSection);
function indexed(rows,label){if(!Array.isArray(rows)||rows.length>10000)throw Error("Explicit bounded "+label+" required");const m=new Map();for(const row of rows){if(!row||!nonempty(row.id)||m.has(row.id))throw Error("Unique "+label+" IDs required");m.set(row.id,row)}return m}

const claimForms = new Set([
 "documented-fact","sample-result","association","possible-explanation","converging-evidence",
 "absence","literature-absence","literature-scarcity","novelty","causal-effect","effect-importance","conditional-prediction","recommendation"
]);
const evidenceStates = new Set(["reviewed","partial","conflicting","unavailable","none"]);
const literatureForms = new Set(["literature-absence","literature-scarcity","novelty"]);

export function auditStudyEvidence(spec) {
  if (!nonempty(spec?.study_id) || !nonempty(spec.work_id) || !nonempty(spec.edition_id) ||
      typeof spec.document_sha256 !== "string" || !/^[a-f0-9]{64}$/.test(spec.document_sha256)) {
    throw Error("Specify the study, work, edition and exact document SHA-256");
  }
  const tools = new Map([
    ["randomized-intervention", "ROB_2"], ["nonrandomized-intervention", "ROBINS_I"],
    ["diagnostic-accuracy", "QUADAS_2"], ["cohort", "NOS"], ["case-control", "NOS"],
  ]);
  const domains = ["selection", "measurement", "analysis", "limitations", "applicability"];
  if (spec.design === "nonrandomized-intervention" || spec.design === "cohort" || spec.design === "case-control") domains.push("confounding");
  if (spec.discipline === "GIS" || spec.discipline === "remote-sensing") domains.push("crs", "spatial_accuracy", "validation_split", "uncertainty");
  if (spec.discipline === "groundwater") domains.push("aquifer", "period", "depth_units", "model_validation");
  if (spec.discipline === "history") domains.push("period", "edition_provenance", "conflicting_sources");
  const observations = indexed(spec.observations ?? [], "study-review observations");
  const review = domains.map(domain => {
    const record = observations.get(domain);
    if (!record || record.document_sha256 !== spec.document_sha256 || !nonempty(record.locator) || !nonempty(record.rationale)) {
      return {domain,status:"NOT_RUN"};
    }
    return {domain,status:"PARTIAL",locator:record.locator,recorded_rationale:record.rationale};
  });
  const publication = spec.publication;
  const revision_bound = publication?.document_sha256 === spec.document_sha256 && nonempty(publication.checked_at) &&
    Array.isArray(publication.sources) && publication.sources.length > 0;
  const status = revision_bound ? publication.status : "NOT_RUN";
  const requires_evidence_rereview = !["CHECKED_NO_NOTICE_FOUND","CORRECTED_VERSION_REVIEWED"].includes(status);
  return {status:"PARTIAL",study_id:spec.study_id,work_id:spec.work_id,edition_id:spec.edition_id,
    design:spec.design ?? null, suggested_appraisal_tool:tools.get(spec.design) ?? null,review,
    publication:{status,revision_bound,coverage_limit:revision_bound ? publication.coverage_limit ?? null : null},
    requires_evidence_rereview, appraisal_decision:"NOT_RUN", claim_support:"NOT_CHECKED"};
}

export function claimStrengthPreflight(spec) {
 if (!nonempty(spec?.claim) || !claimForms.has(spec.form) || !evidenceStates.has(spec.evidence_state)) {
  throw Error("Exact claim, explicit epistemic form and evidence state required");
 }
 const issues = [];
 let searchCoverage = null;
 if (spec.evidence_state !== "reviewed" || !nonempty(spec.evidence_locator)) {
  issues.push("CLAIM_EVIDENCE_REVIEW_REQUIRED");
 }
 if (!nonempty(spec.scope)) issues.push("SCOPE_REQUIRED");
 if (literatureForms.has(spec.form)) {
  searchCoverage = gapPreflight(spec.searches ?? []);
  if (searchCoverage.status === "INSUFFICIENT_SEARCH_COVERAGE" || searchCoverage.failed_or_pending) {
   issues.push("SEARCH_COVERAGE_INCOMPLETE");
  }
  const corpus = spec.screened_corpus;
  if (!Number.isSafeInteger(corpus?.eligible) || !Number.isSafeInteger(corpus?.matching) ||
      corpus.eligible < 1 || corpus.matching < 0 || corpus.matching > corpus.eligible || !nonempty(corpus.locator)) {
   issues.push("SCREENED_CORPUS_REQUIRED");
  }
 }
 if (spec.form === "causal-effect" && (!nonempty(spec.identification?.design) ||
     !nonempty(spec.identification?.locator) || spec.identification.assumptions_reviewed !== true)) {
  issues.push("CAUSAL_IDENTIFICATION_REVIEW_REQUIRED");
 }
 if (spec.form === "effect-importance" && (!Number.isFinite(spec.effect?.estimate) ||
     !nonempty(spec.effect?.unit) || !nonempty(spec.effect?.precision_locator) || !nonempty(spec.effect?.decision_basis))) {
  issues.push("EFFECT_MAGNITUDE_AND_CONTEXT_REQUIRED");
 }
 if (spec.form === "conditional-prediction" && !nonempty(spec.scenario_locator)) {
  issues.push("SCENARIO_CONDITIONS_REQUIRED");
 }
 if (spec.form === "absence" && !nonempty(spec.detection_locator)) {
  issues.push("DETECTION_LIMITS_REQUIRED");
 }
 return {
  status:issues.length?"REVIEW_REQUIRED":"DECLARATIONS_READY_FOR_SEMANTIC_REVIEW",
  form:spec.form, issues, search_coverage:searchCoverage,
  support_established:false, auto_apply:false
 };
}

export function academicEvidenceAudit(spec,approvedProjectOutline=null){
 if(!spec||!documentTypes.has(spec.document_type))throw Error("Explicit document type required");
 const outline=indexed(spec.outline,"outline"),sections=indexed(spec.sections,"section"),sources=indexed(spec.sources,"source"),claims=indexed(spec.claims,"claim"),objectives=indexed(spec.objectives,"objective");
 if(!outline.size||!sections.size)throw Error("Approved outline and actual section inventory required");
 const external=new Set();
 if(approvedProjectOutline!==null){
  const project=indexed(approvedProjectOutline,"project outline");
  for(const [id,heading] of outline){
   if(project.get(id)?.title!==heading.title)throw Error("The scoped heading does not match the approved project outline");
  }
  for(const [id,heading] of project){
   if(!nonempty(heading.title)||!Number.isInteger(heading.level)||heading.level<1||heading.level>9)throw Error("Invalid approved project heading");
   if(!outline.has(id))external.add(id);
  }
 }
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
 const projectLocations=id=>sections.has(id)||external.has(id);
 const objectiveHandoffs=[];
 for(const [id,o] of objectives){
  const exposition=expositionTypes.has(spec.document_type);
  const methodRequired=!exposition||spec.document_type==="literature-review";
  const outcomeRequired=spec.document_type!=="research-proposal";
  const outcomeIds=exposition?o.synthesis_section_ids??o.result_section_ids:o.result_section_ids;
  if(!nonempty(o.text)||!linkedObjectives.has(id)||
    ((methodRequired||o.method_section_ids!==undefined)&&!locationsExist(o.method_section_ids,projectLocations))||
    (outcomeRequired&&!locationsExist(outcomeIds,projectLocations))){
   add("OBJECTIVE_CHAIN",id,"Objective-to-method and result or synthesis chain incomplete");
   continue;
  }
  const methods=(o.method_section_ids??[]).filter(sectionId=>external.has(sectionId));
  const outcomes=outcomeRequired?outcomeIds.filter(sectionId=>external.has(sectionId)):[];
  if(methods.length||outcomes.length)objectiveHandoffs.push({objective_id:id,method_section_ids:methods,outcome_section_ids:outcomes,status:"OUTSIDE_DELIVERY_SCOPE"});
 }
 return {status:issues.length?"BLOCKED_REVIEW":"DECLARATIONS_CONSISTENT",coverage,issues,
  ...(objectiveHandoffs.length?{external_objective_links:objectiveHandoffs}:{}),scientific_acceptance:"NOT_RUN",publication_allowed:false,limitations:"Audits structured author/reviewer declarations and exact claim locators; cannot discover every uncatalogued claim or independently verify source content, actual scientific truth or publication readiness. Approved project links outside this delivery are outline references only. Review full prose and source originals."};
}
