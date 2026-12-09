import {scopeAllowsV10,policyReceipt} from "../core/scope-contracts/policy-v10.mjs";
// Optional V10 permission constraints narrow legacy grants; never expand them.
function v10PermissionAllows(contract,action){
 const p=contract.permissions_v10;
 if(!p||typeof p!=="object"||Array.isArray(p))return false;
 const axes=["read_authorized_local","write_local","search_public","read_public","download","upload","run","install","sync","spend","publish","delete","overwrite","copy_external","execute_external","send"];
 if(Object.keys(p).some(k=>!axes.includes(k)||typeof p[k]!=="boolean"))return false;
 // A generic network grant must not serve as a stand-in for either distinct public operation.
 // Existing generic network call sites cannot tell search from read; require both until migrated.
 if(action==="network")return Object.hasOwn(p,"search_public")&&p.search_public===true&&Object.hasOwn(p,"read_public")&&p.read_public===true;
 const map={read:"read_authorized_local",write:"write_local",search_public:"search_public",read_public:"read_public",download:"download",upload:"upload",run:"run",install:"install",sync:"sync",spend:"spend",publish:"publish",delete:"delete",overwrite:"overwrite",copy_external:"copy_external",execute_external:"execute_external",send:"send"};
 return Object.hasOwn(map,action)&&Object.hasOwn(p,map[action])&&p[map[action]]===true;
}

export function allowAction(contract,action){
 if(!contract||!Array.isArray(contract.allowed_actions)||!Array.isArray(contract.forbidden_actions)||typeof action!=="string")return false;
 if(contract.forbidden_actions.includes(action)||!contract.allowed_actions.includes(action))return false;
 // Legacy pure-analysis adapters retain their own grant; opted-in contracts
 // additionally need the explicit run grant, approval and compatible scope.
 if(action==="analyze"&&(Object.hasOwn(contract,"permissions_v10")||Object.hasOwn(contract,"scope_v10")))return Array.isArray(contract.action_approvals)&&contract.action_approvals.includes("run")&&allowAction(contract,"run");
 // Explicit public operations must honor a blanket network prohibition even when called directly.
 if(["search_public","read_public","download","upload","send"].includes(action)&&contract.forbidden_actions.includes("network"))return false;
 if(Object.hasOwn(contract,"scope_v10")&&!scopeAllowsV10(contract.scope_v10,action))return false;
 const optedIn=Object.hasOwn(contract,"scope_v10")||Object.hasOwn(contract,"permissions_v10");
 // A generic network operation is ambiguous: explicit denial of either
 // constituent operation must block the generic grant in V10 contracts.
 if(optedIn&&action==="network"&&["search_public","read_public"].some(a=>contract.forbidden_actions.includes(a)))return false;
 if(optedIn&&["write","run","sync","spend","search_public","read_public"].includes(action)&&(!Array.isArray(contract.action_approvals)||!contract.action_approvals.includes(action)))return false;
 if(Object.hasOwn(contract,"permissions_v10")){
  if(!v10PermissionAllows(contract,action))return false;
  if(["search_public","read_public"].includes(action)&&contract.network_policy!=="ALLOW")return false;
 }
 const guarded=["network","search_public","read_public","download","upload","send","publish","delete","install","overwrite","copy_external","execute_external"];
 if(guarded.includes(action)&&(!Array.isArray(contract.action_approvals)||!contract.action_approvals.includes(action)))return false;
 if(["network","search_public","read_public","download","upload","send"].includes(action)&&contract.network_policy!=="ALLOW")return false;
 if(action==="download"&&(!["ALLOW_VERIFIED_EXTERNAL","APPROVE_EACH_SOURCE"].includes(contract.data_policy)||contract.data_policy==="APPROVE_EACH_SOURCE"&&contract.source_approved!==true))return false;
 return true
}

export function summarize(values){if(!Array.isArray(values)||!values.length||values.some(x=>typeof x!=="number"||!Number.isFinite(x)))throw Error("Finite numeric data required");const min=Math.min(...values),max=Math.max(...values);return {min,max,range:max-min,mean:values.reduce((a,b)=>a+b,0)/values.length,max_min_ratio:min===0?null:max/min}}

export function ratio(a,b){if(!Number.isFinite(a)||!Number.isFinite(b)||b===0)throw Error("Invalid numerator or denominator");return a/b}

