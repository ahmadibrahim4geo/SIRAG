/* V10 P01 read-only traceability and rights helpers. Metadata never authorizes redistribution. */
export function rightsInventory(data,arabic,integrations){
 const rows=[],seen=new Set();
 for(const [kind,items] of [["data",data],["arabic",arabic],["integration",integrations]]){
  if(!Array.isArray(items))throw Error("Invalid registry "+kind);
  for(const x of items){
   const sourceId=x.source_id??x.id;if(typeof sourceId!=="string"||!sourceId.trim())throw Error("Missing source id");
   const id=kind+":"+sourceId;if(seen.has(id))throw Error("Duplicate source "+id);seen.add(id);
   const prohibited=x.redistribution_allowed===false||/^(BLOCKED|LOCAL_OPTIONAL|REFERENCE|REFERENCE_ONLY|QUARANTINED)$/i.test(x.disposition??x.integration_mode??"");
   rows.push({id,kind,source_id:sourceId,declared_license:x.license_spdx_or_custom??x.license_state??x.license??null,declared_disposition:x.disposition??x.integration_mode??x.allowed_storage??null,declared_redistribution:x.redistribution_allowed??null,evidence_locator:x.evidence_path??x.license_evidence??x.license_url??null,review_state:x.review_status??x.reviewer_status??x.status??null,baseline_policy:prohibited?"DO_NOT_REDISTRIBUTE":"REVIEW_REQUIRED",new_distribution_authorized:false});
  }
 }return rows;
}

export function traceRows(matrixText){
 const out=[],seen=new Set(),pattern=/^(?:P\d{2}|V5|ML|AW|AD|V9|V10)-R\d{2}$/;
 for(const [i,line] of matrixText.split(/\r?\n/).entries()){
  if(!line.startsWith("|"))continue;
  const c=line.split("|").slice(1,-1).map(s=>s.trim());if(!pattern.test(c[0]??""))continue;
  if(seen.has(c[0]))throw Error("Duplicate requirement "+c[0]);seen.add(c[0]);
  const phase=c[0].startsWith("AD-")?"P10":c[1];if(!/^P\d{2}(?:(?:\/|–)P\d{2})*$/.test(phase))throw Error("Invalid phase "+c[0]);
  out.push({id:c[0],line:i+1,phase});
 }if(!out.length)throw Error("No requirement rows");return out;
}

export function verifyFixtures(){
 let n=0;const ok=c=>{if(!c)throw Error("Fixture failure");n++},rejects=fn=>{let threw=false;try{fn()}catch{threw=true}ok(threw)};
 ok(rightsInventory([{source_id:"a",redistribution_allowed:true}],[],[])[0].new_distribution_authorized===false);
 ok(rightsInventory([{source_id:"a",disposition:"BLOCKED"}],[],[])[0].baseline_policy==="DO_NOT_REDISTRIBUTE");
 ok(rightsInventory([],[],[{id:"a",integration_mode:"REFERENCE_ONLY"}])[0].baseline_policy==="DO_NOT_REDISTRIBUTE");
 rejects(()=>rightsInventory([{source_id:"a"},{source_id:"a"}],[],[]));rejects(()=>rightsInventory([{}],[],[]));
 ok(traceRows("| P01-R01 | P01 | work |\n| AD-R01 | label | work |")[1].phase==="P10");
 rejects(()=>traceRows("| P01-R01 | P01 |\n| P01-R01 | P01 |"));rejects(()=>traceRows("| P01-R01 | nonsense |"));rejects(()=>traceRows("empty"));
 return n;
}
