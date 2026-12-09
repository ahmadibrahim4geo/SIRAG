import test from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {delegateTask,verifyDelegation} from "../core/scope-contracts/delegation-v10.mjs";
import {allowAction} from "../scripts/core.mjs";
import {extractTaskContract} from "../core/role-router/router.mjs";
import {createWorkflow,resumeWorkflow,recordWorkflowOutcome} from "../core/role-router/workflow-state-v10.mjs";
import {startSession,startV10Workflow,resumeV10Workflow,recordV10WorkflowOutcome,sessionSummary} from "../core/role-router/advisory-session.mjs";
const sha=x=>createHash("sha256").update(x).digest("hex");
const parent={task_id:"T",allowed_actions:["read","network","upload"],forbidden_actions:[],input_paths:["a.json"],network_policy:"ALLOW",data_policy:"LOCAL_ONLY",action_approvals:["network","upload"],delegated_decisions_v10:["method_selection"],delegation_approval_ids_v10:["A"]};
test("V10 delegation cannot widen actions, input paths or researcher decisions",()=>{
 const req={role_id:"methods",decision_ids:["method_selection"],actions:["read"],input_paths:["a.json"],approval_id:"A"};
 const result=delegateTask(parent,req);
 assert.equal(allowAction(result.contract,"read"),true);
 assert.equal(allowAction(result.contract,"upload"),false);
 assert.equal(allowAction(result.contract,"network"),false);
 assert.deepEqual(verifyDelegation(parent,req,result),result.contract);
 for(const extra of [{actions:["upload"]},{input_paths:["b.json"]},{decision_ids:["presentation"]},{approval_id:"bad"}])assert.throws(()=>delegateTask(parent,{...req,...extra}));
 assert.throws(()=>verifyDelegation({...parent,allowed_actions:[]},req,result));
 const c=extractTaskContract("راجع الإملاء",{task_id:"T",permissions_v10:{read_authorized_local:false}});
 assert.equal(allowAction(c,"read"),false);
 assert.throws(()=>extractTaskContract("test",{permissions_v10:{upload:"true"}}));
});
const plan={nodes:[{role_id:"director",depends_on:[]},{role_id:"writer",depends_on:["director"]},{role_id:"analyst",depends_on:["director"]},{role_id:"qa",depends_on:["writer","analyst"]}]};
function evidence(step){
 const bytes=Buffer.from(JSON.stringify({role_id:step.role_id,input_sha256:step.input_hash,run_id:"RUN-"+step.role_id,status:"PASS"}));
 return {bytes,receipt:{path:step.role_id+".json",sha256:sha(bytes),run_id:"RUN-"+step.role_id}};
}
test("workflow requires dependency proof, supports bounded retry and selective invalidation",()=>{
 const scope=sha("scope"),inputs={writer:sha("draft")};
 let state=createWorkflow(plan,scope,inputs),files=new Map(),read=p=>files.get(p);
 assert.throws(()=>recordWorkflowOutcome(state,{role_id:"writer",status:"FAIL",reason:"x"},read));
 assert.throws(()=>recordWorkflowOutcome(state,{role_id:"director",status:"PASS"},read));
 for(let i=0;i<4;i++){const step=state.steps[i];if(i===1)state=recordWorkflowOutcome(state,{role_id:step.role_id,status:"FAIL",reason:"fixture"},read);const e=evidence(step);files.set(e.receipt.path,e.bytes);state=recordWorkflowOutcome(state,{role_id:step.role_id,status:"PASS",receipt:e.receipt},read)}
 assert.equal(state.steps[1].attempts,2);
 const resumed=resumeWorkflow(state,plan,scope,{writer:sha("new draft")},read);
 assert.deepEqual(resumed.steps.map(x=>x.state),["PASS","STALE","PASS","STALE"]);
 const stale=resumeWorkflow(state,plan,sha("changed scope"),inputs,read);
 assert.ok(stale.steps.every(x=>x.state==="STALE"));
 files.set("director.json",Buffer.from("modified"));
 assert.ok(resumeWorkflow(state,plan,scope,inputs,read).steps.every(x=>x.state==="STALE"));
 let failed=createWorkflow(plan,scope);
 for(let i=0;i<3;i++)failed=recordWorkflowOutcome(failed,{role_id:"director",status:"FAIL",reason:"fixture"},read);
 assert.throws(()=>recordWorkflowOutcome(failed,{role_id:"director",status:"FAIL",reason:"fixture"},read));
 assert.throws(()=>createWorkflow({nodes:[{role_id:"x",depends_on:["x"]}]},scope));
});
test("opt-in session workflow persists and refuses unapproved evidence path",()=>{
 let s=startSession({id:"S",contract:{...parent,network_policy:"DENY",allowed_actions:["read"],input_paths:["director.json"]},mode:"review-only",entry:"idea",categories:["spelling"]});
 assert.equal(sessionSummary(s).workflow_v10,undefined);
 s=startV10Workflow(s);const e=evidence(s.workflow_v10.state.steps[0]);
 assert.throws(()=>recordV10WorkflowOutcome(s,{role_id:"director",status:"PASS",receipt:{...e.receipt,path:"outside.json"}},()=>e.bytes));
 s=recordV10WorkflowOutcome(s,{role_id:"director",status:"PASS",receipt:e.receipt},()=>e.bytes);
 assert.equal(sessionSummary(s,()=>e.bytes).workflow_v10.steps[0].state,"PASS");
 s=resumeV10Workflow(s,{},()=>e.bytes);
 assert.equal(s.workflow_v10.state.steps[0].state,"PASS");
});
