import {verifyRoleExecutionReceipt} from "./execution-mode-v10.mjs";
/* Versioned research workflow state. Pure planning and evidence-bound transitions; no execution. */
import {createHash} from "node:crypto";
const hash=x=>createHash("sha256").update(JSON.stringify(x)).digest("hex");
const sha=/^[a-f0-9]{64}$/;
function graph(plan){
 if(!Array.isArray(plan?.nodes)||!plan.nodes.length)throw Error("Nonempty DAG required");
 const seen=new Set();
 for(const n of plan.nodes){if(typeof n.role_id!=="string"||!n.role_id||seen.has(n.role_id)||!Array.isArray(n.depends_on)||new Set(n.depends_on).size!==n.depends_on.length||n.depends_on.some(id=>!seen.has(id)))throw Error("Invalid DAG order/dependency");seen.add(n.role_id)}
 return plan.nodes;
}
function validatedInputs(nodes,inputs){
 if(!inputs||typeof inputs!=="object"||Array.isArray(inputs)||Object.keys(inputs).some(id=>!nodes.some(n=>n.role_id===id)||!sha.test(inputs[id])))throw Error("Invalid step input hashes");
 return inputs;
}
export function createWorkflow(plan,scopeHash,inputs={}){
 if(!sha.test(scopeHash))throw Error("Scope digest required");
 const nodes=graph(plan);validatedInputs(nodes,inputs);
 return {schema_version:"1.0",scope_hash:scopeHash,max_attempts:3,steps:nodes.map(n=>({role_id:n.role_id,depends_on:[...n.depends_on],input_hash:hash([scopeHash,n.role_id,inputs[n.role_id]??null]),attempts:0,state:"NOT_STARTED",receipt:null,reason:null}))};
}
function proof(step,receipt,read,mode=null,recorded=false){
 if(!receipt||typeof receipt.path!=="string"||!receipt.path||!sha.test(receipt.sha256)||typeof receipt.run_id!=="string"||!receipt.run_id||typeof read!=="function")throw Error("Readback receipt required");
 const bytes=read(receipt.path);
 if(createHash("sha256").update(bytes).digest("hex")!==receipt.sha256)throw Error("Receipt digest mismatch");
 const row=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(bytes));
 if(row.role_id!==step.role_id||row.input_sha256!==step.input_hash||row.run_id!==receipt.run_id||row.status!=="PASS")throw Error("Receipt identity or input mismatch");
 if(mode)verifyRoleExecutionReceipt(row,{...step,attempts:recorded?step.attempts-1:step.attempts},mode,read);
}
// Bind a completed dependent role to the exact upstream receipts it consumed.
function dependencyBinding(step,state){
 return step.depends_on.map(id=>{const p=state.steps.find(x=>x.role_id===id);if(p?.state!=="PASS"||!p.receipt)throw Error("Dependency not passed");return {role_id:id,sha256:p.receipt.sha256,run_id:p.receipt.run_id}});
}
function verifyDependencies(step,state,read,mode,seen=new Set()){
 for(const id of step.depends_on){
  if(seen.has(id))continue;
  const p=state.steps.find(x=>x.role_id===id);
  if(p?.state!=="PASS")throw Error("Dependency not passed");
  verifyDependencies(p,state,read,mode,seen);
  if(p.depends_on.length&&JSON.stringify(p.dependency_receipts)!==JSON.stringify(dependencyBinding(p,state)))throw Error("Upstream receipt binding changed");
  proof(p,p.receipt,read,mode,true);seen.add(id);
 }
}
export function resumeWorkflow(previous,plan,scopeHash,inputs={},read,mode=null){
 const next=createWorkflow(plan,scopeHash,inputs),fresh=new Set();
 if(previous?.schema_version!=="1.0"||!Array.isArray(previous.steps))throw Error("Unsupported workflow checkpoint");
 for(const s of next.steps){
  const old=previous.steps.find(x=>x.role_id===s.role_id);
  if(!old||old.input_hash!==s.input_hash||JSON.stringify(old.depends_on)!==JSON.stringify(s.depends_on)||s.depends_on.some(d=>!fresh.has(d))){if(old)s.state="STALE";continue}
  if(!Number.isSafeInteger(old.attempts)||old.attempts<0||old.attempts>next.max_attempts)throw Error("Invalid attempt count");
  if(old.state==="PASS"){try{
   const binding=dependencyBinding(s,next);
   if(binding.length&&JSON.stringify(old.dependency_receipts)!==JSON.stringify(binding))throw Error("Dependency receipt binding missing or changed");
   proof({...s,attempts:old.attempts},old.receipt,read,mode,true);
   Object.assign(s,{state:"PASS",receipt:structuredClone(old.receipt),attempts:old.attempts,dependency_receipts:binding});fresh.add(s.role_id);
  }catch{s.state="STALE";s.reason="RECEIPT_OR_DEPENDENCY_READBACK_FAILED"}}
  else if(["NOT_STARTED","FAIL","BLOCKED","STALE"].includes(old.state)){s.state=old.state;s.attempts=old.attempts;s.reason=old.reason??null}
  else throw Error("Invalid checkpoint step state");
 }
 return next;
}
export function recordWorkflowOutcome(state,{role_id,status,receipt=null,reason=null},read,mode=null){
 const n=structuredClone(state),step=n.steps.find(s=>s.role_id===role_id);
 if(!step||!["PASS","FAIL","BLOCKED"].includes(status)||step.state==="PASS"||step.attempts>=n.max_attempts)throw Error("Invalid or exhausted workflow step");
 verifyDependencies(step,n,read,mode);
 if(status==="PASS")proof(step,receipt,read,mode);
 else if(typeof reason!=="string"||!reason.trim())throw Error("Failure/block reason required");
 step.attempts++;step.state=status;step.receipt=status==="PASS"?structuredClone(receipt):null;step.reason=status==="PASS"?null:reason;
 step.dependency_receipts=status==="PASS"?dependencyBinding(step,n):[];
 return n;
}
