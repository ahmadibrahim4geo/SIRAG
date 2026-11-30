import {checkMethodCard} from "../../scripts/method_index.mjs";
export function compareMethods(question,candidates,available){
 if(typeof question!=="string"||!question.trim()||!Array.isArray(candidates)||!Array.isArray(available))throw Error("Question, candidates and data inventory required");
 const ids=new Set();const known=new Map();
 for(const d of available){if(typeof d.id!=="string"||!d.id||known.has(d.id))throw Error("Unique dataset IDs required");known.set(d.id,d)}
 const assessed=candidates.map(c=>{
 if(typeof c?.card?.method_id!=="string"||ids.has(c.card.method_id)||!Array.isArray(c.dataset_ids)||!c.dataset_ids.length)throw Error("Unique candidate with declared dataset IDs required");ids.add(c.card.method_id);
 const preflight=checkMethodCard(c.card);const missing=c.dataset_ids.filter(id=>known.get(id)?.readiness!=="READY");
 const blockers=[...missing.map(x=>"DATA_NOT_READY:"+x)];
 if(preflight.status!=="STRUCTURAL_PREFLIGHT_ONLY")blockers.push("METHOD_EVIDENCE_REVIEW");
 if(c.question_fit_reviewed!==true)blockers.push("QUESTION_FIT_UNREVIEWED");
 if(c.assumptions_reviewed!==true)blockers.push("ASSUMPTIONS_UNREVIEWED");
 if(c.validation_plan_reviewed!==true)blockers.push("VALIDATION_UNREVIEWED");
 return {method_id:c.card.method_id,missing_fields:preflight.missing,blockers,tradeoffs:c.tradeoffs??null,status:blockers.length?"REVIEW_REQUIRED":"ELIGIBLE_FOR_SELECTION_REVIEW"};
 });
 return{question,assessed,selected_method:null,auto_execute:false,status:candidates.length?"COMPARE_AND_REVIEW":"DYNAMIC_DISCOVERY_REQUIRED",limitations:"No scoring or automatic method choice; supplied review declarations require evidence."};
}
