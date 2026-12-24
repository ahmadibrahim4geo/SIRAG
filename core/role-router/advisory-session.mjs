import {win32,posix} from "node:path";
import {appendFileSync,mkdirSync,writeFileSync} from "node:fs";
import path from "node:path";
import {selectExecutionMode,verifyExecutionMode} from "./execution-mode-v10.mjs";
import {createWorkflow,resumeWorkflow,recordWorkflowOutcome} from "./workflow-state-v10.mjs";
import {allowAction} from "../../scripts/core.mjs";
import {createHash} from "node:crypto";
import {resolveRoute} from "./router.mjs";
import {compileMixPlan,exportMixProfile} from "./mix-planner.mjs";
import {academicBoard,academicProductRoute,captureProduct,outlineSections,writingOutlineScope,planResearchBoard} from "./academic-product.mjs";

const fields=["idea","purpose","discipline","geography","period","data","academic_level","guidelines","constraints","language"];
const questions={
 idea:"ما الموضوع أو المجال الذي يثير اهتمامك؟",
 purpose:"ما نوع المخرج الذي تحتاجه: بحث، رسالة، تقرير، أم مقترح؟",
 discipline:"ما التخصص أو المجال الذي تريد التركيز عليه؟",
 geography:"هل توجد منطقة دراسة محددة؟",
 period:"هل توجد فترة زمنية محددة؟",
 data:"هل لديك بيانات بالفعل أم نبحث عن مصادر مناسبة؟",
 academic_level:"ما المرحلة الأكاديمية؟",
 guidelines:"هل توجد تعليمات للجامعة أو المجلة؟",
 constraints:"ما القيود المهمة مثل الوقت والبرامج والموارد؟",
 language:"ما لغة البحث المطلوبة؟"
};
const routes={
 spelling:["proofreading"],grammar:["proofreading"],punctuation:["proofreading"],
 style:["academic-editing"],paragraph:["academic-editing"],authenticity:["academic-editing","scientific-review"],
 redundancy:["content-reduction"],padding:["content-reduction"],digression:["content-reduction"],
 similarity:["similarity"],
 structure:["document-formatting"],formatting:["document-formatting"],numbering:["document-formatting"],
 sources:["reference-verification"],claims:["reference-verification"],
 scientific_hedging:["reference-verification","scientific-review"],
 contradiction:["contradiction-detection"],science:["scientific-review"],
 methodology:["scientific-review","research-planning"],statistics:["statistical-review"],data:["local-data-inspection"],
 maps:["map-analysis"],charts:["chart-analysis"],tables:["table-analysis"],
 diacritization:["arabic-diacritization"],translation:["academic-translation"],
 idea:["research-planning","literature-review"],discovery:["source-discovery","data-discovery","research-planning","literature-review"]
};
const editCategories=new Set(["spelling","grammar","punctuation","style","paragraph","authenticity","redundancy","padding","digression","similarity","structure","formatting","numbering","diacritization","translation","sources","claims","scientific_hedging","contradiction","science","methodology","statistics","data","maps","charts","tables"]);
const factual=new Set(["sources","claims","scientific_hedging","contradiction","science","methodology","statistics","data","maps","charts","tables"]);
const modes=new Set(["advise","review-only","propose","edit","create"]);
const dialogueModes=new Set(["quick","guided","expert","delegated","mix","tutor","writing_coach"]);
const sha=/^[a-f0-9]{64}$/i;
const copy=x=>structuredClone(x);
function str(x,label){if(typeof x!=="string"||!x.trim())throw Error("Required "+label);return x;}
function unique(a){return [...new Set(a)]}
function has(s,c){return s.categories.includes(c)}
function contractCheck(c){if(!c||typeof c.task_id!=="string"||!Array.isArray(c.allowed_actions)||!Array.isArray(c.forbidden_actions)||!["ALLOW","DENY"].includes(c.network_policy)||!["LOCAL_ONLY","SUGGEST_MISSING","ALLOW_VERIFIED_EXTERNAL","APPROVE_EACH_SOURCE"].includes(c.data_policy))throw Error("Locked TaskContract required")}
function need(s,action){if(!allowAction(s.contract,action))throw Error("TaskContract denies "+action)}
function validCategories(a){if(!Array.isArray(a)||!a.length||a.some(c=>!Object.hasOwn(routes,c)))throw Error("Explicit supported review categories required");return unique(a)}
export function startSession({id,contract,mode,categories,locale="ar",entry,consent=false,document=null,locations=[],dialogue_mode="guided",product=null}){
 contractCheck(contract);if(!modes.has(mode)||!["no-topic","idea","proposal","manuscript","revision"].includes(entry))throw Error("Explicit entry and mode required");
 if(!dialogueModes.has(dialogue_mode))throw Error("Explicit dialogue mode (quick|guided|expert|delegated|mix|tutor|writing_coach) required");
 if(document!==null&&(!sha.test(document.sha256)||typeof document.id!=="string"))throw Error("Document version needs ID and SHA-256");
 if(["manuscript","revision"].includes(entry)&&!document)throw Error("Manuscript requires exact version");
 if(!Array.isArray(locations)||locations.some(x=>typeof x!=="string"||!x))throw Error("Explicit locator scope");
 const session={schema:1,id:str(id,"session ID"),revision:0,contract:copy(contract),mode,dialogue_mode,categories:validCategories(categories),locale,entry,consent:consent===true,locations:unique(locations),goal_card:null,font_profile:null,exchange_log:[],answers:{},asked:[],assumptions:[],documents:document?[copy(document)]:[],active:document?.sha256??null,issues:[],coverage:[],discovery:[],directions:[],chosen_direction:null,milestones:[],understanding:[],dialogue:[],viewpoints:[],pagination_choices:[],style_guidance:[],events:[],academic_product:null};
 if(product!==null)session.academic_product={...captureProduct(product,session),intake_revision:0};
 return session;
}
export function migrateSession(raw){
 if(!raw||typeof raw!=="object"||raw.schema!==1)throw Error("Unsupported session snapshot");
 const s=copy(raw);
 s.dialogue_mode=dialogueModes.has(s.dialogue_mode)?s.dialogue_mode:"guided";
 if(!Object.hasOwn(s,"goal_card"))s.goal_card=null;
 if(!Object.hasOwn(s,"font_profile"))s.font_profile=null;
 if(!Array.isArray(s.exchange_log))s.exchange_log=[];
 return s;
}
function next(s,type,data={}){const n=copy(s);n.revision++;n.events.push({revision:n.revision,type,...data});return n}
function currentProduct(s){
 const product=s.academic_product;
 return product?.scope_revision===(s.scope_revision??0)&&product.document_version===s.active?product:null;
}
export function setAcademicProduct(s,brief){
 const n=next(s,"academic_product",{kind:brief?.kind});n.academic_product={...captureProduct(brief,s),intake_revision:n.revision};
 return n;
}
export function proposeAcademicOutline(s,{sections,reason}){
 const product=currentProduct(s);
 if(!product||!["create","continue","edit"].includes(product.work))throw Error("Active writing product required");
 const n=next(s,"academic_outline_proposed");
 const previous=product.outline_proposal;
 if(previous?.decision==="accepted"){
  n.academic_product.accepted_outline={sections:copy(previous.sections),revision:previous.revision};
 }
 n.academic_product.outline_proposal={sections:outlineSections(sections),reason:str(reason,"reason"),revision:n.revision,decision:"pending"};
 return n;
}
export function decideAcademicOutline(s,{revision,decision}){
 const proposal=currentProduct(s)?.outline_proposal;
 if(!proposal||proposal.revision!==revision||!["pending","deferred"].includes(proposal.decision)||!["accepted","rejected","deferred"].includes(decision))throw Error("Current outline proposal and explicit decision required");
 const n=next(s,"academic_outline_decided",{revision,decision});
 n.academic_product.outline_proposal.decision=decision;
 return n;
}
function effectiveOutline(product){
 const proposal=product.outline_proposal;
 if(proposal?.decision==="accepted")return proposal.sections;
 return product.accepted_outline?.sections??product.outline?.sections??null;
}
function productSummary(s){
 const product=currentProduct(s);
 if(!product)return null;
 const route=academicProductRoute(product,s.locale);
 route.guidance_response=s.answers.guidelines?.status??null;
 if(Object.hasOwn(s.answers,"guidelines")||s.asked.includes("guidelines"))route.question=null;
 const outline=effectiveOutline(product);
 const writing=["create","continue"].includes(product.work)&&!["source-table","source-report"].includes(product.kind);
 const production_scope=writing ? writingOutlineScope(outline,product.extent,s.locations) : null;
 return {...product,route,effective_outline:outline,production_scope};
}

