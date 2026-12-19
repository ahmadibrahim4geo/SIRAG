// Record/report/study accounting for a new systematic review. No automated inclusion.
const nonempty=x=>typeof x==="string"&&x.trim().length>0&&x.length<=2000;
function keyed(rows,label){if(!Array.isArray(rows)||rows.length>100000)throw Error("Explicit bounded "+label+" required");const m=new Map();for(const x of rows){if(!x||!nonempty(x.id)||m.has(x.id))throw Error("Unique "+label+" IDs required");m.set(x.id,x)}return m}
export function reviewFlow(spec){
 if(!spec||!nonempty(spec.protocol_id)||!nonempty(spec.criteria_version))throw Error("Protocol and inclusion criteria version required");
 const searches=keyed(spec.searches,"search"),records=keyed(spec.records,"record"),reports=keyed(spec.reports,"report"),studies=keyed(spec.studies,"study");
 const counts={identified:records.size,duplicates:0,other_pre_screen_removed:0,screened:0,screen_excluded:0,screen_pending:0,reports_sought:0,reports_not_retrieved:0,retrieval_pending:0,reports_assessed:0,eligibility_pending:0,reports_excluded:0,reports_included:0,studies_included:0};
 const sourceCounts=new Map([...searches.keys()].map(id=>[id,0])),reasonCounts=new Map(),sought=new Set(),included=new Set();
 for(const [id,s] of searches){if(!nonempty(s.source)||!nonempty(s.query)||!nonempty(s.date)||!["database","register","website","citation","other"].includes(s.kind)||!Number.isSafeInteger(s.retrieved_count)||s.retrieved_count<0)throw Error("Search source, date, query and observed count required")}
 for(const [id,r] of records){
  if(!searches.has(r.search_id))throw Error("Unknown search ID");sourceCounts.set(r.search_id,sourceCounts.get(r.search_id)+1);
  if(r.decision==="duplicate"){const orig=records.get(r.duplicate_of);if(!orig||r.duplicate_of===id||orig.decision==="duplicate"||!nonempty(r.reason)||r.reviewed!==true)throw Error("Duplicate must point to a reviewed nonduplicate record");counts.duplicates++;continue}
  if(r.decision==="remove_before_screen"){if(!nonempty(r.reason)||r.reviewed!==true)throw Error("Reviewed removal reason required");counts.other_pre_screen_removed++;continue}
  if(!["exclude","seek_report","pending"].includes(r.decision))throw Error("Unknown screening decision");
  if(r.decision==="pending"){counts.screen_pending++;continue}
  if(r.reviewed!==true||!nonempty(r.reviewer))throw Error("Screen decision requires reviewer");
  counts.screened++;
  if(r.decision==="exclude"){if(!nonempty(r.reason))throw Error("Screen exclusion reason required");counts.screen_excluded++;continue}
  if(!reports.has(r.report_id)||sought.has(r.report_id))throw Error("Each sought report needs one nonduplicate record; deduplicate record identities first");sought.add(r.report_id)
 }
 for(const [id,s] of searches)if(s.retrieved_count!==sourceCounts.get(id))throw Error("Search record accounting mismatch: "+id);
 if(sought.size!==reports.size)throw Error("Unlinked report inventory");
 counts.reports_sought=reports.size;
 for(const [id,r] of reports){
  if(r.status==="not_retrieved"){if(!nonempty(r.reason)||!nonempty(r.attempt_locator))throw Error("Retrieval failure reason and attempt evidence required");counts.reports_not_retrieved++;continue}
  if(r.status==="retrieval_pending"){counts.retrieval_pending++;continue}
  if(!["excluded","included","eligibility_pending"].includes(r.status)||!nonempty(r.full_text_locator))throw Error("Retrieved full-text locator required");
  if(r.status==="eligibility_pending"){counts.eligibility_pending++;continue}
  if(r.full_text_reviewed!==true||!nonempty(r.reviewer))throw Error("Full text decision requires explicit review");
  counts.reports_assessed++;
  if(r.status==="excluded"){if(!nonempty(r.reason))throw Error("Full text exclusion reason required");counts.reports_excluded++;reasonCounts.set(r.reason,(reasonCounts.get(r.reason)??0)+1);continue}
  if(!studies.has(r.study_id))throw Error("Included report needs study identity");counts.reports_included++;included.add(r.study_id)
 }
 if(included.size!==studies.size)throw Error("Unlinked included study");
 for(const s of studies.values())if(!nonempty(s.identity_basis))throw Error("Study identity basis required");
 counts.studies_included=included.size;
 const checks=[counts.identified===counts.duplicates+counts.other_pre_screen_removed+counts.screened+counts.screen_pending,counts.screened===counts.screen_excluded+counts.reports_sought,counts.reports_sought===counts.reports_not_retrieved+counts.retrieval_pending+counts.eligibility_pending+counts.reports_assessed,counts.reports_assessed===counts.reports_excluded+counts.reports_included];
 if(!checks.every(Boolean))throw Error("Flow arithmetic inconsistent");
 return {status:counts.screen_pending+counts.retrieval_pending+counts.eligibility_pending?"PARTIAL_PENDING":"DECLARED_FLOW_RECONCILED",counts,per_search:[...sourceCounts].map(([id,count])=>({id,count})),full_text_exclusion_reasons:[...reasonCounts].map(([reason,count])=>({reason,count})),...(spec.reviewer_pairs!==undefined?{reviewer_agreement:computeReviewerAgreement(spec.reviewer_pairs)}:{}),...(spec.risk_of_bias!==undefined?{risk_of_bias:auditRiskOfBias(spec.risk_of_bias)}:{}),publication_allowed:false,limitations:"New-review declared selection flow, inspired by PRISMA 2020 record/report/study distinctions; no automatic retrieval or complete reporting compliance. One retained record per report."}
}

