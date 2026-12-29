import {allowAction} from "../../scripts/core.mjs";
import {validateScopeV10} from "../scope-contracts/policy-v10.mjs";
import {validatePermissionOverlay} from "../scope-contracts/delegation-v10.mjs";
import {describeSelectedSkillArchitecture} from "./skill-architecture.mjs";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { evaluateComputeTier, selectModulesForIntent, prepareContextPayload } from "../capability-discovery/select.mjs";
import {
  CANONICAL_PERSONAS_REGISTRY,
  DIRECT_SKILL_SHORTCUTS_REGISTRY,
  UNIFIED_GEO_DATA_WORKBENCH,
  autoSelectModeForResearcher,
  buildStrictIntakeProtocol,
  compileActivationLedger,
  detectInvocationCommand,
  renderModeLauncher,
  renderSkillMenu,
  resolveUnifiedGeoDataWorkbench,
} from "./skill-control-plane.mjs";

const ROUTER_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
let cachedDomainReg = null;
let cachedGeoTracks = null;
function getDomainRegistry() {
  if (!cachedDomainReg) {
    cachedDomainReg = JSON.parse(readFileSync(path.join(ROUTER_ROOT, "knowledge/domains/domain-registry.json"), "utf8"));
  }
  return cachedDomainReg;
}
function getGeoTracks() {
  if (!cachedGeoTracks) {
    cachedGeoTracks = JSON.parse(readFileSync(path.join(ROUTER_ROOT, "knowledge/geoscience/tracks.json"), "utf8"));
  }
  return cachedGeoTracks;
}

const routing={
  "research-creation": [
    "scientific-document-architecture",
    "scientific-report-production",
    "thesis-dissertation-structure",
    "academic-document-quality-assurance",
    "research-planning",
    "research-feasibility",
    "scientific-writing",
    "scientific-review",
    "research-reproducibility"
  ],
  "research-assistant": [
    "research-planning"
  ],
  "research-planning": [
    "research-planning",
    "research-feasibility"
  ],
  "academic-writing": [
    "scientific-writing"
  ],
  "literature-review": [
    "literature-review",
    "research-gap-detection"
  ],
  "source-discovery": [
    "source-verification"
  ],
  "reference-verification": [
    "source-verification",
    "claim-evidence-verification"
  ],
  "data-discovery": [
    "data-source-discovery"
  ],
  "local-data-inspection": [
    "local-geospatial-data-discovery",
    "geospatial-data-inspection",
    "scientific-data-quality"
  ],
  "proofreading": [
    "arabic-proofreading",
    "english-proofreading"
  ],
  "academic-editing": [
    "scientific-writing",
    "academic-writing-authenticity"
  ],
  "content-reduction": [
    "scientific-review",
    "academic-writing-authenticity",
    "thesis-dissertation-structure"
  ],
  "similarity": [
    "academic-writing-authenticity",
    "source-verification",
    "claim-evidence-verification"
  ],
  "scientific-review": [
    "scientific-review"
  ],
  "peer-review-simulation": [
    "peer-review"
  ],
  "contradiction-detection": [
    "contradiction-detection",
    "thesis-consistency"
  ],
  "statistical-review": [
    "statistical-analysis",
    "equation-validation"
  ],
  "geographic-analysis": [
    "geographic-analysis"
  ],
  "spatial-analysis-execution": [
    "spatial-methodology-discovery",
    "geospatial-engine-selection",
    "spatial-analysis",
    "geospatial-analysis-review",
    "research-tool-generation"
  ],
  "map-analysis": [
    "map-analysis"
  ],
  "map-production": [
    "scientific-cartography",
    "cartographic-color-science",
    "cartographic-symbolization",
    "scientific-map-production",
    "cartographic-quality-assurance"
  ],
  "table-analysis": [
    "table-analysis"
  ],
  "chart-analysis": [
    "chart-analysis"
  ],
  "comparative-analysis": [
    "geographic-analysis",
    "table-analysis"
  ],
  "style-learning": [
    "writing-style-learning"
  ],
  "academic-translation": [
    "academic-translation"
  ],
  "arabic-diacritization": [
    "arabic-diacritization"
  ],
  "document-formatting": [
    "document-production",
    "scientific-document-architecture",
    "academic-document-indexing",
    "academic-document-quality-assurance"
  ],
  "publication-preparation": [
    "academic-document-quality-assurance",
    "academic-document-indexing",
    "publication-ethics",
    "document-production",
    "reviewer-response"
  ],
  "field-research": [
    "field-research"
  ],
  "research-defense": [
    "research-defense"
  ],
  "reproducibility": [
    "research-reproducibility",
    "research-tool-generation"
  ]
};
export function resolveRoute(mode,locale){if(!Object.hasOwn(routing,mode))throw Error("Unknown mode; do not silently expand scope");const chosen=routing[mode];if(mode==="proofreading"){if(!locale)return chosen;let lang;try{lang=Intl.getCanonicalLocales(locale)[0].split("-")[0]}catch{throw Error("Invalid locale")};return lang==="ar"?["arabic-proofreading"]:lang==="en"?["english-proofreading"]:["academic-translation"];}if(["research-creation","document-formatting","publication-preparation"].includes(mode)&&locale){let lang;try{lang=Intl.getCanonicalLocales(locale)[0].split("-")[0]}catch{throw Error("Invalid locale")};if(lang==="ar")return [...chosen,"arabic-academic-formatting"];}return [...chosen]}

const GRI_LOGICAL_ROLE_RULES=[
 ["geo-data-specialist",/(?:جرد|فحص|مجلد|بيانات|شيب فايل|راستر|shapefile|\.prj|stac|مصادر|inventory|folder|discover|dataset|gpkg|gdb|ourairports|gbif|macrostrat|geonames|pleiades|capmas)/iu],
 ["geo-database-specialist",/(?:gdb|mdb|geopackage|sql|join|تعداد|ربط|schema|personal gdb|postgis|geosciml|gems|borehole)/iu],
 ["gis-analyst",/(?:كثافة|ملاءمة|نطاق|slope|watershed|hydro|انحدار|buffer|clip|سيول|arcmap|qgis|arcgis pro|spatial analysis|2sfca|isochrone|خط الساحل|صدوع|فوالق|طباقية|تضاريس|خطر انزلاق)/iu],
 ["remote-sensing-specialist",/(?:فضائي|ndvi|ndsi|vci|vhi|lst|suhi|landsat|sentinel|استشعار|سحب|qa mask|spectral|sar|insar|تغير خط الساحل|حرارة السطح)/iu],
 ["spatial-statistics-specialist",/(?:moran|gwr|kriging|idw|gi\*|hotspot|إحصاء مكاني|الارتباط الذاتي|maup|ecological fallacy|grim|p-value|smr|empirical bayes|lq|hhi|huff|dissimilarity|shannon)/iu],
 ["scientific-cartographer",/(?:خريطة|خرائط|أطلس|كوروبليث|map|atlas|choropleth|palette|legend|المفتاح|المقياس|قطاع جيولوجي|عمود طباقي|cross section)/iu],
 ["geo-quality-auditor",/(?:افحص|تأكد|audit|maup|crs|إسقاط|cross-validation|qa|reproducib|manifest|execution_guide|lat vs msl|airac|environmental determinism|gadm|wdpa)/iu]
];

const COLLOQUIAL_DOMAIN_HINTS=[
 ["DP-01",/(?:مستشفيات|عيادات|أمراض|مرضى|الوبائ|تطعيم|وفيات|رعاية صحية)/iu],
 ["DP-02",/(?:انتخاب|دوائر انتخابية|حدود سياسية|متنازع|مياه إقليمية|منطقة اقتصادية خالصة|ترسيم)/iu],
 ["DP-03",/(?:مصانع|توطن صناع|تجارة|طاقة شمسية|طاقة رياح|مولات|سلاسل إمداد|ناتج محلي)/iu],
 ["DP-04",/(?:محاصيل|قمح|زراعة|أرض زراعية|زحف عمران|ري المحاصيل|أمن غذائ)/iu],
 ["DP-05",/(?:شاطئ|شواطئ|ساحل|تآكل الساحل|أعماق بحر|مد وجزر|محيطات|موانئ بحرية)/iu],
 ["DP-06",/(?:محميات|طيور|كائنات حية|تنوع حيوي|غابات|مواطن طبيعية|انقراض)/iu],
 ["DP-07",/(?:سياحة|آثار|معبد|أهرامات|مواقع أثرية|طاقة استيعابية|تراث)/iu],
 ["DP-08",/(?:خريطة تاريخية|خرائط قديمة|تعداد قديم|تاريخية|توبونيميا|أسماء الأماكن قديما)/iu],
 ["DP-09",/(?:عزل سكني|عدالة مكانية|أحياء فقيرة|جزيرة حرارية|حرارة سطح|خدمات حضرية|عمران)/iu],
 ["DP-10",/(?:مواصلات|زحمة|طرق|طيران|مطارات|مجال جوي|قطار|صحراء|تصحر|جفاف|ثلوج|جليد|حتمية بيئية)/iu]
];

