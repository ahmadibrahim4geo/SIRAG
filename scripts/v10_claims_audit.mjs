/* P01 canonical claims proposal and phrase taxonomy audit. */
export function phraseCoverage(functions,phrases){
 const counts=new Map();for(const p of phrases){if(typeof p.function_id!=="string"||!p.function_id.trim())throw Error("Missing function ID");counts.set(p.function_id,(counts.get(p.function_id)||0)+1)}
 const seen=new Set();const mismatches=[];let mapped=0;for(const f of functions){if(seen.has(f.function_id))throw Error("Duplicate function ID");seen.add(f.function_id);const actual=counts.get(f.function_id)||0;mapped+=actual;if(actual!==f.variant_count)mismatches.push({id:f.function_id,declared:f.variant_count,actual})}
 return {rows:phrases.length,mapped_rows:mapped,unmapped_rows:phrases.length-mapped,unmapped_functions:[...counts].filter(([id])=>!seen.has(id)).map(([id,rows])=>({id,rows})),mismatches};
}

export function validateClaims(claims){
 const seen=new Set();const states=new Set(["OBSERVED","DECLARED","HISTORICAL","UNKNOWN","NOT_RUN","PARTIAL"]);
 const fields=["claim_id","metric","scope","unit","value","status","source_path","source_sha256","source_commit","run_id","observed_at","applicability","limitation"];
 for(const c of claims){if(fields.some(k=>!Object.hasOwn(c,k)))throw Error("Missing claim field");if(typeof c.claim_id!=="string"||!c.claim_id.trim()||seen.has(c.claim_id))throw Error("Invalid/duplicate claim ID");seen.add(c.claim_id);if(!states.has(c.status)||!c.scope?.trim()||!c.metric?.trim()||!c.unit?.trim())throw Error("Invalid claim semantics");
 if(["UNKNOWN","NOT_RUN"].includes(c.status)&&c.value!==null)throw Error("Unknown cannot be a number");
 if(c.value===null&&!["UNKNOWN","NOT_RUN","PARTIAL"].includes(c.status))throw Error("Observed value missing");
 if(c.source_sha256!==null&&!/^[a-f0-9]{64}$/.test(c.source_sha256))throw Error("Invalid SHA256");
 if(c.source_commit!==null&&!/^[a-f0-9]{40}$/.test(c.source_commit))throw Error("Invalid source commit");
 if(c.status==="HISTORICAL"&&(!c.source_commit||!c.run_id))throw Error("Missing historical run binding");
 if(!c.limitation?.trim()||!c.applicability?.trim()||!c.source_path?.trim())throw Error("Claim provenance absent");}
 return {status:"STRUCTURAL_ONLY",count:seen.size};
}

export function verifyFixtures(){let n=0;const ok=x=>{if(!x)throw Error("Fixture failed");n++},reject=f=>{let t=false;try{f()}catch{t=true}ok(t)};
 const c={claim_id:"a",metric:"count",scope:"example",unit:"records",value:null,status:"UNKNOWN",source_path:"a",source_sha256:null,source_commit:null,run_id:null,observed_at:"2026-12-09",applicability:"example",limitation:"unmeasured"};
 ok(validateClaims([c]).count===1);reject(()=>validateClaims([c,c]));reject(()=>validateClaims([{...c,value:0}]));reject(()=>validateClaims([{...c,status:"OBSERVED"}]));reject(()=>validateClaims([{...c,status:"HISTORICAL",value:1}]));reject(()=>validateClaims([{...c,source_sha256:"invalid"}]));reject(()=>validateClaims([{...c,scope:""}]));
 const r=phraseCoverage([{function_id:"a",variant_count:1}],[{function_id:"a"},{function_id:"b"}]);ok(r.mapped_rows===1&&r.unmapped_rows===1);ok(r.mismatches.length===0);reject(()=>phraseCoverage([{function_id:"a"},{function_id:"a"}],[]));return n}
