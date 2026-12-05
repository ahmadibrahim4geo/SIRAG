export function canonicalLanguage(tag){if(typeof tag!=="string"||!tag.trim()||tag.length>100)throw Error("Explicit valid language tag required");try{const locale=Intl.getCanonicalLocales(tag.trim())[0];if(!locale)throw Error();return locale}catch{throw Error("Invalid BCP 47 language tag")}}

export function localeContract(input){if(!input||typeof input!=="object")throw Error("Language contract required");const output=canonicalLanguage(input.output_language),source=(input.source_languages??[]).map(canonicalLanguage),search=(input.search_languages??[]).map(canonicalLanguage),review=(input.review_languages??[output]).map(canonicalLanguage);const primary=tag=>tag.split("-")[0].toLowerCase();const script=tag=>{try{return new Intl.Locale(tag).maximize().script}catch{return null}};const direction=tag=>["Arab","Hebr","Thaa","Nkoo","Adlm","Rohg","Syrc","Samr","Mand"].includes(script(tag))?"rtl":script(tag)?"ltr":"review_required";return {output_language:output,source_languages:[...new Set(source)],search_languages:[...new Set(search)],review_languages:[...new Set(review)],text_direction:direction(output),review_routes:[...new Set(review.map(t=>primary(t)==="ar"?"arabic-proofreading":primary(t)==="en"?"english-proofreading":"academic-translation"))],preserve_original_titles:true,language_capability:"VERIFY_HOST_AND_LANGUAGE_TOOLS",limitations:"No translation, proofreading engine or language detection is performed by this contract."}}

export function multilingualQueries(topic,variants){if(typeof topic!=="string"||!topic.trim()||!Array.isArray(variants)||!variants.length)throw Error("Topic and reviewed language-specific query variants required");const seen=new Set(),queries=[];for(const v of variants){const language=canonicalLanguage(v.language);if(typeof v.query!=="string"||!v.query.trim()||v.query.length>1000||v.reviewed!==true)throw Error("Reviewed explicit query required");const key=language+"|"+v.query.normalize("NFKC").trim();if(seen.has(key))continue;seen.add(key);queries.push({language,query:v.query.trim(),source_type:v.source_type??"scientific",status:"PLANNED_NOT_EXECUTED"})}return {topic,queries,coverage:"PLANNED_ONLY",network_performed:false,limitations:"Record actual query, database, date, filters, retrieved records and exclusions when authorized; never infer exhaustive coverage."}}

export function protectedTokens(text){if(typeof text!=="string")throw Error("Text required");return text.match(/https?:\/\/[^\s]+|10\.\d{4,9}\/[^\s]+|[+\-−]?\p{Nd}+(?:[.,٫٬]\p{Nd}+)*(?:\s?[%٪])?/gu)??[]}

export function translationCheck(original,translated){const a=protectedTokens(original),b=protectedTokens(translated);const normalize=s=>s.replace(/[٠-٩۰-۹]/g,c=>String(c.charCodeAt(0)-(c<="٩"?0x660:0x6f0))).replace(/−/g,"-").replace(/٫/g,".").replace(/٪/g,"%").replace(/\s+%$/,"%");const left=a.map(normalize).sort(),right=b.map(normalize).sort();return {status:JSON.stringify(left)===JSON.stringify(right)?"TOKENS_PRESERVED_REVIEW_REQUIRED":"TOKEN_MISMATCH",original_token_count:a.length,translated_token_count:b.length,semantic_review_required:true,limitations:"Token inventory is not semantic equivalence, equation or citation correctness. Decimal/grouping changes need explicit review."}}

const TERM_CONCEPT_CLUSTERS=[
 {concept_id:"spatial-resolution",en:"Spatial resolution",variants:["التمييز المكاني","الاستبانة المكانية","الدقة المكانية للخلية","حجم البكسل"],confusables:["الدقة الموضعية","Positional accuracy"],note:"Do not switch inconsistently between الاستبانة المكانية and التمييز المكاني within one manuscript unless defined separately; distinguish pixel size from positional RMSE."},
 {concept_id:"land-cover-vs-use",en:"Land cover / Land use",variants:["غطاء الأرض","الغطاء الأرضي","استخدامات الأرض","استعمالات الأرض"],confusables:["اعتبارهما مترادفين دون تمييز"],note:"Keep biophysical Land Cover distinct from socioeconomic Land Use."},
 {concept_id:"susceptibility-vs-hazard-risk",en:"Susceptibility / Hazard / Risk",variants:["قابلية الحدوث","القابلية للانهيارات","الظاهرة الخطرة","المخاطر الطبيعية"],confusables:[],note:"Maintain distinct terminology across susceptibility index, probabilistic hazard, exposure, vulnerability, and risk."},
 {concept_id:"lst-vs-air-temp",en:"Land Surface Temperature vs Air Temperature",variants:["درجة حرارة السطح","حرارة سطح الأرض","درجة حرارة الهواء"],confusables:[],note:"Keep satellite radiometric LST separate from ambient 2m shelter air temperature."}
];