function matchLazyPacksAndTracks(normedText){
 const packs=[];
 for(const p of (getDomainRegistry().packs||[])){
  const kws=[...(p.routing_keywords_ar||[]),...(p.routing_keywords_en||[])];
  if(kws.some(k=>k&&normedText.includes(normPrompt(k))))packs.push(p.pack_id);
 }
 for(const [pid,re] of COLLOQUIAL_DOMAIN_HINTS){
  if(!packs.includes(pid)&&re.test(normedText))packs.push(pid);
 }
 const tracks=[];
 const trackMatchers=[
  ["G-01",/(?:معدن|معادن|بلورات|كوارتز|كالسيت|موهس|mineral|crystal)/iu],
  ["G-02",/(?:صخور|صخر|ناري|رسوبي|متحول|بتروغرافيا|جرانيت|بازلت|petrol|igneous|limestone|sandstone)/iu],
  ["G-03",/(?:صدع|فالق|صدوع|فوالق|طية|طيات|تكتونية|مضرب|ميل|fault|fold|tectonic|strike|dip)/iu],
  ["G-04",/(?:طباقية|تكوين جيولوجي|تكوين|عمود طباقي|تأريخ إشعاعي|stratigraph|gssp|chronostrat)/iu],
  ["G-05",/(?:رسوبيات|سحنة|أحواض رسوبية|حبيبات|sediment|facies|basin)/iu],
  ["G-06",/(?:حفريات|أحافير|حفرية مرشدة|fossil|paleontol)/iu],
  ["G-07",/(?:خام|تمعدن|احتياطي معدني|بترول|خزان بترول|ore|prospectiv|petroleum)/iu],
  ["G-08",/(?:جيولوجيا هندسية|جيوتقنية|ثقب حفر|بئر|مؤشر جودة الصخور|rqd|borehole|geotech)/iu],
  ["G-09",/(?:هيدروجيولوجيا|خزان جوفي|مياه جوفية|نفاذية|بئر ارتوازي|aquifer|hydrogeol)/iu],
  ["G-10",/(?:جيوفيزياء|زلزال|جاذبية|مغناطيسية|كهربية|رادار اختراق|seismic|resistivity|gpr|gravity)/iu],
  ["G-11",/(?:جيوكيمياء|نظائر|عناصر نزرة|حد الكشف|geochem|xrd|xrf|icp-ms|lod)/iu],
  ["G-12",/(?:انزلاق أرضي|هبوط أرضي|براكين|زلازل|كارست|landslide|sinkhole|volcan)/iu],
  ["G-13",/(?:رباعي|مصطبة بحرية|مروحة فيضية|quaternary|alluvial fan|terrace)/iu],
  ["G-14",/(?:geosciml|gems|(?:ال)?معالم\s*(?:ال)?خطية|lineament|طيف|3d geological)/iu]
 ];
 for(const [tid,re] of trackMatchers){
  if(re.test(normedText))tracks.push(tid);
 }
 return {packs,tracks};
}

function normPrompt(text){
 return String(text||"")
  .replace(/[\u064b-\u065f\u0670]/gu,"")
  .replace(/[أإآ]/gu,"ا")
  .toLowerCase();
}

function detectDeliverableProfile(raw, p) {
  const has = (rx) => rx.test(p) || rx.test(raw);
  const profiles = [];
  if (has(/(?:اكتب|حط|ضع|اضف|اعرض).*(?:التصحيح|البديل|الصياغ[ةه]\s+المقترح[ةه]|التحسين).*(?:تحت|اسفل).*(?:احمر|الاحمر)|(?:تحته|تحتها|اسفله|اسفلها)\s+بالاحمر|annotated[-_\s]full[-_\s]copy|red\s+below\s+original/iu)) {
    profiles.push("annotated-full-copy");
  }
  if (has(/(?:علم|علّم|لون|لوّن|ميز|ميّز|اظهر)\s+(?:الاخطاء|الخطا).*(?:دون|بدون|من\s+غير)\s+تصحيح|mark[-_\s]?red|marked[-_\s]original/iu)) {
    profiles.push("marked-original-copy");
  }
  if (has(/(?:نسخ[ةه]\s+ملون[ةه]|مراجع[ةه]\s+ملون[ةه]|المرحل[ةه]\s+(?:الاولى|الأولى|1)\s+(?:ملون|تشخيص)|color[-_\s]?by[-_\s]?category)/iu) && !profiles.includes("marked-original-copy")) {
    profiles.push("color-by-category");
  }
  if (has(/(?:صحح|تصحيح).*(?:بالاحمر|احمر)|red[-_\s]corrected/iu) && !profiles.includes("annotated-full-copy")) {
    profiles.push("red-corrected-copy");
  }
  if (has(/(?:تعقب\s+التغييرات|تتبع\s+التغييرات|تعديلات\s+متعقب[ةه]|تعديلات\s+قابل[ةه]\s+للقبول|قبول\s+ورفض|قبول\s+أو\s+رفض|مراجع[ةه]\s+وورد\s+تفاعلي[ةه]|track[-_\s]?and[-_\s]?comments|track\s*changes)/iu)) {
    profiles.push("track-and-comments");
  }
  if (has(/(?:نسخ[ةه]\s+نظيف[ةه]|clean[-_\s]revised|clean\s+copy)/iu)) {
    profiles.push("clean-revised-copy");
  }
  if (has(/(?:مقتطفات\s+مصحح[ةه]|الفقرات\s+المصحح[ةه]\s+فقط|corrected[-_\s]paragraphs)/iu)) {
    profiles.push("corrected-paragraphs");
  }
  if (has(/(?:تعليقات\s+فقط|comments[-_\s]only)/iu)) {
    profiles.push("comments-only");
  }
  if (has(/(?:قارن\s+بين\s+(?:اصدارين|نسختين)|comparative[-_\s]review)/iu)) {
    profiles.push("comparative-review");
  }
  if (has(/(?:تقرير\s+(?:التشابه|الاقتباس|الاستلال)|نسب[ةه]\s+(?:الاقتباس|الاستلال|التشابه)|احسب\s+(?:نسب[ةه]\s+)?(?:الاقتباس|التشابه)|similarity[-_\s]report)/iu)) {
    profiles.push("similarity-report");
  }
  if (has(/(?:ماتعدلش|لا\s+تعدل|لا\s+تغير\s+الملف|دون\s+تعديل|من\s+غير\s+تعديل|تقرير\s+فقط|audit[-_\s]report|report\s+only|راجع\s+فقط)/iu) && profiles.length === 0) {
    profiles.push("audit-report");
  }
  const primary = profiles[0] || "audit-report";
  const isApply = ["clean-revised-copy", "red-corrected-copy", "track-and-comments", "track-changes", "production-final"].includes(primary) &&
    !has(/(?:ماتعدلش|لا\s+تعدل|لا\s+تغير|دون\s+تعديل|من\s+غير\s+تعديل|اقتراحات\s+فقط|report\s+only)/iu);
  return {
    profile: primary,
    mode_kind: isApply ? "apply" : "suggest",
    compound_profiles: profiles.length > 1 ? profiles : [primary],
  };
}

function detectScopeGranularity(raw, p) {
  const has = (rx) => rx.test(p) || rx.test(raw);
  if (has(/(?:كلم[ةه]\s+واحد|الكلم[ةه]\s+دي|single\s+word)/iu)) return "word";
  if (has(/(?:فقر[ةه]|الفقر[ةه]|paragraph)/iu)) return "paragraph";
  if (has(/(?:مبحث|قسم|section)/iu)) return "section";
  if (has(/(?:فصل|الفصل|chapter)/iu)) return "chapter";
  if (has(/(?:رسال[ةه]|اطروح[ةه]|thesis|dissertation)/iu)) return "thesis";
  if (has(/(?:مشروع|فولدر|مجلد|project|folder)/iu)) return "project";
  return "paper";
}

function detectOperationType(raw, p, readOnly, selectedEdits) {
  const has = (rx) => rx.test(p) || rx.test(raw);
  if (readOnly) return "understand";
  if (selectedEdits || has(/(?:طبق|نفذ|اعمل\s+لي\s+نسخ[ةه]\s+نظيف[ةه]|apply\s+accepted)/iu)) return "apply";
  if (has(/(?:اكتب\s+(?:بحث|فصل|تقرير|مقترح)|انتج|انشئ|draft|produce|write\s+a\s+(?:paper|chapter))/iu)) return "produce";
  if (has(/(?:تحقق|اثبت|افحص\s+صحة|verify)/iu)) return "verify";
  if (has(/(?:اقترح|بديل|صياغ[ةه]\s+مقترح[ةه]|propose|suggest)/iu)) return "propose";
  return "diagnose";
}

/**
 * Natural-language multilingual intent & GRI classifier (Phase 12 / §5.2 & §18.1 + Phase 14 P14.01 / F-01).
 * Handles MSA Arabic (ar), Egyptian Colloquial (ar-EG), English (en), and mixed (ar-en).
 */
