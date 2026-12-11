import test from "node:test";
import assert from "node:assert/strict";
import {deriveRegistry} from "../scripts/v10_canonical_registry.mjs";
import {planResearchBoard,resolveResearchResponsibility} from "../core/role-router/academic-product.mjs";
import {readFileSync} from "node:fs";
test("all normative responsibility aliases resolve to existing roles without broadening the board",()=>{
 const r=deriveRegistry();assert.equal(r.responsibilities.length,30);
 assert.equal(resolveResearchResponsibility("groundwater-specialist").branch_id,"BR-24");
 assert.equal(resolveResearchResponsibility("surface-hydrology-specialist").domain_id,"HYDROLOGY");
 const s={categories:["spelling"]};
 const p=planResearchBoard(s,null,{responsibility_ids:["proofreader-dia-reviewer"]});
 assert.equal(p.responsibilities[0].execution_status,"NOT_RUN");
 assert.deepEqual(p.nodes,planResearchBoard(s,null).nodes);
 assert.throws(()=>planResearchBoard(s,null,{responsibility_ids:["groundwater-specialist"]}));
 assert.throws(()=>resolveResearchResponsibility("unknown"));
});
test("bootstrap review draft is smaller and all original source lines accounted for, never active",()=>{
 const m=JSON.parse(readFileSync("execution/P02/skill_bootstrap_coverage.json","utf8"));
 const original=readFileSync("docs/SKILL_FULL_REFERENCE.md","utf8").replace(/\r\n/g,"\n"),draft=readFileSync(m.draft_path,"utf8").replace(/\r\n/g,"\n");
 assert.equal(Buffer.byteLength(original),m.source_bytes);
 assert.equal(Buffer.byteLength(draft),m.draft_bytes);
 assert.ok(m.draft_bytes<=24*1024);
 assert.equal(m.source_line_map.length,original.split("\n").length);
 for(const x of m.source_line_map.filter(x=>x.status==="EXACT_IN_DRAFT"))assert.ok(draft.includes(original.split("\n")[x.line-1]));
 assert.equal(m.status,"REVIEW_CANDIDATE_NOT_ACTIVE");
 assert.equal(m.critical_rule_coverage,"NOT_VERIFIED");
});
