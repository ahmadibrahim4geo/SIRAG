import test from "node:test";
import {fetchCrossref} from "../scripts/crossref.mjs";
import assert from "node:assert/strict";
test("Crossref distinguishes a retracted work from a notice about another work",async()=>{
 const expected={doi:"10.1234/synthetic"};
 const contract={allowed_actions:["network"],forbidden_actions:[],network_policy:"ALLOW",action_approvals:["network"]};
 const relation={DOI:"10.1234/notice",type:"Retraction"};
 const lookup=key=>fetchCrossref(expected,contract,{fetcher:async()=>({ok:true,json:async()=>({message:{
   DOI:expected.doi,title:["Synthetic"],[key]:[relation]
 }})})});
 const work=await lookup("updated-by");
 assert.equal(work.publication_status,"RETRACTED_NOTICE");
 assert.deepEqual(work.publication_updates,[{relation:"updated-by",doi:"10.1234/notice",type:"retraction"}]);
 assert.equal((await lookup("update-to")).publication_status,"UPDATE_NOTICE_REVIEW_REQUIRED");
});
test("crossref-no-network-without-explicit-approval",async()=>{let calls=0;const x=await fetchCrossref({doi:"10.1234/synthetic"},{allowed_actions:["network"],forbidden_actions:[],network_policy:"ALLOW"},{fetcher:async()=>{calls++;throw Error("unexpected")}});if(x.status!=="BLOCKED"||calls!==0)throw Error("unexpected network") });
test("crossref-metadata-only",async()=>{let calls=0;const x=await fetchCrossref({doi:"10.1234/synthetic",title:"Synthetic",year:2020,family:"Example"},{allowed_actions:["network"],forbidden_actions:[],network_policy:"ALLOW",action_approvals:["network"]},{fetcher:async(url,options)=>{calls++;if(url!=="https://api.crossref.org/works/10.1234%2Fsynthetic"||options.redirect!=="error")throw Error("endpoint mismatch");return {ok:true,json:async()=>({message:{DOI:"10.1234/synthetic",title:["Synthetic"],author:[{family:"Example"}],issued:{"date-parts":[[2020]]}}})}}});if(calls!==1||x.status!=="METADATA_MATCH"||x.claim_support!=="UNVERIFIED"||x.access_level!=="METADATA_ONLY")throw Error("metadata claim mismatch "+JSON.stringify(x))});
test("crossref-404-unverified",async()=>{const x=await fetchCrossref({doi:"10.1234/synthetic"},{allowed_actions:["network"],forbidden_actions:[],network_policy:"ALLOW",action_approvals:["network"]},{fetcher:async()=>({ok:false,status:404})});if(x.status!=="UNVERIFIED"||x.http_status!==404)throw Error("incorrect failure")});
