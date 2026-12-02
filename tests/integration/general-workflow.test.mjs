import test from "node:test";import assert from "node:assert/strict";import {readFileSync} from "node:fs";
import {runWorkflow,LOCAL_OPERATIONS} from "../../core/scientific-reasoning/workflow.mjs";
import {operations} from "../../scripts/operation_registry.mjs";
const example=id=>JSON.parse(readFileSync(new URL("../../examples/workflows/"+id+".json",import.meta.url)));
test("all executable workflow adapters are explicitly mapped",()=>{for(const op of LOCAL_OPERATIONS)assert.equal(typeof operations[op],"function");assert.ok(!LOCAL_OPERATIONS.includes("crossref"));assert.ok(!LOCAL_OPERATIONS.includes("powerRequest"))});
test("urban, population, environmental and climate workflows",async()=>{for(const id of ["urban-change","population-services","environmental-suitability","climate-anomaly"]){const spec=example(id);const r=await runWorkflow(spec);assert.equal(r.status,"PARTIAL",JSON.stringify(r));assert.equal(r.scientific_acceptance,"NOT_RUN");assert.equal(r.publication_allowed,false);assert.deepEqual(r,await runWorkflow(spec));assert.ok(r.steps.every(s=>s.output_sha256.length===64));if(id==="urban-change")assert.equal(r.steps[0].result.gain_cells,1);if(id==="population-services")assert.equal(r.steps[0].result.regional_density_per_km2,10);if(id==="environmental-suitability")assert.ok(Math.abs(r.steps[0].result-.64)<1e-10);if(id==="climate-anomaly")assert.ok(Math.abs(r.steps[0].result.percent_of_normal-50)<1e-10)}});
test("unknown adapter does not substitute school or other method",async()=>{const spec=example("urban-change");spec.steps[0].operation="unlisted-method";await assert.rejects(runWorkflow(spec),/Unsupported operation/)});
test("contract and reference failures stop execution",async()=>{const spec=example("urban-change");spec.contract.network_policy="ALLOW";await assert.rejects(runWorkflow(spec),/local-only/);spec.contract.network_policy="DENY";spec.steps[0].args.before={$ref:"step.future"};const r=await runWorkflow(spec);assert.equal(r.steps[0].status,"FAIL");assert.equal(r.steps[1].status,"NOT_RUN");assert.equal(r.status,"FAIL")});
test("unsafe references fail closed",async()=>{const spec=example("population-services");spec.steps[0].args.rows={$ref:"input.population.constructor"};assert.equal((await runWorkflow(spec)).status,"FAIL");const polluted=JSON.parse('{"__proto__":{"polluted":true}}');await assert.rejects(runWorkflow(polluted),/Unsafe key/)});
test("blocked evidence preserves audit output and prevents downstream bibliography generation", async()=>{
 const spec=example("urban-change");
 const evidence={document_type:"scientific-report",outline:[{id:"intro",title:"Introduction",level:1}],sections:[
  {id:"intro",title:"Introduction",level:1,content_reviewed:false,paragraphs:[
   {id:"p",text:"A synthetic introduction.",claim_ids:[],citation_ids:[],claim_inventory_reviewed:true}
  ],objective_ids:[]}
 ],sources:[],claims:[],objectives:[]};
 spec.steps=[
  {id:"audit",operation:"academicEvidence",method_id:"evidence",purpose:"Check approved evidence",args:evidence},
  {id:"bibliography",operation:"referenceExport",method_id:"reference-export",purpose:"Export verified records only",
   args:{records:[{id:"R1",title:"Synthetic book",authors:[{family:"Fixture"}],verification_status:"VERIFIED_METADATA"}]}}
 ];
 const refused=await runWorkflow(spec);
 assert.equal(refused.steps[0].result.status,"BLOCKED_REVIEW");
 assert.equal(refused.steps[1].status,"NOT_RUN");
 evidence.sections[0].content_reviewed=true;
 const reviewed=await runWorkflow(spec);
 assert.equal(reviewed.steps[1].result.accepted[0].id,"R1");
 assert.equal(reviewed.scientific_acceptance,"NOT_RUN");
});