export function academicProductionHandoff(s,{operation,spec}){
 contractCheck(s.contract);
 const product=currentProduct(s);
 if(!product||!["create","continue"].includes(product.work))throw Error("Current session writing product required");
 if(!spec||typeof spec!=="object"||Array.isArray(spec))throw Error("Production spec required");
 const sourceProduct=["source-table","source-report"].includes(product.kind);

 if(operation==="discover"){
  if(!sourceProduct||product.source_policy==="provided-only")throw Error("Session does not authorize data-source discovery");
  need(s,"analyze");
  if(spec.provider_queries?.length&&spec.plan_only!==true){
   if(s.contract.data_policy==="LOCAL_ONLY")throw Error("Session allows local catalog discovery only");
   need(s,"network");
  }
  return spec;
 }

 if(s.mode!=="create")throw Error("Session creation mode required for assembly");
 need(s,"draft");
 if(operation==="source-product"){
  const expectedKind={table:"source-table",report:"source-report"}[spec.mode];
  if(!sourceProduct||product.kind!==expectedKind)throw Error("Source delivery mode differs from session product");
  return spec;
 }
 if(operation!=="docx"||sourceProduct||spec.genre!==product.kind)throw Error("DOCX genre differs from session product");
 need(s,"create_output");
 const projectOutline=effectiveOutline(product);
 const selection=writingOutlineScope(projectOutline,product.extent,s.locations);
 if(selection.status==="OUTLINE_REQUIRED")throw Error("Current researcher-supplied or accepted outline required");
 if(selection.status==="SECTION_SCOPE_CONFLICT")throw Error("Whole-document production conflicts with selected section locations");
 if(selection.status!=="READY")throw Error("Partial DOCX production requires authorized section or section-tree IDs in the current approved outline");
 const outline=selection.outline;
 if(spec.approved_outline!==undefined&&JSON.stringify(outlineSections(spec.approved_outline))!==JSON.stringify(outline)){
  throw Error("DOCX outline differs from current session outline");
 }
 const assembly={...spec,approved_outline:outline};
 if(spec.approved_project_outline!==undefined)throw Error("The project outline for partial DOCX production comes from the current session");
 if(product.extent==="part")assembly.approved_project_outline=projectOutline;
 const guidance=product.guidance;
 if(guidance?.kind==="docx-template"){
  need(s,"read");
  const template={path:guidance.locator,sha256:guidance.sha256};
  if(spec.format_template!==undefined&&
     (spec.format_template?.path!==template.path||spec.format_template?.sha256!==template.sha256)){
   throw Error("DOCX formatting template differs from current session guidance");
  }
  return {...assembly,format_template:template};
 }
 if(spec.format_template!==undefined)throw Error("Register the DOCX formatting template in the current session guidance");
 return assembly;
}

export function manuscriptReviewHandoff(s,args,supportedCategories){
 contractCheck(s.contract);
 const product=currentProduct(s);
 if(!product||!["review","edit"].includes(product.work))throw Error("Current session review or edit product required");
 need(s,"read");
 need(s,"analyze");
 const mode=args.mode??"audit";
 const changesWording=["corrected-copy","track","corrected-paragraphs"].includes(mode);
 if(changesWording&&s.mode!=="edit"){
  throw Error("Session edit mode required to change wording");
 }
 if(mode!=="audit")need(s,"create_copy");
 const scopedCategories=s.categories.filter(category=>supportedCategories.includes(category));
 const categories=args.categories??scopedCategories;
 if(!Array.isArray(categories)||!categories.length||categories.some(category=>!scopedCategories.includes(category))||
    args.include_style===true&&!scopedCategories.includes("style")){
  throw Error("Review categories exceed session scope");
 }
 if(changesWording&&s.issues.some(issue=>issue.version===s.active&&categories.includes(issue.category))){
  throw Error("Use the exact approved issue export for recorded review proposals");
 }
 if(typeof args.text==="string"&&!args.source_path){
  if(mode!=="audit")throw Error("Session text excerpts support audit mode");
  if(s.locations.some(locator=>locator!=="excerpt"))throw Error("Review text exceeds the session excerpt scope");
  const textHash=createHash("sha256").update(args.text,"utf8").digest("hex");
  if(textHash!==s.active?.toLowerCase())throw Error("Pasted text differs from the current session excerpt");
  return {...args,categories};
 }
 if(!args.source_path||!sha.test(s.active??"")||
    args.expected_sha256!==undefined&&String(args.expected_sha256).toLowerCase()!==s.active.toLowerCase()){
  throw Error("DOCX source must match the current session document version");
 }
 const scopedIndices=s.locations.map(locator=>/^paragraph:(0|[1-9][0-9]*)$/u.exec(locator));
 if(scopedIndices.some(match=>!match||!Number.isSafeInteger(Number(match[1])))){
  throw Error("Session DOCX review requires zero-based paragraph:<index> locators");
 }
 const indices=scopedIndices.map(match=>Number(match[1]));
 const paragraph_indices=args.paragraph_indices??(indices.length?indices:undefined);
 if(indices.length&&(!Array.isArray(paragraph_indices)||paragraph_indices.some(index=>!indices.includes(index)))){
  throw Error("Review paragraphs exceed session scope");
 }
 return {...args,categories,paragraph_indices,expected_sha256:s.active};
}

