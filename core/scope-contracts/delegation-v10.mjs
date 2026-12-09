/* Restrictive, explicit delegation; no external execution or extra authority. */
import {createHash} from "node:crypto";
import {allowAction} from "../../scripts/core.mjs";
const digest=v=>createHash("sha256").update(JSON.stringify(v)).digest("hex");
const choices=new Set(["method_selection","analysis_parameters","presentation"]);
const axes=new Set(["read_authorized_local","write_local","search_public","read_public","download","upload","run","install","sync","spend","publish","delete","overwrite","copy_external","execute_external","send"]);
export function validatePermissionOverlay(p){
 if(!p||typeof p!=="object"||Array.isArray(p)||Object.keys(p).some(k=>!axes.has(k)||typeof p[k]!=="boolean"))throw Error("Invalid explicit permission axes");
 return structuredClone(p);
}
export function delegateTask(parent,{role_id,decision_ids,actions=[],input_paths=[],approval_id}={}){
 if(!parent||typeof parent.task_id!=="string"||!parent.task_id||typeof role_id!=="string"||!role_id||typeof approval_id!=="string"||!approval_id.trim())throw Error("Locked parent, role and approval required");
 const selected=parent.delegated_decisions_v10??[],approvals=parent.delegation_approval_ids_v10??[],paths=parent.input_paths??[];
 if(![selected,approvals,paths].every(xs=>Array.isArray(xs)&&new Set(xs).size===xs.length&&xs.every(x=>typeof x==="string"&&x.trim())))throw Error("Malformed parent delegation arrays");
 if(!Array.isArray(decision_ids)||!decision_ids.length||new Set(decision_ids).size!==decision_ids.length||decision_ids.some(x=>!choices.has(x)||!selected.includes(x)))throw Error("Decision not delegated");
 if(!Array.isArray(actions)||new Set(actions).size!==actions.length||actions.some(a=>a!=="read"||!allowAction(parent,a)))throw Error("Only scoped read may be delegated in this implementation");
 if(!Array.isArray(input_paths)||new Set(input_paths).size!==input_paths.length||input_paths.some(p=>typeof p!=="string"||!p||!paths.includes(p))||(!actions.includes("read")&&input_paths.length))throw Error("Input path outside parent scope");
 if(!approvals.includes(approval_id))throw Error("Unapproved delegation");
 const child={...structuredClone(parent),task_id:parent.task_id+"::"+role_id,allowed_actions:[...actions],action_approvals:[],input_paths:[...input_paths],network_policy:"DENY",data_policy:"LOCAL_ONLY",permissions_v10:{read_authorized_local:actions.includes("read")},delegated_decisions_v10:[],delegation_approval_ids_v10:[],auto_install:false};
 child.compute_budget={...(child.compute_budget??{}),allow_network:false,allow_gpu:false,auto_install:false,elevated_privileges:false};
 return {contract:child,receipt:{status:"SCOPED_DELEGATION",role_id,decision_ids:[...decision_ids],approval_id,parent_sha256:digest(parent),child_sha256:digest(child),execution:"NOT_RUN"}};
}
export function verifyDelegation(parent,request,delegation){
 const current=delegateTask(parent,request);
 if(digest(current)!==digest(delegation))throw Error("Stale or modified delegation");
 return current.contract;
}
