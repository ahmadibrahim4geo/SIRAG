import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {inspectP02Handover} from "../scripts/v10_p02_handover_guard.mjs";
const read=p=>JSON.parse(readFileSync(p,"utf8"));
test("P02 handover refuses current incomplete gates and mismatched CI",()=>{
 const cp=read("execution/P02/checkpoint.json"),g=read("execution/P02/requirement_gate_coverage.json"),l=read("execution/LOCAL_TASKS.json"),ci=read("execution/P02/ci_receipt_48328819128.json");
 const result=inspectP02Handover(cp,g,l,ci,"a".repeat(40));
 assert.equal(result.status,"BLOCKED");assert.equal(result.can_auto_advance,false);
 assert.ok(result.blockers.includes("candidate_ci"));assert.ok(result.blockers.includes("gate:V10-G05"));assert.ok(result.blockers.includes("local:LOCAL-019"));
 assert.equal(g.inherited_gate_review.gates.length,44);
 assert.throws(()=>inspectP02Handover(cp,{...g,requirements:g.requirements.slice(1)},l,ci,"a".repeat(40)));
});
