import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {inspectP02Handover,verifyP02AcceptanceReceipt} from "../scripts/v10_p02_handover_guard.mjs";
const read=p=>JSON.parse(readFileSync(p,"utf8"));
test("P02 handover refuses current incomplete gates and mismatched CI",()=>{
 const cp=read("execution/P02/checkpoint.json"),g=read("execution/P02/requirement_gate_coverage.json"),l=read("execution/LOCAL_TASKS.json"),ci=read("execution/P02/ci_receipt_48328819128.json");
 const result=inspectP02Handover(cp,g,l,ci,"a".repeat(40));
 assert.equal(result.status,"BLOCKED");assert.equal(result.can_auto_advance,false);
 assert.ok(result.blockers.includes("candidate_ci"));assert.ok(result.blockers.includes("gate:V10-G05"));assert.ok(result.blockers.includes("local:LOCAL-019"));
 assert.equal(g.inherited_gate_review.gates.length,44);
 assert.throws(()=>inspectP02Handover(cp,{...g,requirements:g.requirements.slice(1)},l,ci,"a".repeat(40)));
});

test("handover cannot omit required V9 requirements, shared gates, or CI job evidence",()=>{
 const cp=read("execution/P02/checkpoint.json"),g=read("execution/P02/requirement_gate_coverage.json"),l=read("execution/LOCAL_TASKS.json"),ci=read("execution/P02/ci_receipt_48328819128.json"),candidate=ci.head_sha;
 assert.equal(g.requirements.length,21);
 const altered=structuredClone(cp);delete altered.requirements["V9-R15"];
 assert.throws(()=>inspectP02Handover(altered,{...g,requirements:g.requirements.filter(r=>r.id!=="V9-R15")},l,ci,candidate),/Canonical/);
 assert.throws(()=>inspectP02Handover(cp,{...g,inherited_gate_review:{...g.inherited_gate_review,gates:g.inherited_gate_review.gates.filter(r=>r.id!=="V9-B11")}},l,ci,candidate),/gate missing/);
 assert.ok(inspectP02Handover(cp,g,l,{...ci,jobs:[]},candidate).blockers.includes("candidate_ci"));
});

import {createHash} from "node:crypto";
const sha=bytes=>createHash("sha256").update(bytes).digest("hex");
test("P02 handover rejects a truthy receipt without byte readback and a matching candidate",()=>{
 const cp=read("execution/P02/checkpoint.json"),g=read("execution/P02/requirement_gate_coverage.json"),l=read("execution/LOCAL_TASKS.json"),ci=read("execution/P02/ci_receipt_48328819128.json");
 cp.requirements["P02-R01"]="PASS";
 Object.assign(g.requirements.find(x=>x.id==="P02-R01"),{status:"PASS",acceptance:"ACCEPTED",acceptance_receipt:"nonempty but unverified"});
 assert.ok(inspectP02Handover(cp,g,l,ci,ci.head_sha).blockers.includes("requirement:P02-R01"));
});
test("P02 receipt readback binds actual bytes, exact candidate, normative test IDs and locator",()=>{
 const baseline="a".repeat(40),candidate="b".repeat(40),id="P02-R01",out=Buffer.from("synthetic artifact"),files=new Map([["out.txt",out]]);
 const body={phase:"P02",requirement_id:id,status:"PASS",baseline_commit:baseline,candidate_commit:candidate,input_hashes:[sha("input")],artifact_paths:["out.txt"],artifact_sha256:[sha(out)],artifact_locators:["entire synthetic file"],test_ids:[id+"-T01",id+"-T02",id+"-T03"],runtime:"Node fixture",reviewer_kind:"AUTOMATED",limitations:["Synthetic only"],approval_id:null};
 const readEvidence=p=>files.get(p);
 const put=(overrides={})=>{const b=Buffer.from(JSON.stringify({...body,...overrides}));files.set("receipt.json",b);return {path:"receipt.json",sha256:sha(b)}};
 const scope={id,baseline,candidate};
 assert.equal(verifyP02AcceptanceReceipt(put(),scope,readEvidence).status,"BYTE_READBACK_VERIFIED_NOT_ACCEPTANCE");
 for(const changes of [{candidate_commit:"c".repeat(40)},{test_ids:[id+"-T01"]},{artifact_paths:["../out.txt"]},{artifact_locators:[]},{reviewer_kind:"UNKNOWN"},{input_hashes:[]}])assert.throws(()=>verifyP02AcceptanceReceipt(put(changes),scope,readEvidence));
 const ref=put();files.set("out.txt",Buffer.from("tampered"));
 assert.throws(()=>verifyP02AcceptanceReceipt(ref,scope,readEvidence),/digest/);
 assert.throws(()=>verifyP02AcceptanceReceipt(ref,scope,undefined));
});
