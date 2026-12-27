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
 if(s.role==="bibliography"){
  if(s.content_reviewed!==true||!Array.isArray(s.paragraphs)||s.paragraphs.length||
     !locationsExist(s.reference_ids,key=>sources.has(key))||new Set(s.reference_ids).size!==s.reference_ids.length){
   add("BIBLIOGRAPHY_REVIEW",id,"Review the actual bibliography entries and identify their sources");
  }
  coverage.push({id,status:issues.length===before?"DECLARED_EVIDENCE_COMPLETE":"PARTIAL"});
  continue;
 }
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
 const projectLocations=id=>(sections.has(id)&&sections.get(id).role!=="bibliography")||external.has(id);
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

const EPISTEMIC_TAGS = new Set(["observation", "estimate", "hypothesis", "causal_inference"]);
const IMPACT_LEVELS = new Set(["HIGH", "STANDARD"]);
const ACCESS_LEVELS = new Set(["FULL_TEXT", "ABSTRACT_ONLY", "METADATA_ONLY", "UNAVAILABLE", "USER_PROVIDED", "LOCAL_RUN"]);
const SUPPORT_JUDGMENTS = new Set(["SUPPORTED", "PARTIALLY_SUPPORTED", "CONTRADICTED", "UNSUPPORTED", "NOT_CHECKED"]);

/**
 * ح05: Register material claims during drafting with separated reference-presence, access,
 * locator, support-judgment, contradiction, and version-freshness states.
 */
export function buildInWritingClaimRegistry({ manuscript_sha256, claims = [] } = {}) {
 if (typeof manuscript_sha256 !== "string" || !/^[a-f0-9]{64}$/i.test(manuscript_sha256)) {
  throw Error("Exact 64-hex manuscript_sha256 required for version-bound claim registry");
 }
 if (!Array.isArray(claims)) throw Error("claims array required");
 const seen = new Set();
 const entries = claims.map(c => {
  if (!c || !nonempty(c.claim_id) || seen.has(c.claim_id) || !nonempty(c.paragraph_id) || !nonempty(c.exact_text)) {
   throw Error("Each claim requires unique claim_id, paragraph_id, and exact_text");
  }
  seen.add(c.claim_id);
  const tag = EPISTEMIC_TAGS.has(c.epistemic_tag) ? c.epistemic_tag : "observation";
  const impact = IMPACT_LEVELS.has(c.impact) ? c.impact : "STANDARD";
  const access = ACCESS_LEVELS.has(c.access_level) ? c.access_level : "UNAVAILABLE";
  const support = SUPPORT_JUDGMENTS.has(c.support_judgment) ? c.support_judgment : "NOT_CHECKED";
  const refPresent = Boolean(c.source_id || c.run_id);
  const hasLocator = nonempty(c.evidence_locator);
  const reviewNeeded = support === "NOT_CHECKED" || support === "CONTRADICTED" || support === "UNSUPPORTED" ||
   (impact === "HIGH" && (access === "METADATA_ONLY" || access === "UNAVAILABLE" || !hasLocator)) ||
   c.contradiction_detected === true;
  return {
   claim_id: c.claim_id,
   paragraph_id: c.paragraph_id,
   exact_text: c.exact_text,
   epistemic_tag: tag,
   impact,
   source_id: c.source_id ?? null,
   run_id: c.run_id ?? null,
   reference_presence: refPresent ? "PRESENT" : "MISSING",
   access_level: access,
   evidence_locator: hasLocator ? c.evidence_locator : null,
   support_judgment: support,
   contradiction_status: c.contradiction_detected === true ? "CONFLICT_FLAGGED" : "NO_KNOWN_CONFLICT",
   freshness_status: "BOUND_TO_CURRENT_VERSION",
   review_needed: reviewNeeded,
  };
 });
 return {
  schema_version: "1.0",
  manuscript_sha256,
  registered_count: entries.length,
  high_impact_count: entries.filter(e => e.impact === "HIGH").length,
  entries,
 };
}

/**
 * ح05: Pre-review & delivery claim-integrity gate.
 * Rejects stale registries bound to older manuscript versions and explicitly reports coverage denominator.
 */
