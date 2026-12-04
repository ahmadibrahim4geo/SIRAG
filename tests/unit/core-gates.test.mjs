import test from "node:test";import assert from "node:assert/strict";
import {selectEngine} from "../../core/capability-discovery/select.mjs";
import {compareMethods} from "../../core/scientific-reasoning/compare.mjs";
import {deliveryGate} from "../../core/quality-gates/delivery.mjs";
test("capability gate: install not inferred",()=>{const req={algorithm:"buffer",formats:["gpkg"]};assert.equal(selectEngine(req,[{id:"x",available:true}]).status,"BLOCKED");const base={available:true,version:"fixture",license_status:"CLEARED",algorithms:["buffer"],formats:["gpkg"],local_execution:true};assert.equal(selectEngine(req,[{id:"paid",...base},{id:"free",...base,free:true}]).candidates[0].id,"free")});
test("a desktop engine is eligible only for an explicit engine requirement",()=>{
 const request={algorithm:"buffer",formats:["gpkg"]};
 const base={available:true,version:"fixture",license_status:"CLEARED",algorithms:["buffer"],formats:["gpkg"],local_execution:true,free:true};
 const engines=[{id:"qgis",...base},{id:"shapely",...base}];
 assert.deepEqual(selectEngine(request,engines).candidates.map(engine=>engine.id),["shapely"]);
 assert.deepEqual(selectEngine({...request,required_engine:"qgis"},engines).candidates.map(engine=>engine.id),["qgis"]);
 assert.equal(selectEngine(request,engines.slice(0,1)).status,"BLOCKED");
});
test("unknown method goes to dynamic discovery",()=>{assert.equal(compareMethods("new question",[],[]).status,"DYNAMIC_DISCOVERY_REQUIRED");assert.equal(compareMethods("new",[{card:{method_id:"new"},dataset_ids:["d"]}],[]).assessed[0].status,"REVIEW_REQUIRED")});
test("technical pass cannot imply scientific pass",()=>{const artifacts=[{artifact_id:"a",status:"PASS"}];const checks=[{gate:"technical",status:"PASS",evidence:"fixture"},{gate:"integrity",status:"PASS",evidence:"hash"}];assert.equal(deliveryGate({artifacts,checks}).status,"PARTIAL");assert.throws(()=>deliveryGate({artifacts,checks:[{gate:"scientific",status:"PASS"}]}));assert.equal(deliveryGate({artifacts,checks,scientificRequired:false}).publication_allowed,false)});
