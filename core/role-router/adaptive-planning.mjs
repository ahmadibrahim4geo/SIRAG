export function planEffort({requestedScope,operationCount=1,hasUnverifiedInputs=false,requiresNative=false,requiresResearch=false,actions=[]}={}){
 if(!["single","section","workflow","full-project"].includes(requestedScope)||!Number.isInteger(operationCount)||operationCount<1||!Array.isArray(actions)||actions.some(a=>typeof a!=="string"))throw Error("Explicit scope, operation count and typed actions required");
 const depth=requestedScope==="single"&&!requiresNative&&!requiresResearch&&operationCount===1?0:requestedScope==="section"?1:requestedScope==="workflow"?3:requestedScope==="full-project"?5:2;
 const riskMap={read:0,analyze:0,draft:1,create_copy:1,network:2,download:2,install:3,upload:3,send:3,overwrite:3,delete:4,publish:4,execute_external:4,copy_external:3};
 const unknown=actions.filter(x=>!Object.hasOwn(riskMap,x));if(unknown.length)return{status:"BLOCKED_UNKNOWN_ACTION",unknown,depth,impact:null};
 const impact=Math.max(0,...actions.map(a=>riskMap[a]));return{status:hasUnverifiedInputs?"READINESS_REVIEW":"PLANNED",reasoning_depth:depth,impact,needs_capability_check:requiresNative,needs_evidence_check:requiresResearch||hasUnverifiedInputs,explicit_authorization_required:actions.filter(a=>riskMap[a]>=2),auto_execute:false,limitations:"Depth and impact are separate; task planner is advisory and does not grant permission or infer natural-language intent."}
}

export function approvalGate(plan,contract){
 if(!plan||!contract||plan.status==="BLOCKED_UNKNOWN_ACTION"||!Array.isArray(plan.explicit_authorization_required)||!Array.isArray(contract.allowed_actions)||!Array.isArray(contract.forbidden_actions))return{status:"BLOCKED"};
 const denied=plan.explicit_authorization_required.filter(a=>!contract.allowed_actions.includes(a)||contract.forbidden_actions.includes(a)||!contract.action_approvals?.includes(a)||["network","download","upload","send"].includes(a)&&contract.network_policy!=="ALLOW"||a==="download"&&(!["ALLOW_VERIFIED_EXTERNAL","APPROVE_EACH_SOURCE"].includes(contract.data_policy)||contract.data_policy==="APPROVE_EACH_SOURCE"&&contract.source_approved!==true));
 return{status:denied.length?"BLOCKED":"PREFLIGHT_ONLY",denied,automatic_execution:false}
}

export function recoveryPlan({operation,attempt,maximumAttempts=2,category,originalPreserved,partialOutput}={}){
 if(typeof operation!=="string"||!Number.isInteger(attempt)||attempt<1||!Number.isInteger(maximumAttempts)||maximumAttempts<1||maximumAttempts>5||typeof category!=="string")throw Error("Explicit bounded recovery context required");
 if(originalPreserved!==true)return{status:"STOP_SOURCE_INTEGRITY",retry:false};
 if(["permission","license","unknown_crs","scope","security"].includes(category))return{status:"BLOCKED",retry:false,partial_output:!!partialOutput};
 return{status:attempt<maximumAttempts&&category==="transient"?"RETRY_REVIEW_REQUIRED":"STOP_AND_REPORT",retry:attempt<maximumAttempts&&category==="transient",partial_output:!!partialOutput,automatic_retry:false};
}
