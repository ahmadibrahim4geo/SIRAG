import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {auditSourceReport,auditAcademicText,detectRhetoricAndSyntaxAlerts,planPageBudget,buildSourceLearningMatrix} from "../../scripts/academic_rigor.mjs";

test("academic style screens a calque with an intervening subject without an automatic replacement",()=>{
 const rule=alerts=>alerts.find(alert=>alert.code==="AR_CALQUE_PLAYS_ROLE");
 const hit=rule(detectRhetoricAndSyntaxAlerts("يلعب الغطاء النباتي دورا محوريا في المنطقة."));
 assert.equal(hit.classification,"STYLE_SUGGESTION");
 assert.equal(hit.proposed_edits,undefined);
 assert.equal(rule(detectRhetoricAndSyntaxAlerts("يسهم الغطاء النباتي في تثبيت التربة.")),undefined);
 assert.equal(rule(detectRhetoricAndSyntaxAlerts("ورد «يلعب الغطاء النباتي دورا محوريا» في الاقتباس.")),undefined);
});
import {operations} from "../../scripts/operation_registry.mjs";

test("Arabic alerts report only the unprotected target and preserve valid antecedents", () => {
 const text="ورد «لن يفحصون» اقتباسًا. ولن يفحصون السجل. أرفقت ملخص الدراسة الذي تناولته في المناقشة. من الباحثون المشاركون؟";
 const alerts=detectRhetoricAndSyntaxAlerts(text).filter(alert=>alert.category==="grammar");
 assert.equal(alerts.length,1);
 assert.equal(alerts[0].code,"AR_FIVE_VERBS_PLURAL_NUN");
 assert.deepEqual(alerts[0].matches,["يفحصون"]);
 assert.equal(alerts[0].proposed_edits[0].replacement,"يفحصوا");
});

