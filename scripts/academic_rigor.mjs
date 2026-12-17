import { readFileSync } from "node:fs";

const nonempty=x=>typeof x==="string"&&x.trim().length>0;
const validUrl=u=>{if(typeof u!=="string")return false;try{const p=new URL(u.trim());return p.protocol==="https:"||p.protocol==="http:"}catch{return false}};

const FLUFF_PATTERNS=[
 /بالتأكيد[!،.\s]/i,
 /أتمنى (?:لك|لكم) التوفيق/i,
 /في عالمنا المتسارع/i,
 /مما لا شك فيه أن/i,
 /هذه قائمة (?:رائعة|مميزة|مذهلة)/i,
 /\bsure!\s+here\s+is\b/i,
 /\bin today['’]s fast-paced world\b/i,
 /\bgame-changer\b/i,
 /\bdelve into\b/i
];

const SHARED_RHETORIC_RULES=JSON.parse(
 readFileSync(new URL("../knowledge/terminology/arabic-rhetoric-syntax-rules.json",import.meta.url),"utf8")
);
const ARABIC_PHRASE_FRAMES=JSON.parse(
 readFileSync(new URL("../knowledge/disciplinary-guides/arabic-academic-phrase-frames.json",import.meta.url),"utf8")
);
let referenceGuidance;
function getReviewedReferenceGuidance() {
 if (referenceGuidance) return referenceGuidance;
 const sourceRecords = JSON.parse(readFileSync(
  new URL("../knowledge/arabic-academic/sources/source-registry.json",import.meta.url),"utf8"
 )).sources;
 const registeredSources = new Set(sourceRecords.map(record=>record.source_id));
 const ledger = readFileSync(new URL("../knowledge/arabic-academic/sources/extraction-ledger.jsonl",import.meta.url),"utf8");
 referenceGuidance = ledger.split(/\r?\n/u).filter(line=>line.trim()).map(line=>JSON.parse(line)).filter(card=>
  card.review_state === "REVIEWED_GUIDANCE" && card.access_state === "SECTION_REVIEWED" &&
  card.allowed_use === "REFERENCE_AND_ORIGINAL_NOTES_ONLY" && card.auto_apply === false &&
  registeredSources.has(card.source_id) && validUrl(card.source_url) &&
  nonempty(card.source_locator) && nonempty(card.rights_state) &&
  nonempty(card.evidence_note) && nonempty(card.own_example) && nonempty(card.counterexample)
 );
 return referenceGuidance;
}
const RHETORIC_AND_SYNTAX_ALERTS=SHARED_RHETORIC_RULES.map(r=>({
 code:r.code,
 category:r.category||"style",
 classification:r.classification||"STYLE_SUGGESTION",
 confidence:r.confidence||"context_required",
 pattern:new RegExp(r.pattern.replaceAll("[\\w\\u0621-\\u065f]","[\\p{L}\\p{N}_\\u0621-\\u065f]"),"dgu"+(r.flags||"").replace(/[dgu]/g,"")),
 editGroup:r.edit_group??0,
 replacement:r.replacement??null,
 replacementTemplate:r.replacement_template,
 ruleReference:r.rule_reference,
 suggestion:r.suggestion
}));

export function lookupAcademicKnowledge(query) {
 if (!query || !nonempty(query.query_id) || !nonempty(query.language) || !nonempty(query.rhetorical_function) ||
     !Array.isArray(query.permitted_source_ids) || query.permitted_source_ids.length > 200 ||
     !query.permitted_source_ids.every(nonempty)) {
  throw Error("Query ID, language, function and a bounded list of permitted source IDs are required");
 }
 const language = new Intl.Locale(query.language).language;
 const allowedSources = new Set(query.permitted_source_ids);
 const rules = SHARED_RHETORIC_RULES.filter(rule =>
  rule.language === language &&
  rule.rule_reference?.access_level === "SECTION_REVIEWED" &&
  allowedSources.has(rule.rule_reference.source_id) &&
  rule.knowledge_context?.functions.includes(query.rhetorical_function)
 ).map(rule => ({
  rule_id:rule.code,
  recommendation:rule.suggestion,
  source_locator:rule.rule_reference,
  examples:rule.knowledge_context.examples,
  accepted_variants:rule.knowledge_context.accepted_variants,
  contraindications:rule.knowledge_context.contraindications,
  review_state:"RULE_CANDIDATE_WITH_REVIEWED_SECTION"
 }));
 const phraseFrames = language === "ar" ? ARABIC_PHRASE_FRAMES.frames.filter(frame =>
  frame.section === query.section && frame.rhetorical_function === query.rhetorical_function &&
  frame.claim_form === query.claim_form && frame.evidence_states.includes(query.evidence_state) &&
  allowedSources.has(frame.source_id)
 ).map(frame => ({
  frame_id:frame.id,
  variants:frame.variants,
  condition:frame.condition,
  source_locator:{source_id:frame.source_id,...ARABIC_PHRASE_FRAMES.sources[frame.source_id]}
 })) : [];
 const guidance = getReviewedReferenceGuidance().filter(card=>
  allowedSources.has(card.source_id) && card.language === language &&
  card.rhetorical_function === query.rhetorical_function &&
  (!card.sections || card.sections.includes(query.section)) &&
  (!card.research_design || card.research_design === query.research_design)
 ).map(card=>({
  extraction_id:card.extraction_id,
  rule_id:card.rule_id,
  topic:card.topic,
  recommendation:card.evidence_note,
  example:card.own_example,
  counterexample:card.counterexample,
  source_locator:{source_id:card.source_id,url:card.source_url,locator:card.source_locator,
   access_level:card.access_state,source_language:card.source_language,
   rights_state:card.rights_state,rights_url:card.rights_url},
  relation:card.relation,
  allowed_use:card.allowed_use,
  review_state:card.review_state,
  auto_apply:false
 }));
 const hasCandidates = rules.length || phraseFrames.length || guidance.length;
 const coverage_gaps = [];
 if (!hasCandidates) {
  coverage_gaps.push("No reviewed rule, phrase frame or reference guidance matched the context and authorized sources.");
 }
 if (query.institutional_profile_id || query.researcher_profile_ref) {
  coverage_gaps.push("Institution and researcher profiles are outside this local rule lookup.");
 }
 return structuredClone({
  query_id:query.query_id,
  status:hasCandidates?"CONTEXTUAL_CANDIDATES":"NO_MATCH",
  rules, phrase_frames:phraseFrames, reference_guidance:guidance, coverage_gaps, auto_apply:false
 });
}

export function detectConversationalFluff(text){
 if(typeof text!=="string"||!text.trim())return [];
 const hits=[];
 for(const rx of FLUFF_PATTERNS){
  const m=text.match(rx);
  if(m)hits.push(m[0]);
 }
 return hits;
}

export function detectRhetoricAndSyntaxAlerts(text){
 if(typeof text!=="string"||!text.trim())return [];
 const alerts=[];
 const protectedRanges=[...text.matchAll(/https?:\/\/\S+|10\.\d{4,9}\/\S+|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|«[^»]*»|﴿[^﴾]*﴾|“[^”]*”|"[^"\n]*"|`[^`\n]*`|\$\$[\s\S]*?\$\$|\$[^\n$]+\$|EPSG:\d+|CRS:[A-Za-z0-9:_-]+|\([^()]*\)|\[[^\[\]]*\]/gu)]
  .map(match=>[match.index,match.index+match[0].length]);
 const visibleMatches=pattern=>[...text.matchAll(pattern)].filter(match=>
  !protectedRanges.some(([start,end])=>match.index<end&&match.index+match[0].length>start));
 for(const rule of RHETORIC_AND_SYNTAX_ALERTS){
  const matches=visibleMatches(rule.pattern).filter(match=>match.indices[rule.editGroup]?.[0]<match.indices[rule.editGroup]?.[1]);
  if(!matches.length)continue;
  const shown=matches.slice(0,5);
  const alert={code:rule.code,category:rule.category,classification:rule.classification,confidence:rule.confidence,matches:shown.map(match=>match[rule.editGroup]),count:matches.length,suggestion:rule.suggestion};
  if(rule.ruleReference)alert.rule_reference=structuredClone(rule.ruleReference);
  if(rule.replacement!==null||rule.replacementTemplate!==undefined){
   alert.offset_unit="utf16";
   alert.proposed_edits=shown.map(match=>{
    const [start,end]=match.indices[rule.editGroup];
    const replacement=rule.replacementTemplate===undefined ? rule.replacement :
     rule.replacementTemplate.replace(/\\g<(\d+)>/gu,(_,group)=>match[Number(group)]??"");
    return {start,end,original:match[rule.editGroup],replacement};
   });
  }
  alerts.push(alert);
 }
 const addCount=visibleMatches(/بالإضافة إلى ذلك|علاوة على ذلك/g).length;
 if(addCount>=3)alerts.push({code:"AR_REPETITIVE_CONNECTOR",category:"style",classification:"STYLE_SUGGESTION",confidence:"context_required",matches:["بالإضافة/علاوة على ذلك"],count:addCount,suggestion:"نوّع أدوات الربط المنطقية بين الجمل والفقرات"});
 const moreoverCount=visibleMatches(/\b(?:moreover|furthermore)\b/gi).length;
 if(moreoverCount>=3)alerts.push({code:"EN_REPETITIVE_CONNECTOR",category:"style",classification:"STYLE_SUGGESTION",confidence:"context_required",matches:["moreover/furthermore"],count:moreoverCount,suggestion:"Vary logical transitions rather than repeating mechanical connectors"});
 return alerts;
}

const VALID_TIERS=new Set(["FREE_OPEN","FREEMIUM_CONDITIONAL","PAID_RESTRICTED","FREE_NO_FEE","UNKNOWN"]);
const VALID_ROLES=new Set(["PRODUCER","CATALOG","REPOSITORY","PLATFORM","API"]);
const VALID_VERIFICATION=new Set(["VERIFIED_LIVE","DOCUMENTATION_REVIEWED","CATALOG_RECORD","UNVERIFIED_IN_SESSION"]);

export function auditSourceReport(spec){
 if(!spec||!nonempty(spec.topic)||!Array.isArray(spec.sources))
  throw Error("Source report topic and sources array required");
 const issues=[];
 const add=(code,target,detail)=>issues.push({code,target,detail,severity:"BLOCKING"});

 if(!Array.isArray(spec.subdomains_covered)||spec.subdomains_covered.length<2){
  if(spec.single_layer_justified!==true)
   add("DOMAIN_DECOMPOSITION","report","Deep-search source report must decompose the domain into >=2 sub-layers unless single_layer_justified is explicit");
 }
 if(!nonempty(spec.methodology_text))
  add("MISSING_METHODOLOGY","report","Search & classification methodology section is required");
 if(!nonempty(spec.limitations_text))
  add("MISSING_LIMITATIONS","report","Explicit coverage and currency limitations section is required");

 for(const [field,val] of [["methodology_text",spec.methodology_text],["limitations_text",spec.limitations_text],["summary_text",spec.summary_text]]){
  const fluff=detectConversationalFluff(val??"");
  if(fluff.length)add("CONVERSATIONAL_FLUFF",field,"Informal or promotional phrasing detected: "+fluff.join(", "));
 }

 if(!spec.sources.length)
  add("EMPTY_SOURCES","report","At least one evaluated source is required");

 const tierCounts={FREE_OPEN:0,FREEMIUM_CONDITIONAL:0,PAID_RESTRICTED:0};
 const verificationCounts={VERIFIED_LIVE:0,DOCUMENTATION_REVIEWED:0,CATALOG_RECORD:0,UNVERIFIED_IN_SESSION:0};
 const seenUrls=new Set();

 for(let i=0;i<spec.sources.length;i++){
  const s=spec.sources[i],id=s?.name||"source#"+i;
  if(!s||!nonempty(s.name))add("SOURCE_NAME",id,"Source name required");
  if(!validUrl(s?.url))add("INVALID_URL",id,"Valid http/https official URL required");
  else{
   const normalized=new URL(s.url);
   normalized.hash="";
   const normUrl=JSON.stringify([normalized.href,s.product??null]);
   if(seenUrls.has(normUrl))add("DUPLICATE_URL",id,"Duplicate source URL: "+s.url);
   seenUrls.add(normUrl);
  }
  if(!VALID_TIERS.has(s?.tier))add("MISSING_ACCESS_TIER",id,"Explicit access tier or UNKNOWN required");
  else tierCounts[s.tier]=(tierCounts[s.tier]??0)+1;
  if(!VALID_ROLES.has(s?.role))add("MISSING_ROLE",id,"Explicit producer, catalog, repository, platform or API role required");
  if(!nonempty(s?.producer))add("MISSING_PRODUCER",id,"Producer or governing organization required");
  if(!nonempty(s?.subdomain))add("MISSING_SUBDOMAIN",id,"Mapped domain layer / subdomain required");
  if(!nonempty(s?.coverage))add("MISSING_COVERAGE",id,"Geographic and temporal coverage required");
  if(!nonempty(s?.data_nature))add("MISSING_DATA_NATURE",id,"Data nature (observed/telemetry/vector/official-ais/model) required");
  if(!nonempty(s?.formats))add("MISSING_FORMATS",id,"Available formats or API protocol required");
  if(!nonempty(s?.license))add("MISSING_LICENSE",id,"License or access terms required");
  if(!VALID_VERIFICATION.has(s?.verification_status))add("MISSING_VERIFICATION_STATUS",id,"Explicit verification status required");
  else verificationCounts[s.verification_status]++;
  if(!nonempty(s?.caveats))add("MISSING_CAVEATS",id,"Critical limitations or domain caveats required per source");
  if(s?.tier==="FREE_OPEN"&&typeof s?.license==="string"&&/\b(?:commercial\s+only|paid|subscription\s+required|enterprise)\b/i.test(s.license))
   add("TIER_LICENSE_MISMATCH",id,"Source labeled FREE_OPEN contradicts restrictive/paid license text");
 }

 if(tierCounts.FREE_OPEN>0&&tierCounts.FREEMIUM_CONDITIONAL===0&&tierCounts.PAID_RESTRICTED===0&&spec.free_only_scope!==true&&spec.comparison_limits_reviewed!==true)
  add("MISSING_TIER_COMPARISON","report","Include FREEMIUM_CONDITIONAL / PAID_RESTRICTED benchmarks or explicitly declare free_only_scope");

 const rhetoricAlerts=[
  ...detectRhetoricAndSyntaxAlerts(spec.methodology_text??""),
  ...detectRhetoricAndSyntaxAlerts(spec.limitations_text??""),
  ...detectRhetoricAndSyntaxAlerts(spec.summary_text??"")
 ];

 return {
  status:issues.length?"BLOCKED_RIGOR_AUDIT":"PASS_RIGOR_AUDIT",
  topic:spec.topic,
  source_count:spec.sources.length,
  subdomains_count:Array.isArray(spec.subdomains_covered)?spec.subdomains_covered.length:0,
  tier_counts:tierCounts,
  verification_counts:verificationCounts,
  issues,
  rhetoric_alerts:rhetoricAlerts,
  limitations:"Structural and epistemic rigor check of declared source report metadata; does not confirm live HTTP reachability or legal licensing accuracy."
 };
}

const GENRE_REQUIREMENTS={
 "source-report":["methodology","sources","limitations"],
 "research-paper":["abstract","introduction","methodology","results","discussion","limitations","references"],
 "thesis-chapter":["introduction","analysis","conclusion"],
 "research-proposal":["problem","objectives","methodology","feasibility","references"],
 "literature-review":["search_strategy","synthesis","gaps","references"],
 "scientific-review":["summary","major_issues","minor_issues","recommendation"],
 "book":["introduction","chapters","synthesis","references"],
 "book-chapter":["introduction","analysis","conclusion"],
 "masters-thesis":["introduction","methodology","analysis","discussion","references"],
 "doctoral-dissertation":["introduction","methodology","analysis","discussion","references"],
 "scientific-report":["objectives","methodology","results","limitations","references"],
 "technical-report":["objectives","methodology","results","limitations","references"],
 "conference-paper":["abstract","introduction","methodology","results","discussion","references"],
 "case-study":["case_description","methodology","analysis","limitations","references"],
 "systematic-review":["search_strategy","screening","appraisal","synthesis","limitations","references"]
};
export const ACADEMIC_GENRES=Object.keys(GENRE_REQUIREMENTS);

export function detectMethodologicalTraps(text){
 const body=String(text||"");
 const tl=body.toLowerCase();
 const traps=[];
 if(/(?:المناخ هو السبب الحتمي|الحتمية البيئية|الحتمية الجغرافية|environmental determinism|climate deterministically)/iu.test(tl))
  traps.push({code:"H-A22_ENVIRONMENTAL_DETERMINISM",detail:"Reject environmental determinism; replace deterministic climate/terrain causality with interactive measurable socioeconomic and physical explanations."});
 if(/(?:من بيانات المحافظة نستنتج سلوك الفرد|مغالطة بيئية|ecological fallacy|individual behavior directly from aggregate)/iu.test(tl))
  traps.push({code:"H-A03_ECOLOGICAL_FALLACY",detail:"Ecological fallacy risk: do not infer individual behavior or patient risk directly from aggregate census/areal zone correlations."});
 if(/(?:المعالم الخطية|lineaments?).*(?:صدوع مؤكدة|confirmed faults|تثبت وجود صدع)/iu.test(tl))
  traps.push({code:"G-A01_LINEAMENT_FAULT_CONFLATION",detail:"Do not report remotely sensed lineaments as confirmed geological faults without independent field/subsurface verification."});
 if(/(?:lst|درجة حرارة سطح الأرض|surface urban heat island).*(?:حرارة الهواء|حرارة الجو للمشاة|ambient air temperature|thermal comfort of pedestrians)/iu.test(tl))
  traps.push({code:"H-A18_LST_AIR_TEMP_CONFLATION",detail:"Strictly separate satellite radiometric Land Surface Temperature (LST/SUHI) from pedestrian canopy ambient air temperature (CLUHI)."});
 if(/(?:gbif|presence-only).*(?:الكثافة الحقيقية|true density|true abundance|absence proven)/iu.test(tl))
  traps.push({code:"H-A14_PRESENCE_ONLY_BIAS",detail:"Presence-only biodiversity records lack survey effort and cannot prove true population density or absolute species absence."});
 if(/(?:ndvi|ndwi|ndsi|المؤشر الطيفي).*(?:وحده يثبت|alone proves|suffices alone without calibration)/iu.test(tl))
  traps.push({code:"BR27_SINGLE_SPECTRAL_INDEX",detail:"Single spectral index alone cannot establish crop yield, flood volume, glacier mass balance, or economic mineral reserves without calibration and QA."});
 if(/(?:blindly transfer|نقل أعمى|نفس معاملات المناخ الرطب).*(?:hyper-arid|صحراوي|wadi)/iu.test(tl))
  traps.push({code:"BR17_BLIND_REGIONAL_TRANSFER",detail:"Do not blindly transfer empirical coefficients/weights calibrated in humid climates into arid/hyper-arid basins without local calibration."});
 return traps;
}

export function auditAcademicText(doc){
 if(!doc||!Object.hasOwn(GENRE_REQUIREMENTS,doc.genre)||!nonempty(doc.title)||!Array.isArray(doc.sections))
  throw Error("Valid academic genre, title and sections array required");
 const issues=[],rhetoricAlerts=[];
 const add=(code,target,detail)=>issues.push({code,target,detail,severity:"MAJOR"});

 const sectionRoles=new Set();
 let totalWords=0;
 for(const s of doc.sections){
  if(!s||!nonempty(s.heading)||!nonempty(s.body)){
   add("EMPTY_SECTION",s?.id||"section","Every academic section requires non-empty heading and body");
   continue;
  }
  if(nonempty(s.role))sectionRoles.add(s.role);
  totalWords+=s.body.trim().split(/\s+/).filter(Boolean).length;
  const fluff=detectConversationalFluff(s.body);
  if(fluff.length)add("REGISTER_FLUFF",s.id||s.heading,"Conversational or AI-cliché phrasing incompatible with academic prose: "+fluff.join(", "));
  for(const trap of detectMethodologicalTraps(s.body)){
   add(trap.code,s.id||s.heading,trap.detail);
  }
  for(const alert of detectRhetoricAndSyntaxAlerts(s.body)){
   rhetoricAlerts.push({section:s.id||s.heading,...alert});
  }
 }

 const refEntries=Array.isArray(doc.references)?doc.references.filter(nonempty):[];
 const refKey=s=>{const m=s.trim().match(/^(\[[^\]]+\])/);return m?m[1]:s.trim()};
 const refKeys=new Set(refEntries.map(refKey));
 const cited=Array.isArray(doc.citations_in_text)?doc.citations_in_text.filter(nonempty).map(refKey):[];
 const citedSet=new Set(cited);

 const approvedRoles=doc.approved_section_roles;
 if(approvedRoles!==undefined&&(!Array.isArray(approvedRoles)||!approvedRoles.length||
   approvedRoles.some(role=>!nonempty(role))||new Set(approvedRoles).size!==approvedRoles.length))throw Error("Explicit unique approved section roles required");
 for(const reqRole of approvedRoles??GENRE_REQUIREMENTS[doc.genre]){
  if(reqRole==="references"&&refEntries.length>0)continue;
  if(!sectionRoles.has(reqRole))
   add("MISSING_GENRE_SECTION",reqRole,"Required structural section role missing for genre "+doc.genre);
 }

 if(doc.genre==="research-proposal"&&sectionRoles.has("observed_results"))
  add("PROPOSAL_PREMATURE_RESULTS","observed_results","Research proposal must not report unexecuted results as observed");

 for(const c of citedSet){
  if(!refKeys.has(c))add("DANGLING_CITATION",c,"In-text citation missing from verified reference list");
 }
 for(const k of refKeys){
  if(!citedSet.has(k))add("UNCITED_REFERENCE",k,"Reference entry never cited in manuscript body");
 }

 return {
  status:issues.length?"NEEDS_REVISION":"PASS_STRUCTURAL_RIGOR",
  genre:doc.genre,
  checked_sections:doc.sections.length,
  word_count:totalWords,
  issues,
  rhetoric_alerts:rhetoricAlerts,
  limitations:"Structural academic genre, syntax/rhetoric screening, and citation reconciliation audit only; independent human linguistic and peer review remain separate."
 };
}

const GENRE_PAGE_WEIGHTS={
 "source-report":[["summary",0.12],["methodology",0.15],["sources",0.45],["limitations",0.18],["references",0.10]],
 "research-paper":[["abstract",0.07],["introduction",0.15],["methodology",0.20],["results",0.25],["discussion",0.18],["limitations",0.07],["references",0.08]],
 "thesis-chapter":[["introduction",0.15],["analysis",0.60],["conclusion",0.15],["references",0.10]],
 "research-proposal":[["problem",0.18],["objectives",0.15],["methodology",0.35],["feasibility",0.20],["references",0.12]],
 "literature-review":[["search_strategy",0.15],["synthesis",0.50],["gaps",0.20],["references",0.15]],
 "scientific-review":[["summary",0.15],["major_issues",0.45],["minor_issues",0.25],["recommendation",0.15]]
};
const GENRE_BUDGET_FALLBACKS={"book-chapter":"thesis-chapter", "conference-paper":"research-paper", "systematic-review":"literature-review"};

export function planPageBudget(spec){
 if(!spec||!Object.hasOwn(GENRE_REQUIREMENTS,spec.genre))
  throw Error("Valid academic genre required for page budget");
 const maxPages=spec.max_pages;
 if(typeof maxPages!=="number"||!Number.isFinite(maxPages)||maxPages<1||maxPages>500)
  throw Error("max_pages between 1 and 500 required");
 const lang=spec.language==="en"?"en":"ar";
 const wordsPerPage=Number.isFinite(spec.words_per_page)&&spec.words_per_page>=150&&spec.words_per_page<=800
  ?spec.words_per_page:(lang==="ar"?320:450);
 const visualCount=Number.isInteger(spec.visual_count)&&spec.visual_count>=0?spec.visual_count:0;
 const visualPages=Number.isFinite(spec.visual_pages_estimate)&&spec.visual_pages_estimate>=0
  ?spec.visual_pages_estimate:(visualCount*0.45);
 const prosePages=Math.max(0,maxPages-visualPages);
 const warnings=[];
 if(prosePages<Math.max(0.5,maxPages*0.35))
  warnings.push("RISK_OVERFLOW_VISUALS: Requested visuals occupy too much of max_pages; condense tables or move extras to appendices without truncating limitations/references");
 if(maxPages<3&&["research-paper","literature-review"].includes(spec.genre))
  warnings.push("TIGHT_BUDGET: Tight page budget for "+spec.genre+"; preserve concise evidence and full citation ledger without padding or silent omissions");

 const totalTargetWords=Math.round(prosePages*wordsPerPage);
 const weights=GENRE_PAGE_WEIGHTS[GENRE_BUDGET_FALLBACKS[spec.genre]??spec.genre]??
   GENRE_REQUIREMENTS[spec.genre].map(role=>[role,1/GENRE_REQUIREMENTS[spec.genre].length]);
 const allocations=weights.map(([role,weight])=>({
  role,
  share_percent:Math.round(weight*100),
  target_pages:Number((prosePages*weight).toFixed(2)),
  target_words:Math.max(40,Math.round(totalTargetWords*weight))
 }));

 return {
  status:warnings.length?"BUDGET_WITH_WARNINGS":"BUDGET_ALLOCATED",
  genre:spec.genre,
  language:lang,
  max_pages:maxPages,
  words_per_page_assumption:wordsPerPage,
  visual_count:visualCount,
  estimated_visual_pages:Number(visualPages.toFixed(2)),
  estimated_prose_pages:Number(prosePages.toFixed(2)),
  estimated_total_words:totalTargetWords,
  allocations,
  warnings,
  actual_rendered_pages_verified:false,
  rules:["Never pad sparse evidence to hit a page target","Never silently drop limitations or citations to fit a page cap","Measure actual rendered pages in Word/LibreOffice after assembly"]
 };
}

const LEARNABLE_ACCESS=new Set(["FULL_TEXT","USER_PROVIDED","ABSTRACT_AVAILABLE","ABSTRACT_ONLY","METADATA_ONLY"]);

export function buildSourceLearningMatrix(sources){
 if(!Array.isArray(sources)||!sources.length||sources.length>200)
  throw Error("Non-empty bounded sources array required");
 const warnings=[];
 const glossary=[],methodsObserved=[],rhetoricalPatterns=[],conflicts=[],excludedIds=[];
 let fullTextCount=0,abstractCount=0,metadataOnlyCount=0;
 const seenTerms=new Set();

 for(const s of sources){
  const sid=s?.source_id||s?.doi||s?.title;
  if(!nonempty(sid))throw Error("Each source requires source_id or title");
  const access=s.access_level;
  if(access==="UNAVAILABLE"||!LEARNABLE_ACCESS.has(access)){
   excludedIds.push(sid);
   continue;
  }
  if(access==="FULL_TEXT"||access==="USER_PROVIDED")fullTextCount++;
  else if(access==="ABSTRACT_AVAILABLE"||access==="ABSTRACT_ONLY")abstractCount++;
  else if(access==="METADATA_ONLY"){
   metadataOnlyCount++;
   warnings.push("METADATA_ONLY source "+sid+" may contribute bibliographic existence/title terms only, never unseen full-text findings");
  }

  for(const t of (Array.isArray(s.key_terms)?s.key_terms:[])){
   if(t&&nonempty(t.term)){
    const key=t.term.trim().toLowerCase();
    if(!seenTerms.has(key)){
     seenTerms.add(key);
     glossary.push({term:t.term.trim(),equivalent:nonempty(t.equivalent)?t.equivalent.trim():null,source_id:sid,access_level:access});
    }
   }
  }
  if(access!=="METADATA_ONLY"){
   for(const m of (Array.isArray(s.methods_observed)?s.methods_observed:[])){
    if(nonempty(m))methodsObserved.push({method:m.trim(),source_id:sid,access_level:access});
   }
   for(const r of (Array.isArray(s.rhetorical_moves)?s.rhetorical_moves:[])){
    if(nonempty(r))rhetoricalPatterns.push({pattern:r.trim(),source_id:sid});
   }
   for(const c of (Array.isArray(s.conflicts)?s.conflicts:[])){
    if(nonempty(c))conflicts.push({note:c.trim(),source_id:sid});
   }
  }
 }

 return {
  status:fullTextCount+abstractCount>0?"SOURCE_LEARNING_READY":"METADATA_LIMITED_ONLY",
  inspected_counts:{full_text_or_user:fullTextCount,abstract_level:abstractCount,metadata_only:metadataOnlyCount,excluded_unavailable:excludedIds.length},
  glossary,
  methods_observed:methodsObserved,
  rhetorical_patterns:rhetoricalPatterns,
  conflicts,
  excluded_ids:excludedIds,
  warnings,
  limitations:"Extracts abstract terminology, methods, and scholarly framing patterns without copying text; metadata-only items never support detailed empirical claims."
 };
}

const STANDARD_EXEMPT_ACRONYMS=new Set(["EPSG","DOI","ISBN","ISSN","PDF","DOCX","CSV","JSON","XML","URL","HTTP","HTTPS","WGS","UTM","RTL","LTR","UTF","ASCII","OCR","API","SQL","HTML","SVG","PNG","TIFF"]);

/**
 * ح08: Audit paragraph scientific function/evidence register and check that technical acronyms
 * are defined on first appearance without enforcing rigid uniform sentence length.
 */
export function auditParagraphRegisterAndAcronyms({paragraphs=[],ignore_acronyms=[]}={}){
 if(!Array.isArray(paragraphs)||!paragraphs.length)throw Error("Non-empty paragraphs array required");
 const exempt=new Set([...STANDARD_EXEMPT_ACRONYMS,...(Array.isArray(ignore_acronyms)?ignore_acronyms.map(x=>String(x).toUpperCase()):[])]);
 const firstSeen=new Map();
 const undefinedAcronyms=[];
 const registerGaps=[];

 for(const p of paragraphs){
  if(!p||!nonempty(p.id)||!nonempty(p.text))throw Error("Each paragraph requires id and text");
  if(p.core_scientific===true){
   const missing=[];
   if(!nonempty(p.paragraph_function))missing.push("paragraph_function");
   if(!nonempty(p.conclusion))missing.push("conclusion");
   if(!Array.isArray(p.evidence_refs)||!p.evidence_refs.length)missing.push("evidence_refs");
   if(missing.length)registerGaps.push({paragraph_id:p.id,missing});
  }
  const matches=[...p.text.matchAll(/\b([A-Z]{3,8})\b/g)];
  for(const m of matches){
   const acr=m[1];
   if(exempt.has(acr)||firstSeen.has(acr))continue;
   const idx=m.index??0;
   const before=p.text.slice(Math.max(0,idx-120),idx);
   const after=p.text.slice(idx+acr.length,Math.min(p.text.length,idx+acr.length+120));
   const definedBefore=/[\p{L}]{3,}\s+[\p{L}]{2,}[^()]{0,60}\(\s*$/u.test(before);
   const definedAfter=/^\s*(?:\)|[:：\-–—]\s*[\p{L}]{3,}|\(\s*[\p{L}]{3,})/u.test(after)&&/\(/.test(p.text.slice(Math.max(0,idx-2),idx+acr.length+4));
   const defined=definedBefore||definedAfter;
   firstSeen.set(acr,{paragraph_id:p.id,defined});
   if(!defined)undefinedAcronyms.push({acronym:acr,first_paragraph_id:p.id});
  }
 }

 return {
  schema_version:"1.0",
  status:(registerGaps.length||undefinedAcronyms.length)?"REVIEW_REQUIRED":"REGISTER_AND_ACRONYMS_OK",
  paragraphs_checked:paragraphs.length,
  acronyms_tracked:firstSeen.size,
  undefined_first_use_acronyms:undefinedAcronyms,
  register_gaps:registerGaps,
  limitations:"Heuristic acronym first-definition and paragraph-register audit; domain editor review remains authoritative.",
 };
}

/**
 * ح08: Strictly distinguish D0 (skip diacritization, preserve existing marks) from REMOVE (explicitly strip diacritics).
 */
export function classifyDiacritizationAction({display_mode="D0",operation=null}={}){
 const mode=String(display_mode||"D0").toUpperCase();
 const op=operation?String(operation).toUpperCase():null;
 if(op==="REMOVE"){
  return {action:"STRIP_ALL_DIACRITICS",display_mode:"D0",operation:"REMOVE",modifies_existing_marks:true,requires_explicit_authorization:true};
 }
 if(mode==="D0"&&(!op||op==="NONE"||op==="SKIP")){
  return {action:"SKIP_DIACRITIZATION",display_mode:"D0",operation:"NONE",modifies_existing_marks:false,requires_explicit_authorization:false};
 }
 return {action:"APPLY_OR_REVIEW_DIACRITIZATION",display_mode:mode,operation:op||"ADD",modifies_existing_marks:op==="CORRECT",requires_explicit_authorization:true};
}
