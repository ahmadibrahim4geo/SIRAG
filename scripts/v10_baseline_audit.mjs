/* Read-only V10 P01 audit helpers. No dependency or network access. */
export function parseUnittestLog(log){
  const records=new Map(), summaries=[];
  for(const raw of log.split(/\r?\n/)){
    const line=raw.replace(/^\d{4}-\d{2}-\d{2}T\S+\s+/,"");
    const summary=line.match(/^Ran (\d+) tests? in /);
    if(summary) summaries.push(Number(summary[1]));
    const m=line.match(/^(\S+)\s+\(([^)]+)\)\s+\.\.\.\s+(ok|FAIL|ERROR|expected failure|unexpected success|skipped(?:\s+.*)?)$/);
    if(!m) continue;
    const [,name,id,outcome]=m;
    if(records.has(id)) throw new Error("Duplicate test result: "+id);
    const status=outcome.startsWith("skipped")?"SKIP":({"ok":"PASS","FAIL":"FAIL","ERROR":"ERROR","expected failure":"XFAIL","unexpected success":"XPASS"})[outcome];
    records.set(id,{id,name,status,reason:status==="SKIP"?outcome.slice(7).trim():null});
  }
  if(summaries.length!==1)throw new Error("Expected exactly one unittest summary");
  const counts={PASS:0,FAIL:0,ERROR:0,SKIP:0,XFAIL:0,XPASS:0};
  for(const x of records.values()) counts[x.status]++;
  const collected=summaries[0];
  const accounted=records.size;
  return {collected,accounted,counts,complete:collected===accounted&&collected>0,all_pass:collected===accounted&&collected>0&&counts.PASS===collected,records:[...records.values()].sort((a,b)=>a.id.localeCompare(b.id)),limitations:collected===accounted?[]:["Unparsed or missing test results; no complete accounting claim."]};
}

export function inventoryMethods(baseline,extension){
  const seen=new Set(),rows=[];
  for(const [scope,items] of [["baseline",baseline],["extension",extension]]){
    if(!Array.isArray(items))throw new Error("Invalid method matrix");
    for(const x of items){
      if(typeof x.method_id!=="string"||!x.method_id.trim())throw new Error("Missing method ID");
      if(seen.has(x.method_id))throw new Error("Duplicate method ID: "+x.method_id);
      seen.add(x.method_id);
      rows.push({scope,method_id:x.method_id,component_status:x.component_status??null,reported_acceptance:x.full_method_acceptance??null,source_review:x.primary_scientific_support??null,regional_validation:x.regional_validation??null,host_acceptance:x.host_acceptance??null,human_review:x.human_expert_e5_status??null,fixture:x.fixture??null,next_gate:x.next_gate??null,independent_acceptance:"NOT_VERIFIED_IN_THIS_AUDIT"});
    }
  }
  return {baseline:baseline.length,extension:extension.length,total:rows.length,rows};
}

export function verifyFixtures(){
  const equal=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw new Error("Assertion failed: "+JSON.stringify([a,b]))};
  const throws=(fn)=>{let caught=false;try{fn()}catch{caught=true}if(!caught)throw new Error("Expected rejection")};
  const ok="test_a (pkg.C.test_a) ... ok\nRan 1 test in 0.1s\nOK";
  const mixed="test_a (pkg.C.test_a) ... ok\ntest_b (pkg.C.test_b) ... skipped 'missing COM'\nRan 2 tests in 0.1s\nOK (skipped=1)";
  const bad="test_a (pkg.C.test_a) ... FAIL\nRan 1 test in 0.1s\nFAILED";
  equal(parseUnittestLog(ok).all_pass,true);
  equal(parseUnittestLog(mixed).counts.SKIP,1);
  equal(parseUnittestLog(mixed).all_pass,false);
  equal(parseUnittestLog(bad).counts.FAIL,1);
  equal(parseUnittestLog(ok.replace("Ran 1 test","Ran 2 tests")).complete,false);
  throws(()=>parseUnittestLog(ok+"\n"+ok));
  throws(()=>parseUnittestLog("no summary"));
  equal(inventoryMethods([{method_id:"a"}],[{method_id:"b"}]).total,2);
  throws(()=>inventoryMethods([{method_id:"a"}],[{method_id:"a"}]));
  throws(()=>inventoryMethods([{}],[]));
  equal(inventoryMethods([{method_id:"a",full_method_acceptance:"PASS"}],[]).rows[0].independent_acceptance,"NOT_VERIFIED_IN_THIS_AUDIT");
  equal(parseUnittestLog("test_a (pkg.C.test_a) ... expected failure\nRan 1 test in 0.1s").all_pass,false);
  return 12;
}