export function sessionSourceFolder(s){
 contractCheck(s.contract);
 need(s,"read");
 const product=currentProduct(s);
 const folder=product?.source_folder;
 if(!folder)throw Error("Current session requires an authorized source folder");
 if(!academicBoard(s,product).some(role=>role.id==="source-verifier")){
  throw Error("Source folder reading exceeds the current session scope");
 }
 return folder;
}

function roleInputHash(s, product){
 const binding = [
  s.id, s.active, s.contract, s.mode, s.categories, s.locations, s.scope_revision??0,
  product?.kind??null, product?.work??null, product?.extent??null, product?.source_policy??null,
  product?.intake_revision??null, product?.outline??null,
  product?.outline_proposal??null, product?.guidance??null, product?.source_folder??null
 ];
 return createHash("sha256").update(JSON.stringify(binding)).digest("hex");
}

function verifyRoleResult(result, inputHash, readRoleResult){
 const {evidence,id,status} = result;
 if (evidence?.kind !== "local-json-result" || !sha.test(evidence.sha256??"") ||
     evidence.input_sha256 !== inputHash || typeof evidence.locator !== "string" ||
     !/^(?:\/(?:[^~/]|~[01])*)+$/u.test(evidence.locator) || evidence.locator.length > 1000 ||
     typeof evidence.path !== "string" || !/\.json$/iu.test(evidence.path) || !readRoleResult) {
  throw Error("Role PASS requires a current local JSON result with SHA-256 and JSON Pointer");
 }
 const bytes = readRoleResult(evidence.path);
 if (createHash("sha256").update(bytes).digest("hex") !== evidence.sha256.toLowerCase()) {
  throw Error("Role evidence SHA-256 mismatch");
 }
 let located = JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(bytes));
 for (const component of evidence.locator.slice(1).split("/")) {
  const key = component.replace(/~1/gu,"/").replace(/~0/gu,"~");
  if (!located || typeof located !== "object" || !Object.hasOwn(located,key)) {
   throw Error("Role evidence JSON Pointer does not exist");
  }
  located = located[key];
 }
 if (located?.role_id !== id || located.status !== status || located.input_sha256 !== inputHash ||
     typeof located.run_id !== "string" || !located.run_id.trim()) {
  throw Error("Role, run ID, outcome or input version does not match the local result");
 }
}

function boardPlan(s,readRoleResult){
 const product=currentProduct(s);
 const input_sha256=roleInputHash(s,product);
 return academicBoard(s,product).map(role=>{
  const result=(s.board_evidence??[]).findLast(row=>row.id===role.id&&row.version===s.active&&
    row.scope_revision===(s.scope_revision??0)&&row.intake_revision===(product?.intake_revision??null)&&
    row.outline_revision===(product?.outline_proposal?.revision??null)&&row.outline_decision===(product?.outline_proposal?.decision??null));
  let status=result?.status??"NOT_RUN";
  if(status==="PASS"){
   try{
    need(s,"read");
    verifyRoleResult(result,input_sha256,readRoleResult);
   }catch{
    status="PARTIAL";
   }
  }
  return {...role,status,input_sha256,evidence:result?.evidence??null};
 });
}

