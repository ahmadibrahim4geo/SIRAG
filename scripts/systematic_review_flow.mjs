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
 return {
  status:cohen_kappa===null?"CAPPA_UNDEFINED_ZERO_VARIANCE":"COMPUTED",
  total_pairs:n,
  agreements:agree,
  disagreements_count:disagreements.length,
  disagreements,
  observed_agreement_po:Number(po.toFixed(4)),
  chance_agreement_pe:Number(pe.toFixed(4)),
  cohen_kappa,
  publication_allowed:false,
  limitations:"Unweighted Cohen's kappa on supplied dual-screener records; does not verify independent human blinding."
 };
}

const ROB_TOOLS=new Set(["RoB 2","ROBINS-I","NOS","QUADAS-2"]);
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
