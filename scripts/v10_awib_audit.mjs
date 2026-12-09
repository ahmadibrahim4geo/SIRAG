/* V10 AWIB baseline helpers. Counts are candidates, not card acceptance. */
export function summarizeRecords(records,idKey,textKey=null){
 if(!Array.isArray(records))throw Error("Array required");
 const ids=new Set(),duplicateIds=[],normalized=new Set();let missingIds=0,missingText=0;
 for(const x of records){const id=x[idKey];if(typeof id!=="string"||!id.trim())missingIds++;else if(ids.has(id))duplicateIds.push(id);else ids.add(id);
 if(textKey){const v=x[textKey];if(typeof v!=="string"||!v.trim())missingText++;else normalized.add(v.normalize("NFC").replace(/\s+/gu," ").trim())}}
 return {records:records.length,unique_ids:ids.size,duplicate_ids:duplicateIds,missing_ids:missingIds,unique_normalized_texts:textKey?normalized.size:null,missing_text:textKey?missingText:null};
}

export function targetCells(targets,types){
 const rows=[];const seen=new Set();
 for(const [locale,nums] of targets){if(seen.has(locale)||!Array.isArray(nums)||nums.length!==types.length||nums.some(n=>!Number.isSafeInteger(n)||n<0))throw Error("Invalid target row");seen.add(locale);
 for(let i=0;i<types.length;i++)rows.push({locale,type:types[i],target:nums[i],pilot_target:Math.ceil(nums[i]/100),operational_target:Math.ceil(nums[i]/10),actual_approved:null,actual_unique_eligible:null,status:"NOT_VERIFIED",remaining:null});}
 return rows;
}

export function sourceLinkReview(records,sourceIds,keys){
 const known=new Set(sourceIds),unresolved=new Map();let linked=0;
 for(const r of records){const ids=keys.flatMap(k=>Array.isArray(r[k])?r[k]:typeof r[k]==="string"?[r[k]]:[]);if(ids.length&&ids.every(x=>known.has(x)))linked++;else for(const id of ids.filter(x=>!known.has(x)))unresolved.set(id,(unresolved.get(id)||0)+1);}
 return {records:records.length,all_ids_exact_match:linked,unresolved_exact_ids:[...unresolved].map(([id,mentions])=>({id,mentions})),status:"EXACT_MATCH_ONLY_NOT_RIGHTS_OR_EVIDENCE_VERIFICATION"};
}

export function verifyFixtures(){let n=0;const ok=x=>{if(!x)throw Error("Fixture failed");n++},reject=fn=>{let t=false;try{fn()}catch{t=true}ok(t)};
 const s=summarizeRecords([{id:"1",v:"abc  d"},{id:"1",v:"abc d"},{v:""}],"id","v");ok(s.duplicate_ids.length===1);ok(s.unique_normalized_texts===1);ok(s.missing_ids===1);ok(s.missing_text===1);ok(targetCells([["ar",[100]]],["sentence"])[0].actual_approved===null);ok(targetCells([["ar",[101]]],["sentence"])[0].pilot_target===2);reject(()=>targetCells([["ar",[1]],["ar",[2]]],["sentence"]));reject(()=>targetCells([["ar",[-1]]],["sentence"]));ok(sourceLinkReview([{refs:["a","b"]}],["a"],["refs"]).unresolved_exact_ids[0].id==="b");ok(sourceLinkReview([{refs:["a"]}],["a"],["refs"]).all_ids_exact_match===1);return n}
