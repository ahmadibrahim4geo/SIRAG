import {createHash} from "node:crypto";
const sha256=/^[a-f0-9]{64}$/;
const commitSha=/^[a-f0-9]{40}$/;
const nonblank=x=>typeof x==="string"&&x.trim().length>0;
const safePath=p=>nonblank(p)&&!p.startsWith("/")&&!p.includes("\\")&&!p.includes(":")&&!p.includes("\0")&&p.split("/").every(x=>x&&x!=="."&&x!=="..");
function readBound(ref,readEvidence){
 if(!ref||!safePath(ref.path)||!sha256.test(ref.sha256)||typeof readEvidence!=="function")throw Error("Scoped receipt reader and SHA-256 reference required");
 const bytes=readEvidence(ref.path);
 if(!(bytes instanceof Uint8Array)||createHash("sha256").update(bytes).digest("hex")!==ref.sha256)throw Error("Receipt or artifact digest mismatch");
 return bytes;
}
/* Source: P02/03_TECHNICAL_SPECIFICATIONS.md. This verifies structure and
   exact bytes only. The caller must enforce authorized paths and establish
   reviewer/approval identity and scientific adequacy independently. */
export function verifyP02AcceptanceReceipt(ref,{id,baseline,candidate},readEvidence){
 if(!nonblank(id)||!commitSha.test(baseline)||!commitSha.test(candidate))throw Error("Locked subject and commits required");
 const row=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(readBound(ref,readEvidence)));
 if(row.phase!=="P02"||row.requirement_id!==id||row.status!=="PASS"||row.baseline_commit!==baseline||row.candidate_commit!==candidate)throw Error("Receipt identity, status or commit mismatch");
 if(!Array.isArray(row.input_hashes)||!row.input_hashes.length||row.input_hashes.some(x=>!sha256.test(x)))throw Error("Input SHA-256 evidence required");
 const files=row.artifact_paths,digests=row.artifact_sha256,locators=row.artifact_locators;
 if(!Array.isArray(files)||!files.length||new Set(files).size!==files.length||files.some(p=>!safePath(p)||p===ref.path)||!Array.isArray(digests)||digests.length!==files.length||digests.some(x=>!sha256.test(x))||!Array.isArray(locators)||locators.length!==files.length||!locators.every(nonblank))throw Error("Output paths, digests and locators required");
 if(!Array.isArray(row.test_ids)||!row.test_ids.length||new Set(row.test_ids).size!==row.test_ids.length||!row.test_ids.every(nonblank)||!nonblank(row.runtime)||!["AUTOMATED","HUMAN","HUMAN_INDEPENDENT"].includes(row.reviewer_kind)||!Array.isArray(row.limitations)||!row.limitations.every(x=>typeof x==="string")||!Object.hasOwn(row,"approval_id")||(row.approval_id!==null&&!nonblank(row.approval_id)))throw Error("Receipt execution or review fields missing");
 if(/^P02-R0[1-6]$/.test(id)&&!["T01","T02","T03"].every(t=>row.test_ids.includes(id+"-"+t)))throw Error("Required normative test IDs missing");
 files.forEach((path,i)=>readBound({path,sha256:digests[i]},readEvidence));
 return {status:"BYTE_READBACK_VERIFIED_NOT_ACCEPTANCE",id,artifacts:files.length,reviewer_kind:row.reviewer_kind};
}

/* Structural handover guard. A ready shape is not independent gate acceptance. */
export function inspectP02Handover(checkpoint,coverage,local,ci,candidate,readEvidence){
 if(!/^[a-f0-9]{40}$/.test(candidate)||!checkpoint||!Array.isArray(coverage?.requirements)||!Array.isArray(coverage?.gates)||!Array.isArray(coverage?.inherited_gate_review?.gates)||!Array.isArray(local?.tasks))throw Error("Invalid handover records");
 const blockers=[],reqs=coverage.requirements,allGates=[...coverage.gates,...coverage.inherited_gate_review.gates];
 for(const group of [reqs,allGates,local.tasks])if(new Set(group.map(x=>x.id)).size!==group.length)throw Error("Duplicate evidence ID");
 const expected=["P02-R01","P02-R02","P02-R03","P02-R04","P02-R05","P02-R06","V5-R02","AW-R02","V9-R06","V9-R14","V9-R15","V9-R16","V9-R17","V10-R04","V10-R05","V10-R06","V10-R07","V10-R08","V10-R09","V10-R10","V10-R11"];
 const expectedGates=["A03","A04","A10","A11","V10-G02","V10-G03","V10-G04","V10-G05","V10-G06","V10-G07","V5-A01","V5-A02","V5-A03","V5-A04","V5-A05","V5-A06","V5-A07","V5-A08","ML-A01","ML-A02","ML-A03","ML-A04","ML-A05","ML-A06","ML-A07","ML-A08","AW-A01","AW-A02","AW-A03","AW-A04","AW-A05","AW-A06","AW-A07","AW-A08","AW-A09","AW-A10","AW-A11","AW-A12","V9-B01","V9-B02","V9-B03","V9-B04","V9-B05","V9-B06","V9-B07","V9-B08","V9-B09","V9-B10","V9-B11","V9-B12","V9-B13","V9-B14","V9-B15","V9-B16"];
 if(Object.keys(checkpoint.requirements??{}).length!==expected.length||expected.some(id=>!Object.hasOwn(checkpoint.requirements??{},id)))throw Error("Canonical phase requirement IDs missing");
 if(expectedGates.some(id=>!allGates.some(g=>g.id===id)))throw Error("Canonical inherited or critical gate missing");
 if(expected.length!==reqs.length||expected.some(id=>!reqs.some(r=>r.id===id)))throw Error("Requirement coverage mismatch");
 const valid=(ref,id)=>{try{verifyP02AcceptanceReceipt(ref,{id,baseline:checkpoint.baseline_commit,candidate},readEvidence);return true}catch{return false}};
 for(const r of reqs)if(r.status!=="PASS"||r.acceptance!=="ACCEPTED"||checkpoint.requirements[r.id]!=="PASS"||!valid(r.acceptance_receipt,r.id))blockers.push("requirement:"+r.id);
 for(const g of allGates)if(g.status!=="PASS"||!valid(g.acceptance_receipt,g.id))blockers.push("gate:"+g.id);
 for(const t of local.tasks.filter(x=>x.phase.split("/").includes("P02")))if(t.status!=="PASS"||!Array.isArray(t.actual_receipts)||!t.actual_receipts.length||!t.actual_receipts.every(ref=>valid(ref,t.id)))blockers.push("local:"+t.id);
 if(ci?.head_sha!==candidate||ci?.status!=="completed"||ci?.conclusion!=="success"||!Array.isArray(ci.jobs)||!["offline","native-fixtures","academic-render"].every(name=>ci.jobs.some(j=>j.name===name&&j.conclusion==="success")))blockers.push("candidate_ci");
 if(checkpoint.phase_acceptance!=="ACCEPTED"||coverage.accepted!==true||!checkpoint.approval_id)blockers.push("phase_approval");
 return {status:blockers.length?"BLOCKED":"STRUCTURAL_READY_REQUIRES_INDEPENDENT_REVIEW",candidate,blockers,can_publish:false,can_auto_advance:false};
}
