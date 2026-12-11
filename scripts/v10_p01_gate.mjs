/* P01 evidence gate and pinned dependency audit; no installation or network. */
export function auditPins(requirements,freeze){
 const norm=s=>s.toLowerCase().replace(/[-_.]+/g,"-");
 const pins=new Map(),resolved=new Map();
 for(const line of requirements.flatMap(s=>s.split(/\r?\n/))){const t=line.trim();if(!t||t.startsWith("#")||t==="-r requirements-core-ci.txt")continue;const m=t.match(/^([\w.-]+)==([\w.+!-]+)$/);if(!m)throw Error("Unsupported pin: "+t);const key=norm(m[1]);if(pins.has(key))throw Error("Duplicate pin: "+key);pins.set(key,m[2]);}
 for(const line of freeze){const m=line.match(/^([\w.-]+)==([\w.+!-]+)$/);if(!m)throw Error("Invalid freeze record");const key=norm(m[1]);if(resolved.has(key))throw Error("Duplicate resolved distribution");resolved.set(key,m[2]);}
 const missing=[...pins].filter(([k])=>!resolved.has(k)).map(([k])=>k);const mismatch=[...pins].filter(([k,v])=>resolved.has(k)&&resolved.get(k)!==v).map(([name,required])=>({name,required,observed:resolved.get(name)}));
 return {direct_pins:pins.size,resolved_count:resolved.size,missing,mismatch,pin_match:missing.length===0&&mismatch.length===0,distributions:[...resolved].map(([name,version])=>({name,version,direct:pins.has(name),license:"UNKNOWN",redistribution_authorized:false}))};
}

export function assessGateSet(expected,rows,artifactPaths,sha){
 const ids=new Set(expected);if(ids.size!==expected.length||!ids.size)throw Error("Invalid required gates");
 const seen=new Set(),open=[];
 for(const r of rows){if(!ids.has(r.id)||seen.has(r.id))throw Error("Unknown or duplicate gate: "+r.id);seen.add(r.id);
 if(r.status==="PASS"){if(r.commit!==sha||!r.evidence?.length||r.evidence.some(p=>!artifactPaths.has(p))||!r.test_ids?.length)throw Error("Invalid PASS evidence: "+r.id);}
 else if(!["PARTIAL","BLOCKED","BLOCKED_EXTERNAL","NOT_RUN","DEFERRED_ROADMAP","FAIL"].includes(r.status)||!r.blocker?.trim())throw Error("Invalid open gate: "+r.id);
 if(r.status!=="PASS")open.push(r.id);}
 const missing=expected.filter(x=>!seen.has(x));return {accepted:!missing.length&&!open.length,missing,open};
}

export function verifyFixtures(){let n=0;const ok=x=>{if(!x)throw Error("Fixture");n++},rejects=fn=>{let t=false;try{fn()}catch{t=true}ok(t)};ok(auditPins(["Ab_c==1"],["ab-c==1"]).pin_match);ok(!auditPins(["a==1"],["a==2"]).pin_match);ok(!auditPins(["a==1"],[]).pin_match);rejects(()=>auditPins(["a>=1"],[]));rejects(()=>auditPins(["a==1\na==2"],[]));const expected=["A"],paths=new Set(["receipt"]);ok(!assessGateSet(expected,[],paths,"s").accepted);ok(!assessGateSet(expected,[{id:"A",status:"PARTIAL",blocker:"unverified"}],paths,"s").accepted);rejects(()=>assessGateSet(expected,[{id:"A",status:"PASS",commit:"old",evidence:["receipt"],test_ids:["T"]}],paths,"s"));rejects(()=>assessGateSet(expected,[{id:"A",status:"PASS",commit:"s",evidence:["missing"],test_ids:["T"]}],paths,"s"));ok(assessGateSet(expected,[{id:"A",status:"PASS",commit:"s",evidence:["receipt"],test_ids:["T"]}],paths,"s").accepted);return n}