test("Arabic correction candidates keep exact offsets and preserve attached pronouns",()=>{
 const text="🔎 كتب الباحث «لن يراجعونها». لن يراجعونها، ولم يفحصواها، وكي تراجعين نقترح العينة. لن يراجعو الجداول. پلان لن يفحصوا. پلانلن يراجعونها.";
 const candidates=detectRhetoricAndSyntaxAlerts(text).flatMap(alert=>{
  if(!alert.proposed_edits)return [];
  assert.equal(alert.offset_unit,"utf16");
  return alert.proposed_edits.map(edit=>({category:alert.category,...edit}));
 });
 assert.deepEqual(candidates.map(({category,original,replacement})=>[category,original,replacement]),[
  ["grammar","يراجعونها","يراجعوها"],["grammar","تراجعين","تراجعي"],
  ["spelling","يراجعو","يراجعوا"],["spelling","يفحصواها","يفحصوها"]
 ]);
 for(const {start,end,original} of candidates)assert.equal(text.slice(start,end),original);
});
test("Arabic syntax preserves accepted dual and plural forms and locates the scoped corrections",()=>{
 const text="🔎 بحثنا العلاقة بَيْنَ متغيِّران. لم يدرسون العينة. لَمْ يَدرُسون العينة. بيّن متغيّران الفرق. لم يدرسوا العينة. كتب «لم يدرسون».";
 const alerts=detectRhetoricAndSyntaxAlerts(text);
 assert.equal(alerts.find(alert=>alert.code==="AR_DUAL_BAYNA_VARIABLE").rule_reference.source_id,"AR07");
 assert.match(alerts.find(alert=>alert.code==="AR_FIVE_VERBS_PLURAL_NUN").rule_reference.locator,/الجزم/u);
 const edits=alerts
  .flatMap(alert=>alert.category==="grammar"?alert.proposed_edits??[]:[])
  .sort((a,b)=>a.start-b.start);
 assert.deepEqual(edits.map(({original,replacement})=>[original,replacement]),[
  ["متغيِّران","متغيِّرين"],["يدرسون","يدرسوا"],["يَدرُسون","يَدرُسوا"]
 ]);
 for(const {start,end,original} of edits)assert.equal(text.slice(start,end),original);
});
test("local academic knowledge only returns reviewed sources allowed by the query",()=>{
 const query=JSON.parse(readFileSync(new URL("../../examples/v41-academic-knowledge-query.json",import.meta.url),"utf8"));
 const result=operations.knowledgeLookup(query);
 assert.equal(result.status,"CONTEXTUAL_CANDIDATES");
 assert.equal(result.auto_apply,false);
 const ruleIds=result.rules.map(rule=>rule.rule_id);
 assert.ok(ruleIds.includes("AR_DUAL_BAYNA_VARIABLE"));
 assert.ok(ruleIds.includes("AR_KILA_PRONOUN_OBLIQUE"));
 assert.ok(result.rules.every(rule=>rule.source_locator.source_id==="AR07"));
 assert.match(result.rules.find(rule=>rule.rule_id==="AR_DUAL_BAYNA_VARIABLE").accepted_variants[0],/بيّن/u);
 assert.equal(operations.knowledgeLookup({...query,permitted_source_ids:[]}).status,"NO_MATCH");
 assert.equal(operations.knowledgeLookup({...query,language:"en"}).status,"NO_MATCH");
 assert.throws(()=>operations.knowledgeLookup({...query,permitted_source_ids:null}),/permitted source IDs/);
 assert.equal(operations.knowledgeLookup({...query,researcher_profile_ref:"private"}).coverage_gaps.length,1);
});
test("scarcity wording triggers evidence review without a language replacement",()=>{
 const example=JSON.parse(readFileSync(new URL("../../examples/v41-claim-strength.json",import.meta.url),"utf8"));
 const alerts=detectRhetoricAndSyntaxAlerts(example.claim);
 const rarity=alerts.find(alert=>alert.code==="AR_LITERATURE_SCARCITY");
 assert.equal(rarity.classification,"SCIENTIFIC_REVIEW");
 assert.equal(rarity.proposed_edits,undefined);
 assert.equal(detectRhetoricAndSyntaxAlerts("ورد في المسودة «لم تُدرس هذه الظاهرة إلا نادرًا».").some(alert=>alert.code===rarity.code),false);
 const preflight=operations.claimStrength(example);
 assert.equal(preflight.status,"REVIEW_REQUIRED");
 assert.equal(preflight.search_coverage.completed_sources,0);
 assert.equal(preflight.support_established,false);
 assert.equal(preflight.auto_apply,false);
 assert.ok(preflight.issues.includes("SCREENED_CORPUS_REQUIRED"));
 assert.ok(preflight.issues.includes("SEARCH_COVERAGE_INCOMPLETE"));
});
test("certainty checks preserve documented findings and flag stronger unsupported inferences",()=>{
 const base={claim:"A synthetic study observed a difference.",scope:"Synthetic sample",evidence_state:"reviewed",evidence_locator:"Fixture table 1"};
 const observed=operations.claimStrength({...base,form:"sample-result"});
 assert.equal(observed.status,"DECLARATIONS_READY_FOR_SEMANTIC_REVIEW");
 assert.deepEqual(observed.issues,[]);
 assert.deepEqual(operations.claimStrength({...base,form:"causal-effect"}).issues,["CAUSAL_IDENTIFICATION_REVIEW_REQUIRED"]);
 assert.deepEqual(operations.claimStrength({...base,form:"effect-importance",effect:{p_value:0.01}}).issues,["EFFECT_MAGNITUDE_AND_CONTEXT_REQUIRED"]);
 assert.deepEqual(operations.claimStrength({...base,form:"absence"}).issues,["DETECTION_LIMITS_REQUIRED"]);
});
test("Arabic phrase frames match purpose, section, evidence state and authorized source",()=>{
 const query={query_id:"phrase-fixture",language:"ar-EG",section:"discussion",
  rhetorical_function:"propose-explanation",claim_form:"possible-explanation",
  evidence_state:"partial",permitted_source_ids:["WR02"]};
 const result=operations.knowledgeLookup(query);
 assert.deepEqual(result.phrase_frames.map(frame=>frame.frame_id),["AR-PF-POSSIBLE-MECHANISM"]);
 assert.equal(result.phrase_frames[0].variants.length,2);
 assert.equal(result.phrase_frames[0].source_locator.source_id,"WR02");
 assert.equal(result.auto_apply,false);
 for(const change of [{section:"results"},{evidence_state:"none"},{claim_form:"causal-effect"},{permitted_source_ids:[]}]){
  assert.equal(operations.knowledgeLookup({...query,...change}).status,"NO_MATCH");
 }
});