/**
 * Check Arabic/bilingual terminological consistency across a draft (SIRAG Phase 08 / N14),
 * skipping protected spans (`«...»`, `` `...` ``, `﴿...﴾`, `EPSG:...`, URLs, DOIs).
 */
export function checkTermConsistency(text,preferredTerms={}){
 if(typeof text!=="string"||!text.trim())throw Error("Non-empty text required for term consistency check");
 const masked=text.replace(/https?:\/\/\S+|10\.\d{4,9}\/\S+|«[^»]*»|﴿[^﴾]*﴾|`[^`\n]*`|EPSG:\d+|\$[^$\n]+\$/gu,m=>" ".repeat(m.length));
 const issues=[];
 for(const cluster of TERM_CONCEPT_CLUSTERS){
  const found=cluster.variants.filter(v=>masked.includes(v));
  if(cluster.concept_id==="spatial-resolution"){
   const resTerms=["التمييز المكاني","الاستبانة المكانية","الاستبانة","الدقة الشبكية"].filter(v=>masked.includes(v));
   const preferred=preferredTerms[cluster.en]??preferredTerms["Spatial resolution"]??null;
   if(resTerms.length>1){
    issues.push({issue_id:`TERM-DRIFT-${cluster.concept_id.toUpperCase()}`,concept:cluster.en,detected_variants:resTerms,preferred_term:preferred,classification:"STYLE_SUGGESTION",auto_apply:false,reason:cluster.note});
   } else if(preferred&&resTerms.length===1&&resTerms[0]!==preferred){
    issues.push({issue_id:`TERM-PREF-${cluster.concept_id.toUpperCase()}`,concept:cluster.en,detected_variants:resTerms,preferred_term:preferred,classification:"STYLE_SUGGESTION",auto_apply:false,reason:`Researcher/institutional preference specifies "${preferred}" rather than "${resTerms[0]}".`});
   }
  } else if(found.length>1&&(cluster.concept_id==="land-cover-vs-use"||cluster.concept_id==="lst-vs-air-temp")){
   issues.push({issue_id:`TERM-BOUNDARY-${cluster.concept_id.toUpperCase()}`,concept:cluster.en,detected_variants:found,classification:"SCIENTIFIC_REVIEW",auto_apply:false,reason:cluster.note});
  }
 }
 for(const [enKey,prefAr] of Object.entries(preferredTerms)){
  if(typeof prefAr!=="string"||!prefAr.trim())continue;
  if(enKey==="Spatial resolution"||masked.includes(enKey))continue;
 }
 return {status:issues.length?"TERM_CONSISTENCY_REVIEW":"TERM_CONSISTENCY_OK",issues,protected_spans_preserved:true,auto_apply:false};
}

export function diacritizePolicyContract(input = {}) {
 const mode = String(input.mode ?? "D1").toUpperCase();
 const operation = String(input.operation ?? "ADD").toUpperCase();
 if (!["D0", "D1", "D2", "D3", "D4", "D5"].includes(mode)) throw Error(`Unsupported DIA mode: ${mode}`);
 if (!["ADD", "COMPLETE", "REVIEW", "CORRECT", "REMOVE", "COMPARE", "EXPLAIN", "PRONUNCIATION_GUIDE", "CUSTOM_SCOPE"].includes(operation)) {
  throw Error(`Unsupported DIA operation: ${operation}`);
 }
 return {
  mode,
  operation,
  preserve_existing_marks: input.preserve_existing_marks ?? (operation !== "CORRECT"),
  allow_mark_correction: input.allow_mark_correction ?? (operation === "CORRECT"),
  protect_quotes: input.protect_quotes ?? true,
  external_services_allowed: false,
  base_text_immutable: true,
  engine_entrypoint: "scripts/diacritization/operations.py"
 };
}

export function translationPipelineContract(input = {}) {
 const direction = String(input.direction ?? "en-ar").toLowerCase();
 const requested = String(input.assurance_level ?? "L2").toUpperCase();
 const t1 = new Set(["en-ar", "ar-en"]);
 const t2 = new Set(["fr-ar", "ar-fr", "es-ar", "ar-es", "de-ar", "ar-de", "ru-ar", "ar-ru", "zh-ar", "ar-zh"]);
 const tier = t1.has(direction) ? "T1" : t2.has(direction) ? "T2" : "T3";
 if (!["L0","L1","L2","L3"].includes(requested)) throw Error("Unsupported translation assurance level");
 const effective = requested === "L0" ? "L0" : "L1";
 return {
  direction,
  language_tier: tier,
  requested_level: requested,
  effective_assurance_level: effective,
  assurance_basis: "LOCAL_DRAFT_AUDIT_CEILING",
  hidden_pivot_allowed: false,
  target_diacritization_mode: String(input.target_diacritization_mode ?? "D0").toUpperCase(),
  mqm_profile: input.mqm_profile ?? "SIRAG-MQM-derived-1-5-10",
  engine_entrypoint: "scripts/translation/pipeline.py"
 };
}