export function classifyNaturalIntent(prompt,{locale="auto",hasAttachment=false,desktopBackend=null,launcher_context=null,require_mode_choice=false}={}){
 if(typeof prompt!=="string"||!prompt.trim())throw Error("Non-empty prompt required");
 if(desktopBackend!==null&&!["arcmap","arcgis-pro","qgis"].includes(desktopBackend))throw Error("Unknown requested desktop backend");
 const raw=prompt.trim();
 const p=normPrompt(raw);
 const has=rx=>rx.test(p)||rx.test(raw);
 const invocation=detectInvocationCommand(raw,{launcher_context});
 const detectedLang=locale&&locale!=="auto"?String(locale).toLowerCase().split("-")[0]:(/[\u0600-\u06FF]/u.test(raw)?"ar":"en");

 // Determine autonomy hint (9 canonical modes: Research, Plan, Mix, Quick, Guided, Expert, Delegated, Tutor, Writing Coach)
 let autonomy="Guided";
 if(invocation.kind==="EXPLICIT_MODE"){
  const map={research:"Research",plan:"Plan",mix:"Mix",quick:"Quick",guided:"Guided",expert:"Expert",delegated:"Delegated",tutor:"Tutor",writing_coach:"Writing Coach"};
  autonomy=map[invocation.mode]||"Guided";
 } else if(invocation.kind==="EXPLICIT_SKILL"){
  autonomy="Quick";
 } else if(!invocation.guard_triggered&&has(/(?:وضع\s+الميكس|الميكس|mix\s*mode|custom\s*mix|قائم[ةه]\s+اختيارات)/iu))autonomy="Mix";
 else if(!invocation.guard_triggered&&has(/(?:delegated|فوضني|باجتهادك|فوض)/iu))autonomy="Delegated";
 else if(!invocation.guard_triggered&&has(/(?:فقط|بس$|only\b|paragraph \d|الفقره|الهمزات)/iu))autonomy="Quick";
 else if(!invocation.guard_triggered&&has(/(?:expert\s*mode|وضع\s+الخبير)/iu))autonomy="Expert";

 // Direct Skill Shortcut (`/سراج ترجمة`, `/SIRAG litreview`, `/سراج توثيق`, `/سراج بيانات`, etc.)
 if(invocation.kind==="EXPLICIT_SKILL"){
  const sc=DIRECT_SKILL_SHORTCUTS_REGISTRY[invocation.skill_shortcut];
  const isGeoWorkbench=sc.id==="data";
  const wb=isGeoWorkbench
   ? (invocation.geo_data_workbench||resolveUnifiedGeoDataWorkbench(invocation.remainder||raw,{persona:"skill",focus_hint:invocation.focus_hint,locale:detectedLang}))
   : null;
  const scRoles=sc.id==="litreview"?["P","R"]:isGeoWorkbench?["D","R"]:sc.id==="translate"?["P","R"]:["R"];
  const intakeProtocol=buildStrictIntakeProtocol({locale:detectedLang,hasAttachment,hasGisData:isGeoWorkbench,invocationKind:"EXPLICIT_MODE",selectedMode:"quick"});
  const resolvedMode=isGeoWorkbench
   ? (invocation.focus_hint==="maps"?"map-production":(invocation.focus_hint==="stats"?"statistical-review":"spatial-analysis-execution"))
   : sc.route_mode;
  return {
   primary_role:scRoles[0],
   roles:scRoles,
   persona:"skill",
   skill_shortcut:sc.id,
   research_board:sc.research_board,
   uses_three_file_pipeline:sc.uses_three_file_pipeline,
   ...(sc.integration_id?{integration_id:sc.integration_id}:{}),
   ...(sc.workflow_steps?{workflow_steps:sc.workflow_steps}:{}),
   ...(wb?{geo_data_workbench:wb}:{}),
   mode:resolvedMode,
   subroute:{
    intent:isGeoWorkbench?"unified_geo_data_workbench":`direct_skill_${sc.id}`,
    skill_shortcut:sc.id,
    ...(wb?{workbench:wb,focus_hint:invocation.focus_hint||"auto"}:{}),
    uses_three_file_pipeline:sc.uses_three_file_pipeline,
    invocation_alias:invocation.matched_alias
   },
   invocation,
   intake_protocol:intakeProtocol,
   deliverable_profile:sc.uses_three_file_pipeline?"color-by-category":"audit-report",
   deliverable_spec:{profile:sc.uses_three_file_pipeline?"color-by-category":"audit-report",mode_kind:sc.uses_three_file_pipeline?"three_file_pipeline":"direct",compound_profiles:[sc.uses_three_file_pipeline?"color-by-category":"audit-report"]},
   scope_granularity:detectScopeGranularity(raw,p),
   operation_type:detectOperationType(raw,p,false,false),
   gri_intent:isGeoWorkbench?(invocation.focus_hint==="maps"?"MAP_FROM_DATA":"ANALYSIS_AND_MAPS"):null,
   gri_logical_roles:GRI_LOGICAL_ROLE_RULES.filter(([,rx])=>rx.test(raw)||rx.test(p)).map(([id])=>id),
   autonomy:"Quick",
   skills:wb?[...wb.activated_skills]:[...sc.skills],
   activation_ledger:compileActivationLedger("skill"),
   max_clarifying_questions:1,
   confidence:"rule_based_nl"
  };
 }

 // Bare "سراج" / "/سراج" / "SIRAG" / "/SIRAG" launcher invocation returns the 5-persona command launcher
 if(invocation.kind==="LAUNCHER_MENU"){
  const launcher=renderModeLauncher({hasAttachment,locale:detectedLang});
  const ledger=compileActivationLedger("guided");
  const intakeProtocol=buildStrictIntakeProtocol({locale:detectedLang,hasAttachment,invocationKind:"LAUNCHER_MENU",selectedMode:null});
  return {
   primary_role:"A",
   roles:["A"],
   mode:"research-planning",
   mode_launcher_required:true,
   launcher_menu:launcher,
   invocation,
   intake_protocol:intakeProtocol,
   deliverable_profile:"audit-report",
   deliverable_spec:{profile:"audit-report",mode_kind:"suggest",compound_profiles:["audit-report"]},
   scope_granularity:"paper",
   operation_type:"understand",
   gri_intent:null,
   gri_logical_roles:[],
   autonomy:"Guided",
   skills:resolveRoute("research-planning",locale==="auto"?undefined:locale),
   activation_ledger:ledger,
   max_clarifying_questions:1,
   confidence:"rule_based_nl"
  };
 }

 // Option 8 / Undecided researcher: let SIRAG understand their goal and auto-activate the best-fit mode
 if(invocation.kind==="AUTO_SELECT_REQUEST"){
  const hasGisHint=GRI_LOGICAL_ROLE_RULES.some(([,rx])=>rx.test(raw)||rx.test(p));
  const autoSelection=autoSelectModeForResearcher({prompt:invocation.remainder,hasAttachment,hasGisData:hasGisHint,locale:detectedLang});
  if(autoSelection.awaiting_user_description){
   const intakeProtocol=buildStrictIntakeProtocol({locale:detectedLang,hasAttachment,hasGisData:hasGisHint,invocationKind:"AUTO_SELECT_REQUEST",selectedMode:null});
   return {
    primary_role:"A",
    roles:["A"],
    mode:"research-planning",
    awaiting_goal_for_auto_select:true,
    auto_selection:autoSelection,
    invocation,
    intake_protocol:intakeProtocol,
    deliverable_profile:"audit-report",
    deliverable_spec:{profile:"audit-report",mode_kind:"suggest",compound_profiles:["audit-report"]},
    scope_granularity:"paper",
    operation_type:"understand",
    gri_intent:null,
    gri_logical_roles:[],
    autonomy:"Guided",
    skills:resolveRoute("research-planning",locale==="auto"?undefined:locale),
    activation_ledger:compileActivationLedger("guided"),
    max_clarifying_questions:1,
    confidence:"rule_based_nl"
   };
  }
  const chosen=autoSelection.selected_mode;
  const modeMap={research:"research-creation",plan:"research-planning",mix:"scientific-review",quick:"scientific-review",guided:"research-planning",expert:"scientific-review",delegated:"research-planning",tutor:"academic-editing",writing_coach:"academic-editing"};
  const roleMap={research:["P","D","R","E"],plan:["P","A"],mix:["R","P"],quick:["R"],guided:["A"],expert:["R","E"],delegated:["P","R"],tutor:["A","R"],writing_coach:["A","R"]};
  const chosenMode=modeMap[chosen]||"research-planning";
  const chosenRoles=roleMap[chosen]||["A"];
  const sub=chosen==="research"
   ? {intent:"full_research_creation",mandatory_first_stage:"plan_approval",auto_chains:["plan","mix_production","self_critique_re","assembly_qa"],auto_selected:true}
   : chosen==="mix"
    ? {intent:"mix_checklist_intake",checklist_required:true,auto_selected:true}
    : {intent:`auto_selected_${chosen}`,auto_selected:true};
  return {
   primary_role:chosenRoles[0],
   roles:chosenRoles,
   mode:chosenMode,
   subroute:sub,
   invocation,
   auto_selection:autoSelection,
   intake_protocol:buildStrictIntakeProtocol({locale:detectedLang,hasAttachment,hasGisData:hasGisHint,invocationKind:"EXPLICIT_MODE",selectedMode:chosen}),
   deliverable_profile:"audit-report",
   deliverable_spec:{profile:"audit-report",mode_kind:"suggest",compound_profiles:["audit-report"]},
   scope_granularity:detectScopeGranularity(raw,p),
   operation_type:detectOperationType(raw,p,false,false),
   gri_intent:chosen==="plan"?"RESEARCH_PLAN":null,
   gri_logical_roles:GRI_LOGICAL_ROLE_RULES.filter(([,rx])=>rx.test(raw)||rx.test(p)).map(([id])=>id),
   autonomy:autoSelection.canonical_name,
   skills:resolveRoute(chosenMode,locale==="auto"?undefined:locale),
   activation_ledger:autoSelection.activation_ledger,
   max_clarifying_questions:2,
   confidence:"rule_based_nl"
  };
 }

 // Determine GRI logical specialists if geospatial tokens exist
 const gri_logical_roles=GRI_LOGICAL_ROLE_RULES.filter(([,rx])=>rx.test(raw)||rx.test(p)).map(([id])=>id);

 let roles=["R"];
 let mode="scientific-review";
 let gri_intent=null;
 let subroute=null;
 let extraSkills=[];

 const wantsTranslation=has(/(?:^|[\s،.])(?:ترجم|تَرْجِم|ترجمة|translate|translation|مقارن[ةه]\s+ترجمتين|ذاكر[ةه]\s+الترجم[ةه]|tmx|xliff)/iu);
 const auditTranslation=has(/(?:راجع|دقق|قيم|افحص)\s+(?:ال)?ترجم[ةه]|(?:audit|review|proofread)\s+(?:the\s+)?translation/iu);
 const spellingOnly=has(/(?:الاملاء\s+فقط|املائيا\s+فقط|صحح\s+الاملاء\s+فقط|spelling\s+only)/iu);
 const readOnly=has(/^(?:اقرا|افهم|اطلع على)(?:\s|$).*(?:فقط|بس|دون تعديل|من غير تعديل)/iu);
 const explicitNoModify=has(/(?:ماتعدلش|لا\s+تعدل|لا\s+تغير\s+الملف|دون\s+تعديل|من\s+غير\s+تعديل|راجع\s+فقط\s+ولا\s+تغير|قراء[ةه]\s+فقط|\bread[-\s]?only\b|without\s+modifying|do\s+not\s+edit)/iu);
 const indexRepair=has(/(?:اصلح|صحح|اعد|حدث|اضبط|fix|update|repair)\s+(?:ترقيم\s+|تحديث\s+|the\s+)?(?:(?:ال)?فهارس|الفهرس|فهرس|ترقيم\s+الصفحات|قوائم\s+الجداول|table of contents|page numbering)/iu);
 const selectedEdits=has(/(?:طبق|نفذ)\s+(?:فقط\s+)?(?:التعديلات|التصحيحات|الاقتراحات|المقترحات)\s+(?:المختارة|المقبولة|المعتمدة|\d)|(?:اعمل\s+لي\s+)?نسخ[ةه]\s+نظيف[ةه]\s+بعد\s+قبول|apply\s+(?:only\s+)?(?:the\s+)?(?:selected|accepted)\s+edits/iu);
 const wantsContentReduction=has(/(?:شيل|احذف|ازل|قلص|اختصر|رشد|ترشيد|تقليص)\s+(?:ال)?(?:حشو|تكرار|استطراد|اطناب)|(?:ال)?حشو\s+و(?:ال)?تكرار|حشو\s+بس|(?:راجع|افحص)\s+(?:ال)?تكرار\s+بين\s+الفصول|(?:remove|reduce|cut|trim|eliminate)\s+(?:the\s+)?(?:redundanc\w*|padding|fluff|wordiness|repetition|digression)|content\s+reduction|\bacr\b/iu);
 const wantsSimilarity=has(/(?:احسب|قيس|افحص|فحص|راجع|تقرير)\s+(?:نسب[ةه]\s+)?(?:ال)?(?:اقتباس|استلال|تشابه|انتحال)|نسب[ةه]\s+(?:ال)?(?:اقتباس|استلال|تشابه)|(?:check|compute|calculate|audit|measure)\s+(?:the\s+)?(?:similarity|plagiarism|overlap\s+ratio|quotation\s+ratio)|similarity\s+(?:audit|report|check)/iu);
 const wantsAnnotatedRedBelow=has(/(?:اكتب|حط|ضع|اعرض).*(?:التصحيح|البديل|الصياغ[ةه]\s+المقترح[ةه]).*(?:تحت|اسفل).*(?:احمر|الاحمر)|(?:تحته|تحتها|اسفله|اسفلها)\s+بالاحمر|annotated[-_\s]full[-_\s]copy/iu);
 const deliverableProfile=detectDeliverableProfile(raw,p);
 const scopeGranularity=detectScopeGranularity(raw,p);
 const operationType=detectOperationType(raw,p,readOnly,selectedEdits);
 const protectedConstraints=[];
 if(has(/(?:من\s+غير\s+ما\s+تغير\s+النتائج|دون\s+تغيير\s+النتائج|without\s+changing\s+results|preserve\s+results)/iu))protectedConstraints.push("preserve_results");
 if(has(/(?:من\s+غير\s+تعديل\s+الارقام|دون\s+تعديل\s+الارقام|without\s+changing\s+numbers)/iu))protectedConstraints.push("preserve_numbers");
 if(has(/(?:من\s+المراجع\s+المحلية\s+فقط|المراجع\s+الموجودة\s+في\s+الفولدر|local\s+references?\s+only)/iu))protectedConstraints.push("local_corpus_only");
 const autoExcludedPipelines=[];
 const explicitMapShape=has(/شكل\s+(?:ال)?خريط[ةه]|شكل\s+خرائط|map\s+layout|map\s+form/iu)&&!has(/(?:تشكيل|حركات|diacrit|tashkeel|vocaliz|أواخر الكلمات)/iu);
 const localInspection=has(/(?:جرد|افحص|فحص|كام طبق[ةه]|الاسقاط|الإسقاط|اسقاطهم|قراءة فقط|\b(?:inspect|inventory)\b|\.(?:prj|shx)\b)/iu)
  &&has(/(?:فولدر|مجلد|طبقات|طبق[ةه]|شي[بف]\s*فايل|راستر|\b(?:shapefile|folder|gdb|mdb|raster)\b|\.(?:prj|shx)\b)/iu)
  &&!has(/خريط[ةه]|خرائط|\bmaps?\b|تحليل مكاني|\b(?:compute|calculate)\b|(?:ثم|وبعدين|و)\s*احسب/iu);
 const wantsDiacritization=!explicitMapShape&&(
  /(?:شَكِّل|شكّل|تَشْكِيل)/u.test(raw)||
  has(/^شكل\s+(?:النص|الكلمات|الفقر[ةه]|العبار[ةه]|الجمل[ةه])/iu)||
  (wantsTranslation&&has(/(?:^|\s)ترجم\s+و\s*اضبط(?:\s|$|[.!؟،])/iu))||
  has(/(?:تشكيل|ب?الحركات|اواخر الكلمات|منع اللبس|صحح التشكيل|ازل التشكيل|ازال[ةه]\s+التشكيل|اضبط\s+(?:النص|الفقر[ةه]|الجمل[ةه]|الكلمات|اواخر|التسميات|المصطلحات)|ضبط\s+(?:العربي[ةه]|النص|الكلمات|الأعلام|المصطلحات)|اضبطها|diacritiz|vocaliz|tashkeel|case\s+endings)/iu)
 );
 const fullDIA=wantsDiacritization&&has(/(?:بالكامل|كامل[اةه]?|كله|كلها|full\s+(?:diacritiz\w*|vocaliz\w*))(?=\s|$|[.،!؟])/iu);
 const endingsOnly=wantsDiacritization&&has(/(?:اواخر الكلمات\s+(?:فقط|بس)|case endings only)/iu);
 const diaMode=endingsOnly?"D5":fullDIA?"D4":"D1";
 const diaOperation=!wantsDiacritization?null:
  has(/(?:ازل|احذف|امسح|انزع|remove|strip)\s+(?:ال)?(?:تشكيل|حركات|diacriti)/iu)?"REMOVE":
  has(/(?:اقرا|للنطق|للقراءة\s+بصوت|pronunciation guide)/iu)?"PRONUNCIATION_GUIDE":
  has(/(?:راجع|دقق|افحص|review|audit)\s+(?:ال)?(?:تشكيل|diacriti)/iu)?"REVIEW":
  has(/(?:صحح|correct)\s+(?:ال)?(?:تشكيل|diacriti)/iu)?"CORRECT":
  has(/(?:اكمل|استكمل|complete)\s+(?:ال)?(?:تشكيل|diacriti)/iu)?"COMPLETE":"ADD";
 const diaDisplay=diaOperation==="REMOVE"?"D0":diaMode;
 const diaScope=wantsDiacritization?{
  display_mode:diaDisplay,operation:diaOperation,
  ...(diaOperation==="REMOVE"&&{remove_policy:"all"}),
  ...(diaOperation==="CORRECT"&&{allow_mark_correction:true,preserve_existing_marks:false}),
  ending_policy:diaDisplay==="D5"?"endings_only":diaDisplay==="D4"?"connected_when_supported":
   diaDisplay==="D0"?"as_specified_by_operation":"preserve_existing_without_full_inflection"
 }:null;

 if(invocation.kind==="EXPLICIT_MODE"&&invocation.mode==="research"){
  roles=["P","D","R","E"];mode="research-creation";
  subroute={intent:"full_research_creation",mandatory_first_stage:"plan_approval",auto_chains:["plan","mix_production","self_critique_re","assembly_qa"],invocation_alias:invocation.matched_alias};
  extraSkills=["arabic-proofreading","academic-translation","arabic-diacritization","peer-review"];
 } else if(invocation.kind==="EXPLICIT_MODE"&&invocation.mode==="plan"){
  roles=["P","A"];mode="research-planning";gri_intent="RESEARCH_PLAN";
  subroute={intent:"standalone_research_blueprint",components:6,invocation_alias:invocation.matched_alias};
 } else if(invocation.kind==="EXPLICIT_MODE"&&invocation.mode==="mix"&&!invocation.remainder){
  roles=["R","P"];mode="scientific-review";
  subroute={intent:"reviewer_full_3stage_intake",checklist_required:true,mandatory_checklist_items:10,three_file_pipeline:true,invocation_alias:invocation.matched_alias};
 } else if(invocation.kind==="EXPLICIT_MODE"&&invocation.mode==="expert"){
  roles=["E","R"];mode="scientific-review";
  subroute={intent:"examiner_read_only_committee",write_policy:"read_only",mock_viva_optional:true,handoff_offer:"reviewer",invocation_alias:invocation.matched_alias};
  extraSkills=["peer-review","research-defense"];
 } else if(invocation.kind==="EXPLICIT_MODE"&&invocation.mode==="quick"&&invocation.persona==="skill"&&!invocation.remainder){
  roles=["A"];mode="research-planning";
  subroute={intent:"skill_directory_menu",skill_menu:renderSkillMenu({locale:detectedLang}),invocation_alias:invocation.matched_alias};
 } else if(invocation.kind==="EXPLICIT_MODE"&&invocation.mode==="tutor"){
  roles=["A","R"];mode="academic-editing";
  subroute={intent:"tutor_training_session",mastery_requires_transfer:true,invocation_alias:invocation.matched_alias};
  extraSkills=["academic-writing-authenticity","writing-style-learning"];
 } else if(invocation.kind==="EXPLICIT_MODE"&&invocation.mode==="writing_coach"){
  roles=["A","R"];mode="academic-editing";
  subroute={intent:"writing_coach_co_drafting",preserve_approved_outline:true,invocation_alias:invocation.matched_alias};
  extraSkills=["academic-writing-authenticity","writing-style-learning"];
 } else if(!invocation.guard_triggered&&has(/(?:علمني|درّبني|دربني|اتعلم|أتعلم|ازاي\s+استخرج|كيف\s+اتعلم|teach\s+me|train\s+me|coach\s+me\s+to\s+learn)/iu)&&!has(/(?:مش\s+عارف\s+ابدا|عندي\s+فهرس|لدي\s+فهرس)/iu)){
  autonomy="Tutor";
  roles=["A","R"];mode="academic-editing";
  subroute={intent:"tutor_training_session",mastery_requires_transfer:true,invocation_alias:"natural_tutor"};
  extraSkills=["academic-writing-authenticity","writing-style-learning"];
 } else if(!invocation.guard_triggered&&has(/(?:(?:عندي|معايا|لدي)\s+(?:فهرس|خطه).*(?:ابدا|اكتب|كتابه|مصادر|مقدمه|منهجيه|نتائج)|مش\s+عارف\s+ابدا\s+(?:الكتابه|اكتب|المقدمه|المنهجيه)|ساعدني\s+اكتب\s+تحت|help\s+me\s+start\s+writing)/iu)){
  autonomy="Writing Coach";
  roles=["A","R"];mode="academic-editing";
  subroute={intent:"writing_coach_co_drafting",preserve_approved_outline:true,invocation_alias:"natural_writing_coach"};
  extraSkills=["academic-writing-authenticity","writing-style-learning"];
 } else if(readOnly){
  subroute={intent:"document_understanding",write_policy:"read_only"};
  autoExcludedPipelines.push("similarity","auto_edit");
 } else if(indexRepair){
  roles=["P"];mode="document-formatting";
  subroute={intent:"academic_document_repair",scope:"numbering_and_indexes",preserve_source_text:true};
  autoExcludedPipelines.push("similarity");
 } else if(spellingOnly){
  roles=["R"];mode="proofreading";
  subroute={intent:"language_review",categories:["spelling"],...(selectedEdits&&{edit_action:"apply_accepted"})};
  autoExcludedPipelines.push("similarity","content-reduction","rephrasing","web_search");
 } else if(wantsSimilarity){
  roles=["R"];mode="similarity";
  const localOnly=has(/(?:المحلي[ةه]\s+فقط|الفولدر|المجلد|local\s+only|no\s+network)/iu)||!has(/(?:انترنت|شبك[ةه]|crossref|openalex|external\s+web)/iu);
  subroute={intent:"similarity_audit",categories:["similarity"],corpus_policy:localOnly?"LOCAL_ONLY":"AUTHORIZED_EXTERNAL",explicit_authorization_required:true};
  autoExcludedPipelines.push("plagiarism_accusation","unauthorized_upload");
 } else if(wantsContentReduction){
  roles=["R"];mode="content-reduction";
  subroute={intent:"content_reduction",categories:["redundancy","padding","digression"],preserve_results:true,requires_context_gate:true};
  autoExcludedPipelines.push("similarity","delete_evidence_or_results");
 } else if(selectedEdits){
  roles=["R"];mode="academic-editing";
  subroute={intent:"advisory_edits",edit_action:"apply_accepted"};
  autoExcludedPipelines.push("similarity");
 } else if(wantsAnnotatedRedBelow){
  roles=["R"];mode="scientific-review";
  subroute={intent:"annotated_full_copy_review",deliverable_profile:"annotated-full-copy",preserve_original:true};
  autoExcludedPipelines.push("similarity","in_place_overwrite");
 } else if(wantsTranslation&&wantsDiacritization){
  roles=["P"];mode="academic-translation";
  subroute={mode_code:"Mode DIA",intent:"diacritization",order:["translation","diacritization"],
   translation_action:auditTranslation?"audit_pair":"draft",...diaScope};
  extraSkills=["arabic-diacritization"];
 } else if(wantsDiacritization&&!has(/(?:خريط[ةه]\s+موقع|spatial analysis|تحليل مكاني)/iu)){
  roles=["R"];mode="arabic-diacritization";
  subroute={mode_code:"Mode DIA",intent:"diacritization",...diaScope};
 } else if(has(/(?:نفذ|تنفيذ)\s*خطة البحث|execute\s+(?:the\s+)?approved\s+full\s+research\s+plan|استخدم بياناتي.*لتنفيذ خطة البحث/iu)){
  roles=["P","D","R"];mode="research-creation";gri_intent="RESEARCH_EXECUTION";
 } else if(has(/(?:دون تشغيل|من غير ما تنفذ|without executing|guide only|اشرح لي خطوات تنفيذ|step-by-step.*guide|compare two gis engines)/iu)){
  roles=has(/compare two gis engines/iu)?["D"]:["A","D"];mode="spatial-analysis-execution";gri_intent="GUIDE_ONLY";
 } else if(localInspection){
  roles=["D"];mode="local-data-inspection";
 } else if(has(/(?:خريطة جاهزة|خريطه جاهزه|existing.*(?:qgis|arcmap)\s*(?:project|map)|مشروع.*mxd.*(?:خريطة|مفتاح)|maup.*ecological fallacy|افحص.*(?:الخريطة|خريطة)|الخريطه دي)/iu)){
  roles=has(/maup|ecological fallacy/iu)?["R","E"]:["R","D"];mode="map-analysis";gri_intent="REVIEW_EXISTING";
 } else if(has(/(?:اطلس|أطلس|atlas)/iu)){
  roles=["D"];mode="map-production";gri_intent="ATLAS";
 } else if(has(/(?:كثافة|normalize by area).*(?:خريطة|\bmap\b)|خريطة كثافة|خريطة كوروبليث|(?:excel|اكسيل|إكسيل).*gdb.*خريطة|join.*(?:geopackage|gdb).*map/iu)){
  roles=["D"];mode="map-production";gri_intent="MAP_FROM_DATA";
 } else if((has(/(?:خريطة موقع|locator map|من ملف الحدود|(?:في\s+)?الفولدر(?:\s+ده)?|بلاش شغل رسالة|filegdb)/iu)||has(/(?:خريطة|mxd).*(?:arcmap|فولدر|folder)/iu))&&!has(/كثافة|تحليل مكاني|spatial analysis|moran|kriging|lst|ndvi|مناخ/iu)){
  roles=["D"];mode="map-production";gri_intent="MAP_ONLY";
 } else if(has(/(?:time series charts|wind rose).*(?:بدون خرائط|(?:no|without)\s+maps?)|بدون خرائط|دون اخراج خرائط|من غير خرائط|without generating maps|compute slope and drainage|\bslope and drainage\b/iu)){
  roles=["D"];mode=has(/wind rose|charts/iu)?"chart-analysis":"spatial-analysis-execution";gri_intent="ANALYSIS_ONLY";
 } else if(has(/(?:spatial analysis|تحليل مكاني|ملاءمة المواقع|بياناتي المكانية|بيانات المحطات|محطات المناخية|محطات المطر|flood susceptibility|idw.*kriging|benchmark.*lst|landsat.*qa mask)/iu)&&(has(/(?:خرائط|خريطة|\bmaps?\b)/iu)||has(/lst|cross-validation/iu))){
  roles=["D"];mode="spatial-analysis-execution";gri_intent="ANALYSIS_AND_MAPS";
 } else if(has(/(?:تحليل ملاءمة|ارتباط ذاتي|spatial autocorrelation).*(?:دون|بدون|without)/iu)){
  roles=["D"];mode="spatial-analysis-execution";gri_intent="ANALYSIS_ONLY";
 } else if(has(/(?:جرد|فولدر|مجلد|shapefile|\.prj|personal gdb|geospatial folder).*(?:بيانات|شيب فايل|طبقات|إسقاط|schemas|mdb|فحص|قراءة فقط|vector)/iu)&&!has(/خريطة|\bmaps?\b/iu)){
  roles=["D"];mode="local-data-inspection";
 } else if(has(/(?:اعمل|ارسم|انتج|صمم|جهز|طلع|اخرج|حسن\s+شكل|شكل\s+الخريط[ةه]|\b(?:make|create|draw|render|export|fix)\b)[^.؟\n]*(?:خريط[ةه]|خرائط|\bmaps?\b|map\s+layout)/iu)){
  roles=["D"];mode="map-production";gri_intent="MAP_ONLY";
 } else if(has(/(?:تحليل مكاني|تحليل\s+ملاءم[ةه]|حلل.*(?:مكاني|جغرافي)|احسب.*(?:انحدار|حوض\s+التصريف|الارتباط\s+الذاتي|moran)|spatial analysis|(?:analyze|analyse).*spatial data|\bcompute\s+(?:buffer|clip|slope|watershed))/iu)){
  roles=["D"];mode="spatial-analysis-execution";gri_intent="ANALYSIS_ONLY";
 } else if(has(/(?:تقرير.*عن مصادر بيانات|مواقع تنزيل بيانات|data-source and portal report|stac api metadata)/iu)){
  roles=has(/stac api/iu)?["D"]:["P","D"];mode="data-discovery";
 } else if(has(/(?:عرض الشرائح للمناقشة|مناقشة الماجستير|لجنة المناقشة|ناقشني في الرسالة|ناقشني في هذه الرسالة|لجنة تحكيم|academic examiner|mock viva|الدفاع الشفهي|e1_pre_exam|اختبر دفاعي|جاهزية رسالة|challenge my dissertation)/iu)&&!has(/(?:ردودي على ملاحظات|peer reviewers|التعديلات المفتوحة|فقط)/iu)){
  if(has(/تدرب|mock viva|استعد مع|جاهزية رسالة/iu)){roles=["S","E"];mode="research-defense";}
  else if(has(/شرائح للمناقشة|slides/iu)){roles=["P","E"];mode="research-defense";}
  else if(has(/راجع.*عدل|combining peer editor.*revise/iu)){roles=["R","E","P"];mode="scientific-review";}
  else{roles=["E"];mode="research-defense";}
 } else if(has(/(?:r\+e review|r\+e\s+critique|combine\s+r\+e|المناقش.*والادعاءات.*عدل|راجع.*ناقش.*قو[ةه]\s+(?:الحجج|الادعاءات)|راجع.*وناقش.*وعدل|comprehensive review combining)/iu)){
  roles=has(/عدل|revise/iu)?["R","E","P"]:["R","E"];mode="scientific-review";
 } else if(has(/(?:هل استخدام|هل التعبير|هل الافضل|هل الأفضل|قارن بين صيغتي|قارنلي بين الجملتين|compare two sentence|ما الفرق العلمي بين|مصطلح spatial resolution)/iu)){
  roles=["A"];mode=has(/فرق العلمي|مصطلح/iu)?"academic-translation":"academic-editing";
 } else if(has(/(?:عندي طالب|لدي مشروع طالب|طالب بيشتغل|جولات|الجوله\s+الاولي|تابع التعديلات المفتوحة|سجل متابعة|supervision|خطة اشراف)/iu)){
  roles=["S"];mode=has(/action items|التعديلات المفتوحة|verify whether.*resolved/iu)?"contradiction-detection":has(/خطة اشراف/iu)?"research-planning":"research-assistant";
 } else if(has(/(?:ردودي على ملاحظات|peer reviewers|reviewer response matrix|اعلان استخدام الذكاء الاصطناعي)/iu)){
  roles=has(/اعلان|تأكد من ان اعلان/iu)?["R"]:["P","R"];mode="publication-preparation";
 } else if(has(/(?:مراجع|citations|dois|crossref|openalex|حقيقية ولا فيها حاجة غلط)/iu)){
  roles=["R"];mode="reference-verification";
 } else if(has(/(?:همزات|املاء|املائي\w*|لغوي\w*|نحوي\w*|تدقيق\s+(?:لغو|املا|نحو)\w*|proofread|track changes|التاء المربوطة)/iu) && !has(/(?:راجع|فحص|نقد).*(?:علمي|منهج|بحث|ورقة|دراسة|رسالة|فصل)|peer/iu)){
  roles=["R"];mode="proofreading";
 } else if(has(/(?:توافقها مع قيمة p|p-values.*grim|الاختبار الاحصائي|(?:check|verify)\s+statistical consistency|check p-values)/iu)){
  roles=["R","D"];mode="statistical-review";
 } else if(has(/(?:table values and chart axes)/iu)){
  roles=["R","D"];mode="table-analysis";
 } else if(has(/(?:تناقضات في الارقام|كشف\s+التناقضات|افحص\s+التناقض|الارقام في الملخص|الارقام اللي في الملخص|cross-chapter argument|التعديلات المفتوحة)/iu)){
  roles=["R"];mode="contradiction-detection";
 } else if(has(/(?:هيكل gri-10|appendix_methods)/iu)){
  roles=has(/ملحق/iu)?["P","D"]:["D","P"];mode="reproducibility";
 } else if(has(/(?:خطة بحث|عناوين بحثية|research proposal|georesearchplan|تصميم البحث|session_charter)/iu)){
  roles=has(/georesearchplan/iu)?["P","D"]:["P"];mode="research-planning";
  if(!has(/session_charter|delegated/iu))gri_intent="RESEARCH_PLAN";
 } else if(has(/(?:استبيان|sample size.*codebook)/iu)){
  roles=["P","D"];mode="field-research";
 } else if(has(/(?:فجوات البحث|الدراسات السابقة|literature review|synthesize literature|prisma systematic)/iu)){
  roles=["P"];mode="literature-review";
 } else if(auditTranslation||has(/(?:^ترجم(?:\s|$|[:：،])|ترجم هذه الفقرة|ترجم[ةه]\s+تقرير|ترجم\s+(?:هذا|هذه|النص|الفصل|المقال|الملخص)|translate\s+(?:this|the)\s+(?:text|paragraph|abstract|section|paper)|مقارن[ةه]\s+ترجمتين|ذاكر[ةه]\s+الترجم[ةه])/iu)){
  roles=["P"];mode="academic-translation";
  subroute={intent:"translation",translation_action:auditTranslation?"audit_pair":
   has(/مقارن[ةه]\s+ترجمتين/iu)?"compare":has(/ذاكر[ةه]\s+الترجم[ةه]/iu)?"memory":"draft"};
 } else if(has(/(?:اضبط|حسن|اعد|حرر|راجع|اقترح)[^.؟\n]*(?:الصياغ[ةه]|الفصحى\s+الاكاديمي[ةه]|الاسلوب\s+العلمي)|polish.*academic\s+(?:style|prose)/iu)){
  roles=["R"];mode="academic-editing";
  subroute={intent:"language_review",categories:["style"],preserve_scientific_content:true};
 } else if(has(/(?:ملفي الاسلوبي|style profile|preferred terminology.*consent)/iu)){
  roles=["P"];mode="style-learning";
 } else if(has(/(?:تنسيق\s+ال?رسال|وثيقة وورد|format this.*docx|academic_document_repair|formatting profile)/iu)){
  roles=["P"];mode="document-formatting";
 } else if(has(/(?:كمله|كمل|complete|فصل.*من المجلد|اكمل)/iu)&&has(/(?:راجع|review)/iu)){
  roles=["R","P"];mode="academic-writing";
 } else if(has(/(?:المستخلص العربي والانجليزي|اكتب المستخلص)/iu)){
  roles=["P"];mode="academic-writing";
 } else if(has(/(?:analysis-claim-gate)/iu)){
  roles=["P","R"];mode="scientific-review";
 } else if(has(/(?:فقرات ضعيفة|الفقرات الضعيفة|weak paragraphs|prisma أو strobe|review this manuscript|راجع\s+(?:فقط|هذا\s+)?(?:الفصل|البحث|المقال|الورقة)?|راجع\s+علميا|مراجعة\s+فقط|review\s+only|تدقيق\s+(?:بحث|مقال|ورقة))/iu)){
  roles=["R"];mode="scientific-review";
 } else if(hasAttachment){
  roles=["R"];mode="scientific-review";
 } else if(has(/(?:عايز|اريد|ابغي|ابغى|اعمل\s+لي|انشئ\s+لي|اكتب\s+لي|سوي\s+لي)\s+(?:اعمل\s+)?(?:بحث|تقرير\s+علمي|ورق[ةه]\s+علمي[ةه]|مقال\s+علمي)|(?:create|write|author|produce)\s+(?:a\s+)?(?:full\s+)?(?:research\s+paper|scientific\s+report)/iu)&&!has(/(?:مصادر\s+بيانات|data-source|portal\s+report|خطة\s+بحث|research\s+proposal)/iu)){
  autonomy="Research";
  roles=["P","D","R","E"];mode="research-creation";
  subroute={intent:"full_research_creation",auto_chains:["plan","mix_production","self_critique_re","assembly_qa"],invocation_alias:"natural_research_creation"};
  extraSkills=["arabic-proofreading","academic-translation","arabic-diacritization","peer-review"];
 } else {
  roles=["A"];mode="research-planning";
 }

 const skills=Object.hasOwn(routing,mode)?[...new Set([...resolveRoute(mode,locale==="auto"?undefined:locale),...extraSkills])]:[];
 const execution = gri_intent || mode==="local-data-inspection"
  ? {strategy:["GUIDE_ONLY","RESEARCH_PLAN"].includes(gri_intent)?"PLAN_ONLY":desktopBackend?"DESKTOP_REQUESTED":"LIBRARY_FIRST",
     desktop_backend:desktopBackend}
  : null;
 const proposalOnly=explicitNoModify||has(/(?:اقتراحات?\s+فقط|اقترح\s+فقط|من غير (?:تعديل|تنفيذ)|دون تعديل|لا تعدل|report only|suggestions only)/iu);
 const lazyMatch = matchLazyPacksAndTracks(raw);
 const hasGisData = gri_logical_roles.length > 0 || Boolean(gri_intent);
 const intakeProtocol = buildStrictIntakeProtocol({
  locale: detectedLang,
  hasAttachment,
  hasGisData,
  invocationKind: invocation.kind,
  selectedMode: invocation.kind === "EXPLICIT_MODE" ? invocation.mode : null,
 });
 const launcherMenu = (require_mode_choice === true && invocation.kind !== "EXPLICIT_MODE")
  ? renderModeLauncher({ hasAttachment, hasGisData, locale: detectedLang })
  : null;
 const ledger=compileActivationLedger(String(autonomy||"Guided").toLowerCase().replace(/\s+/g,"_"));
 const personaId=invocation.persona||ledger.persona_id||"researcher";
 const personaSpec=CANONICAL_PERSONAS_REGISTRY[personaId]||null;
 const examinerReadOnly=personaId==="examiner"&&invocation.kind==="EXPLICIT_MODE";
 return {
  primary_role:roles[0],
  roles,
  persona:personaId,
  ...(personaSpec?{research_board:personaSpec.research_board}:{}),
  mode,
  ...(subroute?{subroute}:{}),
  invocation,
  intake_protocol:intakeProtocol,
  ...(launcherMenu?{mode_launcher_required:true,launcher_menu:launcherMenu}:{}),
  deliverable_profile:deliverableProfile.profile,
  deliverable_spec:deliverableProfile,
  scope_granularity:scopeGranularity,
  operation_type:operationType,
  ...(protectedConstraints.length?{protected_constraints:protectedConstraints}:{}),
  ...(autoExcludedPipelines.length?{auto_excluded_pipelines:autoExcludedPipelines}:{}),
  gri_intent,
  gri_logical_roles,
  ...(lazyMatch.packs.length?{matched_domain_packs:lazyMatch.packs,lazy_domain_loading:true}:{}),
  ...(lazyMatch.tracks.length?{matched_geoscience_tracks:lazyMatch.tracks}:{}),
  ...(execution?{execution}:{}),
  ...((readOnly||proposalOnly||examinerReadOnly)&&{write_policy:"read_only"}),
  autonomy,
  skills,
  activation_ledger:ledger,
  max_clarifying_questions:2,
  confidence:"rule_based_nl"
 };
}

