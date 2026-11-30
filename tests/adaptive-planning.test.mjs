import test from "node:test";
import {planEffort,approvalGate,recoveryPlan} from "../core/role-router/adaptive-planning.mjs";
function assert(x){if(!x)throw Error("assertion failed")}
test("small-request-impact-independent",()=>{const x=planEffort({requestedScope:"single",actions:["publish"]});assert(x.reasoning_depth===0&&x.impact===4&&x.explicit_authorization_required[0]==="publish"&&!x.auto_execute)});
test("unknown-action",()=>assert(planEffort({requestedScope:"single",actions:["arbitrary_shell"]}).status==="BLOCKED_UNKNOWN_ACTION"));
test("network-denial",()=>{const x=planEffort({requestedScope:"full-project",actions:["network","download"]});const y=approvalGate(x,{allowed_actions:["network","download"],forbidden_actions:[],action_approvals:["network","download"],network_policy:"DENY",data_policy:"LOCAL_ONLY"});assert(y.status==="BLOCKED"&&y.denied.length===2)});
test("bounded-recovery",()=>{assert(!recoveryPlan({operation:"gis",attempt:1,category:"unknown_crs",originalPreserved:true}).retry);assert(recoveryPlan({operation:"gis",attempt:1,category:"transient",originalPreserved:true}).retry);assert(!recoveryPlan({operation:"gis",attempt:2,category:"transient",originalPreserved:true}).retry);assert(recoveryPlan({operation:"gis",attempt:1,category:"transient",originalPreserved:false}).status==="STOP_SOURCE_INTEGRITY")});
