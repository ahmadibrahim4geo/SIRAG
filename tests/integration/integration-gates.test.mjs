import test from "node:test";import assert from "node:assert/strict";import {readFileSync} from "node:fs";
import {findCandidates,inspectAtlasCatalog} from "../../integrations/repository-discovery/resolve.mjs";import {integrationPreflight} from "../../integrations/compatibility-checks/preflight.mjs";
test("candidate lookup does not grant execution",()=>{const r=JSON.parse(readFileSync(new URL("../../integrations/registry.json",import.meta.url)));const result=findCandidates(r,"MIRSAD");assert.equal(result.length,1);assert.equal(result[0].automatic_execution,false);assert.equal(integrationPreflight(r.find(x=>x.id===result[0].id),{url:result[0].url,commit:"a".repeat(40)}).status,"BLOCKED")});
test("local Atlas records remain candidates and malformed listings fail closed",()=>{
 const id="a".repeat(24);
 const row={atlas_id:id,atlas_url:"https://agentskillsatlas.com/skill/?id="+id,title:"تحرير أكاديمي",topic:"Writing",license_verified:true};
 const result=inspectAtlasCatalog([row],{topic:"Writing"});
 assert.deepEqual(result.topic_counts,{Writing:1});
 assert.equal(result.candidates[0].license_verified,false);
 assert.equal(result.candidates[0].automatic_execution,false);
 assert.throws(()=>inspectAtlasCatalog([row,row]),/unique/);
 assert.throws(()=>inspectAtlasCatalog([{...row,atlas_url:"https://example.invalid"}]),/URL/);
});