function detectLanguageCode(text, explicitLocale) {
  if (explicitLocale && explicitLocale !== "auto") {
    try { return Intl.getCanonicalLocales(explicitLocale)[0]; } catch { /* fallback below */ }
  }
  const s = String(text || "");
  if (/\b(?:french|français|francais|بالفرنسية|بحث فرنسي|نص فرنسي)\b/iu.test(s) || /[éèêàçùœ]/u.test(s)) return "fr";
  if (/\b(?:spanish|español|بالإسبانية|بحث إسباني)\b/iu.test(s) || /[ñ¿¡]/u.test(s)) return "es";
  if (/\b(?:german|deutsch|بالألمانية|بحث ألماني)\b/iu.test(s) || /[äöüß]/u.test(s)) return "de";
  if (/\b(?:russian|русский|بالروسية)\b/iu.test(s) || /[\u0400-\u04FF]/u.test(s)) return "ru";
  if (/\b(?:chinese|中文|بالصينية)\b/iu.test(s) || /[\u4E00-\u9FFF]/u.test(s)) return "zh";
  if (/[\u0600-\u06FF]/u.test(s)) return "ar";
  return "en";
}

function detectCountryAndCode(text) {
  const s = normPrompt(text);
  if (/ابوظبي|أبوظبي|abu\s*dhabi|qcc|dmt/iu.test(s)) return { country_code: "AE-AbuDhabi", code_standard: "Abu Dhabi QCC/DMT Stormwater Manual" };
  if (/دبي|dubai|\bdm\.gov\.ae\b/iu.test(s)) return { country_code: "AE-Dubai", code_standard: "Dubai Municipality Drainage Guidelines" };
  if (/الامارات|الإمارات|\buae\b/iu.test(s)) return { country_code: "AE-other", code_standard: "UAE Local Emirate Authority Code" };
  if (/السعودية|الرياض|جدة|امانة|أمانة|كود الطرق السعودي|momah|\bksa\b|saudi/iu.test(s)) return { country_code: "SA", code_standard: "Saudi Highway Code 302 / MOMAH Guidelines" };
  if (/مصر|القاهرة|الدلتا|الوادي|\bhbrc\b|\bnwrc\b|egypt/iu.test(s)) return { country_code: "EG", code_standard: "HBRC / MWRI Egyptian Codes" };
  if (/قطر|أشغال|ashghal|\bqcs\b|qatar/iu.test(s)) return { country_code: "QA", code_standard: "Qatar Ashghal / QCS" };
  if (/عمان|مسقط|oman/iu.test(s)) return { country_code: "OM", code_standard: "Oman Surface Water Drainage & Flood Approval" };
  if (/الكويت|\bmpw\b|kuwait/iu.test(s)) return { country_code: "KW", code_standard: "Kuwait MPW Specifications" };
  if (/البحرين|bahrain/iu.test(s)) return { country_code: "BH", code_standard: "Bahrain Works Specifications" };
  return { country_code: null, code_standard: null };
}