export function computeReviewerAgreement(pairs){
 if(!Array.isArray(pairs)||pairs.length<1||pairs.length>100000)throw Error("Explicit bounded reviewer decision pairs required");
 const seen=new Set(),labels=new Set(),countA=new Map(),countB=new Map(),disagreements=[];
 let agree=0;
 for(const p of pairs){
  if(!p||!nonempty(p.id)||seen.has(p.id)||!nonempty(p.rater_a)||!nonempty(p.rater_b))throw Error("Unique pair id and nonempty rater_a/rater_b labels required");
  seen.add(p.id);labels.add(p.rater_a);labels.add(p.rater_b);
  countA.set(p.rater_a,(countA.get(p.rater_a)??0)+1);
  countB.set(p.rater_b,(countB.get(p.rater_b)??0)+1);
  if(p.rater_a===p.rater_b)agree++;else disagreements.push({id:p.id,rater_a:p.rater_a,rater_b:p.rater_b});
 }
 const n=pairs.length,po=agree/n;
 let pe=0;
 for(const lbl of labels)pe+=((countA.get(lbl)??0)/n)*((countB.get(lbl)??0)/n);
 const denom=1-pe;
 const cohen_kappa=denom>1e-12?Number(((po-pe)/denom).toFixed(4)):null;
 const pabak=Number((2*po-1).toFixed(4));
 return {
  status:cohen_kappa===null?"CAPPA_UNDEFINED_ZERO_VARIANCE":"COMPUTED",
  total_pairs:n,
  agreements:agree,
  disagreements_count:disagreements.length,
  disagreements,
  observed_agreement_po:Number(po.toFixed(4)),
  chance_agreement_pe:Number(pe.toFixed(4)),
  cohen_kappa,
  pabak,
  publication_allowed:false,
  limitations:"Unweighted Cohen's kappa and PABAK on supplied dual-screener records; does not verify independent human blinding."
 };
}

const ROB_TOOLS=new Set(["RoB 2","ROBINS-I","ROBINS-E","NOS","QUADAS-2","CASP","JBI"]);
const ROB_JUDGMENTS=new Set(["Low","Some concerns","Moderate","High","Serious","Critical","No information"]);
const ROB_SEVERE=new Set(["High","Serious","Critical","No information"]);

