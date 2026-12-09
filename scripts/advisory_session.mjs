import {startV10Workflow,resumeV10Workflow,recordV10WorkflowOutcome} from "../core/role-router/advisory-session.mjs";
import {readFileSync,writeFileSync,mkdirSync,realpathSync,existsSync,lstatSync,openSync,fstatSync,readSync,closeSync} from "node:fs";
import {dirname,join,resolve,basename} from "node:path";
import {startSession,migrateSession,answer,delegateUnknowns,markAsked,addAssumption,recordDiscovery,recordIssue,decide,setScope,coverage,approvedEdits,recordVersion,recordDirection,chooseDirection,recordMilestone,attachDocument,recordUnderstanding,proposeQuestion,markDialogueAsked,answerDialogue,recordViewpoint,choosePagination,recordStyleGuidance,setDialogueMode,recordGoalCard,chooseFontProfile,recordUserTurn,sessionSummary} from "../core/role-router/advisory-session.mjs";
import {pathToFileURL} from "node:url";
import {setAcademicProduct,proposeAcademicOutline,decideAcademicOutline,recordResearchRole} from "../core/role-router/advisory-session.mjs";

function privateDir(dir,create=false){
 const target=resolve(dir),parent=realpathSync(dirname(target));
 if(target!==join(parent,basename(target)))throw Error("Use real private directory path");
 for(let p=parent;;p=dirname(p)){if(existsSync(join(p,".git")))throw Error("Private sessions cannot be stored in a Git checkout");if(p===dirname(p))break;}
 if(create)mkdirSync(target,{mode:0o700});
 if(lstatSync(target).isSymbolicLink()||!lstatSync(target).isDirectory()||existsSync(join(target,".git")))throw Error("Private real session directory required");
 return target;
}
function filename(revision){if(!Number.isSafeInteger(revision)||revision<0)throw Error("Invalid session revision");return "session-"+String(revision).padStart(8,"0")+".json"}
export function saveSession(dir,s,{create=false}={}){
 if(s.consent!==true)throw Error("Persistence requires researcher opt-in");
 const d=privateDir(dir,create);
 if(!create){const previous=loadSession(d,s.revision-1);if(previous.id!==s.id)throw Error("Session ID mismatch");}
 const p=join(d,filename(s.revision));writeFileSync(p,JSON.stringify(s,null,2)+"\n",{flag:"wx",mode:0o600});return p;
}
export function loadSession(dir,revision){
 const p=join(privateDir(dir),filename(revision));const st=lstatSync(p);
 if(st.isSymbolicLink()||!st.isFile()||st.size>20*1024*1024)throw Error("Invalid session snapshot");
 const s=JSON.parse(readFileSync(p,"utf8"));if(s.consent!==true||s.revision!==revision||s.schema!==1)throw Error("Invalid snapshot");return migrateSession(s);
}
export function readRoleResult(file) {
 const pathStat = lstatSync(file);
 if (pathStat.isSymbolicLink() || !pathStat.isFile()) throw Error("Role result must be a regular file");
 const fd = openSync(file,"r");
 try {
  const stat = fstatSync(fd);
  const maxBytes = 2 * 1024 * 1024;
  if (!stat.isFile() || stat.size > maxBytes) throw Error("Expected a role result file no larger than 2 MiB");
  const bytes = Buffer.alloc(stat.size + 1);
  let used = 0;
  while (used < bytes.length) {
   const count = readSync(fd,bytes,used,bytes.length-used,null);
   if (count === 0) break;
   used += count;
  }
  if (used !== stat.size) throw Error("Role result changed during read");
  return bytes.subarray(0,used);
 } finally {
  closeSync(fd);
 }
}

export function applyEvent(s,e,readEvidence){
 switch(e.type){
 case "academic_product":return setAcademicProduct(s,e.product);
 case "propose_outline":return proposeAcademicOutline(s,e.proposal);
 case "decide_outline":return decideAcademicOutline(s,e.selection);
 case "record_role":return recordResearchRole(s,e.observation,readEvidence);
 case "v10_workflow_start":return startV10Workflow(s,e.step_inputs??{});
 case "v10_workflow_resume":return resumeV10Workflow(s,e.step_inputs,readEvidence);
 case "v10_workflow_outcome":return recordV10WorkflowOutcome(s,e.outcome,readEvidence);
 case "answer":return answer(s,e.key,e.status,e.value);
 case "delegate_unknowns":return delegateUnknowns(s);
 case "asked":return markAsked(s,e.keys);
 case "assumption":return addAssumption(s,e.key,e.value);
 case "discovery":return recordDiscovery(s,e.item);
 case "issue":return recordIssue(s,e.issue);
 case "decision":return decide(s,e.id,e.decision,e.replacement);
 case "scope":return setScope(s,e.scope);
 case "coverage":return coverage(s,e.coverage);
 case "version":return recordVersion(s,e.version);
 case "direction":return recordDirection(s,e.direction);
 case "choose_direction":return chooseDirection(s,e.id);
 case "milestone":return recordMilestone(s,e.milestone);
 case "attach_document":return attachDocument(s,e.document);
 case "understanding":return recordUnderstanding(s,e.understanding);
 case "question":return proposeQuestion(s,e.question);
 case "dialogue_asked":return markDialogueAsked(s,e.ids);
 case "dialogue_answer":return answerDialogue(s,e.id,e.status,e.value);
 case "viewpoint":return recordViewpoint(s,e.viewpoint);
 case "pagination_choice":return choosePagination(s,e.choice);
 case "style_guidance":return recordStyleGuidance(s,e.guidance);
 case "dialogue_mode":return setDialogueMode(s,e.dialogue_mode);
 case "goal_card":return recordGoalCard(s,e.goal_card);
 case "font_profile":return chooseFontProfile(s,e.choice);
 case "user_turn":return recordUserTurn(s,e.turn);
 default:throw Error("Unknown advisory event");
 }
}
function json(path){return JSON.parse(readFileSync(path,"utf8"))}
function main(args){
 const [command,dir,rev,extra]=args;
 if(command==="start"){const s=startSession(json(rev));saveSession(dir,s,{create:true});return sessionSummary(s);}
 const s=loadSession(dir,Number(rev));
 if(command==="summary")return sessionSummary(s,readRoleResult);
 if(command==="event"){const n=applyEvent(s,json(extra),readRoleResult);saveSession(dir,n);return sessionSummary(n,readRoleResult);}
 if(command==="approved"){const e=json(extra);return approvedEdits(s,e.ids,e.sha256);}
 throw Error("Commands: start DIR config.json | summary DIR REV | event DIR REV event.json | approved DIR REV selection.json");
}
if(process.argv[1]&&import.meta.url===pathToFileURL(resolve(process.argv[1])).href)console.log(JSON.stringify(main(process.argv.slice(2)),null,2));
