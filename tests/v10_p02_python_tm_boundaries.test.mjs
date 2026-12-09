import test from "node:test";
import assert from "node:assert/strict";
import {callMcpTool} from "../scripts/sirag_mcp.mjs";
import {extractTaskContract} from "../core/role-router/router.mjs";
const contract={task_id:"F",allowed_actions:["read","run"],forbidden_actions:["network"],action_approvals:["run"],permissions_v10:{read_authorized_local:true,run:true},network_policy:"DENY",data_policy:"LOCAL_ONLY",project_id_v10:"P",translation_memory_consent_v10:true};
const request={project_id:"P",query:"Basin",units:[{project_id:"P",source:"Basin",target:"حوض",direction:"en-ar"}],direction:"en-ar",contract};
test("V10 translation memory is project-bound and explicit before Python execution",async()=>{
 for(const bad of [{project_id:"Q"},{allow_cross_project:true},{units:[{project_id:"Q",source:"Basin"}]},{sub_action:"export_csv"},{contract:{...contract,translation_memory_consent_v10:false}},{contract:{...contract,action_approvals:[]}}]){
  await assert.rejects(callMcpTool("sirag_translation_memory",{...request,...bad}),/V10/);
 }
 const result=await callMcpTool("sirag_translation_memory",request);
 assert.equal(result.matches.length,1);assert.equal(result.project_isolated,true);
 const c=extractTaskContract("ذاكرة الترجمة",{...contract,locale:"ar"});
 assert.equal(c.project_id_v10,"P");assert.equal(c.translation_memory_consent_v10,true);
});
test("E06 conflicting nested public grants never override V10 network prohibition",async()=>{
 await assert.rejects(callMcpTool("sirag_discover_literature",{query:"synthetic public",approve_network:true,query_contains_private_data:false,contract}),/forbidden/);
 const inner={allowed_actions:["network"],forbidden_actions:[],network_policy:"ALLOW",action_approvals:["network"],query_contains_private_data:false};
 const res=await callMcpTool("sirag_verify_reference",{contract,spec:{references:[{id:"fixture",doi:"10.1234/fixture"}],contract:inner}});
 assert.deepEqual(res.results[0].providers_attempted,[]);
});
