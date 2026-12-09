/* Explicit project-local memory. The host owns storage, authorization and clock. */
import {createHash} from "node:crypto";
const digest=v=>createHash("sha256").update(JSON.stringify(v)).digest("hex");
const nonblank=v=>typeof v==="string"&&v.trim().length>0;
function validTime(value){if(typeof value!=="string"||!Number.isFinite(Date.parse(value)))throw Error("Valid explicit timestamp required");return Date.parse(value)}
function checkIdentity(state,project){
 if(!state||state.schema_version!=="2.0"||state.project_id!==project)throw Error("Memory project mismatch");
 if(state.revoked===true){if(state.consent!==false||state.records?.length!==0)throw Error("Invalid revocation tombstone");return}
 if(state.consent!==true||!Array.isArray(state.records)||!Array.isArray(state.decisions)||!Array.isArray(state.assumptions))throw Error("Invalid memory state");
 const ids=new Set();
 for(const row of state.records){const {content_hash,...body}=row;if(ids.has(row.record_id)||!nonblank(row.record_id)||digest(body)!==content_hash||row.project_id!==project||!["decision","assumption"].includes(row.kind))throw Error("Corrupt memory record");ids.add(row.record_id)}
 if(JSON.stringify(state.decisions)!==JSON.stringify(state.records.filter(r=>r.kind==="decision").map(r=>r.record_id))||JSON.stringify(state.assumptions)!==JSON.stringify(state.records.filter(r=>r.kind==="assumption").map(r=>r.record_id)))throw Error("Memory index mismatch");
 validTime(state.expires_at);
}
function active(state,project,now){checkIdentity(state,project);if(state.revoked||validTime(now)>=validTime(state.expires_at))throw Error("Memory consent revoked or expired")}
export function createProjectMemory({project_id,consent,expires_at,approval_id},now){
 if(!nonblank(project_id)||consent!==true||!nonblank(approval_id)||validTime(expires_at)<=validTime(now))throw Error("Explicit project consent, approval and future expiry required");
 return {schema_version:"2.0",project_id,consent:true,revoked:false,approval_id,expires_at,retention:"Until explicit expiry or revocation",last_updated:now,decisions:[],assumptions:[],records:[]};
}
export function appendProjectMemory(state,project,entry,now){
 active(state,project,now);
 if(!entry||!nonblank(entry.record_id)||!nonblank(entry.value)||entry.value.length>16000||!nonblank(entry.provenance)||entry.provenance.length>2000||!["decision","assumption"].includes(entry.kind)||state.records.some(x=>x.record_id===entry.record_id))throw Error("Unique scoped record with provenance required");
 if(entry.kind==="decision"&&(entry.approved!==true||!nonblank(entry.approval_id)))throw Error("Researcher decision requires explicit approval");
 const body={project_id:project,record_id:entry.record_id,kind:entry.kind,value:entry.value,provenance:entry.provenance,approval_id:entry.kind==="decision"?entry.approval_id:null,recorded_at:now,verification_status:entry.kind==="decision"?"RESEARCHER_DECLARED_DECISION":"PROVISIONAL_ASSUMPTION"};
 const n=structuredClone(state);n.records.push({...body,content_hash:digest(body)});n[entry.kind==="decision"?"decisions":"assumptions"].push(entry.record_id);n.last_updated=now;
 return n;
}
export function readProjectMemory(state,project,now){active(state,project,now);return structuredClone(state)}
export function revokeProjectMemory(state,project,now){checkIdentity(state,project);validTime(now);return {schema_version:"2.0",project_id:project,consent:false,revoked:true,revoked_at:now,decisions:[],assumptions:[],records:[]}}
