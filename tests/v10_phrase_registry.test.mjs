import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {reconcile} from "../scripts/v10_phrase_registry.mjs";
const reg=JSON.parse(readFileSync(new URL("../knowledge/arabic-academic/rhetoric/communicative-functions.json",import.meta.url),"utf8"));
const phrases=readFileSync(new URL("../knowledge/arabic-academic/phrasebank/arabic-phrasebank.jsonl",import.meta.url),"utf8").split(/\r?\n/).filter(l=>l.trim()).map(JSON.parse);
test("all phrase function IDs registered and variant counts exact",()=>{const r=reconcile(reg,phrases);assert.deepEqual(r.added,[]);assert.deepEqual(r.registry,reg);assert.equal(reg.total_functions,reg.functions.length);assert.equal(reg.total_original_phrases,phrases.length);});
test("missing function repaired without altering existing records",()=>{const removed=reg.functions.find(x=>x.function_id==="AR-PF-OBSERVED-LEVEL");const reduced={...reg,functions:reg.functions.filter(x=>x.function_id!==removed.function_id)};const r=reconcile(reduced,phrases);assert.deepEqual(r.added,[removed.function_id]);assert.deepEqual(r.registry.functions.at(-1),removed);});
test("conflicting metadata, duplicate phrases and count drift rejected",()=>{const reduced={...reg,functions:reg.functions.filter(x=>x.function_id!=="AR-PF-OBSERVED-LEVEL")};assert.throws(()=>reconcile(reduced,phrases.map(p=>p.phrase_id==="PHR-BASE-002"?{...p,condition:"conflict"}:p)));assert.throws(()=>reconcile(reg,[...phrases,phrases[0]]));assert.throws(()=>reconcile(reg,phrases.slice(1)));});