export function recordResearchRole(s,{id,status,evidence},readRoleResult){
 const product=currentProduct(s);
 if(!academicBoard(s,product).some(role=>role.id===id)||!["PASS","PARTIAL","FAIL","BLOCKED","NOT_APPLICABLE"].includes(status))throw Error("Scoped role and observed outcome required");
 if(status==="PASS" && typeof evidence==="string") {
  str(evidence,"role evidence locator or reason");
  status="PARTIAL";
 } else if(status==="PASS") {
  need(s,"read");
  verifyRoleResult({id,status,evidence},roleInputHash(s,product),readRoleResult);
 } else {
  str(evidence,"role evidence locator or reason");
 }
 const n=next(s,"research_role_observation",{id,status});
 (n.board_evidence??=[]).push({id,status,evidence,version:s.active,scope_revision:s.scope_revision??0,
  intake_revision:product?.intake_revision??null,outline_revision:product?.outline_proposal?.revision??null,
  outline_decision:product?.outline_proposal?.decision??null});
 return n;
}
export function answer(s,key,status,value=null){
 if(!fields.includes(key)||!["known","unknown","delegated","not-applicable"].includes(status)||status==="known"&&(typeof value!=="string"||!value.trim()))throw Error("Invalid answer");
 const n=next(s,"answer",{key,status});n.answers[key]={status,value:status==="known"?value:null};return n;
}
export function delegateUnknowns(s){
 const n=next(s,"delegate_unknowns");for(const k of fields)if(!Object.hasOwn(n.answers,k))n.answers[k]={status:"delegated",value:null};for(const q of n.dialogue??[])if(q.version===n.active&&q.scope_revision===(n.scope_revision??0)&&["pending","asked"].includes(q.status)&&q.required!==true){q.status="delegated";q.answer=null;}return n;
}
export function questionPlan(s,maximum=1){
 if(!Number.isInteger(maximum)||maximum<1||maximum>3)throw Error("Ask at most three questions per round");
 const followups=(s.dialogue??[]).filter(q=>q.status==="pending"&&q.version===s.active&&q.scope_revision===(s.scope_revision??0));
 if(followups.length)return followups.slice(0,maximum).map(q=>({key:q.id,question:q.question,stage:q.stage,reason:q.reason}));
 const product=currentProduct(s);
 if(product){
  const route=academicProductRoute(product,s.locale);
  if(route.needs_guidance&&!Object.hasOwn(s.answers,"guidelines")&&!s.asked.includes("guidelines"))return [{key:"guidelines",question:route.question}];
  if(product.work!=="discuss")return [];
 }
 if(!["no-topic","idea","proposal"].includes(s.entry))return [];
 return fields.filter(k=>!Object.hasOwn(s.answers,k)&&!s.asked.includes(k)).slice(0,maximum).map(k=>({key:k,question:questions[k]}));
}
export function markAsked(s,keys){
 if(!Array.isArray(keys)||!keys.length||keys.length>3||keys.some(k=>!fields.includes(k)||Object.hasOwn(s.answers,k)||s.asked.includes(k)))throw Error("Do not repeat answered or asked questions");
 const n=next(s,"asked",{keys:unique(keys)});n.asked.push(...unique(keys));return n;
}
export function addAssumption(s,key,value){if(!fields.includes(key)||s.answers[key]?.status==="known")throw Error("Do not override known answer");const n=next(s,"assumption",{key});n.assumptions.push({key,value:str(value,"assumption"),status:"PROVISIONAL"});return n}
export function relevantSkills(s){return unique([...s.categories.flatMap(c=>routes[c].flatMap(r=>resolveRoute(r,s.locale))),...(productSummary(s)?.route.skills??[])])}
export function discoveryPlan(s){
 if(!s.categories.some(c=>["idea","discovery"].includes(c)))return [];
 const network=allowAction(s.contract,"network")&&s.contract.data_policy!=="LOCAL_ONLY";
 const downloadable=network&&allowAction(s.contract,"download");
 return [
  {id:"literature",skills:["literature-review","source-verification","research-gap-detection"],needs:"Search actual sources; access, support, novelty limits"},
  {id:"datasets",skills:["data-source-discovery","scientific-data-quality"],needs:"AOI, period, variables, resolution, CRS, license, suitability"},
  {id:"methods",skills:["research-planning","research-feasibility","spatial-methodology-discovery"],needs:"Compare feasible methods and resources"},
  {id:"visuals",skills:["scientific-cartography","scientific-visualization"],needs:"Relevant maps/images, provenance and license; conceptual vs measured"}
 ].map(x=>({...x,status:network?"READY_FOR_AUTHORIZED_DISCOVERY":"BLOCKED_NETWORK",download_allowed:downloadable,execution:"NOT_RUN"}));
}
export function recordDiscovery(s,item){
 if(!discoveryPlan(s).some(x=>x.id===item.id)||!["FOUND","NOT_FOUND","BLOCKED","PARTIAL"].includes(item.status))throw Error("Unknown discovery item");
 if(["FOUND","NOT_FOUND","PARTIAL"].includes(item.status)){if(s.contract.data_policy==="LOCAL_ONLY")throw Error("Local-only discovery");need(s,"network");str(item.query,"actual query");str(item.evidence,"actual evidence or search log");if(item.status==="FOUND")str(item.locator,"source locator")}
 const n=next(s,"discovery",{id:item.id,status:item.status});n.discovery.push(copy(item));return n;
}
function inLocation(s,locator){
 const parent=/^(paragraph:(?:0|[1-9]\d*)):(?:0|[1-9]\d*):(?:0|[1-9]\d*)$/u.exec(locator)?.[1];
 return !s.locations.length||s.locations.includes(locator)||Boolean(parent&&s.locations.includes(parent));
}
export function recordIssue(s,issue){
 need(s,"analyze");if(!has(s,issue.category)||!inLocation(s,issue.locator))throw Error("Outside requested scope");
 if(s.issues.some(x=>x.id===issue.id)||!["confirmed","potential","conflict","improvement","missing"].includes(issue.classification)||!["CRITICAL","MAJOR","MINOR","INFO"].includes(issue.severity))throw Error("Invalid issue");
 for(const k of ["id","locator","original","explanation"])str(issue[k],k);
 if(issue.classification==="confirmed"&&factual.has(issue.category)&&(!issue.evidence?.locator||issue.evidence?.reviewed!==true))throw Error("Confirmed factual issue requires reviewed evidence");
 if(issue.proposed!==null&&issue.proposed!==undefined&&typeof issue.proposed!=="string")throw Error("Invalid proposed replacement");
 const n=next(s,"issue",{id:issue.id});n.issues.push({...copy(issue),version:s.active,decision:"pending",proposal_revision:1,applied:false});return n;
}
export function decide(s,id,decision,replacement,options={}){
 if(!["accepted","rejected","deferred","revised","reopened"].includes(decision))throw Error("Unknown decision");
 const n=next(s,"decision",{id,decision});const x=n.issues.find(i=>i.id===id);
 if(!x||x.version!==s.active||x.applied||!has(s,x.category)||!inLocation(s,x.locator))throw Error("Stale, applied or out-of-scope issue");
 if(x.decision==="rejected"&&decision!=="reopened")throw Error("Rejected issue must explicitly reopen");
 if(decision==="accepted"&&typeof x.proposed!=="string")throw Error("No concrete proposed edit");
 if(decision==="revised"){x.proposed=str(replacement,"replacement");x.proposal_revision++;x.decision="pending"}
 else x.decision=decision==="reopened"?"pending":decision;
 // P14 §10.4 (ج-2 / F-08): record privacy-safe point-of-use decision for E-T3 metrics (no manuscript text).
 const mappedDecision=decision==="accepted"?"ACCEPT":decision==="rejected"?"REJECT":decision==="deferred"?"DEFER":null;
 if(mappedDecision){
  (n.decision_log??=[]).push({
   capability:x.category,
   issue_id:x.id,
   decision:mappedDecision,
   reason:typeof options?.reason==="string"&&options.reason.trim()?options.reason.trim().slice(0,300):null,
   sirag_version:"4.2.0",
   recorded_at:new Date().toISOString()
  });
 }
 return n;
}
export function setScope(s,{contract,mode,categories,locations=[]}){
 contractCheck(contract);if(!modes.has(mode)||!Array.isArray(locations)||locations.some(x=>typeof x!=="string"||!x))throw Error("Invalid updated scope");
 const n=next(s,"scope_changed");n.scope_revision=(s.scope_revision??0)+1;n.contract=copy(contract);n.mode=mode;n.categories=validCategories(categories);n.locations=unique(locations);
 for(const x of n.issues)if(x.decision==="accepted"&&!x.applied)x.decision="pending";
 return n;
}
export function coverage(s,{category,locator,status,evidence}){
 need(s,"analyze");if(!has(s,category)||!inLocation(s,locator)||!["COMPLETE","PARTIAL","BLOCKED","NOT_RUN"].includes(status))throw Error("Invalid coverage");
 if(status==="COMPLETE")str(evidence,"coverage evidence");
 const n=next(s,"coverage",{category,locator,status});n.coverage.push({category,locator,status,evidence,version:s.active});return n;
}
export function approvedEdits(s,ids,currentSha){
 if(s.mode!=="edit"||currentSha!==s.active||!sha.test(currentSha))throw Error("Edit mode and exact current source version required");
 need(s,"create_copy");
 if(!Array.isArray(ids)||!ids.length||unique(ids).length!==ids.length)throw Error("Unique selected IDs required");
 return ids.map(id=>{
  const i=s.issues.find(x=>x.id===id);
  if(!i||i.decision!=="accepted"||i.applied||i.version!==currentSha||!has(s,i.category)||!editCategories.has(i.category)||!inLocation(s,i.locator)||typeof i.proposed!=="string")throw Error("Unapproved, stale or out-of-scope issue: "+id);
  if(factual.has(i.category)&&(!i.evidence?.locator||i.evidence?.reviewed!==true||i.classification==="potential"||i.classification==="conflict"))throw Error("Unresolved factual change: "+id);
  return {id:i.id,category:i.category,locator:i.locator,original:i.original,replacement:i.proposed,proposal_revision:i.proposal_revision,source_sha256:currentSha,...(Number.isInteger(i.order)&&i.order>=0?{order:i.order}:{}),...(["rtl","ltr"].includes(i.direction)?{direction:i.direction}:{})};
 });
}
export function recordVersion(s,{id,sha256,source_sha256,applied_ids,verification}){
 if(!sha.test(sha256)||sha256===s.active||s.documents.some(d=>d.sha256===sha256)||!["STRUCTURAL_ONLY","RENDERED_VERIFIED","PARTIAL"].includes(verification))throw Error("New verified version identity required");
 const selected=approvedEdits(s,applied_ids,source_sha256);
 const n=next(s,"new_version",{id,sha256,applied_ids});n.documents.push({id:str(id,"version ID"),sha256,source_sha256,verification});n.active=sha256;
 for(const x of n.issues){if(selected.some(a=>a.id===x.id))x.applied=true;else if(x.decision==="accepted")x.decision="pending";}return n;
}
export function sessionSummary(s,readRoleResult){
 return {academic_product:productSummary(s),research_board:boardPlan(s,readRoleResult),research_board_plan:planResearchBoard(s,currentProduct(s)),...(s.workflow_v10?{workflow_v10:workflowSummary(s,readRoleResult)}:{}),revision:s.revision,mode:s.mode,dialogue_mode:s.dialogue_mode??"guided",categories:s.categories,active:s.active,skills:relevantSkills(s),goal_card:s.goal_card??null,font_profile:s.font_profile??null,exchange_log:s.exchange_log??[],next_questions:questionPlan(s),discovery:discoveryPlan(s),issues:s.issues.map(i=>({id:i.id,decision:i.decision,applied:i.applied,stale:i.version!==s.active})),coverage:s.coverage.filter(x=>x.version===s.active),assumptions:s.assumptions,directions:s.directions,chosen_direction:s.chosen_direction,milestones:s.milestones,discovery_records:s.discovery,understanding:(s.understanding??[]).filter(x=>x.version===s.active),dialogue:(s.dialogue??[]).filter(x=>x.version===s.active&&x.scope_revision===(s.scope_revision??0)),viewpoints:s.viewpoints??[],pagination_choices:s.pagination_choices??[],style_guidance:s.style_guidance??[],pagination_options:paginationOptions(s)};
}

