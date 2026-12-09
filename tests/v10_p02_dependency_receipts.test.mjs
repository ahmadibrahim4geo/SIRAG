import test from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {createWorkflow,recordWorkflowOutcome,resumeWorkflow} from "../core/role-router/workflow-state-v10.mjs";
const sha=v=>createHash("sha256").update(v).digest("hex");
const plan={nodes:[{role_id:"source",depends_on:[]},{role_id:"writer",depends_on:["source"]},{role_id:"qa",depends_on:["writer"]}]},scope=sha("scope");
function receipt(state,id,run,files){
 const step=state.steps.find(x=>x.role_id===id),bytes=Buffer.from(JSON.stringify({role_id:id,input_sha256:step.input_hash,run_id:run,status:"PASS"}));
 const path=id+"-"+run+".json";files.set(path,bytes);return {path,sha256:sha(bytes),run_id:run};
}
test("P02-R04-T02 upstream receipt replacement invalidates dependent approval even with unchanged direct inputs",()=>{
 const files=new Map(),read=p=>files.get(p);let state=createWorkflow(plan,scope);
 for(const id of ["source","writer","qa"])state=recordWorkflowOutcome(state,{role_id:id,status:"PASS",receipt:receipt(state,id,"old",files)},read);
 assert.deepEqual(resumeWorkflow(state,plan,scope,{},read).steps.map(x=>x.state),["PASS","PASS","PASS"]);
 const replaced=structuredClone(state);replaced.steps[0].receipt=receipt(replaced,"source","new",files);
 assert.deepEqual(resumeWorkflow(replaced,plan,scope,{},read).steps.map(x=>x.state),["PASS","STALE","STALE"]);
 const legacy=structuredClone(state);delete legacy.steps[1].dependency_receipts;
 assert.deepEqual(resumeWorkflow(legacy,plan,scope,{},read).steps.map(x=>x.state),["PASS","STALE","STALE"]);
});
test("P02-R06-T02 direct transition refuses stale transitive source proof",()=>{
 const files=new Map(),read=p=>files.get(p);let state=createWorkflow(plan,scope);
 for(const id of ["source","writer"])state=recordWorkflowOutcome(state,{role_id:id,status:"PASS",receipt:receipt(state,id,"old",files)},read);
 files.set(state.steps[0].receipt.path,Buffer.from("tampered"));
 assert.throws(()=>recordWorkflowOutcome(state,{role_id:"qa",status:"PASS",receipt:receipt(state,"qa","new",files)},read),/digest/);
 assert.equal(state.steps[2].state,"NOT_STARTED");
});
