/* Mode selection and role receipt checks. Hosts execute; this module never spawns agents. */
import {createHash} from "node:crypto";
const modes=["ROLE_PASSES","NATIVE_SUBAGENTS","HYBRID"];
const sha=/^[a-f0-9]{64}$/;
const nonblank=x=>typeof x==="string"&&x.trim().length>0;
const hash=bytes=>createHash("sha256").update(bytes).digest("hex");
function readVerified(ref,read){
 if(!ref||!nonblank(ref.path)||!sha.test(ref.sha256)||typeof read!=="function")throw Error("Authorized artifact reference required");
 const bytes=read(ref.path);
 if(hash(bytes)!==ref.sha256)throw Error("Artifact digest mismatch");
 return bytes;
}
export function selectExecutionMode(request,contract,read,allow){
 if(!request||!modes.includes(request.requested_mode))throw Error("Explicit execution mode required");
 const requested=request.requested_mode;
 let host=null,reason=null;
 if(requested!=="ROLE_PASSES"){
  if(!request.host_probe||typeof allow!=="function"||!allow(contract,"read")||!allow(contract,"run")||request.native_execution_approved!==true)reason="NATIVE_EXECUTION_NOT_AUTHORIZED";
  else{
   try{
    const p=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(readVerified(request.host_probe,read)));
    if(!nonblank(p.host_id)||!nonblank(p.host_version)||!nonblank(p.probe_run_id)||p.native_subagents!==true||p.status!=="OBSERVED")throw Error("No observed capability");
    host={host_id:p.host_id,host_version:p.host_version,probe_run_id:p.probe_run_id,sha256:request.host_probe.sha256,path:request.host_probe.path};
   }catch{reason="NATIVE_CAPABILITY_UNVERIFIED"}
  }
 }
 return {schema_version:"1.0",requested_mode:requested,effective_mode:reason?"ROLE_PASSES":requested,status:reason?"FALLBACK_PLANNED":"PLANNED",reason,host,execution_status:"NOT_RUN",auto_install:false};
}
export function verifyExecutionMode(binding,contract,read,allow){
 if(!binding||!modes.includes(binding.effective_mode)||!modes.includes(binding.requested_mode)||binding.execution_status!=="NOT_RUN")throw Error("Invalid execution mode binding");
 if(binding.effective_mode==="ROLE_PASSES")return;
 if(binding.requested_mode!==binding.effective_mode||!binding.host||!allow(contract,"read")||!allow(contract,"run"))throw Error("Native mode authorization missing");
 const p=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(readVerified(binding.host,read)));
 if(p.status!=="OBSERVED"||p.native_subagents!==true||p.host_id!==binding.host.host_id||p.host_version!==binding.host.host_version||p.probe_run_id!==binding.host.probe_run_id)throw Error("Native capability receipt changed");
}
export function verifyRoleExecutionReceipt(row,step,mode,read){
 const fields=["schema_version","role_id","input_sha256","run_id","status","execution_kind","reviewer_kind","attempt","outputs","critical_issues"];
 if(!row||Object.keys(row).some(k=>!fields.includes(k)&&!["subagent_run_id","host_id"].includes(k))||fields.some(k=>!Object.hasOwn(row,k)))throw Error("Role receipt fields invalid");
 if(row.schema_version!=="1.0"||row.role_id!==step.role_id||row.input_sha256!==step.input_hash||!nonblank(row.run_id)||row.status!=="PASS"||row.attempt!==step.attempts+1||row.reviewer_kind!=="AUTOMATED"||!Array.isArray(row.critical_issues)||row.critical_issues.length!==0)throw Error("Role identity, attempt or critical gate mismatch");
 if(!["ROLE_PASS","NATIVE_SUBAGENT"].includes(row.execution_kind)||mode.effective_mode==="ROLE_PASSES"&&row.execution_kind!=="ROLE_PASS"||mode.effective_mode==="NATIVE_SUBAGENTS"&&row.execution_kind!=="NATIVE_SUBAGENT")throw Error("Execution mode mismatch");
 if(row.execution_kind==="NATIVE_SUBAGENT"&&(!nonblank(row.subagent_run_id)||row.subagent_run_id===row.run_id||row.host_id!==mode.host?.host_id))throw Error("Independent host run identifier required");
 if(row.execution_kind==="ROLE_PASS"&&(row.subagent_run_id!==undefined||row.host_id!==undefined))throw Error("Role pass cannot claim native identity");
 if(!Array.isArray(row.outputs)||!row.outputs.length||new Set(row.outputs.map(x=>x.path)).size!==row.outputs.length)throw Error("Actual output references required");
 for(const artifact of row.outputs){
  if(Object.keys(artifact).some(k=>!["path","sha256","locator"].includes(k))||!nonblank(artifact.locator))throw Error("Output locator required");
  readVerified(artifact,read);
 }
 return {status:"ARTIFACT_READBACK_VERIFIED",reviewer_kind:"AUTOMATED",limitation:"Host-supplied identities and artifacts are not proof of human independence or scientific correctness."};
}
