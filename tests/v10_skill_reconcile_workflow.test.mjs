import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {reviewSkillSource,reconcileSkillSource} from "../scripts/v10_skill_source_reconcile.mjs";
import {startSession,startV10Workflow,sessionSummary} from "../core/role-router/advisory-session.mjs";
test("exact canonical source reconstruction and line fingerprints do not activate compact candidate",()=>{
 const r=reviewSkillSource();assert.equal(r.status,"EXACT_RECONSTRUCTION_VERIFIED");assert.equal(r.line_receipts.length,262);assert.equal(r.active,false);assert.equal(r.semantic_coverage,"NOT_VERIFIED");
 assert.ok(r.critical.some(x=>x.candidate_exact_nonblank<x.nonblank));
 const read=p=>readFileSync(p,"utf8"),m=JSON.parse(read("execution/P02/skill_source_partition.json")),c=JSON.parse(read("execution/P02/skill_bootstrap_coverage.json"));
 assert.throws(()=>reconcileSkillSource(read("SKILL.md"),"",c,m));
 assert.throws(()=>reconcileSkillSource(read("SKILL.md"),read(m.candidate_path),c,{...m,candidate_active:true}));
});
test("explicit responsibilities persist in workflow without adding unauthorized roles",()=>{
 const s=startSession({id:"R",contract:{task_id:"T",allowed_actions:["read"],forbidden_actions:[],network_policy:"DENY",data_policy:"LOCAL_ONLY"},mode:"review-only",entry:"idea",categories:["spelling"]});
 const a=startV10Workflow(s),b=startV10Workflow(s,{},undefined,undefined,["proofreader-dia-reviewer"]);
 assert.deepEqual(a.workflow_v10.state.steps.map(x=>x.role_id),b.workflow_v10.state.steps.map(x=>x.role_id));
 assert.notEqual(a.workflow_v10.state.scope_hash,b.workflow_v10.state.scope_hash);
 assert.equal(sessionSummary(b).workflow_v10.responsibilities[0].execution_status,"NOT_RUN");
 assert.throws(()=>startV10Workflow(s,{},undefined,undefined,["groundwater-specialist"]));
});
