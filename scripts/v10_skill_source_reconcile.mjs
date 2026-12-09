/* Offline review aid: reproduce every source byte, not a semantic acceptance claim. */
import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
import {resolve} from "node:path";
const hash=x=>createHash("sha256").update(x).digest("hex");
export function reconcileSkillSource(original,draft,coverage,registry){
 const eolNormalized=original.includes("\r\n")||draft.includes("\r\n");
 original=original.replace(/\r\n/g,"\n");draft=draft.replace(/\r\n/g,"\n");
 const gitBlob=value=>{const bytes=Buffer.from(value,"utf8");return createHash("sha1").update("blob "+bytes.length+"\0").update(bytes).digest("hex")};
 if(gitBlob(original)!==registry.source_git_blob||gitBlob(draft)!==registry.candidate_git_blob)throw Error("Pinned source or candidate changed");
 const lines=original.split("\n");
 let draftCursor=0;const draftLines=draft.split("\n");
 if(coverage.source_line_map.length!==lines.length||coverage.status!=="REVIEW_CANDIDATE_NOT_ACTIVE"||registry.candidate_active!==false||registry.default_loader!=="FULL_CANONICAL")throw Error("Invalid inactive review manifest");
 const sections=[];let cursor=1;
 for(const s of registry.sections){
  if(s.start_line!==cursor||!Number.isSafeInteger(s.end_line)||s.end_line<s.start_line||s.end_line>lines.length)throw Error("Noncontiguous source partition");
  const content=lines.slice(s.start_line-1,s.end_line).join("\n");
  sections.push({...s,sha256:hash(content),content});cursor=s.end_line+1;
 }
 if(cursor!==lines.length+1||sections.map(s=>s.content).join("\n")!==original)throw Error("Source reconstruction mismatch");
 const line_receipts=coverage.source_line_map.map((row,i)=>{
  if(row.line!==i+1)throw Error("Line mapping drift");
  const line=lines[i];
  if(row.status==="EXACT_IN_DRAFT"){const position=draftLines.indexOf(line,draftCursor);if(position<0)throw Error("Exact retained line missing or reordered");draftCursor=position+1}
  else if(row.status==="BLANK"){if(line.trim())throw Error("Nonblank line omitted")}
  else if(row.status!=="RETAINED_IN_CANONICAL_NOT_MIGRATED")throw Error("Unknown line disposition");
  return {id:"SKILL-L"+String(i+1).padStart(4,"0"),line:i+1,sha256:hash(line),disposition:row.status,canonical_section:sections.find(s=>s.start_line<=i+1&&s.end_line>=i+1).id};
 });
 const critical=registry.critical_ranges.map(r=>{
  if(!Number.isSafeInteger(r.start)||!Number.isSafeInteger(r.end)||r.start<1||r.end<r.start||r.end>lines.length)throw Error("Invalid critical review range");
  const rows=line_receipts.slice(r.start-1,r.end);
  return {...r,sha256:hash(lines.slice(r.start-1,r.end).join("\n")),full_source_preserved:true,candidate_exact_nonblank:rows.filter(x=>x.disposition==="EXACT_IN_DRAFT"&&lines[x.line-1].trim()).length,nonblank:rows.filter(x=>lines[x.line-1].trim()).length,semantic_coverage:"NOT_VERIFIED"};
 });
 return {status:"EXACT_RECONSTRUCTION_VERIFIED",source_sha256:hash(original),candidate_sha256:hash(draft),source_bytes:Buffer.byteLength(original),candidate_bytes:Buffer.byteLength(draft),source_line_count:lines.length,eol_normalized:eolNormalized,sections:sections.map(({content,...s})=>s),line_receipts,critical,active:false,semantic_coverage:"NOT_VERIFIED",runtime_fallback:"FULL_CANONICAL"};
}
export function reviewSkillSource(root="."){
 const read=p=>readFileSync(resolve(root,p),"utf8");
 const registry=JSON.parse(read("execution/P02/skill_source_partition.json"));
 return reconcileSkillSource(read(registry.source_path),read(registry.candidate_path),JSON.parse(read("execution/P02/skill_bootstrap_coverage.json")),registry);
}
