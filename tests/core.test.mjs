import test from "node:test";
import {allowAction,summarize,ratio,compareFacts,checkPercent,weightedOverlay,shortestPath,checkJoin,sourceSupport} from "../scripts/core.mjs";
function assert(condition,message){if(!condition)throw Error(message)}
function throws(fn){try{fn();return false}catch{return true}}
test("scope-deny", ()=>{const c={allowed_actions:["read","download","network"],forbidden_actions:["edit"],network_policy:"DENY",data_policy:"LOCAL_ONLY"};assert(allowAction(c,"read")&&!allowAction(c,"edit")&&!allowAction(c,"download")&&!allowAction(c,"network"),"scope");assert(!allowAction({...c,network_policy:"ALLOW",data_policy:"APPROVE_EACH_SOURCE"},"download"),"approval") });
test("rainfall", ()=>{const v=summarize([200,125,60,15]);assert(v.range===185&&Math.abs(v.max_min_ratio-13.3333333333)<1e-8,"rainfall")});
test("contradiction", ()=>{const a={entity:"area",variable:"area",geography:"A",period:2020,definition:"boundary",unit:"km2",denominator:"none",methodology:"same",value:12500};assert(compareFacts(a,{...a,value:15200})==="CONFIRMED_CONTRADICTION","conflict");assert(compareFacts(a,{...a,period:2021,value:15200})==="VALID_DIFFERENCE_OR_NOT_COMPARABLE","different year")});
test("percent-rounding", ()=>{assert(checkPercent([33.3,33.3,33.3]).within_rounding&&!checkPercent([20,20,20]).within_rounding,"rounding")});
test("zero-denominator", ()=>{assert(throws(()=>ratio(1,0))&&ratio(2,4)===0.5,"ratio")});
test("overlay", ()=>{assert(throws(()=>weightedOverlay([2,4],[0.2,0.3]))&&weightedOverlay([2,4],[0.5,0.5])===3&&weightedOverlay([null,4],[0.5,0.5])===null,"overlay")});
test("network", ()=>{const e=[["v","bridge",5],["bridge","a",5],["v","b",3]];const x=shortestPath(e,"v",["a","b"]);assert(x.facilities[0]==="b"&&x.distance===3&&shortestPath(e,"v",["c"]).status==="UNREACHABLE","network")});
test("join", ()=>{const j=checkJoin(["a","a","b",null],["a","a"]);assert(j.duplicate_left[0]==="a"&&j.duplicate_right[0]==="a"&&j.unmatched_left.length===2,"join")});
test("abstract-limit", ()=>{assert(sourceSupport({verified_metadata:true,access_level:"ABSTRACT_ONLY"},{requires_full_text:true,locator:"p1",evidence_summary:"x"})==="UNVERIFIED","abstract")});

test("explicit high-impact permission",()=>{const c={allowed_actions:["network","download","publish","read"],forbidden_actions:[],network_policy:"ALLOW",data_policy:"APPROVE_EACH_SOURCE",source_approved:true};assert(allowAction(c,"read")&&!allowAction(c,"network")&&!allowAction(c,"download")&&!allowAction(c,"publish"),"explicit approval");assert(allowAction({...c,action_approvals:["network"]},"network"),"approved metadata");assert(!allowAction({...c,action_approvals:["download"],source_approved:false},"download"),"source gate");assert(allowAction({...c,action_approvals:["download"]},"download"),"approved data source")});
