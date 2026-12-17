/* Multi-axis skill classification. Classification is metadata; it never grants permissions or executes tools. */
import {readFileSync} from "node:fs";
let cachedArchitecture=null;
let cachedIndex=null;
function loadArchitecture(){
 if(!cachedArchitecture){
  cachedArchitecture=JSON.parse(readFileSync(new URL("./skill-architecture.json",import.meta.url),"utf8"));
  cachedIndex=new Map(cachedArchitecture.skills.map(x=>[x.id,x]));
 }
 return cachedArchitecture;
}
export function validateArchitecture(records,domains,functions,capabilities,expectedIds,expectedBranchIds){
 const ids=records.map(x=>x.id);
 if(new Set(ids).size!==ids.length||ids.length!==expectedIds.length||expectedIds.some(x=>!ids.includes(x)))throw Error("Skill coverage mismatch");
 const branchIds=Object.values(domains).flatMap(x=>x.branch_ids);
 if(new Set(branchIds).size!==branchIds.length||branchIds.length!==expectedBranchIds.length||expectedBranchIds.some(x=>!branchIds.includes(x)))throw Error("Branch coverage mismatch");
 if(domains.GROUNDWATER?.independent!==true||domains.GROUNDWATER?.branch_ids?.join()!=="BR-24"||domains.GROUNDWATER?.axis_id!=="Q15")throw Error("Groundwater independence lost");
 for(const r of records){
  if(r.canonical_path!=="skills/"+r.id+"/SKILL.md"||!r.group_ids.includes(r.primary_group)||!r.group_ids.includes(r.legacy_primary_group))throw Error("Invalid canonical identity "+r.id);
  for(const [values,known] of [[r.group_ids,Array.from({length:10},(_,i)=>"GR"+String(i+1).padStart(2,"0"))],[r.function_ids,Object.keys(functions)],[r.capability_ids,Object.keys(capabilities)],[r.domain_links.map(x=>x.domain_id),Object.keys(domains)]]){
   if(!values.length||new Set(values).size!==values.length||values.some(x=>!known.includes(x)))throw Error("Invalid axis "+r.id);
  }
  if(r.domain_links.some(x=>!["SUBJECT_FOCUSED","SHARED_APPLICABILITY"].includes(x.relation)))throw Error("Invalid domain relation");
 }
 return {skills:ids.length,domains:Object.keys(domains).length,branches:branchIds.length,functions:Object.keys(functions).length,capabilities:Object.keys(capabilities).length};
}
export function getSkillArchitecture(){
 return structuredClone(loadArchitecture());
}
export function describeSelectedSkillArchitecture(skillIds){
 if(!Array.isArray(skillIds)||new Set(skillIds).size!==skillIds.length)throw Error("Unique selected skill IDs required");
 loadArchitecture();
 return skillIds.map(id=>{if(!cachedIndex.has(id))throw Error("Unknown skill ID "+id);return structuredClone(cachedIndex.get(id));});
}
