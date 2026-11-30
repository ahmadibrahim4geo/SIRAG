import test from "node:test";
import assert from "node:assert/strict";
import {mkdtempSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {startSession,answer,delegateUnknowns,markAsked,questionPlan,addAssumption,discoveryPlan,recordDiscovery,recordIssue,decide,setScope,coverage,approvedEdits,recordVersion,relevantSkills} from "../../core/role-router/advisory-session.mjs";
import {saveSession,loadSession} from "../../scripts/advisory_session.mjs";
const A="a".repeat(64),B="b".repeat(64);
const contract={task_id:"fixture",allowed_actions:["read","analyze","draft","create_copy"],forbidden_actions:[],network_policy:"DENY",data_policy:"LOCAL_ONLY"};
function idea(){return startSession({id:"idea",contract,entry:"idea",mode:"advise",categories:["idea","discovery"]})}
function review(mode="edit"){return startSession({id:"review",contract,entry:"manuscript",mode,categories:["spelling","claims"],document:{id:"v1",sha256:A},locations:["p1","p2"]})}
function issue(id="L1"){return {id,category:"spelling",classification:"confirmed",severity:"MINOR",locator:"p1",original:"بإرتفاع",proposed:"بارتفاع",explanation:"همزة وصل",order:1,direction:"rtl"}}
test("delegate missing details, no repeated questions and local network denial",()=>{
 let s=idea();assert.equal(questionPlan(s)[0].key,"idea");
 s=markAsked(s,["idea"]);assert.notEqual(questionPlan(s)[0].key,"idea");
 s=answer(s,"idea","known","UV in Egypt");s=delegateUnknowns(s);
 assert.deepEqual(questionPlan(s),[]);assert.equal(s.answers.geography.status,"delegated");
 s=addAssumption(s,"geography","Egypt");assert.throws(()=>addAssumption(s,"idea","Other"));
 assert.ok(discoveryPlan(s).every(x=>x.status==="BLOCKED_NETWORK"&&!x.download_allowed));
 assert.throws(()=>recordDiscovery(s,{id:"literature",status:"FOUND",query:"x",evidence:"x",locator:"x"}));
 assert.ok(relevantSkills(s).includes("literature-review"));
});
test("network and download separately gated",()=>{
 const c={...contract,allowed_actions:[...contract.allowed_actions,"network"],action_approvals:["network"],network_policy:"ALLOW",data_policy:"SUGGEST_MISSING"};
 let s=startSession({id:"x",contract:c,entry:"no-topic",mode:"advise",categories:["discovery"]});
 assert.ok(discoveryPlan(s).every(x=>x.status==="READY_FOR_AUTHORIZED_DISCOVERY"&&!x.download_allowed));
 s=recordDiscovery(s,{id:"literature",status:"FOUND",query:"actual query",evidence:"reviewed metadata",locator:"source URL"});assert.equal(s.discovery.length,1);
});
test("review-only cannot execute, narrow locations/categories, confirmed fact needs evidence",()=>{
 let s=review("review-only");assert.throws(()=>recordIssue(s,{...issue(),category:"style"}));assert.throws(()=>recordIssue(s,{...issue(),locator:"p3"}));
 assert.throws(()=>recordIssue(s,{...issue(),category:"claims"}));
 s=recordIssue(s,issue());s=decide(s,"L1","accepted");assert.throws(()=>approvedEdits(s,["L1"],A));
});
test("selective edits, rejection, revision invalidates acceptance, new version invalidates old issues",()=>{
 let s=review();s=recordIssue(s,issue());s=recordIssue(s,{...issue("L2"),locator:"p2"});s=decide(s,"L2","rejected");assert.throws(()=>decide(s,"L2","accepted"));
 s=decide(s,"L1","accepted");s=decide(s,"L1","revised","بارتفاع درجات الحرارة");assert.throws(()=>approvedEdits(s,["L1"],A));
 s=decide(s,"L1","accepted");assert.equal(approvedEdits(s,["L1"],A)[0].proposal_revision,2);
 assert.throws(()=>approvedEdits(s,["L1","L2"],A));
 s=coverage(s,{category:"spelling",locator:"p1",status:"COMPLETE",evidence:"fixture inspection"});
 s=recordVersion(s,{id:"v2",sha256:B,source_sha256:A,applied_ids:["L1"],verification:"STRUCTURAL_ONLY"});
 assert.equal(s.issues[0].applied,true);assert.throws(()=>decide(s,"L2","reopened"));assert.throws(()=>approvedEdits(s,["L1"],A));
});
test("new contract revokes prior approval, no silent scope growth",()=>{
 let s=review();s=recordIssue(s,issue());s=decide(s,"L1","accepted");
 s=setScope(s,{contract,mode:"edit",categories:["claims"],locations:["p2"]});
 assert.throws(()=>approvedEdits(s,["L1"],A));assert.throws(()=>decide(s,"L1","accepted"));
});
test("private opt-in snapshots and resume",()=>{
 const parent=mkdtempSync(join(tmpdir(),"sirag-session-"));
 try{
  assert.throws(()=>saveSession(join(parent,"denied"),idea(),{create:true}));
  let s=startSession({id:"saved",contract,entry:"idea",mode:"advise",categories:["idea"],consent:true});
  const dir=join(parent,"private");saveSession(dir,s,{create:true});
  s=answer(s,"idea","known","rainfall");saveSession(dir,s);
  assert.equal(loadSession(dir,1).answers.idea.value,"rainfall");assert.throws(()=>saveSession(dir,s));
 }finally{rmSync(parent,{recursive:true,force:true})}
});
