/* Structural handover guard. A ready shape is not independent gate acceptance. */
export function inspectP02Handover(checkpoint,coverage,local,ci,candidate){
 if(!/^[a-f0-9]{40}$/.test(candidate)||!checkpoint||!Array.isArray(coverage?.requirements)||!Array.isArray(coverage?.gates)||!Array.isArray(coverage?.inherited_gate_review?.gates)||!Array.isArray(local?.tasks))throw Error("Invalid handover records");
 const blockers=[],reqs=coverage.requirements,allGates=[...coverage.gates,...coverage.inherited_gate_review.gates];
 for(const group of [reqs,allGates,local.tasks])if(new Set(group.map(x=>x.id)).size!==group.length)throw Error("Duplicate evidence ID");
 const expected=["P02-R01","P02-R02","P02-R03","P02-R04","P02-R05","P02-R06","V5-R02","AW-R02","V9-R06","V9-R14","V9-R15","V9-R16","V9-R17","V10-R04","V10-R05","V10-R06","V10-R07","V10-R08","V10-R09","V10-R10","V10-R11"];
 const expectedGates=["A03","A04","A10","A11","V10-G02","V10-G03","V10-G04","V10-G05","V10-G06","V10-G07","V5-A01","V5-A02","V5-A03","V5-A04","V5-A05","V5-A06","V5-A07","V5-A08","ML-A01","ML-A02","ML-A03","ML-A04","ML-A05","ML-A06","ML-A07","ML-A08","AW-A01","AW-A02","AW-A03","AW-A04","AW-A05","AW-A06","AW-A07","AW-A08","AW-A09","AW-A10","AW-A11","AW-A12","V9-B01","V9-B02","V9-B03","V9-B04","V9-B05","V9-B06","V9-B07","V9-B08","V9-B09","V9-B10","V9-B11","V9-B12","V9-B13","V9-B14","V9-B15","V9-B16"];
 if(Object.keys(checkpoint.requirements??{}).length!==expected.length||expected.some(id=>!Object.hasOwn(checkpoint.requirements??{},id)))throw Error("Canonical phase requirement IDs missing");
 if(expectedGates.some(id=>!allGates.some(g=>g.id===id)))throw Error("Canonical inherited or critical gate missing");
 if(expected.length!==reqs.length||expected.some(id=>!reqs.some(r=>r.id===id)))throw Error("Requirement coverage mismatch");
 for(const r of reqs)if(r.status!=="PASS"||r.acceptance!=="ACCEPTED"||checkpoint.requirements[r.id]!=="PASS"||!r.acceptance_receipt)blockers.push("requirement:"+r.id);
 for(const g of allGates)if(g.status!=="PASS"||!g.acceptance_receipt)blockers.push("gate:"+g.id);
 for(const t of local.tasks.filter(x=>x.phase.split("/").includes("P02")))if(t.status!=="PASS"||!t.actual_receipts?.length)blockers.push("local:"+t.id);
 if(ci?.head_sha!==candidate||ci?.status!=="completed"||ci?.conclusion!=="success"||!Array.isArray(ci.jobs)||!["offline","native-fixtures","academic-render"].every(name=>ci.jobs.some(j=>j.name===name&&j.conclusion==="success")))blockers.push("candidate_ci");
 if(checkpoint.phase_acceptance!=="ACCEPTED"||coverage.accepted!==true||!checkpoint.approval_id)blockers.push("phase_approval");
 return {status:blockers.length?"BLOCKED":"STRUCTURAL_READY_REQUIRES_INDEPENDENT_REVIEW",candidate,blockers,can_publish:false,can_auto_advance:false};
}
