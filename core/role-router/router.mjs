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
 ["geo-data-specialist",/(?:جرد|فحص|مجلد|بيانات|شيب فايل|راستر|shapefile|\.prj|stac|مصادر|inventory|folder|discover|dataset|gpkg|gdb)/iu],
 ["geo-database-specialist",/(?:gdb|mdb|geopackage|sql|join|تعداد|ربط|schema|personal gdb)/iu],
 ["gis-analyst",/(?:كثافة|ملاءمة|نطاق|slope|watershed|hydro|انحدار|buffer|clip|سيول|arcmap|qgis|arcgis pro|spatial analysis)/iu],
 ["remote-sensing-specialist",/(?:فضائي|ndvi|lst|landsat|sentinel|استشعار|سحب|qa mask|spectral)/iu],
 ["spatial-statistics-specialist",/(?:moran|gwr|kriging|idw|gi\*|hotspot|إحصاء مكاني|الارتباط الذاتي|maup|ecological fallacy|grim|p-value)/iu],
 ["scientific-cartographer",/(?:خريطة|خرائط|أطلس|كوروبليث|map|atlas|choropleth|palette|legend|المفتاح|المقياس)/iu],
 ["geo-quality-auditor",/(?:افحص|تأكد|audit|maup|crs|إسقاط|cross-validation|qa|reproducib|manifest|execution_guide)/iu]
];

function normPrompt(text){
 return String(text||"")
  .replace(/[\u064b-\u065f\u0670]/gu,"")
  .replace(/[أإآ]/gu,"ا")
  .toLowerCase();
}

/**
 * Natural-language multilingual intent & GRI classifier (Phase 12 / §5.2 & §18.1).
 * Handles MSA Arabic (ar), Egyptian Colloquial (ar-EG), English (en), and mixed (ar-en).
 */