export function recordDirection(s,d){
 if(!s.categories.some(c=>["idea","discovery"].includes(c)))throw Error("Idea exploration not requested");
 need(s,"draft");
 for(const k of ["id","title","question","feasibility","data_needs","method","limitations"])str(d[k],k);
 if(s.directions.some(x=>x.id===d.id))throw Error("Duplicate direction");
 const n=next(s,"direction",{id:d.id});n.directions.push({...copy(d),status:"candidate",novelty:"NOT_ESTABLISHED"});return n;
}
export function chooseDirection(s,id){
 if(!s.directions.some(x=>x.id===id))throw Error("Unknown candidate direction");
 const n=next(s,"choose_direction",{id});n.chosen_direction=id;return n;
}
export function recordMilestone(s,m){
 if(!["question","objectives","hypotheses","outline","sources","data","methods","analysis","validation","deliverables"].includes(m.kind)||!["PROPOSED","APPROVED","PARTIAL","BLOCKED","COMPLETED"].includes(m.status))throw Error("Unknown research milestone");
 need(s,"draft");str(m.description,"milestone description");
 if(m.status==="COMPLETED")str(m.evidence,"actual milestone evidence");
 const n=next(s,"milestone",{kind:m.kind,status:m.status});n.milestones.push(copy(m));return n;
}
export function attachDocument(s,d){
 need(s,"read");if(!d||!sha.test(d.sha256)||s.documents.some(x=>x.sha256===d.sha256))throw Error("New document version required");
 const n=next(s,"attach_document",{id:str(d.id,"document ID"),sha256:d.sha256});n.documents.push(copy(d));n.active=d.sha256;n.entry="manuscript";
 for(const x of n.issues)if(x.decision==="accepted"&&!x.applied)x.decision="pending";
 return n;
}

