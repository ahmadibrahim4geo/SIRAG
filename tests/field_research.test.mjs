import test from "node:test";
import {sampleSize,allocateStrata,validateCodebook,cronbachAlpha} from "../scripts/field_research.mjs";
function assert(x){if(!x)throw Error("assertion failed")}
function rejects(f){try{f();return false}catch{return true}}
test("finite-population",()=>{const x=sampleSize({population:1000,confidenceZ:1.96,margin:.05});assert(x.completed===278);assert(sampleSize({confidenceZ:1.96,margin:.05}).completed===385);assert(rejects(()=>sampleSize({confidenceZ:1.96,margin:0})))});
test("stratified-allocation",()=>{const a=allocateStrata([{id:"A",size:50},{id:"B",size:30},{id:"C",size:20}],11);assert(a.allocation.map(x=>x.n).join(",")==="6,3,2");assert(rejects(()=>allocateStrata([{id:"A",size:3}],4)))});
test("codebook",()=>{const x=validateCodebook([{id:"q1",prompt:"Synthetic question",objective_ids:["o1"],type:"ordinal",codes:[{code:"1",label:"Low"},{code:"2",label:"High"}],missing_policy:"explicit missing"}],["o1","o2"]);assert(!x.issues.length&&x.uncovered_objectives[0]==="o2"&&!x.pilot_performed)});
test("alpha",()=>{assert(cronbachAlpha([[1,1],[2,2],[3,3]],{consent:true,scaleReviewed:true,reverseCoded:true}).alpha===1);assert(cronbachAlpha([],{}).status==="BLOCKED");assert(rejects(()=>cronbachAlpha([[1,1],[1,1],[1,1]],{consent:true,scaleReviewed:true,reverseCoded:true})))});