export function classifyNaturalIntent(prompt,{locale="auto",hasAttachment=false,desktopBackend=null}={}){
 if(typeof prompt!=="string"||!prompt.trim())throw Error("Non-empty prompt required");
 if(desktopBackend!==null&&!["arcmap","arcgis-pro","qgis"].includes(desktopBackend))throw Error("Unknown requested desktop backend");
 const raw=prompt.trim();
 const p=normPrompt(raw);
 const has=rx=>rx.test(p)||rx.test(raw);

 // Determine autonomy hint
 let autonomy="Guided";
 if(has(/(?:delegated|فوضني|باجتهادك|فوض)/iu))autonomy="Delegated";
 else if(has(/(?:فقط|بس$|only\b|paragraph \d|الفقره|الهمزات)/iu))autonomy="Quick";

 // Determine GRI logical specialists if geospatial tokens exist
 const gri_logical_roles=GRI_LOGICAL_ROLE_RULES.filter(([,rx])=>rx.test(raw)||rx.test(p)).map(([id])=>id);

 let roles=["R"];
 let mode="scientific-review";
 let gri_intent=null;
 let subroute=null;
 let extraSkills=[];

 const wantsTranslation=has(/(?:^|[\s،.])(?:ترجم|تَرْجِم|ترجمة|translate|translation|مقارن[ةه]\s+ترجمتين|ذاكر[ةه]\s+الترجم[ةه]|tmx|xliff)/iu);
 const explicitMapShape=has(/شكل\s+(?:ال)?خريط[ةه]|شكل\s+خرائط|map\s+layout|map\s+form/iu)&&!has(/(?:تشكيل|حركات|diacrit|tashkeel|vocaliz|أواخر الكلمات)/iu);
 const wantsDiacritization=!explicitMapShape&&(
  /(?:شَكِّل|شكّل|تَشْكِيل)/u.test(raw)||
  has(/(?:تشكيل|ب?الحركات|اواخر الكلمات|منع اللبس|صحح التشكيل|ازل التشكيل|ازال[ةه]\s+التشكيل|اضبط\s+(?:النص|الفقر[ةه]|الجمل[ةه]|الكلمات|اواخر|التسميات|المصطلحات)|ضبط\s+(?:العربي[ةه]|النص|الكلمات|الأعلام|المصطلحات)|اضبطها|diacritiz|vocaliz|tashkeel|case\s+endings)/iu)
 );

 if(wantsTranslation&&wantsDiacritization){
  roles=["P"];mode="academic-translation";
  subroute={mode_code:"Mode DIA",intent:"diacritization",order:["translation","diacritization"]};
  extraSkills=["arabic-diacritization"];
 } else if(wantsDiacritization&&!has(/(?:خريط[ةه]\s+موقع|spatial analysis|تحليل مكاني)/iu)){
  roles=["R"];mode="arabic-diacritization";
  subroute={mode_code:"Mode DIA",intent:"diacritization"};
 } else if(has(/(?:نفذ|تنفيذ)\s*خطة البحث|execute\s+(?:the\s+)?approved\s+full\s+research\s+plan|استخدم بياناتي.*لتنفيذ خطة البحث/iu)){
  roles=["P","D","R"];mode="research-creation";gri_intent="RESEARCH_EXECUTION";
 } else if(has(/(?:دون تشغيل|من غير ما تنفذ|without executing|guide only|اشرح لي خطوات تنفيذ|step-by-step.*guide|compare two gis engines)/iu)){
  roles=has(/compare two gis engines/iu)?["D"]:["A","D"];mode="spatial-analysis-execution";gri_intent="GUIDE_ONLY";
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
 } else if(has(/(?:اعمل|ارسم|انتج|صمم|جهز|طلع|\b(?:make|create|draw|render|export)\b)[^.؟\n]*(?:خريط[ةه]|خرائط|\bmaps?\b)/iu)){
  roles=["D"];mode="map-production";gri_intent="MAP_ONLY";
 } else if(has(/(?:تحليل مكاني|حلل.*(?:مكاني|جغرافي)|spatial analysis|(?:analyze|analyse).*spatial data)/iu)){
  roles=["D"];mode="spatial-analysis-execution";gri_intent="ANALYSIS_ONLY";
 } else if(has(/(?:تقرير.*عن مصادر بيانات|مواقع تنزيل بيانات|data-source and portal report|stac api metadata)/iu)){
  roles=has(/stac api/iu)?["D"]:["P","D"];mode="data-discovery";
 } else if(has(/(?:عرض الشرائح للمناقشة|مناقشة الماجستير|لجنة المناقشة|ناقشني في الرسالة|ناقشني في هذه الرسالة|لجنة تحكيم|academic examiner|mock viva|الدفاع الشفهي|e1_pre_exam|اختبر دفاعي|جاهزية رسالة|challenge my dissertation)/iu)&&!has(/(?:ردودي على ملاحظات|peer reviewers|التعديلات المفتوحة|فقط)/iu)){
  if(has(/تدرب|mock viva|استعد مع|جاهزية رسالة/iu)){roles=["S","E"];mode="research-defense";}
  else if(has(/شرائح للمناقشة|slides/iu)){roles=["P","E"];mode="research-defense";}
  else if(has(/راجع.*عدل|combining peer editor.*revise/iu)){roles=["R","E","P"];mode="scientific-review";}
  else{roles=["E"];mode="research-defense";}
 } else if(has(/(?:r\+e review|r\+e\s+critique|combine\s+r\+e|المناقش.*والادعاءات.*عدل|راجع.*وناقش.*وعدل|comprehensive review combining)/iu)){
  roles=has(/عدل|revise/iu)?["R","E","P"]:["R","E"];mode="scientific-review";
 } else if(has(/(?:هل استخدام|هل التعبير|هل الافضل|هل الأفضل|قارن بين صيغتي|قارنلي بين الجملتين|compare two sentence|ما الفرق العلمي بين|مصطلح spatial resolution)/iu)){
  roles=["A"];mode=has(/فرق العلمي|مصطلح/iu)?"academic-translation":"academic-editing";
 } else if(has(/(?:عندي طالب|لدي مشروع طالب|طالب بيشتغل|جولات|الجوله\s+الاولي|تابع التعديلات المفتوحة|سجل متابعة|supervision|خطة اشراف)/iu)){
  roles=["S"];mode=has(/action items|التعديلات المفتوحة|verify whether.*resolved/iu)?"contradiction-detection":has(/خطة اشراف/iu)?"research-planning":"research-assistant";
 } else if(has(/(?:ردودي على ملاحظات|peer reviewers|reviewer response matrix|اعلان استخدام الذكاء الاصطناعي)/iu)){
  roles=has(/اعلان|تأكد من ان اعلان/iu)?["R"]:["P","R"];mode="publication-preparation";
 } else if(has(/(?:مراجع|citations|dois|crossref|openalex|حقيقية ولا فيها حاجة غلط)/iu)){
  roles=["R"];mode="reference-verification";
 } else if(has(/(?:همزات|املاء|املائية|proofread|track changes|التاء المربوطة)/iu)){
  roles=["R"];mode="proofreading";
 } else if(has(/(?:توافقها مع قيمة p|p-values.*grim|الاختبار الاحصائي|(?:check|verify)\s+statistical consistency|check p-values)/iu)){
  roles=["R","D"];mode="statistical-review";
 } else if(has(/(?:table values and chart axes)/iu)){
  roles=["R","D"];mode="table-analysis";
 } else if(has(/(?:تناقضات في الارقام|الارقام في الملخص|الارقام اللي في الملخص|cross-chapter argument|التعديلات المفتوحة)/iu)){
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
 } else if(has(/(?:ترجم هذه الفقرة|ترجم\s+(?:هذا|هذه|النص|الفصل|المقال|الملخص)|translate\s+(?:this|the)\s+(?:text|paragraph|abstract|section|paper)|مقارن[ةه]\s+ترجمتين|ذاكر[ةه]\s+الترجم[ةه])/iu)){
  roles=["P"];mode="academic-translation";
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
 } else if(has(/(?:فقرات ضعيفة|الفقرات الضعيفة|weak paragraphs|prisma أو strobe|review this manuscript|راجع\s+(?:هذا\s+)?الفصل)/iu)){
  roles=["R"];mode="scientific-review";
 } else if(hasAttachment){
  roles=["R"];mode="scientific-review";
 } else {
  roles=["A"];mode="research-planning";
 }

 const skills=Object.hasOwn(routing,mode)?[...new Set([...resolveRoute(mode,locale==="auto"?undefined:locale),...extraSkills])]:[];
 const execution = gri_intent || mode==="local-data-inspection"
  ? {strategy:["GUIDE_ONLY","RESEARCH_PLAN"].includes(gri_intent)?"PLAN_ONLY":desktopBackend?"DESKTOP_REQUESTED":"LIBRARY_FIRST",
     desktop_backend:desktopBackend}
  : null;
 return {
  primary_role:roles[0],
  roles,
  mode,
  ...(subroute?{subroute}:{}),
  gri_intent,
  gri_logical_roles,
  ...(execution?{execution}:{}),
  autonomy,
  skills,
  max_clarifying_questions:2,
  confidence:"rule_based_nl"
 };
}

export {routing};
