// Validate declared records only; does not open files, verify geometry, evidence, or render documents.
export function reviewVisualPlan({required=false,assessment,visuals=[],documentVersion,scopeRevision,requireRendered=true}={}) {
 const errors=[], blockers=[], pending=[], seen=new Set(); let delivered=0, verified=0, reserved_placeholders=0;
 const nonempty=x=>typeof x==="string"&&x.trim().length>0;
 const issue=(arr,id,reason)=>arr.push({id,reason});
 if(required&&(!assessment||!nonempty(assessment.reason)||!["needed","not-needed"].includes(assessment.decision)))issue(errors,"assessment","Full-document visual relevance must be assessed");
 if(required&&assessment?.decision==="needed"&&!visuals.length)issue(errors,"assessment","Relevant visual plan has no items");
 if(!Array.isArray(visuals))throw Error("Visual records must be an array");
 for(const v of visuals){
  const id=v?.id;
  if(!nonempty(id)||seen.has(id)){issue(errors,id??null,"Missing or duplicate stable visual ID");continue;}seen.add(id);
  if(!["map","chart","table","diagram","illustration","photo","section"].includes(v.type)||!nonempty(v.title)||!nonempty(v.objectiveId)||!nonempty(v.sectionId)||!nonempty(v.proposalVersion))issue(errors,id,"Missing visual type, title, objective, section or proposal version");
  const d=v.decision??{};
  if(!["approved","delegated","declined","deferred","pending"].includes(d.status)){issue(errors,id,"Unknown decision");continue;}
  if(d.proposalVersion!==v.proposalVersion||d.documentVersion!==documentVersion||d.scopeRevision!==scopeRevision){issue(pending,id,"Decision missing or stale");continue;}
  if(d.status==="pending"){issue(pending,id,"Awaiting decision");continue;}
  if(["declined","deferred"].includes(d.status)){if(!nonempty(v.reason))issue(errors,id,"Omission requires reason");if(v.status==="delivered")issue(errors,id,"Unapproved visual delivered");continue;}
  if(v.placeholder_reserved===true||v.owner==="researcher_owned"){
   if(v.status==="delivered"){issue(errors,id,"Researcher-owned reserved placeholder must not be counted as a delivered measured visual");continue;}
   const l=v.linkage??{};
   if(l.captionTitle!==v.title||!nonempty(l.number)||!nonempty(l.bodyReference)||l.sectionId!==v.sectionId){issue(errors,id,"Reserved placeholder requires matching caption, number, body reference, and section linkage");continue;}
   reserved_placeholders++;
   continue;
  }
  if(v.status==="blocked"||v.status==="not-run"){if(!nonempty(v.reason)||!nonempty(v.remedy))issue(errors,id,"Missing blocker reason or remedy");issue(blockers,id,v.reason??"No reason");continue;}
  if(v.status!=="delivered"){issue(pending,id,"Approved visual not yet delivered");continue;}
  delivered++;
  const a=v.artifact??{},l=v.linkage??{},q=v.qa??{};
  const before=errors.length;
  if(!nonempty(a.path)||!nonempty(a.sha256)||!nonempty(a.method)||!nonempty(a.provenance)||!nonempty(a.engine))issue(errors,id,"Missing artifact, method or provenance record");
  if(v.type==="map"&&v.conceptual!==true&&(!Array.isArray(a.dataIds)||!a.dataIds.length||!nonempty(a.crs)||!nonempty(a.units)||q.dataChecked!==true))issue(errors,id,"Measured map requires identified data, CRS, units and data QA");
  if(v.conceptual===true&&l.conceptualLabel!==true)issue(errors,id,"Conceptual visual not labeled");
  if(l.captionTitle!==v.title||!nonempty(l.number)||!nonempty(l.bodyReference)||!nonempty(l.discussionLocator)||l.sectionId!==v.sectionId)issue(errors,id,"Caption, body interpretation or section linkage mismatch");
  if(v.indexRequired===true&&(!nonempty(l.indexLocator)||!nonempty(l.printedPage)))issue(errors,id,"Missing requested index entry or printed page");
  if(requireRendered&&(q.rendered!==true||!nonempty(q.evidenceLocator)))issue(errors,id,"Final rendering not verified");
  if(q.documentVersion!==documentVersion)issue(errors,id,"QA refers to a different document version");
  if(errors.length===before)verified++;
 }
 return {status:errors.length?"FAIL":blockers.length?"BLOCKED":pending.length?"PARTIAL":"PASS",delivered,verified,reserved_placeholders,errors,blockers,pending};
}