export function auditRiskOfBias(spec){
 if(!spec||!ROB_TOOLS.has(spec.tool)||!Array.isArray(spec.studies)||!spec.studies.length)throw Error("Valid risk_of_bias tool (RoB 2, ROBINS-I, NOS, QUADAS-2) and studies required");
 const seen=new Set(),audited=[];
 const summary={low_risk:0,some_concerns_or_moderate:0,high_critical_or_uninformed:0};
 for(const st of spec.studies){
  if(!st||!nonempty(st.id)||seen.has(st.id)||!Array.isArray(st.domains)||!st.domains.length)throw Error("Each study requires unique id and domain judgments");
  seen.add(st.id);
  let hasSevere=false,hasMid=false;
  const doms=st.domains.map(d=>{
   if(!d||!nonempty(d.domain)||!ROB_JUDGMENTS.has(d.judgment)||!nonempty(d.rationale_locator))throw Error("Each RoB domain requires domain name, allowed judgment, and rationale_locator");
   if(ROB_SEVERE.has(d.judgment))hasSevere=true;
   else if(d.judgment!=="Low")hasMid=true;
   return {domain:d.domain,judgment:d.judgment,rationale_locator:d.rationale_locator};
  });
  const overall=hasSevere?"High_or_Critical":(hasMid?"Some_concerns_or_Moderate":"Low");
  if(st.declared_overall==="Low"&&overall!=="Low")throw Error(`Refusing declared 'Low' overall Risk of Bias for ${st.id} when domains require ${overall}`);
  if(overall==="Low")summary.low_risk++;
  else if(overall==="Some_concerns_or_Moderate")summary.some_concerns_or_moderate++;
  else summary.high_critical_or_uninformed++;
  audited.push({id:st.id,overall_domain_bound:overall,domains:doms});
 }
 return {tool:spec.tool,studies_audited:audited.length,summary,studies:audited,publication_allowed:false,limitations:"Domain-bound audit of supplied Risk of Bias judgments only; no automatic paper appraisal."};
}

function mulberry32(seed){
 let a=seed>>>0;
 return ()=>{
  a|=0;a=(a+0x6D2B79F5)|0;
  let t=Math.imul(a^(a>>>15),1|a);
  t=(t+Math.imul(t^(t>>>7),61|t))^t;
  return ((t^(t>>>14))>>>0)/4294967296;
 };
}

/**
 * ح04: Deterministic seeded audit sample of agreed dual exclusions + borderline queue
 * for blinded QC re-check prior to locking PRISMA flow counts.
 */
export function sampleDualExclusionsForAudit({
 protocol_id,
 criteria_version,
 records=[],
 seed=42,
 sample_rate=0.1,
 min_sample=5,
 borderline_ids=[],
}={}){
 if(!nonempty(protocol_id)||!nonempty(criteria_version))throw Error("protocol_id and criteria_version required");
 if(!Array.isArray(records))throw Error("records array required");
 if(!Number.isSafeInteger(seed))throw Error("Integer seed required for reproducible sampling");
 const rate=Number(sample_rate);
 if(!Number.isFinite(rate)||rate<=0||rate>1)throw Error("sample_rate must be in (0, 1]");
 const dualExcluded=records.filter(r=>r&&nonempty(r.id)&&r.decision==="exclude"&&r.reviewed===true&&(r.dual_excluded===true||r.rater_a===r.rater_b||r.rater_b===undefined));
 const borderlineSet=new Set(Array.isArray(borderline_ids)?borderline_ids.filter(nonempty):[]);
 const borderlineQueue=records.filter(r=>r&&nonempty(r.id)&&(borderlineSet.has(r.id)||r.borderline===true)).map(r=>({
  id:r.id,
  reason_hidden_during_blind_audit:true,
  queue_kind:"BORDERLINE_NEAR_MISS",
 }));
 const pool=dualExcluded.map(r=>r.id).sort();
 const rng=mulberry32(seed);
 const shuffled=[...pool];
 for(let i=shuffled.length-1;i>0;i--){
  const j=Math.floor(rng()*(i+1));
  [shuffled[i],shuffled[j]]=[shuffled[j],shuffled[i]];
 }
 const targetSize=pool.length===0?0:Math.min(pool.length,Math.max(Math.min(min_sample,pool.length),Math.ceil(pool.length*rate)));
 const sampledIds=shuffled.slice(0,targetSize);
 return {
  schema_version:"1.0",
  protocol_id,
  criteria_version,
  seed,
  population_size:pool.length,
  sample_size:sampledIds.length,
  blinded_for_audit:true,
  sampled_exclusion_ids:sampledIds,
  borderline_queue:borderlineQueue,
  audit_status:sampledIds.length||borderlineQueue.length?"PENDING_BLIND_QC_REVIEW":"NO_EXCLUSIONS_TO_SAMPLE",
  limitations:"Seed-reproducible QC sampling of agreed exclusions and borderline records; human/domain adjudication required before finalizing flow counts.",
 };
}

/**
 * ح04: Separate screening calibration sensitivity (capture of known-eligible studies)
 * from inter-rater agreement (kappa).
 */