test("reference-guidance-source-scope",()=>{
 const rows=readFileSync(new URL("../../knowledge/arabic-academic/sources/extraction-ledger.jsonl",import.meta.url),"utf8")
  .trim().split(/\r?\n/u).map(line=>JSON.parse(line));
 const registry=JSON.parse(readFileSync(new URL("../../knowledge/arabic-academic/sources/source-registry.json",import.meta.url),"utf8"));
 const registeredIds=new Set(registry.sources.map(source=>source.source_id));
 const reviewed=rows.filter(row=>row.review_state==="REVIEWED_GUIDANCE");
 const ruleIds=new Set();
 assert.ok(reviewed.length>=26);
 for(const row of reviewed){
  assert.ok(registeredIds.has(row.source_id),row.extraction_id);
  assert.ok(!ruleIds.has(row.rule_id),row.rule_id);
  ruleIds.add(row.rule_id);
  assert.match(row.source_url,/^https:\/\//u);
  assert.ok(row.source_locator && row.source_language && row.rights_state && row.reviewed_on);
  assert.ok(row.evidence_note && row.own_example && row.counterexample);
  assert.notEqual(row.own_example,row.counterexample);
  assert.equal(row.access_state,"SECTION_REVIEWED");
  assert.equal(row.allowed_use,"REFERENCE_AND_ORIGINAL_NOTES_ONLY");
  assert.ok(row.test_ids.includes("reference-guidance-source-scope"));

  const query={query_id:row.extraction_id,language:row.language==="ar"?"ar-EG":"en-GB",
   rhetorical_function:row.rhetorical_function,section:row.sections?.[0],research_design:row.research_design,
   permitted_source_ids:[row.source_id]};
  for(const lookup of [operations.knowledgeLookup,operations.knowledgeQuery]){
   const result=lookup(query);
   const match=result.reference_guidance.find(card=>card.rule_id===row.rule_id);
   assert.equal(result.status,"CONTEXTUAL_CANDIDATES",row.rule_id);
   assert.deepEqual(result.coverage_gaps,[],row.rule_id);
   assert.equal(match?.source_locator.url,row.source_url,row.rule_id);
   assert.equal(match?.counterexample,row.counterexample,row.rule_id);
   assert.equal(match?.auto_apply,false,row.rule_id);
   assert.ok(result.reference_guidance.every(card=>card.source_locator.source_id===row.source_id));
   const excluded=[{permitted_source_ids:[]},{language:"fr-FR"},{rhetorical_function:"out-of-scope"}];
   if(row.sections) excluded.push({section:"appendix"});
   if(row.research_design) excluded.push({research_design:undefined},{research_design:"experimental"});
   for(const change of excluded){
    assert.equal(lookup({...query,...change}).reference_guidance.length,0,row.rule_id);
   }
  }
 }
 const legacy=operations.knowledgeLookup({query_id:"legacy",language:"ar",rhetorical_function:"review-syntax",permitted_source_ids:["AR07"]});
 assert.deepEqual(legacy.reference_guidance,[]);
});

test("Combined reference guidance is scoped to the reported study design",()=>{
 const baseQuery={language:"ar-EG",section:"methods",rhetorical_function:"report-methods",permitted_source_ids:["WR11","WR12"]};
 const crossSectional=operations.knowledgeQuery({...baseQuery,research_design:"cross-sectional"});
 const systematic=operations.knowledgeQuery({...baseQuery,research_design:"systematic-review"});
 assert.deepEqual(crossSectional.reference_guidance.map(card=>card.rule_id),["REF-AR-STROBE-MEASUREMENT"]);
 assert.deepEqual(systematic.reference_guidance.map(card=>card.rule_id),["REF-AR-PRISMA-REPRODUCIBLE-SEARCH"]);
 assert.deepEqual(operations.knowledgeQuery(baseQuery).reference_guidance,[]);
});

test("Real academic model readings are traceable and metadata remains discovery-only",()=>{
 const root=new URL("../../knowledge/arabic-academic/model-bank/",import.meta.url);
 const index=JSON.parse(readFileSync(new URL("research-model-index.json",root),"utf8"));
 const {readings}=JSON.parse(readFileSync(new URL("research-model-readings.json",root),"utf8"));
 const models=new Map(index.records.map(record=>[record.bibliographic_id,record]));
 const byQuery=new Map(index.queries.map(query=>[query.query_id,query]));
 assert.equal(models.size,index.records.length);
 assert.ok(models.size>=100);
 assert.ok(readings.length>=30);
 assert.deepEqual(new Set(index.records.map(record=>record.document_type)),new Set(["journal-article","dissertation","report","conference-paper"]));
 assert.ok(index.records.some(record=>record.language==="ar"));
 assert.ok(index.records.some(record=>record.language==="en"));
 assert.ok(index.records.every(record=>record.authors.length && /^https:\/\//u.test(record.url)));
 for(const record of index.records.filter(entry=>entry.access==="METADATA_ONLY")){
  assert.equal(record.rights,"NOT_REVIEWED");
  assert.ok(byQuery.get(record.discovery_query)?.selected_ranks.includes(record.index_rank));
 }
 assert.deepEqual(new Set(readings.map(reading=>reading.bibliographic_id)),
  new Set(index.records.filter(record=>record.access==="SECTION_REVIEWED").map(record=>record.bibliographic_id)));
 assert.equal(new Set(readings.map(reading=>reading.bibliographic_id)).size,readings.length);
 for(const reading of readings){
  assert.equal(reading.access,"SECTION_REVIEWED");
  assert.equal(reading.allowed_storage,"REFERENCE_AND_ORIGINAL_NOTES_ONLY");
  assert.equal(reading.auto_apply,false);
  assert.match(reading.url,/^https:\/\//u);
  assert.ok(reading.locator && reading.evidence && reading.weaknesses && reading.counterexample);
  assert.ok(reading.structure.length>1);
 }
});

test("research model lookup respects source access, language, section and authorization",()=>{
 const query={language:"ar",section:"methods",include_research_models:true,
  model_source_language:"en-GB",permitted_source_ids:["whiterose:25138","10.53989/bu.ga.v13i1.10"]};
 const result=operations.knowledgeQuery(query);
 assert.equal(result.status,"CONTEXTUAL_CANDIDATES");
 assert.deepEqual(result.research_models.map(model=>model.bibliographic_id),["whiterose:25138"]);
 assert.equal(result.research_models[0].auto_apply,false);
 assert.deepEqual(operations.knowledgeQuery({...query,section:"abstract"}).research_models,[]);
 assert.deepEqual(operations.knowledgeQuery({...query,model_source_language:"ar"}).research_models,[]);
});

test("aviation gold-standard source report passes rigor audit",()=>{
 const sample=JSON.parse(readFileSync(new URL("../../examples/aviation-source-report-sample.json",import.meta.url),"utf8"));
 const res=auditSourceReport(sample);
 assert.equal(res.status,"PASS_RIGOR_AUDIT");
 assert.equal(res.tier_counts.FREE_OPEN,4);
 assert.equal(res.tier_counts.FREEMIUM_CONDITIONAL,3);
 assert.equal(res.tier_counts.PAID_RESTRICTED,1);
 assert.deepEqual(res.issues,[]);
});

test("source report audit blocks fluff, single-layer omission, and mislabeled tier",()=>{
 const bad={
  topic:"مصادر الطيران",
  subdomains_covered:["مطارات فقط"],
  methodology_text:"بالتأكيد! إليك قائمة رائعة بالمواقع.",
  limitations_text:"",
  sources:[{name:"Commercial API",url:"not-a-url",tier:"FREE_OPEN",role:"PRODUCER",producer:"X",subdomain:"Airports",coverage:"Global",data_nature:"API",formats:"JSON",license:"Commercial only paid subscription required",verification_status:"VERIFIED_LIVE",caveats:"None"}]
 };
 const res=auditSourceReport(bad);
 assert.equal(res.status,"BLOCKED_RIGOR_AUDIT");
 const codes=res.issues.map(x=>x.code);
 assert.ok(codes.includes("DOMAIN_DECOMPOSITION"));
 assert.ok(codes.includes("CONVERSATIONAL_FLUFF"));
 assert.ok(codes.includes("MISSING_LIMITATIONS"));
 assert.ok(codes.includes("INVALID_URL"));
 assert.ok(codes.includes("TIER_LICENSE_MISMATCH"));
});

test("academic text audit validates genre structure and detects fluff or dangling citations",()=>{
 const good={
  genre:"source-report",
  title:"تقرير علمي لتقييم مصادر البيانات الجغرافية لقطاع الطيران",
  sections:[
   {id:"s1",role:"methodology",heading:"1. منهجية التفكيك والتصنيف",body:"اعتمد التقرير على تفكيك قطاع الطيران إلى خمس طبقات مكانية وفحص التراخيص الموثقة."},
   {id:"s2",role:"sources",heading:"2. تحليل المصادر حسب مستوى الإتاحة",body:"تُظهر النتائج تفوق قاعدة OurAirports في تغطية المدارج المفتوحة [1]."},
   {id:"s3",role:"limitations",heading:"3. القيود العلمية والفجوات",body:"لا تغني المصادر المجتمعية عن دورات AIRAC الرسمية الصادرة عن هيئات الطيران المدني."}
  ],
  citations_in_text:["[1]"],
  references:["[1]"]
 };
 assert.equal(auditAcademicText(good).status,"PASS_STRUCTURAL_RIGOR");

 const bad={
  ...good,
  sections:[{id:"s1",role:"methodology",heading:"مقدمة",body:"Sure! Here is a game-changer overview [2]."}],
  citations_in_text:["[2]"],
  references:["[1]"]
 };
 const badRes=auditAcademicText(bad);
 assert.equal(badRes.status,"NEEDS_REVISION");
 assert.ok(badRes.issues.some(i=>i.code==="REGISTER_FLUFF"));
 assert.ok(badRes.issues.some(i=>i.code==="DANGLING_CITATION"));
 assert.ok(badRes.issues.some(i=>i.code==="UNCITED_REFERENCE"));
 assert.ok(badRes.issues.some(i=>i.code==="MISSING_GENRE_SECTION"));
});

test("syntax, morphology, calque, and foreign grammar screening alerts",()=>{
 const arSample="في ضوء حقيقة أن المناخ يلعب دورًا محوريًا، تراوح المتوسط بين 10 إلى 20 ملم وأثر على الغطاء وساهم في التصحر، وقد دُرس من قِبل الباحثين.";
 const arCodes=detectRhetoricAndSyntaxAlerts(arSample).map(x=>x.code);
 assert.ok(arCodes.includes("AR_CALQUE_IN_LIGHT_OF_FACT"));
 assert.ok(arCodes.includes("AR_CALQUE_PLAYS_ROLE"));
 assert.ok(arCodes.includes("AR_CALQUE_BY_PASSIVE"));
 assert.ok(arCodes.includes("AR_PREPOSITION_TARAAWAH"));
 assert.ok(arCodes.includes("AR_PREPOSITION_ATHTHAR_ALA"));
 assert.ok(arCodes.includes("AR_VERB_SAAHAMA"));

 const enSample="This dataset plays a pivotal role in the tapestry of geography. Needless to say, it is worth noting that moreover, moreover, moreover.";
 const enCodes=detectRhetoricAndSyntaxAlerts(enSample).map(x=>x.code);
 assert.ok(enCodes.includes("EN_AI_CLICHE_PIVOTAL"));
 assert.ok(enCodes.includes("EN_AI_CLICHE_TAPESTRY"));
 assert.ok(enCodes.includes("EN_FILLER_WORTH_NOTING"));
 assert.ok(enCodes.includes("EN_FILLER_NEEDLESS"));
 assert.ok(enCodes.includes("EN_REPETITIVE_CONNECTOR"));
});

test("page budget allocation and overflow guard",()=>{
 const ok=planPageBudget({genre:"research-paper",max_pages:8,language:"ar",visual_count:2});
 assert.equal(ok.status,"BUDGET_ALLOCATED");
 assert.equal(ok.actual_rendered_pages_verified,false);
 assert.ok(ok.allocations.some(a=>a.role==="methodology"&&a.target_words>0));

 const tight=planPageBudget({genre:"research-paper",max_pages:2,language:"ar",visual_count:3});
 assert.equal(tight.status,"BUDGET_WITH_WARNINGS");
 assert.ok(tight.warnings.some(w=>w.startsWith("RISK_OVERFLOW_VISUALS")));
});

test("source learning matrix blocks UNAVAILABLE and isolates METADATA_ONLY",()=>{
 const res=buildSourceLearningMatrix([
  {source_id:"S1",access_level:"FULL_TEXT",key_terms:[{term:"إقليم معلومات الطيران",equivalent:"FIR"}],methods_observed:["Network graph analysis"],rhetorical_moves:["Hedging spatial coverage limits"]},
  {source_id:"S2",access_level:"METADATA_ONLY",key_terms:[{term:"UV Index",equivalent:"مؤشر الأشعة فوق البنفسجية"}],methods_observed:["Should NOT be extracted as full-text method"]},
  {source_id:"S3",access_level:"UNAVAILABLE",key_terms:[{term:"Hidden"}]}
 ]);
 assert.equal(res.status,"SOURCE_LEARNING_READY");
 assert.equal(res.inspected_counts.full_text_or_user,1);
 assert.equal(res.inspected_counts.metadata_only,1);
 assert.equal(res.inspected_counts.excluded_unavailable,1);
 assert.deepEqual(res.excluded_ids,["S3"]);
 assert.equal(res.methods_observed.length,1);
 assert.ok(res.warnings.some(w=>w.includes("METADATA_ONLY")));
});

test("phase 3 institute paper fixture passes structural rigor with zero alerts",()=>{
 const paper=JSON.parse(readFileSync(new URL("../../examples/phase3-institute-paper-fixture.json",import.meta.url),"utf8"));
 const res=auditAcademicText(paper);
 assert.equal(res.status,"PASS_STRUCTURAL_RIGOR");
 assert.deepEqual(res.issues,[]);
 assert.deepEqual(res.rhetoric_alerts,[]);
});