const stages=new Set(["intake","review","analysis","drafting","validation","delivery"]);
export function recordUnderstanding(s,u){
 need(s,"read");need(s,"analyze");
 if(!s.active||u.version!==s.active||!["COMPLETE","PARTIAL","BLOCKED"].includes(u.status))throw Error("Actual current document version and coverage required");
 for(const k of ["summary","coverage","instructions","evidence"])str(u[k],k);
 const n=next(s,"understanding",{version:s.active,status:u.status});(n.understanding??=[]).push(copy(u));return n;
}
export function proposeQuestion(s,q){
 if(!stages.has(q.stage)||!["clarify","viewpoint","choice","evidence","followup"].includes(q.kind))throw Error("Explicit question stage and purpose required");
 for(const k of ["id","question","reason","topic"])str(q[k],k);
 if(s.active&&!(s.understanding??[]).some(u=>u.version===s.active&&["COMPLETE","PARTIAL"].includes(u.status))&&q.kind!=="evidence")throw Error("Read and understand actual document before consultation");
 if(q.kind==="viewpoint"&&!["advise","review-only","propose"].includes(s.mode)&&q.required!==true)throw Error("Do not delay clear edits with optional questions");
 const history=s.dialogue??[];
 if(history.some(x=>x.id===q.id))throw Error("Duplicate question ID");
 if(history.some(x=>x.topic===q.topic&&x.version===s.active&&x.scope_revision===(s.scope_revision??0)))throw Error("Topic already asked; changed context required");
 const n=next(s,"question",{id:q.id,stage:q.stage});(n.dialogue??=[]).push({...copy(q),version:s.active,scope_revision:s.scope_revision??0,status:"pending"});return n;
}
export function markDialogueAsked(s,ids){
 if(!Array.isArray(ids)||!ids.length||ids.length>3||unique(ids).length!==ids.length)throw Error("One to three questions per round");
 const n=next(s,"dialogue_asked",{ids});
 for(const id of ids){const q=(n.dialogue??[]).find(x=>x.id===id);if(!q||q.status!=="pending"||q.version!==s.active||q.scope_revision!==(s.scope_revision??0))throw Error("Question stale or already asked");q.status="asked";}
 return n;
}
export function answerDialogue(s,id,status,value=null){
 if(!["known","unknown","delegated","not-applicable"].includes(status)||status==="known"&&(typeof value!=="string"||!value.trim()))throw Error("Invalid answer");
 const n=next(s,"dialogue_answer",{id,status});const q=(n.dialogue??[]).find(x=>x.id===id);
 if(!q||!["pending","asked"].includes(q.status)||q.version!==s.active||q.scope_revision!==(s.scope_revision??0))throw Error("Stale or answered question");
 q.status=status;q.answer=status==="known"?value:null;return n;
}
export function recordViewpoint(s,v){
 for(const k of ["topic","viewpoint"])str(v[k],k);
 const n=next(s,"viewpoint",{topic:v.topic});(n.viewpoints??=[]).push({topic:v.topic,viewpoint:v.viewpoint,version:s.active,classification:"RESEARCHER_VIEW_NOT_VERIFIED_FACT"});return n;
}
export function paginationOptions(s){
 if(!s.categories.some(c=>["numbering","formatting","structure"].includes(c)))return [];
 return [{id:"continuous-0",profile:{continuous_pages:{start:0,cover:"visible"}}},{id:"continuous-1",profile:{continuous_pages:{start:1,cover:"visible"}}},...["arabicAbjad","arabicAlpha","lowerRoman","upperRoman","lowerLetter","upperLetter"].map(fmt=>({id:fmt,profile:{page_sections:{preliminary_format:fmt,main_start:1}}}))];
}
export function choosePagination(s,p){
 if(!paginationOptions(s).length||!["institution","researcher","fallback"].includes(p.basis))throw Error("Numbering scope and policy basis required");
 if(p.basis==="institution")str(p.locator,"institution guideline locator");
 if(p.basis==="fallback"&&p.disclosed!==true)throw Error("Fallback must be disclosed");
 const profile=p.profile;
 if(!profile||Object.keys(profile).length!==1)throw Error("Choose one numbering profile");
 if(profile.continuous_pages){const x=profile.continuous_pages;if(!Number.isInteger(x.start)||x.start<0||x.start>9999||!["visible","hidden_counted","excluded"].includes(x.cover))throw Error("Invalid continuous numbering");}
 else if(profile.page_sections){const x=profile.page_sections;if(!["decimal","arabicAbjad","arabicAlpha","lowerRoman","upperRoman","lowerLetter","upperLetter"].includes(x.preliminary_format)||!Number.isInteger(x.main_start)||x.main_start<0||x.main_start>9999)throw Error("Invalid split numbering");}
 else throw Error("Unknown numbering profile");
 const n=next(s,"pagination_choice",{basis:p.basis});(n.pagination_choices??=[]).push({...copy(p),version:s.active,scope_revision:s.scope_revision??0});return n;
}
export function recordStyleGuidance(s,g){
 if(!s.categories.some(c=>["style","paragraph"].includes(c))&&s.mode!=="create")throw Error("Style scope required");
 for(const k of ["feature","guidance","source_id","locator"])str(g[k],k);
 if(g.reviewed!==true||g.use_permitted!==true||!["FULL_TEXT","USER_PROVIDED"].includes(g.access))throw Error("Actual inspected text required");
 if(g.kind==="researcher-correction"&&g.consent!==true)throw Error("Consent required to learn from researcher corrections");
 if(!["academic-source","researcher-correction","institution"].includes(g.kind))throw Error("Style source kind required");
 if(g.guidance.length>500)throw Error("Store abstract guidance, not passages");
 const n=next(s,"style_guidance",{feature:g.feature});(n.style_guidance??=[]).push({feature:g.feature,guidance:g.guidance,source_id:g.source_id,locator:g.locator,kind:g.kind,access:g.access,version:s.active});return n;
}
export function setDialogueMode(s,dialogueMode){
 if(!dialogueModes.has(dialogueMode))throw Error("Valid dialogue mode (quick|guided|expert|delegated|mix|tutor|writing_coach) required");
 const n=next(s,"dialogue_mode",{dialogue_mode:dialogueMode});n.dialogue_mode=dialogueMode;return n;
}
export function recordGoalCard(s,card){
 if(!card||typeof card!=="object")throw Error("Goal card object required");
 str(card.goal,"goal");
 const status=card.status??"pending";
 if(!["pending","approved","modified","delegated","cancelled"].includes(status))throw Error("Valid goal card status required");
 const n=next(s,"goal_card",{status});
 n.goal_card={
  goal:card.goal,
  scope:typeof card.scope==="string"?card.scope:"",
  deliverables:Array.isArray(card.deliverables)?copy(card.deliverables):[],
  available_data:Array.isArray(card.available_data)?copy(card.available_data):[],
  constraints:Array.isArray(card.constraints)?copy(card.constraints):[],
  missing_decisions:Array.isArray(card.missing_decisions)?copy(card.missing_decisions):[],
  status,
  scope_revision:n.scope_revision??0
 };
 return n;
}
export function chooseFontProfile(s,choice){
 if(!choice||typeof choice!=="object"||!["institution","researcher","fallback"].includes(choice.basis))throw Error("Font profile basis (institution|researcher|fallback) required");
 str(choice.profile_id,"profile_id");
 if(choice.basis==="institution")str(choice.locator,"institution guideline locator");
 if(choice.basis==="fallback"&&choice.disclosed!==true)throw Error("Fallback font choice must be disclosed");
 const n=next(s,"font_profile",{profile_id:choice.profile_id,basis:choice.basis});
 n.font_profile={profile_id:choice.profile_id,basis:choice.basis,overrides:choice.overrides?copy(choice.overrides):null,locator:choice.locator??null,disclosed:choice.disclosed===true};
 return n;
}
export function recordUserTurn(s,turn){
 if(!turn||typeof turn!=="object"||!["researcher","agent"].includes(turn.role)||!["question","answer","note","clarification"].includes(turn.kind))throw Error("Valid turn role and kind required");
 str(turn.content,"turn content");
 if(turn.stage&&!stages.has(turn.stage))throw Error("Invalid turn stage");
 const n=next(s,"user_turn",{role:turn.role,kind:turn.kind});
 (n.exchange_log??=[]).push({revision:n.revision,role:turn.role,kind:turn.kind,content:turn.content,stage:turn.stage??"intake",active_document:s.active});
 return n;
}

