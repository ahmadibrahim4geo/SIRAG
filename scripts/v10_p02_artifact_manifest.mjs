/* Verify a source snapshot against the actual checkout; not a scientific acceptance gate. */
import {createHash} from "node:crypto";
import {readFileSync,lstatSync,realpathSync} from "node:fs";
import {resolve,relative,isAbsolute,sep} from "node:path";
export function verifyP02ArtifactManifest(manifest,root="."){
 const base=realpathSync(root),seen=new Set(),mismatches=[];
 if(!/^[a-f0-9]{40}$/.test(manifest?.source_commit)||!Array.isArray(manifest.artifacts)||!manifest.artifacts.length)throw Error("Invalid artifact manifest");
 for(const row of manifest.artifacts){
  const path=row.path;
  if(typeof path!=="string"||!path||isAbsolute(path)||path.includes("\\")||path.includes(":")||path.split("/").some(p=>!p||p==="."||p==="..")||seen.has(path)||!/^[a-f0-9]{40}$/.test(row.git_blob_sha)||!Number.isSafeInteger(row.bytes)||row.bytes<0)throw Error("Unsafe artifact entry");
  seen.add(path);
  try{
   const full=resolve(base,path),real=realpathSync(full),rel=relative(base,real);
   if(!rel||isAbsolute(rel)||rel===".."||rel.startsWith(".."+sep)||real!==full||!lstatSync(full).isFile())throw Error("Artifact outside canonical tree");
   const bytes=readFileSync(full),sha=createHash("sha1").update("blob "+bytes.length+"\0").update(bytes).digest("hex");
   if(bytes.length!==row.bytes||sha!==row.git_blob_sha)mismatches.push({path,reason:"SOURCE_BYTES_CHANGED"});
  }catch{mismatches.push({path,reason:"NOT_READABLE_OR_UNSAFE"})}
 }
 return {status:mismatches.length?"MISMATCH":"SOURCE_IDENTITY_VERIFIED",checked:seen.size,mismatches,phase_acceptance:"NOT_ACCEPTED_BY_THIS_CHECK"};
}
