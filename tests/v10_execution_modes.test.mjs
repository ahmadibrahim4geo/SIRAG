import test from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {selectExecutionMode,verifyExecutionMode} from "../core/role-router/execution-mode-v10.mjs";
import {createWorkflow,recordWorkflowOutcome,resumeWorkflow} from "../core/role-router/workflow-state-v10.mjs";
import {allowAction} from "../scripts/core.mjs";
const sha=x=>createHash("sha256").update(x).digest("hex");
const contract={task_id:"T",allowed_actions:["read","run"],forbidden_actions:[],network_policy:"DENY",data_policy:"LOCAL_ONLY"};
const bytes=Buffer.from(JSON.stringify({host_id:"fixture-host",host_version:"1",probe_run_id:"P1",native_subagents:true,status:"OBSERVED"}));
const readProbe=()=>bytes,req={requested_mode:"NATIVE_SUBAGENTS",host_probe:{path:"probe.json",sha256:sha(bytes)},native_execution_approved:true};
test("native mode selection requires explicit approval and current capability receipt",()=>{
 assert.equal(selectExecutionMode(req,{},readProbe,allowAction).effective_mode,"ROLE_PASSES");
 assert.equal(selectExecutionMode({...req,native_execution_approved:false},contract,readProbe,allowAction).status,"FALLBACK_PLANNED");
 const mode=selectExecutionMode(req,contract,readProbe,allowAction);
 assert.equal(mode.effective_mode,"NATIVE_SUBAGENTS");
 assert.equal(mode.execution_status,"NOT_RUN");
 verifyExecutionMode(mode,contract,readProbe,allowAction);
 assert.throws(()=>verifyExecutionMode(mode,contract,()=>Buffer.from("bad"),allowAction));
});
test("strict automated role receipts verify output bytes, distinguish role passes and reject human or critical claims",()=>{
 const plan={nodes:[{role_id:"director",depends_on:[]}]},scope=sha("scope"),mode=selectExecutionMode({requested_mode:"ROLE_PASSES"},contract,null,allowAction);
 const state=createWorkflow(plan,scope),step=state.steps[0],out=Buffer.from("synthetic output");
 const files=new Map([["output",out]]);
 const row={schema_version:"1.0",role_id:"director",input_sha256:step.input_hash,run_id:"R",status:"PASS",execution_kind:"ROLE_PASS",reviewer_kind:"AUTOMATED",attempt:1,outputs:[{path:"output",sha256:sha(out),locator:"whole fixture"}],critical_issues:[]};
 function record(overrides={}){const data=Buffer.from(JSON.stringify({...row,...overrides}));files.set("receipt",data);return recordWorkflowOutcome(state,{role_id:"director",status:"PASS",receipt:{path:"receipt",sha256:sha(data),run_id:"R"}},p=>files.get(p),mode)}
 assert.throws(()=>record({reviewer_kind:"HUMAN"}));
 assert.throws(()=>record({critical_issues:["privacy"]}));
 assert.throws(()=>record({outputs:[]}));
 assert.throws(()=>record({execution_kind:"NATIVE_SUBAGENT",subagent_run_id:"S",host_id:"host"}));
 const passed=record();
 assert.equal(resumeWorkflow(passed,plan,scope,{},p=>files.get(p),mode).steps[0].state,"PASS");
 files.set("output",Buffer.from("changed"));
 assert.equal(resumeWorkflow(passed,plan,scope,{},p=>files.get(p),mode).steps[0].state,"STALE");
});
