/* Additive scope policy. Never infer authorization from classification. */
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
const policy=JSON.parse(readFileSync(new URL("./policy-v10.json",import.meta.url),"utf8"));
export function validateScopeV10(scope){
 if(!scope||typeof scope!=="object"||Array.isArray(scope)||Object.keys(scope).length!==4||Object.entries(policy.axes).some(([k,v])=>!v.includes(scope[k])))throw Error("Explicit independent V10 scope axes required");
 if(scope.scope==="SCOPE-L0"&&scope.depth!=="structural")throw Error("L0 requires structural depth");
 if(scope.scope==="SCOPE-L1"&&!["structural","evidence_local"].includes(scope.depth))throw Error("L1 local evidence only");
 return structuredClone(scope);
}
export function scopeAllowsV10(scope,action){
 try{scope=validateScopeV10(scope)}catch{return false}
 if(!policy.actions.includes(action))return false;
 if(scope.scope==="SCOPE-L0"&&!policy.structural_only.includes(action))return false;
 if(scope.scope==="SCOPE-L1"&&!policy.local_only.includes(action))return false;
 if(scope.operation==="ADVISE_ONLY"&&action!=="read")return false;
 if(scope.operation==="EXECUTE_LOCAL"&&!policy.local_only.includes(action))return false;
 return true;
}
export function policyReceipt(contract,action,check){
 if(typeof check!=="function"||!policy.actions.includes(action)||!contract?.task_id)throw Error("Known operation and locked contract required");
 return {schema_version:"1.0",task_id:contract.task_id,contract_sha256:createHash("sha256").update(JSON.stringify(contract)).digest("hex"),action,decision:check(contract,action)===true?"ALLOW":"DENY",execution_status:"NOT_RUN"};
}
