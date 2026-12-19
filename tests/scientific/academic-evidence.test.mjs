import test from "node:test";import assert from "node:assert/strict";import {academicEvidenceAudit,evaluateReReviewGoalpostGuard,auditAiResearchFailureModes} from "../../scripts/academic_evidence.mjs";
const fixture=()=>({document_type:"scientific-report",outline:[{id:"s",title:"المنهج",level:1}],sections:[{id:"s",title:"المنهج",level:1,content_reviewed:true,objective_ids:["o"],paragraphs:[{id:"p",text:"تستخدم بيانات تجريبية.",claim_ids:["c"],citation_ids:["d"],claim_inventory_reviewed:true}]}],sources:[{id:"d",type:"dataset",creator:"Synthetic creator",title:"Synthetic data",publisher:"Fixture",year:"2020",url:"https://example.invalid/data",version:"1",provenance_id:"P1",metadata_verified:true,publication_status:"NOT_APPLICABLE_REVIEWED"}],claims:[{id:"c",section_id:"s",paragraph_id:"p",text:"تستخدم بيانات تجريبية.",kind:"dataset",evidence:[{source_id:"d",locator:"fixture",support_summary:"Synthetic support",reviewed:true,support:"SUPPORTS",access:"OFFICIAL_DATA_DOCUMENTATION"}]}],objectives:[{id:"o",text:"اختبار",method_section_ids:["s"],result_section_ids:["s"]}]});
test("structured academic evidence is not scientific acceptance",()=>{const x=academicEvidenceAudit(fixture());assert.equal(x.status,"DECLARATIONS_CONSISTENT");assert.equal(x.scientific_acceptance,"NOT_RUN");assert.equal(x.publication_allowed,false)});
test("metadata-only or dangling citation cannot pass",()=>{const f=fixture();f.claims[0].evidence[0].access="METADATA_ONLY";f.sections[0].paragraphs[0].citation_ids.push("fake");const x=academicEvidenceAudit(f);assert.equal(x.status,"BLOCKED_REVIEW");assert.ok(x.issues.some(y=>y.code==="CLAIM_EVIDENCE"));assert.ok(x.issues.some(y=>y.code==="MISSING_REFERENCE"))});
test("missing section, stale claim and incomplete objective are blocked",()=>{const f=fixture();f.outline.push({id:"missing",title:"النتائج",level:1});f.claims[0].text="غير موجود";f.objectives[0].result_section_ids=[];const x=academicEvidenceAudit(f);for(const code of ["MISSING_SECTION","CLAIM_LOCATOR","OBJECTIVE_CHAIN"])assert.ok(x.issues.some(y=>y.code===code))});
test("proposal never passes fabricated result declaration",()=>{const f=fixture();f.document_type="research-proposal";f.claims[0].kind="own-result";const x=academicEvidenceAudit(f);assert.ok(x.issues.some(y=>y.code==="PROPOSAL_RESULT"));assert.ok(x.issues.some(y=>y.code==="RESULT_EVIDENCE"))});

test("S6 re-review goalpost guard blocks arbitrary new blocking criteria and stale manifests, and 7 AI failure modes require evidence",()=>{
 const blocked=evaluateReReviewGoalpostGuard({
  frozen_rubric_ids:["R1_DATA","R2_METHOD"],
  expected_manifest_sha256:"aaa",
  observed_manifest_sha256:"aaa",
  commitments:[{id:"C1",priority:"must_fix",status:"resolved",edit_locator:"Section 3.2",recheck_evidence:"Verified Table 2"}],
  new_issues:[{id:"N1",rubric_id:"R99_NEW_UNFROZEN",severity:"blocking"}]
 });
 assert.equal(blocked.status,"RE_REVIEW_BLOCKED");
 assert.equal(blocked.blocked_goalpost_moves.length,1);

 const ok=evaluateReReviewGoalpostGuard({
  frozen_rubric_ids:["R1_DATA","R2_METHOD"],
  expected_manifest_sha256:"aaa",
  observed_manifest_sha256:"aaa",
  commitments:[{id:"C1",priority:"must_fix",status:"resolved",edit_locator:"Section 3.2",recheck_evidence:"Verified Table 2"}],
  new_issues:[{id:"N1",rubric_id:"R99_NEW_UNFROZEN",severity:"blocking"}],
  escalation_exceptions:[{issue_id:"N1",justification:"Critical data leakage discovered in revised script"}]
 });
 assert.equal(ok.status,"RE_REVIEW_VERIFIED");

 const fmBad=auditAiResearchFailureModes({stage:"final_integrity",checks:{M1_impl_bug_passing_self_review:{status:"PASS"}}});
 assert.equal(fmBad.status,"FAIL_BLOCKING");
 assert.equal(fmBad.modes_failed,1);
});
