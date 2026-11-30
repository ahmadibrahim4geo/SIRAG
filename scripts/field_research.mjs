export function sampleSize({population=null,confidenceZ,margin,proportion=.5,designEffect=1,responseRate=1}={}){
 if(population!==null&&(!Number.isSafeInteger(population)||population<1)||![confidenceZ,margin,proportion,designEffect,responseRate].every(Number.isFinite)||confidenceZ<=0||margin<=0||margin>=1||proportion<=0||proportion>=1||designEffect<1||responseRate<=0||responseRate>1)throw Error("Explicit valid sample design parameters required");
 const n0=confidenceZ**2*proportion*(1-proportion)/margin**2*designEffect;
 const n=population===null?n0:n0/(1+(n0-1)/population);
 const completed=Math.ceil(n),contacts=Math.ceil(completed/responseRate);
 return {completed,contacts:population===null?contacts:Math.min(population,contacts),contact_target_exceeds_frame:population!==null&&contacts>population,unrounded:n,assumptions:"Approximate proportion precision for probability sampling; finite population correction; design effect and expected response rate explicitly supplied. Not a power calculation or guarantee of representativeness."};
}

export function allocateStrata(strata,n){
 if(!Array.isArray(strata)||!strata.length||strata.length>10000||!Number.isSafeInteger(n)||n<1||strata.some(s=>typeof s.id!=="string"||!s.id||!Number.isSafeInteger(s.size)||s.size<0)||new Set(strata.map(s=>s.id)).size!==strata.length)throw Error("Unique stratum IDs, integer sizes and total sample required");
 const total=strata.reduce((a,s)=>a+s.size,0);if(!Number.isSafeInteger(total)||n>total||total<=0)throw Error("Sample exceeds frame");
 const rows=strata.map((s,i)=>{const exact=s.size/total*n;return{id:s.id,population:s.size,n:Math.floor(exact),remainder:exact-Math.floor(exact),i}});
 let left=n-rows.reduce((s,x)=>s+x.n,0);for(const x of [...rows].sort((a,b)=>b.remainder-a.remainder||a.i-b.i)){if(left<=0)break;if(x.n<x.population){x.n++;left--}}
 if(left!==0)throw Error("Allocation reconciliation failed");
 return{allocation:rows.map(({id,population,n})=>({id,population,n})),total:n,zero_sample_strata:rows.filter(x=>x.population>0&&!x.n).map(x=>x.id),limitations:"Proportionate largest-remainder allocation only; selection within strata, rare strata coverage and weights need researcher review."}
}

export function validateCodebook(items,objectives){
 if(!Array.isArray(items)||!items.length||!Array.isArray(objectives)||!objectives.length||new Set(objectives).size!==objectives.length||objectives.some(x=>typeof x!=="string"||!x))throw Error("Explicit instrument and unique objective IDs required");
 const seen=new Set(),issues=[],covered=new Set();
 for(const x of items){if(typeof x.id!=="string"||!x.id||seen.has(x.id))throw Error("Unique item IDs required");seen.add(x.id);
 if(typeof x.prompt!=="string"||!x.prompt.trim())issues.push({id:x.id,issue:"MISSING_PROMPT"});
 if(!Array.isArray(x.objective_ids)||!x.objective_ids.length||x.objective_ids.some(y=>!objectives.includes(y)))issues.push({id:x.id,issue:"OBJECTIVE_LINK_REQUIRED"});else x.objective_ids.forEach(y=>covered.add(y));
 if(!["categorical","ordinal","numeric","text"].includes(x.type))issues.push({id:x.id,issue:"TYPE_REQUIRED"});
 if(["categorical","ordinal"].includes(x.type)&&(!Array.isArray(x.codes)||x.codes.length<2||x.codes.some(c=>typeof c.code!=="string"||!c.code||typeof c.label!=="string"||!c.label)||new Set(x.codes.map(c=>c.code)).size!==x.codes.length))issues.push({id:x.id,issue:"UNIQUE_RESPONSE_CODES_REQUIRED"});
 if(typeof x.missing_policy!=="string"||!x.missing_policy.trim())issues.push({id:x.id,issue:"MISSING_POLICY_REQUIRED"});
 if(x.identifying===true||x.sensitive_location===true)issues.push({id:x.id,issue:"PRIVACY_REVIEW_REQUIRED"});
 }
 return{status:"REVIEW_REQUIRED",issues,uncovered_objectives:objectives.filter(o=>!covered.has(o)),pilot_performed:false,limitations:"Structural preflight only; no psychometric validation, ethics approval or synthetic participant responses."}
}

export function cronbachAlpha(rows,{consent,scaleReviewed,reverseCoded}={}){
 if(consent!==true||scaleReviewed!==true||reverseCoded!==true) return{status:"BLOCKED",reason:"Authorized data, scale and reverse-coding review required"};
 if(!Array.isArray(rows)||rows.length<3||rows.length>100000||!Array.isArray(rows[0])||rows[0].length<2||rows[0].length>100||rows.some(x=>!Array.isArray(x)||x.length!==rows[0].length||x.some(v=>!Number.isFinite(v)||Math.abs(v)>1e10)))throw Error("Complete finite item-response matrix required; missing-data policy must precede calculation");
 const n=rows.length,k=rows[0].length,variance=a=>{const m=a.reduce((s,x)=>s+x,0)/a.length;return a.reduce((s,x)=>s+(x-m)**2,0)/(a.length-1)};
 const totalVar=variance(rows.map(x=>x.reduce((a,b)=>a+b,0)));if(totalVar===0)throw Error("Zero variance of summed scores");
 return{status:"PARTIAL",alpha:k/(k-1)*(1-Array.from({length:k},(_,j)=>variance(rows.map(x=>x[j]))).reduce((a,b)=>a+b,0)/totalVar),n,items:k,limitations:"Internal consistency estimate, not evidence of unidimensionality, validity or test–retest reliability. Researcher-declared assumptions."}
}