export function auditClaimRegistryGate(registry, { manuscript_sha256, gate = "delivery" } = {}) {
 if (!registry || !Array.isArray(registry.entries)) throw Error("Valid claim registry required");
 if (!["pre_review", "delivery"].includes(gate)) throw Error("gate must be 'pre_review' or 'delivery'");
 if (typeof manuscript_sha256 !== "string" || registry.manuscript_sha256 !== manuscript_sha256) {
  return {
   status: "BLOCKED_STALE_VERSION",
   gate,
   can_pass: false,
   reason: "Claim registry manuscript_sha256 does not match current manuscript version.",
   registered_count: registry.entries.length,
   verified_count: 0,
   unregistered_claims_risk: "Audit covers registered claims only; full-text check required for uncatalogued claims.",
  };
 }
 const targetEntries = gate === "pre_review"
  ? registry.entries.filter(e => e.impact === "HIGH")
  : registry.entries;
 const blockers = [];
 let verifiedCount = 0;
 for (const e of targetEntries) {
  if (e.support_judgment === "SUPPORTED" && e.contradiction_status === "NO_KNOWN_CONFLICT" &&
      e.evidence_locator && ["FULL_TEXT", "USER_PROVIDED", "LOCAL_RUN"].includes(e.access_level)) {
   verifiedCount++;
  } else {
   blockers.push({
    claim_id: e.claim_id,
    impact: e.impact,
    support_judgment: e.support_judgment,
    access_level: e.access_level,
    contradiction_status: e.contradiction_status,
    missing_locator: !e.evidence_locator,
   });
  }
 }
 return {
  schema_version: "1.0",
  gate,
  manuscript_sha256,
  status: blockers.length ? "REVIEW_REQUIRED" : "GATE_VERIFIED_FOR_REGISTERED_CLAIMS",
  can_pass: blockers.length === 0,
  coverage_denominator: {
   verified_in_scope: verifiedCount,
   required_in_scope: targetEntries.length,
   total_registered: registry.entries.length,
  },
  blockers,
  unregistered_claims_risk: "Audit covers registered claims only; full-text inspection is still required to detect uncatalogued claims.",
 };
}

const CAUSAL_RX = /(?:يسبب|تسبب|يؤدي\s+(?:[\p{L}\p{N}\s]{0,40}\s+)?إلى|تؤدي\s+(?:[\p{L}\p{N}\s]{0,40}\s+)?إلى|أثبت\s+أن|يثبت\s+أن|نتيجة\s+مباشرة|\bcauses?\b|\bproves?\b|\bleads?\s+to\b|\bdemonstrates?\s+caus)/iu;
const CORRELATIONAL_RX = /(?:يرتبط|ترتبط|ارتباط|علاقة|يصاحب|مقترن|\bassociat\w*\b|\bcorrelat\w*\b|\blinked\s+with\b|\brelated\s+to\b)/iu;
const CAVEAT_RX = /(?:قد\s|يحتمل|ربما|في\s+حدود|ضمن\s+عينة|غير\s+دال|عدم\s+يقين|قيد|محدود|\bmay\b|\bmight\b|\bcould\b|\bwithin\s+the\s+sample\b|\blimited\s+to\b|\bnot\s+significant\b|\buncertain)/iu;
const UNIVERSAL_RX = /(?:جميع|كافة|دائمًا|دائما|بشكل\s+مطلق|بالضرورة|حتمًا|\ball\b|\balways\b|\buniversally\b|\bproves\s+beyond\b|\bdefinitively\b)/iu;
const NEGATION_RX = /(?:^|[\s،.])(?:لا\s|لم\s|لن\s|ليس|ليست|غير\s|دون\s|\bno\b|\bnot\b|\bnever\b|\bnone\b)/iu;
const UNIT_RX = /(?:%|‰|km²|km2|m²|m2|\bkm\b|\bm\b|\bmm\b|°c|°f|\bkelvin\b|per\s+100,?000|لكل\s+100|كم²|كم|متر|ملم)/giu;

/**
 * ح07: Detect cross-draft claim-strength drift (correlation->causation escalation, dropped caveats,
 * sample->generalization, negation flips, unit/denominator shifts) while ignoring pure reordering.
 */
