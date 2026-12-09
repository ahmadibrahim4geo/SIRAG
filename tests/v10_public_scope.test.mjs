import test from "node:test";
import assert from "node:assert/strict";
import {allowAction,allowPublicOperation} from "../scripts/core.mjs";
import {withinCharterDirectory} from "../core/role-router/advisory-session.mjs";
import {discoverLiterature} from "../scripts/literature_discovery.mjs";
import {fetchCrossref} from "../scripts/crossref.mjs";
const legacy={task_id:"T",allowed_actions:["network"],forbidden_actions:[],action_approvals:["network"],network_policy:"ALLOW"};
test("public search/read adapter gates distinguish explicit permissions and preserve legacy",async()=>{
 assert.equal(allowPublicOperation(legacy,"search_public"),true);
 const c={...legacy,allowed_actions:["search_public"],action_approvals:["search_public"],permissions_v10:{search_public:true}};
 assert.equal(allowPublicOperation(c,"search_public"),true);
 assert.equal(allowPublicOperation(c,"read_public"),false);
 assert.equal(allowPublicOperation({...c,forbidden_actions:["network"]},"search_public"),false);
 assert.equal(allowAction({...c,network_policy:"DENY"},"search_public"),false);
 assert.equal(allowAction({...legacy,allowed_actions:["read_public"],action_approvals:[]},"read_public"),false);
 let calls=0;const fetcher=async()=>{calls++;throw Error("fixture");};
 const denied=await fetchCrossref({doi:"10.1234/example"},c,{fetcher});
 assert.equal(denied.status,"BLOCKED");assert.equal(calls,0);
 await discoverLiterature("public fixture",{...c,approved_public_search_query:"public fixture",query_contains_private_data:false},{fetcher});
 assert.equal(calls,1);
});
test("directory boundaries reject sibling prefixes and traversal in POSIX and Windows",()=>{
 for(const [root,target,expected] of [["/safe","/safe/a",true],["/safe","/safe2/a",false],["/safe","/safe/../secret",false],["/safe","relative",false],["C:\\Research","c:\\Research\\maps",true],["C:\\Research","C:\\Research2",false],["C:\\Research","D:\\Research",false],["C:\\Research","C:Research",false]])assert.equal(withinCharterDirectory(root,target),expected,root+" -> "+target);
});

test("legacy project-relative charter paths remain compatible without prefix escapes",()=>{
 assert.equal(withinCharterDirectory("data/raw","data/raw/basin.shp"),true);
 assert.equal(withinCharterDirectory("data/raw","data/raw2/basin.shp"),false);
 assert.equal(withinCharterDirectory("data/raw","data/raw/../secret"),false);
 assert.equal(withinCharterDirectory("data/raw","/data/raw/basin.shp"),false);
 assert.equal(withinCharterDirectory(".","data/raw"),false);
});

test("direct guarded operations honor blanket network denial",()=>{
 for(const action of ["search_public","read_public","download","upload","send"]){
 const c={...legacy,allowed_actions:[action],action_approvals:[action],forbidden_actions:["network"],data_policy:"ALLOW_VERIFIED_EXTERNAL"};
 assert.equal(allowAction(c,action),false,action);
 }
});
