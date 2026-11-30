import test from "node:test";
import {searchMethods,checkMethodCard} from "../scripts/method_index.mjs";
function assert(x){if(!x)throw Error("assertion failed")}
test("arabic-method-index",()=>{const x=searchMethods([{method_id:"slope",name_ar:"الانحدار",name_en:"Slope",definition:"gradient",family:"terrain",implementation_status:"NUMERIC_TESTED"}],"الانحدار");assert(x.matches[0].method_id==="slope")});
test("unknown-method-dynamic",()=>assert(searchMethods([{method_id:"slope",name_en:"Slope",name_ar:"انحدار",definition:"gradient"}],"unlisted-nebula").status==="DYNAMIC_DISCOVERY_REQUIRED"));
test("missing-method-fields",()=>{const x=checkMethodCard({method_id:"fixture",definition:"test",scientific_sources:[{access:"METADATA_ONLY"}]});assert(x.status==="REVIEW_REQUIRED"&&x.missing.includes("equations")&&!x.full_text_scientific_support_reviewed&&!x.auto_execute)});