export function compareFacts(a,b){const fields=["entity","variable","geography","period","definition","unit","denominator","methodology"];if(fields.some(k=>a[k]==null||b[k]==null))return "UNRESOLVED";if(fields.some(k=>a[k]!==b[k]))return "VALID_DIFFERENCE_OR_NOT_COMPARABLE";if(!Number.isFinite(a.value)||!Number.isFinite(b.value))return "UNRESOLVED";const p=a.precision??0,q=b.precision??0;if(!Number.isFinite(p)||p<0||!Number.isFinite(q)||q<0)return "UNRESOLVED";return Math.abs(a.value-b.value)>(p+q)/2?"CONFIRMED_CONTRADICTION":"CONSISTENT_WITH_PRECISION"}

export function checkPercent(values,decimalPlaces=1){if(!Array.isArray(values)||!values.length||values.some(x=>!Number.isFinite(x)||x<0||x>100)||!Number.isInteger(decimalPlaces)||decimalPlaces<0||decimalPlaces>10)throw Error("Invalid percentages");const sum=values.reduce((a,b)=>a+b,0);return {sum,within_rounding:Math.abs(sum-100)<=values.length*0.5*10**(-decimalPlaces)+1e-9}}

export function weightedOverlay(values,weights){if(!Array.isArray(values)||!Array.isArray(weights)||!values.length||values.length!==weights.length||weights.some(w=>!Number.isFinite(w)||w<0)||Math.abs(weights.reduce((a,b)=>a+b,0)-1)>1e-9)throw Error("Weights must be nonnegative and sum to 1");if(values.some(x=>x===null))return null;if(values.some(x=>!Number.isFinite(x)))throw Error("Invalid criterion value");return values.reduce((s,x,i)=>s+x*weights[i],0)}

export function shortestPath(edges,start,goals){if(!Array.isArray(edges)||!Array.isArray(goals)||!goals.length)throw Error("Graph and facilities required");const dist=new Map([[start,0]]),prev=new Map(),done=new Set(),adj=new Map();for(const [u,v,w] of edges){if(!Number.isFinite(w)||w<0)throw Error("Nonnegative edge cost required");if(!adj.has(u))adj.set(u,[]);adj.get(u).push([v,w])}while(true){let u=null,best=Infinity;for(const [n,d] of dist)if(!done.has(n)&&d<best){u=n;best=d}if(u===null)break;done.add(u);for(const [v,w] of adj.get(u)??[]){if(best+w<(dist.get(v)??Infinity)){dist.set(v,best+w);prev.set(v,u)}}}const costs=goals.filter(g=>dist.has(g)).map(g=>[g,dist.get(g)]).sort((a,b)=>a[1]-b[1]);if(!costs.length)return {status:"UNREACHABLE",distance:null,facilities:[],path:[]};const facilities=costs.filter(x=>x[1]===costs[0][1]).map(x=>x[0]);let u=facilities[0],path=[u];while(u!==start){u=prev.get(u);path.unshift(u)}return {status:"REACHABLE",distance:costs[0][1],facilities,path}}

export function checkJoin(left,right){const counts=rows=>{const m=new Map();for(const k of rows){if(k===null||k===undefined||k==="")continue;m.set(k,(m.get(k)??0)+1)}return m};const a=counts(left),b=counts(right);return {duplicate_left:[...a].filter(x=>x[1]>1).map(x=>x[0]),duplicate_right:[...b].filter(x=>x[1]>1).map(x=>x[0]),unmatched_left:left.filter(k=>k==null||k===""||!b.has(k)),missing_right:right.filter(k=>k==null||k==="").length}}

export function sourceSupport(source,claim){if(!source||!claim||!source.verified_metadata)return "UNVERIFIED";if(claim.requires_full_text&&source.access_level!=="FULL_TEXT"&&source.access_level!=="USER_PROVIDED")return "UNVERIFIED";if(!claim.locator||!claim.evidence_summary)return "UNVERIFIED";return "REQUIRES_HUMAN_OR_AGENT_SEMANTIC_REVIEW"}

export function actionDecisionReceipt(contract,action){return policyReceipt(contract,action,allowAction);}

/* Explicit public operation grants cannot bypass a network denial. Legacy generic
   grants retain their existing conservative behavior. Query-level checks remain in adapters. */
export function allowPublicOperation(contract,action){
 if(!["search_public","read_public"].includes(action)||!contract||contract.network_policy!=="ALLOW"||contract.forbidden_actions?.includes("network")||contract.forbidden_actions?.includes(action))return false;
 if(Object.hasOwn(contract,"scope_v10")&&!scopeAllowsV10(contract.scope_v10,action))return false;
 if(Object.hasOwn(contract,"permissions_v10")&&!v10PermissionAllows(contract,action))return false;
 if(contract.allowed_actions?.includes(action))return allowAction(contract,action);
 return allowAction(contract,"network");
}
