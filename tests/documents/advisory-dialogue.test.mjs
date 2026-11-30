import test from "node:test";
import assert from "node:assert/strict";
import {startSession,recordUnderstanding,proposeQuestion,markDialogueAsked,answerDialogue,questionPlan,recordViewpoint,setScope,choosePagination,paginationOptions,recordStyleGuidance} from "../../core/role-router/advisory-session.mjs";
const A="a".repeat(64),contract={task_id:"fixture",allowed_actions:["read","analyze","draft","create_copy"],forbidden_actions:[],network_policy:"DENY",data_policy:"LOCAL_ONLY"};
const start=()=>startSession({id:"x",entry:"manuscript",mode:"advise",contract,categories:["style","numbering"],document:{id:"v1",sha256:A}});
const q={id:"q1",topic:"purpose",kind:"viewpoint",stage:"review",question:"ما وجهة نظرك في تفسير النتائج؟",reason:"Clarify researcher perspective"};
test("read before open dialogue, later followups and no repetition",()=>{
 let s=start();assert.throws(()=>proposeQuestion(s,q));
 s=recordUnderstanding(s,{version:A,status:"PARTIAL",summary:"Reviewed report",coverage:"Introduction and results",instructions:"Read and discuss",evidence:"Actual reviewed paragraph locators"});
 s=proposeQuestion(s,q);assert.equal(questionPlan(s)[0].key,"q1");s=markDialogueAsked(s,["q1"]);assert.deepEqual(questionPlan(s),[]);
 s=answerDialogue(s,"q1","known","Interpretation A");s=recordViewpoint(s,{topic:"results",viewpoint:"Interpretation A"});assert.equal(s.viewpoints[0].classification,"RESEARCHER_VIEW_NOT_VERIFIED_FACT");
 assert.throws(()=>proposeQuestion(s,{...q,id:"q2"}));
 s=proposeQuestion(s,{...q,id:"q3",topic:"data provenance",stage:"validation",kind:"evidence"});s=answerDialogue(s,"q3","delegated");assert.deepEqual(questionPlan(s),[]);
 s=setScope(s,{contract,mode:"edit",categories:["style","numbering"]});assert.throws(()=>proposeQuestion(s,{...q,id:"q4"}));
});
test("numbering choices and reviewed style provenance",()=>{
 let s=start();assert.ok(paginationOptions(s).some(x=>x.id==="arabicAbjad"));
 s=choosePagination(s,{basis:"researcher",profile:{continuous_pages:{start:0,cover:"hidden_counted"}}});
 assert.equal(s.pagination_choices[0].profile.continuous_pages.start,0);
 assert.throws(()=>choosePagination(s,{basis:"fallback",profile:{page_sections:{preliminary_format:"arabicAlpha",main_start:1}}}));
 const g={feature:"paragraph-function",guidance:"State result before explaining it",source_id:"T1",locator:"section 3",reviewed:true,use_permitted:true,access:"FULL_TEXT",kind:"academic-source"};
 s=recordStyleGuidance(s,g);assert.equal(s.style_guidance.length,1);
 assert.throws(()=>recordStyleGuidance(s,{...g,access:"ABSTRACT_ONLY"}));
 assert.throws(()=>recordStyleGuidance(s,{...g,kind:"researcher-correction"}));
});