export function detectClaimStrengthDrift({ before_claims = null, after_claims = [], authorized_upgrades = [] } = {}) {
 if (!Array.isArray(before_claims) || before_claims.length === 0) {
  return {
   schema_version: "1.0",
   status: "NOT_RUN",
   reason: "NO_PRIOR_DRAFT_AVAILABLE",
   drifts: [],
   auto_apply: false,
  };
 }
 if (!Array.isArray(after_claims)) throw Error("after_claims array required");
 const authMap = new Map();
 for (const a of (Array.isArray(authorized_upgrades) ? authorized_upgrades : [])) {
  if (a && nonempty(a.claim_id) && nonempty(a.evidence_ref) && nonempty(a.decision_id)) {
   authMap.set(a.claim_id, a);
  }
 }
 const beforeMap = new Map(before_claims.filter(c => c && nonempty(c.id)).map(c => [c.id, c]));
 const drifts = [];
 let comparedCount = 0;

 for (const after of after_claims) {
  if (!after || !nonempty(after.id) || !nonempty(after.text)) continue;
  const before = beforeMap.get(after.id);
  if (!before || !nonempty(before.text)) continue;
  comparedCount++;
  // Pure reordering with identical text produces zero drift
  if (before.text.trim() === after.text.trim()) continue;

  const flags = [];
  if (CORRELATIONAL_RX.test(before.text) && !CAUSAL_RX.test(before.text) && CAUSAL_RX.test(after.text)) {
   flags.push("CORRELATION_TO_CAUSATION");
  }
  if (CAVEAT_RX.test(before.text) && !CAVEAT_RX.test(after.text)) {
   flags.push("DROPPED_CAVEAT_OR_LIMITATION");
  }
  if (!UNIVERSAL_RX.test(before.text) && UNIVERSAL_RX.test(after.text)) {
   flags.push("SAMPLE_TO_GENERALIZATION");
  }
  if (NEGATION_RX.test(before.text) !== NEGATION_RX.test(after.text)) {
   flags.push("NEGATION_FLIP");
  }
  const beforeUnits = [...before.text.matchAll(UNIT_RX)].map(m => m[0].toLowerCase()).sort().join("|");
  const afterUnits = [...after.text.matchAll(UNIT_RX)].map(m => m[0].toLowerCase()).sort().join("|");
  if (beforeUnits !== afterUnits) {
   flags.push("UNIT_OR_DENOMINATOR_SHIFT");
  }
  if (flags.length > 0) {
   const auth = authMap.get(after.id) || null;
   drifts.push({
    claim_id: after.id,
    before_locator: before.locator ?? null,
    after_locator: after.locator ?? null,
    flags,
    authorized: Boolean(auth),
    authorization: auth ? { decision_id: auth.decision_id, evidence_ref: auth.evidence_ref } : null,
    status: auth ? "AUTHORIZED_WITH_EVIDENCE" : "REVIEW_REQUIRED",
   });
  }
 }

 const unauthorizedDrifts = drifts.filter(d => !d.authorized);
 return {
  schema_version: "1.0",
  status: unauthorizedDrifts.length ? "DRIFT_REVIEW_REQUIRED" : "NO_UNAUTHORIZED_DRIFT",
  compared_claims: comparedCount,
  total_drifts: drifts.length,
  unauthorized_drift_count: unauthorizedDrifts.length,
  drifts,
  auto_apply: false,
  limitations: "Lexical/epistemic marker comparison across aligned claim IDs; semantic review is required before approving any wording change.",
 };
}

/**
 * S6 Clean-Room: Re-Review Goalpost Guard & Commitment Ledger Verifier.
 * Freezes rubric criteria across revision rounds (Yardstick Continuity),
 * enforces hash-bound manifest freshness, tracks must_fix/should_fix/consider
 * items with edit & recheck evidence, and blocks arbitrary moving of goalposts
 * unless an explicit documented escalation exception is provided.
 */
