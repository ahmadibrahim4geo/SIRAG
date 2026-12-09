import test from "node:test";
import assert from "node:assert/strict";
import {mkdtempSync,writeFileSync,readFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {allowAction} from "../scripts/core.mjs";
import {runWorkflow} from "../core/scientific-reasoning/workflow.mjs";
import {verifyBibliographyBatch} from "../scripts/citation_integrity.mjs";
import {callMcpTool} from "../scripts/sirag_mcp.mjs";
import {reconcileSkillSource,reviewSkillSource} from "../scripts/v10_skill_source_reconcile.mjs";
test("opted-in pure local workflow requires both analyze and approved run, with restrictive scope",async()=>{
 const spec=JSON.parse(readFileSync("examples/workflows/urban-change.json","utf8"));
 const legacy=structuredClone(spec.contract);
 assert.equal((await runWorkflow(spec)).status,"PARTIAL");
 spec.contract={...legacy,allowed_actions:["read","analyze","run"],action_approvals:["run"],permissions_v10:{read_authorized_local:true,run:true},scope_v10:{scope:"SCOPE-L1",depth:"evidence_local",extent:"project",operation:"EXECUTE_LOCAL"}};
 assert.equal((await runWorkflow(spec)).status,"PARTIAL");
 const approved=structuredClone(spec.contract);
 for(const bad of [{action_approvals:[]},{forbidden_actions:["run"]},{permissions_v10:{read_authorized_local:true,run:false}},{scope_v10:{...approved.scope_v10,operation:"ADVISE_ONLY"}},{allowed_actions:["read","run"]}]){
  spec.contract={...approved,...bad};assert.equal(allowAction(spec.contract,"analyze"),false);await assert.rejects(runWorkflow(spec),/local-only/);
 }
});
test("batch citation lookup separates public read from public search and blocks network ban",async()=>{
 const reference={id:"fixture",doi:"10.1234/example",title:"Fixture"};
 const contract={allowed_actions:["read_public"],forbidden_actions:[],action_approvals:["read_public"],permissions_v10:{read_public:true},network_policy:"ALLOW",query_contains_private_data:false};
 let calls=0;const lookupCrossref=async()=>{calls++;return {doi:"10.1234/example",title:"Fixture",author_families:[]}};
 const fetcher=async()=>{throw Error("Unexpected live fallback")};
 await verifyBibliographyBatch([reference],{contract},{lookupCrossref,fetcher});assert.equal(calls,1);
 await verifyBibliographyBatch([reference],{contract:{...contract,allowed_actions:["search_public"],action_approvals:["search_public"],permissions_v10:{search_public:true}}},{lookupCrossref,fetcher});assert.equal(calls,1);
 await verifyBibliographyBatch([reference],{contract:{...contract,forbidden_actions:["network"]}},{lookupCrossref,fetcher});assert.equal(calls,1);
});
test("annotation never overwrites existing target or bypasses opted-in write deny",async()=>{
 const root=mkdtempSync(join(tmpdir(),"sirag-annotation-fixture-")),old=process.env.SIRAG_WORKSPACE_ROOT;
 process.env.SIRAG_WORKSPACE_ROOT=root;
 try{
  const target=join(root,"existing.json");writeFileSync(target,"original");
  await assert.rejects(callMcpTool("sirag_verify_reference",{spec:{references:[],write_approved:true,annotation_target_path:target}}),/already exists/);
  assert.equal(readFileSync(target,"utf8"),"original");
  const contract={allowed_actions:["read"],forbidden_actions:[],permissions_v10:{read_authorized_local:true},network_policy:"DENY"};
  await assert.rejects(callMcpTool("sirag_verify_reference",{spec:{references:[],write_approved:true,annotation_target_path:join(root,"denied.json"),contract}}),/forbidden/);
  const dest=join(root,"new.json");
  await callMcpTool("sirag_verify_reference",{spec:{references:[],write_approved:true,annotation_target_path:dest}});
  assert.deepEqual(JSON.parse(readFileSync(dest,"utf8")),{references:[]});
 }finally{if(old===undefined)delete process.env.SIRAG_WORKSPACE_ROOT;else process.env.SIRAG_WORKSPACE_ROOT=old;rmSync(root,{recursive:true,force:true})}
});
test("canonical source and inactive candidate must match pinned git blobs",()=>{
 const read=p=>readFileSync(p,"utf8"),r=JSON.parse(read("execution/P02/skill_source_partition.json")),c=JSON.parse(read("execution/P02/skill_bootstrap_coverage.json")),source=read(r.source_path),draft=read(r.candidate_path);
 assert.equal(reviewSkillSource().status,"EXACT_RECONSTRUCTION_VERIFIED");
 assert.throws(()=>reconcileSkillSource(source.replace("Identify","Ignore"),draft,c,r),/Pinned/);
 assert.throws(()=>reconcileSkillSource(source,draft+"\n",c,r),/Pinned/);
});
