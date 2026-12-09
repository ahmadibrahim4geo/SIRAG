/* Structural handover guard. A ready shape is not independent gate acceptance. */
export function inspectP02Handover(checkpoint,coverage,local,ci,candidate){
 if(!/^[a-f0-9]{40}$/.test(candidate)||!checkpoint||!Array.isArray(coverage?.requirements)||!Array.isArray(coverage?.gates)||!Array.isArray(coverage?.inherited_gate_review?.gates)||!Array.isArray(local?.tasks))throw Error("Invalid handover records");
 const blockers=[],reqs=coverage.requirements,allGates=[...coverage.gates,...coverage.inherited_gate_review.gates];
 for(const group of [reqs,allGates,local.tasks])if(new Set(group.map(x=>x.id)).size!==group.length)throw Error("Duplicate evidence ID");
 const expected=Object.keys(checkpoint.requirements??{});
 if(expected.length!==reqs.length||expected.some(id=>!reqs.some(r=>r.id===id)))throw Error("Requirement coverage mismatch");
 for(const r of reqs)if(r.status!=="PASS"||r.acceptance!=="ACCEPTED"||checkpoint.requirements[r.id]!=="PASS"||!r.acceptance_receipt)blockers.push("requirement:"+r.id);
 for(const g of allGates)if(g.status!=="PASS"||!g.acceptance_receipt)blockers.push("gate:"+g.id);
 for(const t of local.tasks.filter(x=>x.phase.split("/").includes("P02")))if(t.status!=="PASS"||!t.actual_receipts?.length)blockers.push("local:"+t.id);
 if(ci?.head_sha!==candidate||ci?.status!=="completed"||ci?.conclusion!=="success")blockers.push("candidate_ci");
 if(checkpoint.phase_acceptance!=="ACCEPTED"||coverage.accepted!==true||!checkpoint.approval_id)blockers.push("phase_approval");
 return {status:blockers.length?"BLOCKED":"STRUCTURAL_READY_REQUIRES_INDEPENDENT_REVIEW",candidate,blockers,can_publish:false,can_auto_advance:false};
}
