import test from "node:test";
import assert from "node:assert/strict";
import {allowAction,actionDecisionReceipt} from "../scripts/core.mjs";
import {extractTaskContract} from "../core/role-router/router.mjs";
import {assessLanguageSource,verifyProtectedEdits,awibHash,validateAwibCards,awibUseDecision} from "../core/contracts/language-policy-v10.mjs";
test("P02 independent scope axes restrict permissions without expanding legacy contract",()=>{
 const c={task_id:"T",allowed_actions:["read","network","download"],forbidden_actions:[],action_approvals:["network","download"],network_policy:"ALLOW",data_policy:"ALLOW_VERIFIED_EXTERNAL"};
 assert.equal(allowAction(c,"download"),true);
 const scope_v10={scope:"SCOPE-L0",depth:"structural",extent:"section",operation:"ADVISE_ONLY"};
 assert.equal(allowAction({...c,scope_v10},"read"),true);
 assert.equal(actionDecisionReceipt({...c,scope_v10},"download").decision,"DENY");
 assert.equal(allowAction({...c,scope_v10:{...scope_v10,depth:"methodological"}},"read"),false);
 assert.deepEqual(extractTaskContract("راجع التوثيق",{scope_v10}).scope_v10,scope_v10);
});
test("V5 source access is not distribution rights or scientific evidence; protected spans unchanged",()=>{
 const src={source_id:"A",access_level:"FULL_TEXT",language_evidence_v5:{version:"v1",locator:"p1",actually_read:true,register:"SACRED_TEXT",source_kind:"LINGUISTIC_WITNESS",rights_status:"REFERENCE_ONLY"}};
 assert.equal(assessLanguageSource(src,"redistribute").status,"BLOCKED");
 assert.equal(assessLanguageSource(src,"modern_academic_style").status,"BLOCKED");
 assert.equal(assessLanguageSource(src,"scientific_claim").status,"UNVERIFIED");
 assert.equal(assessLanguageSource({...src,access_level:"METADATA_ONLY"},"linguistic_witness").status,"UNVERIFIED");
 assert.equal(verifyProtectedEdits("نص 12 m","تعديل 12 m",[{start:3,end:7,kind:"NUMBER"}]).status,"PASS_DECLARED_SPANS_ONLY");
 assert.equal(verifyProtectedEdits("نص 12 m","تعديل 13 m",[{start:3,end:7,kind:"NUMBER"}]).status,"BLOCKED");
});
function card(overrides={}){
 const c={id:"A",schema_version:"6.0",primary_type:"sentence",locale:"ar",domain_ids:["general"],genre:"research_article",section:"discussion",function_id:"limitation",family_id:"F",parallel_family_id:null,parent_id:null,text_original:"صيغة تدريبية",sense_id:null,slots:[],context:"fixture",counter_context:null,allowed_variants:[],evidence_condition:"data required",claim_strength:"conditional",source_ids:[],source_locators:[],license_status:"original_pending_review",origin:"synthetic fixture",review_status:"DRAFT",split:"dev",created_at:"2026-12-09",test_ids:[],...overrides};return {...c,hash:awibHash(c)};
}
test("AWIB validates identity, hash, family split and refuses unverified promotion",()=>{
 const a=card();assert.equal(validateAwibCards([a],[]).verified_approved,null);
 assert.throws(()=>validateAwibCards([a,{...a,text_original:"tampered"}],[]));
 assert.throws(()=>validateAwibCards([a,card({id:"B",text_original:"بديل",split:"holdout"})],[]));
 assert.throws(()=>validateAwibCards([card({review_status:"APPROVED"})],[]));
 assert.equal(awibUseDecision(a,{},"scientific_claim",allowAction),"DENY_STYLE_NOT_SCIENTIFIC_EVIDENCE");
 assert.equal(awibUseDecision(a,{},"download",allowAction),"DENY_PERMISSION");
});

test("AW-R02 protected occurrences and parent lineage reject disguised loss, split leaks and cycles",()=>{
 assert.equal(verifyProtectedEdits("قيمة 12 ثم 12","قيمة 12",[{start:5,end:7,kind:"NUMBER"}]).status,"BLOCKED");
 assert.equal(verifyProtectedEdits("قيمة 12","قيمة 12 ثم 12",[{start:5,end:7,kind:"NUMBER"}]).status,"BLOCKED");
 assert.throws(()=>validateAwibCards([card(),card({id:"B",text_original:"بديل",family_id:"G",parent_id:"A",split:"holdout"})],[]),/lineage/);
 assert.throws(()=>validateAwibCards([card({parent_id:"B"}),card({id:"B",text_original:"بديل",parent_id:"A"})],[]),/cyclic/);
 assert.equal(validateAwibCards([card(),card({id:"B",text_original:"بديل",parent_id:"A"})],[]).records,2);
});