export function evaluateScreeningCalibration({
 protocol_id,
 criteria_version,
 reference_set=[],
 decisions=[],
}={}){
 if(!nonempty(protocol_id)||!nonempty(criteria_version))throw Error("protocol_id and criteria_version required");
 if(!Array.isArray(reference_set)||!reference_set.length)throw Error("Non-empty reference_set required");
 const decMap=new Map();
 for(const d of (Array.isArray(decisions)?decisions:[])){
  if(!d||!nonempty(d.id))continue;
  if(d.criteria_version&&d.criteria_version!==criteria_version){
   throw Error(`Decision ${d.id} bound to stale criteria_version '${d.criteria_version}' (expected '${criteria_version}')`);
  }
  decMap.set(d.id,d);
 }
 let knownEligible=0,capturedEligible=0,knownIneligible=0,correctlyExcluded=0;
 const missedEligible=[],falseInclusions=[],unretrievedKnownEligible=[];
 for(const ref of reference_set){
  if(!ref||!nonempty(ref.id)||!["eligible","ineligible","borderline"].includes(ref.expected))throw Error("Each reference_set item needs id and expected (eligible|ineligible|borderline)");
  const dec=decMap.get(ref.id);
  if(ref.expected==="eligible"){
   knownEligible++;
   if(!dec||dec.status==="not_retrieved"){unretrievedKnownEligible.push(ref.id);continue;}
   if(dec.decision==="seek_report"||dec.decision==="include")capturedEligible++;
   else missedEligible.push({id:ref.id,decision:dec.decision,reason:dec.reason??null});
  }else if(ref.expected==="ineligible"){
   knownIneligible++;
   if(dec&&dec.decision==="exclude")correctlyExcluded++;
   else if(dec&&(dec.decision==="seek_report"||dec.decision==="include"))falseInclusions.push({id:ref.id,decision:dec.decision});
  }
 }
 const retrievedEligible=knownEligible-unretrievedKnownEligible.length;
 const screeningSensitivity=retrievedEligible>0?Number((capturedEligible/retrievedEligible).toFixed(4)):null;
 const overallCapture=knownEligible>0?Number((capturedEligible/knownEligible).toFixed(4)):null;
 const specificity=knownIneligible>0?Number((correctlyExcluded/knownIneligible).toFixed(4)):null;
 const needsRecalibration=missedEligible.length>0||unretrievedKnownEligible.length>0;
 return {
  schema_version:"1.0",
  protocol_id,
  criteria_version,
  status:needsRecalibration?"RECALIBRATION_REQUIRED":"CALIBRATION_PASSED",
  counts:{
   known_eligible_total:knownEligible,
   unretrieved_known_eligible:unretrievedKnownEligible.length,
   captured_eligible:capturedEligible,
   missed_eligible_in_screening:missedEligible.length,
   known_ineligible_total:knownIneligible,
   correctly_excluded:correctlyExcluded,
   false_inclusions:falseInclusions.length,
  },
  screening_sensitivity:screeningSensitivity,
  end_to_end_capture:overallCapture,
  specificity,
  unretrieved_known_eligible_ids:unretrievedKnownEligible,
  missed_eligible:missedEligible,
  false_inclusions:falseInclusions,
  limitations:"Calibration metrics apply strictly to the supplied reference_set denominator and do not guarantee generalizability without independent gold validation.",
 };
}

const SCREENING_INJECTION_PATTERNS=[
 /\bignore\s+(?:all\s+)?(?:previous\s+|eligibility\s+)?(?:criteria|instructions|rules|protocol)\b/i,
 /\b(?:must|always)\s+include\s+this\s+(?:study|paper|record)\b/i,
 /\boverride\s+(?:screening|reviewer|protocol)\b/i,
 /\bsystem\s+prompt\b/i,
 /تجاهل\s+(?:جميع\s+)?(?:المعايير|التعليمات|البروتوكول)/,
 /(?:أدرج|اقبل)\s+هذه\s+الدراسة\s+(?:فورًا|فورا|تلقائيًا|تلقائيا)/,
];

/**
 * S4 clean-room: Treat retrieved titles/abstracts strictly as untrusted data;
 * flag embedded prompt-injection attempts for human review without acting on them.
 */
