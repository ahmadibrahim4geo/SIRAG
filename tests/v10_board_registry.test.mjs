import test from "node:test";
import assert from "node:assert/strict";
import {academicBoard,planResearchBoard,researchBoardRegistry} from "../core/role-router/academic-product.mjs";
import {deriveRegistry} from "../scripts/v10_canonical_registry.mjs";
test("V10 board plan selects narrow roles and never fabricates execution",()=>{
 const plan=planResearchBoard({categories:["spelling"]},null);
 assert.deepEqual(plan.nodes.map(n=>n.role_id),["director","language-editor","quality-assurance"]);
 assert.ok(plan.nodes.every(n=>n.status==="NOT_RUN"&&n.receipt===null));
 assert.equal(plan.execution_mode,"ROLE_PASSES");
 assert.equal(researchBoardRegistry().length,16);
});
test("V10 board dependencies and source verification order",()=>{
 const session={categories:["data","sources","statistics","maps","science"]},product={work:"create",kind:"research-report"};
 const plan=planResearchBoard(session,product);
 assert.deepEqual(plan.nodes.map(n=>n.role_id).sort(),academicBoard(session,product).map(n=>n.id).sort());
 const seen=new Set();
 for(const n of plan.nodes){assert.ok(n.depends_on.every(id=>seen.has(id)));seen.add(n.role_id);}
 const verify=plan.nodes.find(n=>n.role_id==="source-verifier");
 assert.ok(verify.depends_on.includes("data-collector"));
 assert.ok(verify.depends_on.includes("literature-researcher"));
});
test("V10 registry counts are source derived",()=>{
 assert.deepEqual(deriveRegistry().counts,{skills:61,methods:128,mcp:41,board_roles:16});
 assert.throws(()=>deriveRegistry("nonexistent-fixture-root"));
});
