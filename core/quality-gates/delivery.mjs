// Distinct structural, technical, scientific and host gates. Never auto-publish.
export function deliveryGate({artifacts,checks,scientificRequired=true,hostRequired=false}={}){
 if(!Array.isArray(artifacts)||!artifacts.length||!Array.isArray(checks)||typeof scientificRequired!=="boolean"||typeof hostRequired!=="boolean")throw Error("Explicit artifacts and acceptance checks required");
 const ids=new Set();for(const a of artifacts){if(typeof a.artifact_id!=="string"||!a.artifact_id||ids.has(a.artifact_id)||!["PASS","PARTIAL","FAIL","BLOCKED","NOT_RUN"].includes(a.status))throw Error("Unique artifact IDs and status required");ids.add(a.artifact_id)}
 const required=["integrity","technical",...(scientificRequired?["scientific"]:[]),...(hostRequired?["host"]:[])];const found=new Map();
 for(const c of checks){if(!required.includes(c.gate)&&!["scientific","host"].includes(c.gate)||found.has(c.gate)||!["PASS","FAIL","BLOCKED","NOT_RUN","PARTIAL"].includes(c.status))throw Error("Unique recognized gates required");if(c.status==="PASS"&&(typeof c.evidence!=="string"||!c.evidence.trim()))throw Error("PASS requires evidence locator");found.set(c.gate,c)}
 const pending=required.filter(x=>found.get(x)?.status!=="PASS");const failed=artifacts.some(a=>a.status==="FAIL")||[...found.values()].some(c=>c.status==="FAIL");
 return{status:failed?"FAIL":pending.length||artifacts.some(a=>a.status!=="PASS")?"PARTIAL":"ELIGIBLE_FOR_FINAL_REVIEW",pending,publication_allowed:false,limitations:"Structural gate only; evidence must be independently inspected."};
}