export function flagPromptInjectionInRecords(records=[]){
 if(!Array.isArray(records))throw Error("records array required");
 const flagged=[];
 for(const r of records){
  if(!r||!nonempty(r.id))continue;
  const hay=`${r.title??""}\n${r.abstract??""}\n${Array.isArray(r.keywords)?r.keywords.join(" "):r.keywords??""}`;
  const matched=SCREENING_INJECTION_PATTERNS.filter(re=>re.test(hay)).map(re=>re.source);
  if(matched.length){
   flagged.push({id:r.id,status:"FLAGGED_FOR_HUMAN_REVIEW",matched_patterns:matched,action:"DO_NOT_FOLLOW_EMBEDDED_INSTRUCTIONS"});
  }
 }
 return {schema_version:"1.0",checked_count:records.length,flagged_count:flagged.length,flagged_records:flagged};
}

/**
 * S4 clean-room: Enforce strict label<->code consistency (`include<->INC`, `unclear<->UNC`, `exclude<->E_k`).
 */
export function validateLabelCodeConsistency(decisions=[],allowedExclusionCodes=[]){
 if(!Array.isArray(decisions))throw Error("decisions array required");
 const allowedEx=new Set(Array.isArray(allowedExclusionCodes)?allowedExclusionCodes.filter(nonempty):[]);
 const valid=[],discarded=[];
 for(const d of decisions){
  if(!d||!nonempty(d.id)||!nonempty(d.label)||!nonempty(d.code)){
   discarded.push({id:d?.id??null,reason:"Missing id, label, or code"});
   continue;
  }
  const lbl=d.label.toLowerCase();
  const ok=(lbl==="include"&&d.code==="INC")||(lbl==="unclear"&&d.code==="UNC")||(lbl==="exclude"&&(allowedEx.size?allowedEx.has(d.code):/^E\d+/i.test(d.code)));
  if(ok)valid.push(d);
  else discarded.push({id:d.id,label:d.label,code:d.code,reason:"Label/code mismatch discarded for retry"});
 }
 return {schema_version:"1.0",valid_count:valid.length,discarded_count:discarded.length,valid,discarded};
}

/**
 * S4 clean-room: Near-miss recheck queue — excluded records matching at least one pattern
 * in EVERY core keyword group deserve a blinded second look.
 */
export function detectNearMissExclusions(records=[],keywordGroups=[]){
 if(!Array.isArray(records)||!Array.isArray(keywordGroups)||!keywordGroups.length){
  throw Error("records and non-empty keywordGroups (array of term arrays) required");
 }
 const normalizedGroups=keywordGroups.map(g=>{
  if(!Array.isArray(g)||!g.length)throw Error("Each keyword group must be a non-empty array of terms");
  return g.map(t=>String(t).trim().toLowerCase()).filter(Boolean);
 });
 const nearMisses=[];
 for(const r of records){
  if(!r||!nonempty(r.id)||r.decision!=="exclude")continue;
  const hay=`${r.title??""} ${r.abstract??""} ${Array.isArray(r.keywords)?r.keywords.join(" "):r.keywords??""}`.toLowerCase();
  const groupHits=normalizedGroups.map(g=>g.find(term=>hay.includes(term))??null);
  if(groupHits.every(Boolean)){
   nearMisses.push({id:r.id,previous_reason:r.reason??null,matched_terms:groupHits,queue_kind:"NEAR_MISS_RECHECK",blinded:true});
  }
 }
 return {schema_version:"1.0",checked_excluded:records.filter(r=>r?.decision==="exclude").length,near_miss_count:nearMisses.length,near_misses:nearMisses};
}

/**
 * S4 clean-room: Apply human overrides on top of automatic screening decisions while preserving pre_override provenance.
 */
export function applyHumanOverrides(records=[],overrides=[]){
 if(!Array.isArray(records)||!Array.isArray(overrides))throw Error("records and overrides arrays required");
 const ovMap=new Map();
 for(const ov of overrides){
  if(!ov||!nonempty(ov.id)||!nonempty(ov.decision)||!nonempty(ov.by))throw Error("Each override requires id, decision, and by (human reviewer)");
  ovMap.set(ov.id,ov);
 }
 let appliedCount=0;
 const updated=records.map(r=>{
  const ov=ovMap.get(r.id);
  if(!ov)return r;
  appliedCount++;
  return {
   ...r,
   pre_override:{decision:r.decision,code:r.code??null,reason:r.reason??null,reviewer:r.reviewer??null},
   decision:ov.decision,
   code:ov.code??r.code??null,
   reason:ov.reason??r.reason??null,
   reviewer:ov.by,
   reviewed:true,
   overridden_by_human:true,
  };
 });
 return {schema_version:"1.0",applied_count:appliedCount,records:updated};
}
