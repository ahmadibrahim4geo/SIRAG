import test from "node:test";
import assert from "node:assert/strict";
import {mkdtempSync,writeFileSync,rmSync,readFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {createHash} from "node:crypto";
import {verifyP02ArtifactManifest} from "../scripts/v10_p02_artifact_manifest.mjs";
test("manifest reader checks real bytes, duplicate entries, traversal and stale files",()=>{
 const root=mkdtempSync(join(tmpdir(),"sirag-artifact-"));
 try{
  const bytes=Buffer.from("fixture");writeFileSync(join(root,"a.txt"),bytes);
  const entry={path:"a.txt",bytes:bytes.length,git_blob_sha:createHash("sha1").update("blob "+bytes.length+"\0").update(bytes).digest("hex")};
  const m={source_commit:"a".repeat(40),artifacts:[entry]};
  assert.equal(verifyP02ArtifactManifest(m,root).status,"SOURCE_IDENTITY_VERIFIED");
  writeFileSync(join(root,"a.txt"),"changed");assert.equal(verifyP02ArtifactManifest(m,root).status,"MISMATCH");
  assert.throws(()=>verifyP02ArtifactManifest({...m,artifacts:[entry,entry]},root));
  assert.throws(()=>verifyP02ArtifactManifest({...m,artifacts:[{...entry,path:"../a.txt"}]},root));
 }finally{rmSync(root,{recursive:true,force:true})}
});
test("recorded CI counts exclude skipped cases and do not promote phase acceptance",()=>{
 const r=JSON.parse(readFileSync("execution/P02/test-results.json","utf8"));
 assert.equal(r.status,"PARTIAL_EVIDENCE_NOT_PHASE_ACCEPTANCE");
 assert.deepEqual(r.jobs.filter(x=>x.python_unittest).map(x=>[x.python_unittest.passed,x.python_unittest.skipped]),[[200,74],[269,5]]);
 assert.equal(r.jobs[2].python_unittest,null);
});