export function evaluateReReviewGoalpostGuard({
 frozen_rubric_ids = [],
 expected_manifest_sha256 = null,
 observed_manifest_sha256 = null,
 commitments = [],
 new_issues = [],
 escalation_exceptions = [],
} = {}) {
 if (!Array.isArray(frozen_rubric_ids) || !frozen_rubric_ids.length) {
  throw Error("frozen_rubric_ids required for yardstick continuity");
 }
 const rubricSet = new Set(frozen_rubric_ids.map(String));
 const issues = [];

 if (expected_manifest_sha256 && observed_manifest_sha256 && expected_manifest_sha256 !== observed_manifest_sha256) {
  issues.push({
   code: "MANIFEST_HASH_MISMATCH",
   severity: "blocking",
   detail: "Manuscript/input manifest hash changed from bound review round; re-verification required.",
  });
 }

 const commitmentSummary = { must_fix_open: 0, must_fix_resolved: 0, should_fix_open: 0, consider_open: 0 };
 const auditedCommitments = [];
 for (const c of (Array.isArray(commitments) ? commitments : [])) {
  if (!c || !nonempty(c.id) || !["must_fix", "should_fix", "consider"].includes(c.priority)) {
   throw Error("Each commitment requires id and priority (must_fix|should_fix|consider)");
  }
  const resolved = c.status === "resolved" && nonempty(c.edit_locator) && nonempty(c.recheck_evidence);
  if (c.priority === "must_fix") {
   if (resolved) commitmentSummary.must_fix_resolved++;
   else {
    commitmentSummary.must_fix_open++;
    issues.push({ code: "UNRESOLVED_MUST_FIX", severity: "blocking", commitment_id: c.id, detail: "must_fix commitment lacks edit_locator or recheck_evidence." });
   }
  } else if (!resolved) {
   if (c.priority === "should_fix") commitmentSummary.should_fix_open++;
   else commitmentSummary.consider_open++;
  }
  auditedCommitments.push({ id: c.id, priority: c.priority, verified_resolved: resolved, edit_locator: c.edit_locator ?? null, recheck_evidence: c.recheck_evidence ?? null });
 }

 const excMap = new Map();
 for (const ex of (Array.isArray(escalation_exceptions) ? escalation_exceptions : [])) {
  if (ex && nonempty(ex.issue_id) && nonempty(ex.justification)) excMap.set(ex.issue_id, ex);
 }

 const blockedGoalpostMoves = [];
 for (const ni of (Array.isArray(new_issues) ? new_issues : [])) {
  if (!ni || !nonempty(ni.id)) continue;
  const outsideRubric = !ni.rubric_id || !rubricSet.has(String(ni.rubric_id));
  if (outsideRubric && ni.severity === "blocking" && !excMap.has(ni.id)) {
   blockedGoalpostMoves.push({
    issue_id: ni.id,
    rubric_id: ni.rubric_id ?? null,
    status: "BLOCKED_GOALPOST_DRIFT",
    reason: "New blocking criterion outside frozen rubric requires an explicit documented escalation_exception.",
   });
   issues.push({ code: "GOALPOST_DRIFT_BLOCKED", severity: "blocking", issue_id: ni.id });
  }
 }

 const hasBlocking = issues.some(i => i.severity === "blocking");
 return {
  schema_version: "1.0",
  status: hasBlocking ? "RE_REVIEW_BLOCKED" : "RE_REVIEW_VERIFIED",
  yardstick_frozen_count: rubricSet.size,
  manifest_fresh: !expected_manifest_sha256 || expected_manifest_sha256 === observed_manifest_sha256,
  commitment_summary: commitmentSummary,
  commitments: auditedCommitments,
  blocked_goalpost_moves: blockedGoalpostMoves,
  issues,
  auto_edit_allowed: false,
 };
}

const AI_FAILURE_MODES = [
 "M1_impl_bug_passing_self_review",
 "M2_hallucinated_citation",
 "M3_hallucinated_result",
 "M4_shortcut_reliance",
 "M5_bug_reframed_as_insight",
 "M6_methodology_fabrication",
 "M7_early_frame_lock",
];

/**
 * S6 Clean-Room: Audit the 7 AI-Assisted Research Failure Modes at intermediate/final integrity gates.
 */
export function auditAiResearchFailureModes({ stage = "final_integrity", checks = {} } = {}) {
 const findings = [];
 let checked = 0;
 let failed = 0;
 for (const mode of AI_FAILURE_MODES) {
  const entry = checks?.[mode];
  if (!entry || typeof entry !== "object") {
   findings.push({ mode, status: "NOT_CHECKED", evidence: null });
   continue;
  }
  checked++;
  const st = String(entry.status || "NOT_CHECKED").toUpperCase();
  const hasEv = nonempty(entry.evidence);
  if (st === "FAIL" || (st === "PASS" && !hasEv)) {
   failed++;
   findings.push({
    mode,
    status: st === "FAIL" ? "FAIL" : "FAIL_MISSING_EVIDENCE",
    evidence: entry.evidence ?? null,
    note: st === "PASS" && !hasEv ? "PASS claim rejected without explicit check evidence." : (entry.note ?? null),
   });
  } else {
   findings.push({ mode, status: st, evidence: entry.evidence ?? null, note: entry.note ?? null });
  }
 }
 const overall = failed > 0 ? "FAIL_BLOCKING" : (checked === AI_FAILURE_MODES.length ? "PASS" : "PARTIAL_PENDING");
 return {
  schema_version: "1.0",
  stage,
  status: overall,
  modes_total: AI_FAILURE_MODES.length,
  modes_checked: checked,
  modes_failed: failed,
  findings,
 };
}
