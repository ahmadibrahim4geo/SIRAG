import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {skillInventory,compareModes,releaseEvidence} from "../scripts/v10_skill_release_audit.mjs";
test("preserve 61 modes in both skill entries and measure UTF8 without token guesses",()=>{
 const a=skillInventory(readFileSync("SKILL.md","utf8")),b=skillInventory(readFileSync("standalone/SKILL.md","utf8"));
 assert.equal(compareModes(a,b),61);
 assert.equal(skillInventory("ع").utf8_bytes,2);
 assert.equal(a.token_count,null);
 assert.throws(()=>skillInventory("- **x** — a\n- **x** — b"));
 assert.throws(()=>compareModes({mode_ids:["a"]},{mode_ids:["b"]}));
});
test("release structural preflight rejects unauthorized and mismatched candidate",()=>{
 const c={channel:"development",product_version:"4.1.0",commit:"a".repeat(40),publish:false};
 assert.equal(releaseEvidence(c).status,"NO_PUBLICATION_REQUESTED");
 assert.throws(()=>releaseEvidence({...c,publish:true}));
 const candidate={...c,publish:true,phase:"P11",owner_approved:true,critical_gates_pass:true,ci:{sha:c.commit,conclusion:"success"},tag:"v4.1.0",tag_commit:c.commit,packages:[{commit:c.commit,sha256:"b".repeat(64)}]};
 assert.equal(releaseEvidence(candidate).status,"STRUCTURAL_PREFLIGHT_ONLY");
 assert.throws(()=>releaseEvidence({...candidate,ci:{sha:"c".repeat(40),conclusion:"success"}}));
 assert.throws(()=>releaseEvidence({...candidate,packages:[]}));
});