const VALID_NET_MODES=new Set(["OFF","METADATA_ONLY","DOWNLOAD_APPROVED"]);
const VALID_WRITE_MODES=new Set(["NEW_COPY_ONLY","TRACK_CHANGES","READ_ONLY_DENY_EDIT"]);
const VALID_AUTONOMY=new Set(["Quick","Guided","Expert","Delegated","Mix","Plan","Research","Tutor","Writing Coach"]);
const STOP_GATE_REASONS=new Set(["conflicting_sources","unclear_license","scope_or_size_exceeded","unexpected_diagnostic_shock","outside_charter_dir","network_disallowed"]);

/**
 * Bind an explicit SessionCharter (T5.1.3 / §5.3) to an advisory session with canonical SHA-256 digest.
 */
export function setSessionCharter(s,input={}){
 const net=input.network_mode??(s.contract?.network_policy==="ALLOW"?"DOWNLOAD_APPROVED":"OFF");
 const write=input.write_mode??"NEW_COPY_ONLY";
 const auto=input.autonomy_mode??"Guided";
 if(!VALID_NET_MODES.has(net))throw Error("Invalid charter network_mode (OFF|METADATA_ONLY|DOWNLOAD_APPROVED)");
 if(!VALID_WRITE_MODES.has(write))throw Error("Invalid charter write_mode");
 if(!VALID_AUTONOMY.has(auto))throw Error("Invalid charter autonomy_mode");
 const base={
  charter_id:input.charter_id??`charter-${s.id}`,
  allowed_read_dirs:Array.isArray(input.allowed_read_dirs)?copy(input.allowed_read_dirs):copy(s.locations??[]),
  allowed_write_dirs:Array.isArray(input.allowed_write_dirs)?copy(input.allowed_write_dirs):[],
  network_mode:net,
  allowed_domains:Array.isArray(input.allowed_domains)?copy(input.allowed_domains):[],
  max_download_mb:Number(input.max_download_mb??50),
  write_mode:write,
  autonomy_mode:auto,
  language:input.language??s.locale??"ar",
  register:input.register??"formal_msa",
  institutional_guide_id:input.institutional_guide_id??null,
  stop_gates_active:["conflicting_sources","unclear_license","scope_or_size_exceeded","unexpected_diagnostic_shock"]
 };
 const digest=createHash("sha256").update(JSON.stringify(base),"utf8").digest("hex");
 const charter={...base,charter_sha256:digest};
 const n=next(s,"session_charter_set",{charter_id:charter.charter_id,autonomy_mode:charter.autonomy_mode,network_mode:charter.network_mode});
 n.session_charter=charter;
 return n;
}

export function getSessionCharter(s){
 return {charter:s.session_charter?copy(s.session_charter):null,assumptions:copy(s.assumptions??[])};
}

export function recordDelegatedAssumption(s,{assumption,rationale,risk="low"}){
 str(assumption,"assumption");
 str(rationale,"rationale");
 const n=next(s,"delegated_assumption",{assumption});
 (n.assumptions??=[]).push({assumption,rationale,risk,revision:n.revision});
 return n;
}

/**
 * Evaluate mandatory stop gates under Delegated (and other) modes (T5.1.4).
 */
export function checkDelegatedStopGate(s,signal={}){
 const charter=s.session_charter;
 const triggered=[];
 if(signal.reason&&STOP_GATE_REASONS.has(signal.reason))triggered.push(signal.reason);
 if(signal.conflicting_sources)triggered.push("conflicting_sources");
 if(signal.unclear_license)triggered.push("unclear_license");
 if(signal.download_mb&&charter&&signal.download_mb>charter.max_download_mb)triggered.push("scope_or_size_exceeded");
 if(signal.requires_network&&charter?.network_mode==="OFF")triggered.push("network_disallowed");
 if(signal.target_dir&&charter&&!charter.allowed_read_dirs.some(d=>withinCharterDirectory(d,signal.target_dir)))triggered.push("outside_charter_dir");
 const uniqueReasons=unique(triggered);
 return {
  status:uniqueReasons.length?"STOP_GATE_TRIGGERED":"PROCEED_WITH_ASSUMPTIONS_LOGGED",
  reasons:uniqueReasons,
  requires_user_decision:uniqueReasons.length>0,
  assumptions_logged:Array.isArray(s.assumptions)?s.assumptions.length:0
 };
}


/* Optional workflow extension of the existing schema-1 session. */
function scopedWorkflowReader(s,read){
 return path=>{need(s,"read");if(!s.contract.input_paths?.includes(path)||typeof read!=="function")throw Error("Workflow receipt path must be explicitly authorized");return read(path)};
}
function workflowInputs(s){return s.workflow_v10?.step_inputs??{}}
function workflowPlan(s){return planResearchBoard(s,currentProduct(s),s.workflow_v10?.responsibility_ids===undefined?{}:{responsibility_ids:s.workflow_v10.responsibility_ids})}
function workflowBinding(s){const base=roleInputHash(s,currentProduct(s)),w=s.workflow_v10;if(w?.responsibility_ids!==undefined)return createHash("sha256").update(JSON.stringify([base,w.execution_mode??null,workflowPlan(s).responsibilities])).digest("hex");return w?.execution_mode?createHash("sha256").update(JSON.stringify([base,w.execution_mode])).digest("hex"):base;}
export function startV10Workflow(s,inputs={},modeRequest,read,responsibilityIds){
 if(s.workflow_v10)throw Error("Workflow already exists; resume instead");
 const n=next(s,"v10_workflow_started");
 const mode=modeRequest===undefined?null:selectExecutionMode(modeRequest,s.contract,scopedWorkflowReader(s,read),allowAction);
 n.workflow_v10={step_inputs:copy(inputs),...(mode?{execution_mode:mode}:{}),...(responsibilityIds===undefined?{}:{responsibility_ids:copy(responsibilityIds)})};
 n.workflow_v10.state=createWorkflow(workflowPlan(n),workflowBinding(n),inputs);
 return n;
}
export function resumeV10Workflow(s,inputs,read){
 if(!s.workflow_v10)throw Error("No workflow checkpoint");
 const selected=inputs??workflowInputs(s),n=next(s,"v10_workflow_resumed");
 const reader=scopedWorkflowReader(s,read),mode=s.workflow_v10.execution_mode??null;
 if(mode)verifyExecutionMode(mode,s.contract,reader,allowAction);
 n.workflow_v10={...copy(s.workflow_v10),step_inputs:copy(selected),state:resumeWorkflow(s.workflow_v10.state,workflowPlan(s),workflowBinding(s),selected,reader,mode)};
 return n;
}
export function recordV10WorkflowOutcome(s,outcome,read){
 if(!s.workflow_v10)throw Error("No workflow checkpoint");
 const reader=scopedWorkflowReader(s,read),inputs=workflowInputs(s);
 const mode=s.workflow_v10.execution_mode??null;
 if(mode)verifyExecutionMode(mode,s.contract,reader,allowAction);
 const current=resumeWorkflow(s.workflow_v10.state,workflowPlan(s),workflowBinding(s),inputs,reader,mode);
 const updated=recordWorkflowOutcome(current,outcome,reader,mode);
 const n=next(s,"v10_workflow_outcome",{role_id:outcome.role_id,status:outcome.status});
 n.workflow_v10={...copy(s.workflow_v10),step_inputs:copy(inputs),state:updated};return n;
}
function workflowSummary(s,read){
 if(!s.workflow_v10)return null;
 const mode=s.workflow_v10.execution_mode??null,reader=scopedWorkflowReader(s,read);
 if(mode){try{verifyExecutionMode(mode,s.contract,reader,allowAction)}catch{return {status:"BLOCKED_MODE_EVIDENCE",execution_mode:mode,steps:s.workflow_v10.state.steps.map(x=>({...x,state:"STALE",receipt:null}))}}}
 const state=resumeWorkflow(s.workflow_v10.state,workflowPlan(s),workflowBinding(s),workflowInputs(s),reader,mode);
 return {...state,...(mode?{execution_mode:mode}:{}),...(s.workflow_v10.responsibility_ids===undefined?{}:{responsibilities:workflowPlan(s).responsibilities})};
}