/**
 * Extract a structured TaskContract with selective module loading and T0/T1/T2 compute policy (§3.1-3.2).
 */
export function extractTaskContract(prompt, options = {}) {
  const cls = classifyNaturalIntent(prompt, options);
  const raw = String(prompt || "").trim();
  const p = normPrompt(raw);
  const inputLang = options.input_language || detectLanguageCode(raw, options.locale);
  const outputLang = options.output_language || (cls.mode === "academic-translation" && /عربي|arabic|العربية/iu.test(p) ? "ar" : inputLang);
  const { country_code, code_standard } = detectCountryAndCode(raw);

  const executionRequested = Boolean(
    options.execution_requested ||
    options.desktopBackend ||
    /(?:نفذ|شغل|تشغيل|محاكاة|\brun\b|\bexecute\b|\bsimulate\b|modflow|hec-ras|hec-hms|swmm)/iu.test(p)
  ) && !/(?:تقرير|مراجعة|ترجم|ترجمة|بحث في|دون تشغيل|without executing|review|audit|translate)/iu.test(p);

  const groundwaterWords = /(?:ال)?مياه\s+(?:ال)?جوفية|هيدروجيولوجيا|خزان(?:ات)?\s+جوفي(?:ة)?|بئر|ابار|آبار|groundwater|hydrogeolog|aquifer|well|modflow|drawdown|pumping test/iu.test(p);
  const floodHydroWords = /سيول|فيضان|هيدرولوج|هيدروليك|تصريف امطار|امطار|حوض|عبّار|عبار|flood|hydrolog|hydraulic|stormwater|drainage|culvert|runoff|idf|hec-ras|swmm/iu.test(p);
  const medicalWords = /طبية|وبائيات|امراض|أمراض|مرضى|مستشفيات|صحة|medical|epidemiolog|disease|patient|smr|2sfca/iu.test(p);
  const imageryWords = /مرئية|مرئيات|تصنيف|فضائ|استشعار|ندفي|ndvi|sentinel|landsat|imagery|classification|earth observation/iu.test(p);
  const spatialWords = /تحليل مكاني|نظم معلومات جغرافية|gis|shapefile|geopackage|buffer|clip|خريطة/iu.test(p);
  const iotWords = /مستشعر|مستشعرات|حساس|انترنت الاشياء|mqtt|sensorthings|iot|aiot|telemetry/iu.test(p);

  let taskProfile = "general_academic";
  let domain = "geography";
  let specialization = cls.mode;
  const negatedModeling = /(?:بدون|دون|بلا|من غير|without|no)\s+(?:ال)?(?:gis|modflow|نموذج رقمي|نمذجة رقمية)/iu.test(p);
  if ((cls.mode === "proofreading" || cls.mode === "arabic-diacritization" || cls.mode === "academic-editing") && inputLang.startsWith("ar") && !groundwaterWords && !floodHydroWords && !spatialWords && !imageryWords) {
    taskProfile = "arabic_text_proofreading";
    domain = "arabic_language";
  } else if (/^(?:fr|es|de|ru|zh|fa|ur|he|ja|ko)/u.test(inputLang) && (["scientific-review", "proofreading", "academic-editing"].includes(cls.mode) || /راجع|دقق|تحرير|review|audit/iu.test(p))) {
    taskProfile = "foreign_paper_review";
    domain = "multilingual_research";
  } else if (floodHydroWords && cls.mode === "academic-translation") {
    taskProfile = "flood_report_translation";
    domain = "hydrology_hydraulics";
  } else if (/آبار|ابار|well report|تقرير.*بئر/iu.test(p) && /مراجعة|تدقيق|review|audit/iu.test(p) && !/شغل|نفذ|run\s+modflow/iu.test(p)) {
    taskProfile = "well_report_review";
    domain = "groundwater_hydrogeology";
    specialization = "well_report_review";
  } else if (groundwaterWords && !negatedModeling && (/modflow|flopy|محاكاة|تشغيل|run\s+modflow|simulate/iu.test(p) || (/نمذج|نموذج/iu.test(p) && !/مقترح|literature|مراجعة|أطروحة|رسالة|دكتوراه|ماجستير|thesis|conceptual/iu.test(p))) && !/مراجعة تقرير|دون تشغيل|بحث نظري/iu.test(p)) {
    taskProfile = "groundwater_modeling";
    domain = "groundwater_hydrogeology";
    specialization = "groundwater_modeling";
  } else if (groundwaterWords) {
    taskProfile = "groundwater_research";
    domain = "groundwater_hydrogeology";
    specialization = "groundwater_research";
  } else if (medicalWords && /منهج|مراجعة|مقال|دراسة|review|method/iu.test(p)) {
    taskProfile = "medical_study_review";
    domain = "medical_health_geography";
    specialization = "medical_geography";
  } else if (imageryWords) {
    taskProfile = "imagery_classification";
    domain = "remote_sensing_geoai";
    specialization = "imagery_classification";
  } else if (spatialWords || cls.gri_intent) {
    taskProfile = "spatial_analysis";
    domain = "gis_spatial_analysis";
  } else if (iotWords) {
    taskProfile = "iot_telemetry";
    domain = "iot_aiot";
  }

  const modPlan = selectModulesForIntent({
    task_profile: taskProfile,
    input_language: inputLang,
    output_language: outputLang,
    execution_requested: executionRequested
  });

  const legacyNetworkAllow = options.network_policy === "ALLOW" && Array.isArray(options.action_approvals) && options.action_approvals.includes("network");
  const overlay = Object.hasOwn(options,"permissions_v10") ? {permissions_v10:validatePermissionOverlay(options.permissions_v10)} : {};
  const scope = Object.hasOwn(options,"scope_v10") ? {scope_v10:validateScopeV10(options.scope_v10)} : {};
  const optedIn = Object.keys(overlay).length>0 || Object.keys(scope).length>0;
  const allowedActions=options.allowed_actions || (legacyNetworkAllow?["read","network"]:["read"]);
  const forbiddenActions=options.forbidden_actions || ["auto_install","overwrite_source","field_control_write"];
  const permissionContext={...overlay,...scope,allowed_actions:allowedActions,forbidden_actions:forbiddenActions,action_approvals:options.action_approvals||[],network_policy:options.network_policy==="ALLOW"?"ALLOW":"DENY",data_policy:options.data_policy||"LOCAL_ONLY",source_approved:options.source_approved===true};
  // Explicit public operations require the corresponding grant and approval,
  // not a redundant generic grant. No inferred or automatic remote permission.
  const networkAllow=optedIn?["network","search_public","read_public","download","upload","send"].some(a=>allowAction(permissionContext,a)):legacyNetworkAllow;
  const computeTier = options.compute_tier || (networkAllow && options.allow_cloud ? "T2" : (executionRequested || ["spatial_analysis", "imagery_classification", "groundwater_modeling"].includes(taskProfile)) ? "T1" : "T0");
  const tierInfo = evaluateComputeTier({
    compute_tier: computeTier,
    network_policy: networkAllow ? "ALLOW" : "DENY",
    action_approvals: options.action_approvals || [],
    extras_required: modPlan.extras_required
  }, options.available_extras || ["core", "language-ar", "language-en", "geolex"]);

  const riskLevel = (medicalWords || /كود|تصميم|سد|تصريف|نزح|dewatering|flood|bridge|culvert|drinking/iu.test(p))
    ? "HIGH"
    : (executionRequested ? "MEDIUM" : "LOW");

  const dialogueDepth = options.dialogue_depth || (
    ["Research", "Plan", "Mix", "Expert", "Delegated"].includes(cls.autonomy)
      ? cls.autonomy
      : (cls.autonomy === "Quick" || taskProfile === "arabic_text_proofreading" || taskProfile === "foreign_paper_review" || taskProfile === "flood_report_translation" ? "Quick" : cls.autonomy)
  );
  const needsDialogue = dialogueDepth !== "Quick" && !options.input_paths?.length && (
    cls.mode_launcher_required === true ||
    ["Research", "Plan"].includes(cls.autonomy) ||
    (!raw.includes("تقرير") && cls.mode === "research-planning")
  );

  const contract = {
    task_id: options.task_id || `TASK-${Date.now()}`,
    ...overlay,
    ...scope,
    intent: raw,
    mode: cls.mode,
    ...(cls.persona ? { persona: cls.persona } : {}),
    ...(cls.skill_shortcut ? { skill_shortcut: cls.skill_shortcut } : {}),
    ...(cls.research_board ? { research_board: cls.research_board } : {}),
    ...(cls.uses_three_file_pipeline !== undefined ? { uses_three_file_pipeline: cls.uses_three_file_pipeline } : {}),
    review_type: cls.subroute?.intent || cls.mode,
    deliverable_profile: cls.deliverable_profile,
    scope_granularity: cls.scope_granularity,
    operation_type: cls.operation_type,
    ...(cls.protected_constraints ? { protected_constraints: cls.protected_constraints } : {}),
    ...(cls.auto_excluded_pipelines ? { auto_excluded_pipelines: cls.auto_excluded_pipelines } : {}),
    domain,
    specialization,
    task_profile: taskProfile,
    country_code,
    code_standard,
    input_language: inputLang,
    output_language: outputLang,
    locale: options.locale && options.locale !== "auto" ? options.locale : inputLang,
    source_languages: [inputLang],
    search_languages: [inputLang],
    review_languages: [inputLang],
    allowed_actions: allowedActions,
    forbidden_actions: forbiddenActions,
    action_approvals: options.action_approvals || [],
    input_paths: options.input_paths || [],
    ...(optedIn&&Object.hasOwn(options,"output_paths_v10")?{output_paths_v10:structuredClone(options.output_paths_v10)}:{}),
    ...(optedIn&&typeof options.project_id_v10==="string"&&options.project_id_v10.trim()?{project_id_v10:options.project_id_v10}:{}),
    ...(optedIn&&Object.hasOwn(options,"translation_memory_consent_v10")?{translation_memory_consent_v10:options.translation_memory_consent_v10===true}:{}),
    ...(optedIn&&Object.hasOwn(options,"translation_memory_export_v10")?{translation_memory_export_v10:options.translation_memory_export_v10===true}:{}),
    data_sources: options.data_sources || [],
    output_formats: options.output_formats || ["markdown"],
    network_policy: networkAllow ? "ALLOW" : "DENY",
    data_policy: options.data_policy || "LOCAL_ONLY",
    ...(optedIn&&Object.hasOwn(options,"source_approved")?{source_approved:options.source_approved===true}:{}),
    compute_tier: tierInfo.effective_tier,
    compute_budget: tierInfo.compute_budget,
    dialogue_depth: dialogueDepth,
    force_long_dialogue: false,
    missing_high_impact_decisions: needsDialogue ? ["scope_and_data_confirmation"] : [],
    available_engines: options.available_engines || [],
    loaded_modules: modPlan.loaded_modules,
    excluded_modules: modPlan.excluded_modules,
    extras_required: modPlan.extras_required,
    risk_level: riskLevel,
    review_steps: ["scope_lock", "capability_probe", ...(riskLevel === "HIGH" ? ["domain_safety_disclaimer"] : []), "evidence_check"],
    roles: cls.roles,
    skills: cls.skills,
    ...(cls.mode_launcher_required ? { mode_launcher_required: true, launcher_menu: cls.launcher_menu } : {}),
    ...(cls.intake_protocol ? { intake_protocol: cls.intake_protocol } : {}),
    ...(cls.activation_ledger ? { activation_ledger: cls.activation_ledger } : {}),
    ...(options.include_skill_architecture===true?{skill_architecture:describeSelectedSkillArchitecture(cls.skills)}:{}),
    auto_install: false
  };
  if(options.context_payload!==undefined)contract.context_payload=prepareContextPayload(contract,options.context_payload);
  return contract;
}

export {routing};
