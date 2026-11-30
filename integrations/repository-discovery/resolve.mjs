export function findCandidates(registry,query){
 if(!Array.isArray(registry)||typeof query!=="string"||!query.trim())throw Error("Registry and query required");
 const q=query.toLowerCase().trim();return registry.filter(r=>[r.id,r.canonical_url,r.plan_context].some(x=>typeof x==="string"&&x.toLowerCase().includes(q))).map(r=>({id:r.id,url:r.canonical_url,status:r.status,mode:r.integration_mode,version:r.version_or_commit,license_verified:r.license_verified===true,automatic_execution:false}));
}
