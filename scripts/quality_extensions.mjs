export function parseCoordinate(raw,{axis,decimalComma=false}={}){
 if(!["lat","lon"].includes(axis))throw Error("Explicit axis required");
 let value,format;
 if(typeof raw==="number"){value=raw;format="DD"}else if(typeof raw==="string"){
  let s=raw.trim().replace(/[٠-٩۰-۹]/g,c=>String(c.charCodeAt(0)-(c<="٩"?0x660:0x6f0))).replace(/٫/g,".").replace(/−/g,"-");
  if(decimalComma)s=s.replace(/,/g,".");
  let m=s.match(/^([+-]?\d+(?:\.\d+)?)\s*°?\s*([NSEW])?$/i);
  if(m){value=Number(m[1]);format="DD"}else{
   m=s.match(/^([+-]?\d{1,3})\s*(?:°|d|:|\s)\s*(\d{1,2})\s*(?:['′’]|m|:|\s)\s*(\d{1,2}(?:\.\d+)?)\s*(?:["″”]|s)?\s*([NSEW])?$/i);
   if(!m)throw Error("Unrecognized or ambiguous coordinate format");
   const min=Number(m[2]),sec=Number(m[3]);if(min>=60||sec>=60)throw Error("Invalid DMS minutes or seconds");
   value=(m[1].startsWith("-")?-1:1)*(Math.abs(Number(m[1]))+min/60+sec/3600);format="DMS";m=[m[0],m[1],m[4]];
  }
  const dir=m[2]?.toUpperCase();
  if(dir){if(!(axis==="lat"?"NS":"EW").includes(dir))throw Error("Hemisphere conflicts with axis");if(m[1].startsWith("-")&&["N","E"].includes(dir)||m[1].startsWith("+")&&["S","W"].includes(dir))throw Error("Sign conflicts with hemisphere");value=Math.abs(value)*("SW".includes(dir)?-1:1)}
 }else throw Error("Missing coordinate");
 if(!Number.isFinite(value)||Math.abs(value)>(axis==="lat"?90:180))throw Error("Outside axis range");
 return {value,format};
}

export function inspectCoordinates(rows,{longitude,latitude,crs,confirmedOrder=false,decimalComma=false}={}){
 if(!Array.isArray(rows)||!rows.length||!longitude||!latitude||longitude===latitude)throw Error("Explicit distinct column names and rows required");
 const results=rows.map((row,i)=>{
  const test=(a,b)=>{try{return {lon:parseCoordinate(a,{axis:"lon",decimalComma}),lat:parseCoordinate(b,{axis:"lat",decimalComma})}}catch(e){return {error:String(e.message)}}};
  const direct=test(row[longitude],row[latitude]),swapped=test(row[latitude],row[longitude]);
  return {row:i+1,direct,swapped,status:direct.error?(swapped.error?"INVALID":"POSSIBLE_SWAPPED"):swapped.error?"DIRECT_RANGE_ONLY":"AMBIGUOUS_RANGE"};
 });
 const issues=results.filter(x=>x.direct.error||!confirmedOrder&&x.status==="AMBIGUOUS_RANGE").length;
 return {status:crs!=="EPSG:4326"?"BLOCKED_CRS":issues?"REVIEW_REQUIRED":!confirmedOrder?"CONFIRM_ORDER":"READY_FOR_WGS84_POINT_CREATION",issues,rows:results,points:crs==="EPSG:4326"&&confirmedOrder&&!issues?results.map(x=>[x.direct.lon.value,x.direct.lat.value]):null,limitation:"Range checks never establish CRS or correct axis order. No automatic flipping."};
}

export function styleCompatibility(format,engine){
 format=String(format).toLowerCase().replace(/^\./,"");engine=String(engine).toLowerCase();
 const direct={arcmap:["style"],"arcgis-pro":["stylx","lyrx"],qgis:["qml","sld","svg"]};
 if(!Object.hasOwn(direct,engine))return {status:"UNVERIFIED",reason:"Unknown engine"};
 if(direct[engine].includes(format))return {status:"CANDIDATE_NATIVE_FORMAT",reason:"Actual version, asset and rendering require verification"};
 if(engine==="arcgis-pro"&&format==="style")return {status:"IMPORT_REQUIRED",reason:"Use supported import/conversion, then verify render"};
 if(engine==="arcmap"&&format==="stylx")return {status:"INCOMPATIBLE_NATIVE",reason:"Use authorized original .style or verified alternative"};
 return {status:"CONVERSION_REQUIRED",reason:"No lossless conversion assumed; use verified native alternative"};
}

export function symbolCrosswalk(codes,assets,{engine,theme,standard,scale,geometry}={}){
 if(!Array.isArray(codes)||!Array.isArray(assets)||!engine||!theme||!standard||!Number.isFinite(scale)||scale<=0||!geometry)throw Error("Explicit theme, standard, positive scale, geometry and engine required");
 return codes.map(code=>{
 const candidates=assets.filter(a=>String(a.code)===String(code)&&a.theme===theme&&a.standard===standard&&a.geometry===geometry&&Number.isFinite(a.scale_min)&&Number.isFinite(a.scale_max)&&scale>=a.scale_min&&scale<=a.scale_max);
 const eligible=candidates.filter(a=>a.rights_verified===true&&a.use_permitted===true&&a.source_url&&a.version&&a.symbol_id&&styleCompatibility(a.format,engine).status==="CANDIDATE_NATIVE_FORMAT");
 if(eligible.length!==1)return {code,status:!candidates.length?"UNMATCHED":eligible.length>1?"AMBIGUOUS":"BLOCKED_RIGHTS_OR_COMPATIBILITY",symbol:null,candidate_count:candidates.length};
 const a=eligible[0];return {code,status:"MATCHED_PENDING_RENDER",symbol:a.symbol_id,source_url:a.source_url,version:a.version,license:a.license??null,render_verified:false};
 });
}

export function assessPalette(hex,{kind="categorical",background="#ffffff"}={}){
 if(!Array.isArray(hex)||hex.length<2||hex.length>30||!["categorical","sequential","diverging","cyclic"].includes(kind))throw Error("2-30 colors and palette kind required");
 const lin=x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4;
 const rgb=h=>{if(!/^#[0-9a-f]{6}$/i.test(h))throw Error("Use #RRGGBB");return [1,3,5].map(i=>lin(parseInt(h.slice(i,i+2),16)/255))};
 const lum=c=>.2126*c[0]+.7152*c[1]+.0722*c[2];
 const contrast=(a,b)=>(Math.max(a,b)+.05)/(Math.min(a,b)+.05);
 // Screening matrices for full-severity protan/deutan/tritan simulation in linear RGB.
 const matrices={protan:[[.152286,1.052583,-.204868],[.114503,.786281,.099216],[-.003882,-.048116,1.051998]],deutan:[[.367322,.860646,-.227968],[.280085,.672501,.047413],[-.011820,.042940,.968881]],tritan:[[1.255528,-.076749,-.178779],[-.078411,.930809,.147602],[.004733,.691367,.303900]]};
 const colors=hex.map(rgb),gray=colors.map(lum),bg=lum(rgb(background));
 const modes={normal:colors,grayscale:gray.map(x=>[x,x,x])};
 for(const [mode,m] of Object.entries(matrices))modes[mode]=colors.map(c=>m.map(row=>Math.max(0,Math.min(1,row.reduce((s,x,i)=>s+x*c[i],0)))));
 const warnings=[];
 for(const [mode,vals] of Object.entries(modes))for(let i=0;i<vals.length;i++)for(let j=i+1;j<vals.length;j++){if(kind==="sequential"&&j!==i+1)continue;const d=Math.hypot(...vals[i].map((x,k)=>x-vals[j][k]));if(d<.12)warnings.push({mode,pair:[i,j],distance:d})}
 const monotonic=gray.every((x,i)=>i===0||x>gray[i-1])||gray.every((x,i)=>i===0||x<gray[i-1]);
 return {status:warnings.length||kind==="sequential"&&!monotonic?"REVIEW_REQUIRED":"SCREENING_ONLY",grayscale_luminance:gray,monotonic_lightness:monotonic,background_contrast:gray.map(x=>contrast(x,bg)),warnings,noncolor_encoding_recommended:true,limitation:"Approximate simulation and heuristic distance, not accessibility certification. Inspect labels, patterns and actual print."};
}

export function profileWriting(samples,consent,{language,scope}={}){
 if(consent?.approved!==true||consent?.local_only!==true||!scope||typeof language!=="string"||!language.trim())throw Error("Explicit authorized local style-analysis consent, scope and language required");
 if(!Array.isArray(samples)||!samples.length||samples.length>30||samples.some(x=>typeof x!=="string"||!x.trim()||x.length>100000))throw Error("1–30 bounded nonempty authorized samples required");
 let locale;try{locale=language==="mixed"?"und":Intl.getCanonicalLocales(language)[0]}catch{throw Error("Invalid language tag")}
 const words=s=>Array.from(new Intl.Segmenter(locale,{granularity:"word"}).segment(s)).filter(x=>x.isWordLike).map(x=>x.segment),sentences=s=>Array.from(new Intl.Segmenter(locale,{granularity:"sentence"}).segment(s)).map(x=>x.segment).filter(x=>x.trim());
 const ss=samples.flatMap(sentences),paragraphs=samples.flatMap(s=>s.split(/\n\s*\n/u).filter(x=>x.trim()));
 const average=a=>a.reduce((x,y)=>x+y,0)/Math.max(a.length,1);
 const punctuation={};for(const s of samples)for(const c of s.match(/[،,؛;:؟?!().]/gu)??[])punctuation[c]=(punctuation[c]??0)+1;
 return {language,samples_scope:scope,sample_count:samples.length,observed_patterns:{mean_sentence_words:average(ss.map(s=>words(s).length)),mean_paragraph_words:average(paragraphs.map(s=>words(s).length)),sentence_count:ss.length,punctuation},terminology:[],formatting:{paragraph_count:paragraphs.length},citation_preferences:"REQUIRES_AUTHOR_REVIEW",avoid_patterns:[],confidence:samples.length<3?"LIMITED_SAMPLE":"DESCRIPTIVE_ONLY",consent:{approved:true,local_only:true,revocable:true},last_updated:consent.date??null,limitations:"Descriptive heuristic; no copied passages, identity inference or automatic persistence. Author reviews terminology and patterns."};
}

export function authenticityReview(text){
 if(typeof text!=="string"||text.length>200000)throw Error("Bounded text required");
 const sentences=text.split(/[.!?؟]+(?=\s|$)/u).map(x=>x.trim()).filter(Boolean),seen=new Map(),repeated=[];
 for(let i=0;i<sentences.length;i++){const s=sentences[i].normalize("NFKC").toLowerCase().replace(/\s+/g," ");if(s.length<30)continue;if(seen.has(s))repeated.push({first_sentence:seen.get(s)+1,repeated_sentence:i+1});else seen.set(s,i)}
 return {status:"REVIEW_REQUIRED",repeated_passages:repeated,ai_probability:null,authorship:"NOT_DETERMINED",similarity_score:null,required_checks:["verify claim evidence and quotations","inspect attribution and institutional AI disclosure","review repetitive wording without altering facts"],limitations:"Internal exact-repeat screening only; no external plagiarism comparison, AI detection or evasion guarantee."};
}

export function methodDiscovery(question,candidates,{networkAllowed=false,localEvidence=[]}={}){
 if(typeof question!=="string"||!question.trim()||!Array.isArray(candidates)||!Array.isArray(localEvidence))throw Error("Question and candidate/evidence arrays required");
 const usable=candidates.filter(x=>x.method_id&&x.definition&&Array.isArray(x.scientific_sources)&&x.scientific_sources.length&&Array.isArray(x.validation)&&x.validation.length);
 return {status:usable.length?"COMPARE_CANDIDATES":"DISCOVERY_REQUIRED",question,usable:usable.map(x=>x.method_id),search_plan:[{query:question+" methodology validation limitations",source:"peer-reviewed literature"},{query:question+" algorithm documentation",source:"official software documentation, separate from scientific evidence"}],local_evidence_count:localEvidence.length,network_performed:false,next:usable.length?"Compare assumptions, data, scale, uncertainty, engine and independent validation":networkAllowed?"Use authorized source discovery, verify literature, create MethodCard and fixture":"Use local verified literature or mark BLOCKED if missing",limitations:"No search performed and no scientific method invented."};
}

/** Build a descriptive academic style profile from inspected, authorized samples.
 * Never persist excerpts; guidance is reviewed abstraction, not a copied passage.
 * Provenance declarations require agent review; no automatic source retrieval. */
export function academicStyleProfile({samples,corrections=[],language,scope,consent}={}){
 if(!Array.isArray(samples)||!samples.length||samples.length>30||!Array.isArray(corrections)||corrections.length>100)throw Error("Bounded inspected samples required");
 const text=x=>typeof x==="string"&&x.trim();
 const kinds=new Set(["thesis","article","manual","researcher-sample"]);
 const features=new Set(["paragraph-function","argument","transition","hedging","terminology","citation-integration","table-map-interpretation","register","grammar","punctuation","sentence-structure"]);
 const seen=new Set(),observations=[];
 for(const s of samples){
  if(!s||!text(s.source_id)||!text(s.locator)||!text(s.text)||!text(s.genre)||!kinds.has(s.kind)||!["FULL_TEXT","USER_PROVIDED"].includes(s.access)||s.reviewed!==true||s.use_permitted!==true)throw Error("Inspected accessible and permitted source sample required");
  if(s.kind==="researcher-sample"&&s.consent!==true)throw Error("Author sample consent required");
  const key=s.source_id+"#"+s.locator;if(seen.has(key))throw Error("Duplicate sample locator");seen.add(key);
  if(!Array.isArray(s.observations))throw Error("Explicit reviewed style observations required");
  for(const o of s.observations){if(!features.has(o.feature)||!text(o.guidance)||o.guidance.length>500||s.text.includes(o.guidance))throw Error("Abstract stylistic guidance, not copied excerpt, required");observations.push({source_id:s.source_id,locator:s.locator,feature:o.feature,guidance:o.guidance});}
 }
 const rules=[];
 for(const c of corrections){
  if(c?.accepted!==true||c.consent!==true||!text(c.id)||!features.has(c.feature)||!text(c.guidance)||c.guidance.length>500)throw Error("Consented accepted abstract correction required");
  rules.push({id:c.id,feature:c.feature,guidance:c.guidance});
 }
 const aggregate=profileWriting(samples.map(s=>s.text),consent,{language,scope});
 return {...aggregate,provenance:samples.map(({source_id,locator,genre,kind,access})=>({source_id,locator,genre,kind,access})),observations,accepted_correction_rules:rules,scientific_claim_transfer:false,model_training:false,status:"DESCRIPTIVE_REVIEW_REQUIRED"};
}

/**
 * P14.04 — Authorized project-scoped Arabic academic style adaptation & discourse templates.
 * Never copies verbatim distinctive phrases, never learns spelling/grammar errors,
 * never persists across projects without explicit consent, and preserves Quranic spans & D0..D5.
 */
export const ARABIC_ACADEMIC_DISCOURSE_TEMPLATES = Object.freeze({
  origin_tag: "SYNTHETIC_TEMPLATE",
  register: "modern_standard_academic_arabic",
  functions: {
    transition: [
      "واستنادًا إلى ما تقدّم من نتائج، ينتقل المبحث التالي إلى تحليل ...",
      "وبعد استعراض الإطار المنهجي، تتناول الفقرة الآتية ..."
    ],
    map_table_intro: [
      "يوضّح الشكل (رقم) التوزيع المكاني لـ ... وفق نظام الإحداثيات (EPSG:XXXX) خلال الفترة (...).",
      "يلخّص الجدول (رقم) المؤشرات الإحصائية لـ ... بوحدة القياس (...) لعيّنة قدرها (n = ...)."
    ],
    hedging: [
      "تشير النتائج المرصودة ضمن حدود العينة والفترة المدروسة إلى احتمال ...",
      "لا تثبت البيانات المتاحة علاقة سببية مباشرة، وإنما تُظهر اقترانًا إحصائيًا مقيدًا بـ ..."
    ],
    comparison: [
      "وتتسق هذه النتيجة جزئيًا مع ما أورده (المؤلف، السنة)، بيد أنها تختلف من حيث ...",
      "وبالمقارنة مع النطاق المجاور، يُلاحظ تباين في ... قد يُعزى إلى ..."
    ],
    limitation: [
      "تقتصر دلالة هذه النتائج على نطاق الرصد المتاح؛ إذ تحدّ فجوات البيانات من التعميم خارج منطقة الدراسة."
    ]
  }
});

const KNOWN_ERROR_PATTERNS_NEVER_LEARN = [
  /بإرتفاع|إستخدام|إستخراج|إقتصاد|إنتشار|بواسطة\s+استخدام|العدد\s+الإجمالي\s+الكلي/u,
  /تم\s+القيام\s+بإجراء\s+عملية/u
];

export function adaptArabicAcademicStyle(samples, { consent, projectId, language = "ar", allowCrossProject = false } = {}) {
  if (consent?.approved !== true || consent?.local_only !== true) {
    throw Error("Explicit local researcher consent required for style adaptation");
  }
  if (typeof projectId !== "string" || !projectId.trim()) {
    throw Error("Explicit projectId required for project-isolated style profile");
  }
  if (!Array.isArray(samples) || !samples.length || samples.length > 30) {
    throw Error("1-30 authorized samples required");
  }
  const filteredErrorSignals = [];
  const cleanedSamples = samples.map((s, idx) => {
    let txt = String(s ?? "");
    txt = txt.replace(/﴿[^﴾]+﴾/gu, " ");
    for (const errRe of KNOWN_ERROR_PATTERNS_NEVER_LEARN) {
      if (errRe.test(txt)) {
        filteredErrorSignals.push({ sample_index: idx, pattern: errRe.source, action: "EXCLUDED_NEVER_LEARN_ERROR" });
        txt = txt.replace(errRe, " ");
      }
    }
    return txt.trim();
  }).filter(Boolean);

  if (!cleanedSamples.length) throw Error("No usable authorized text after excluding protected/erroneous spans");
  const base = profileWriting(cleanedSamples, consent, { language, scope: `project:${projectId}` });
  const connectors = {};
  for (const s of cleanedSamples) {
    for (const c of (s.match(/(?:إذ|حيث|بيد أن|غير أن|في حين|واستنادًا إلى|وبالمقارنة مع|وعلى الرغم من|كما|بينما)/gu) || [])) {
      connectors[c] = (connectors[c] || 0) + 1;
    }
  }
  const hedgingCount = cleanedSamples.reduce((acc, s) => acc + ((s.match(/(?:قد|ربما|يُحتمل|ضمن حدود|تشير|محتمل)/gu) || []).length), 0);
  const sentenceLen = base.observed_patterns.mean_sentence_words;
  const preferredSentenceBand = sentenceLen < 14 ? "concise" : sentenceLen <= 26 ? "balanced_academic" : "elaborated";

  return {
    schema_version: "1.0.0",
    project_id: projectId,
    cross_project_persistence: allowCrossProject === true && consent.cross_project_approved === true,
    language,
    register_target: "modern_standard_academic_arabic",
    diacritization_modes_preserved: ["D0", "D1", "D2", "D3", "D4", "D5"],
    quranic_imitation_forbidden: true,
    verbatim_phrase_copying: false,
    observed_style_features: {
      mean_sentence_words: Number(sentenceLen.toFixed(2)),
      preferred_sentence_band: preferredSentenceBand,
      connector_profile: connectors,
      hedging_markers_observed: hedgingCount,
      punctuation: base.observed_patterns.punctuation
    },
    filtered_errors_never_learned: filteredErrorSignals,
    discourse_templates: ARABIC_ACADEMIC_DISCOURSE_TEMPLATES,
    consent: { approved: true, local_only: true, revocable: true, date: consent.date ?? null },
    status: "AUTHORIZED_PROJECT_STYLE_PROFILE"
  };
}

export {
  reviewAcademicWritingAuthenticity,
  verifyAuthenticityEdit,
  preparePreDraftAuthenticityContext,
  proposeContextualEdit,
  toUnifiedDocxFindings,
  loadAwtRules,
} from "./academic_writing_authenticity.mjs";