export function setMixSelection(s, selection, { saveProfile = false } = {}) {
  const compiled = compileMixPlan({ ...selection, source_sha256: selection?.source_sha256 ?? s.active }, s.contract);
  if (!compiled.valid) {
    return { session: s, mix_plan: compiled, status: "CONFLICT_BLOCKED" };
  }
  const n = next(s, "mix_selection_locked", { preset: compiled.preset, categories: compiled.selected_categories });
  n.dialogue_mode = "mix";
  n.mix_plan = compiled;
  if (saveProfile === true) {
    n.saved_mix_profile = exportMixProfile(compiled, { consent: s.consent === true || selection?.consent === true });
  }
  return { session: n, mix_plan: compiled, status: "READY" };
}

/* Lexical directory scope check; actual filesystem callers must also resolve symlinks. */
export function withinCharterDirectory(root,target){
 if(typeof root!=="string"||typeof target!=="string"||!root||!target||root.includes("\0")||target.includes("\0"))return false;
 const win=/^[A-Za-z]:[\\/]|^\\\\/.test(root),targetWin=/^[A-Za-z]:[\\/]|^\\\\/.test(target);
 if(win!==targetWin)return false;
 const api=win?win32:posix;
 const rootAbsolute=api.isAbsolute(root),targetAbsolute=api.isAbsolute(target);
 if(rootAbsolute!==targetAbsolute)return false;
 // Historical charters may use relative project paths. Compare both within
 // an imaginary fixed root, never infer authority over a real working directory.
 if(!rootAbsolute){
  if(win||root.includes("\\")||target.includes("\\")||root.includes(":")||target.includes(":")||[".","./"].includes(root))return false;
  if(root.split("/").includes("..")||target.split("/").includes(".."))return false;
  root=posix.join("/__sirag_project_scope__",root);
  target=posix.join("/__sirag_project_scope__",target);
 }
 // Reject ambiguous traversal and Windows device/drive-relative syntax.
 if(root.split(/[\\/]/).includes("..")||target.split(/[\\/]/).includes("..")||win&&(/^\\\\[?.]\\/.test(root)||/^\\\\[?.]\\/.test(target)))return false;
 const rel=api.relative(api.normalize(root),api.normalize(target));
 return rel===""||(!api.isAbsolute(rel)&&rel!==".."&&!rel.startsWith(".."+api.sep));
}

/**
 * P14 §10.4 (ج-2 / F-08): Write opt-in local point-of-use decision JSONL
 * directly compatible with scripts/export_point_of_use_metrics.mjs (zero manuscript text).
 */
export function writeOptInDecisionLog(session, logPath, { append = true } = {}) {
 if (!session || typeof session !== "object") throw Error("Session object required");
 if (typeof logPath !== "string" || !logPath.trim()) throw Error("Explicit local logPath required");
 const entries = (session.decision_log ?? [])
  .filter((r) => ["ACCEPT", "REJECT", "DEFER"].includes(r?.decision))
  .map((r) => JSON.stringify({
   capability: r.capability,
   decision: r.decision,
   recorded_at: r.recorded_at,
   sirag_version: r.sirag_version || "4.2.0"
  }));
 mkdirSync(path.dirname(path.resolve(logPath)), { recursive: true });
 const payload = entries.length ? entries.join("\n") + "\n" : "";
 if (append) appendFileSync(logPath, payload, "utf8");
 else writeFileSync(logPath, payload, "utf8");
 return {
  status: "WRITTEN_LOCAL_OPT_IN",
  path: logPath,
  records_written: entries.length,
  manuscript_text_included: false,
  tier: "POINT_OF_USE_ACCEPTED"
 };
}

/**
 * P14 §10.4 (ج-2 / F-08): Build optional sirag_feedback_<date>.json bundle for researcher field feedback.
 * NEVER includes manuscript text unless explicitConsentForExcerpts === true.
 */
export function buildResearcherFeedbackBundle(session, { explicitConsentForExcerpts = false, maxExcerptChars = 160, siragVersion = "4.2.0" } = {}) {
 if (!session || typeof session !== "object") throw Error("Session object required");
 const issueById = new Map((session.issues ?? []).map((i) => [i.id, i]));
 const records = (session.decision_log ?? []).map((entry) => {
  const issue = issueById.get(entry.issue_id);
  const rec = {
   issue_id: entry.issue_id,
   category: entry.capability,
   decision: entry.decision,
   reason: entry.reason ?? null,
   recorded_at: entry.recorded_at
  };
  if (explicitConsentForExcerpts === true && issue?.original) {
   rec.consented_short_excerpt = String(issue.original).slice(0, maxExcerptChars);
  }
  return rec;
 });
 const dateStamp = new Date().toISOString().slice(0, 10);
 return {
  schema_version: "1.0.0",
  suggested_filename: `sirag_feedback_${dateStamp}.json`,
  generated_at: new Date().toISOString(),
  sirag_version: siragVersion,
  tier: "E-T3",
  manuscript_text_included: explicitConsentForExcerpts === true,
  privacy_guarantee: explicitConsentForExcerpts === true
   ? "Short excerpts included only under explicit researcher consent."
   : "Zero manuscript text, paths, or author identities included.",
  total_decisions: records.length,
  decisions: records
 };
}
