import test from "node:test";
import {fetchCrossref} from "../scripts/crossref.mjs";
import {verifyBibliographyBatch} from "../scripts/citation_integrity.mjs";
import {citationCardFromBibliography} from "../core/evidence/evidence-ledger-v10.mjs";
import {exportReferences} from "../scripts/references.mjs";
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

test("publication notices reach the citation card and gate ordinary reference export", async () => {
  const reference = {id: "ref-1", doi: "10.1234/study", title: "Fixture", authors: []};
  const contract = {allowed_actions: ["network"], forbidden_actions: [], network_policy: "ALLOW", action_approvals: ["network"]};
  const notice = {DOI: "10.1234/concern", type: "expression_of_concern"};
  const fetcher = async () => new Response(JSON.stringify({message: {
    DOI: reference.doi, title: [reference.title], "updated-by": [notice],
  }}));

  const batch = await verifyBibliographyBatch([reference], {contract, annotate: true}, {fetcher});
  const [result] = batch.results;
  assert.equal(result.status, "EXPRESSION_OF_CONCERN");
  assert.equal(result.publication.status, "EXPRESSION_OF_CONCERN");
  assert.deepEqual(result.publication.signals, [{relation: "updated-by", doi: notice.DOI, type: notice.type}]);
  assert.ok(!Number.isNaN(Date.parse(result.publication.checked_at)));
  assert.match(result.publication.source_url, /api\.crossref\.org/u);
  assert.deepEqual(batch.annotated_references[0].verification.publication, result.publication);
  const card = citationCardFromBibliography(reference, result, {citation_id: "cite-1", claim_ids: ["claim-1"]});
  assert.deepEqual(card.publication, result.publication);
  assert.equal(card.audit.support_established, false);

  const exported = exportReferences([{...reference, verification_status: "VERIFIED_METADATA",
    publication_status: result.publication.status}], {csl_style: "apa"});
  assert.equal(exported.accepted.length, 0);
  assert.equal(exported.excluded.length, 1);
  assert.equal(exported.rendered_bibliography.count, 0);
});

test("a publisher-only notice requires review for the same verified DOI", async () => {
  const record = {id: "work", doi: "10.1234/study", title: "Fixture"};
  const publisherNotice = {doi: record.doi, source_url: "https://example.org/publisher/notice",
    checked_at: "2026-01-01T00:00:00Z", source_sha256: "a".repeat(64)};
  const indexed_records = {[record.doi]: {doi: record.doi, title: record.title}};
  const valid = await verifyBibliographyBatch([record], {indexed_records, publisher_notices: [publisherNotice]});
  const [review] = valid.results;
  assert.equal(review.status, "UPDATE_RELATION_REVIEW_REQUIRED");
  assert.equal(review.publisher_notices[0].source_sha256, publisherNotice.source_sha256);
  const card = citationCardFromBibliography(record, review, {citation_id: "cite-1", claim_ids: ["claim-1"]});
  assert.equal(card.audit.support_established, false);
  assert.deepEqual(card.publisher_notices, review.publisher_notices);
  const mismatch = await verifyBibliographyBatch([{...record, title: "Different work"}],
    {indexed_records, publisher_notices: [publisherNotice]});
  assert.equal(mismatch.results[0].status, "MISMATCH(title)");
  assert.equal(mismatch.results[0].publisher_notices, undefined);
});
test("crossref-no-network-without-explicit-approval",async()=>{let calls=0;const x=await fetchCrossref({doi:"10.1234/synthetic"},{allowed_actions:["network"],forbidden_actions:[],network_policy:"ALLOW"},{fetcher:async()=>{calls++;throw Error("unexpected")}});if(x.status!=="BLOCKED"||calls!==0)throw Error("unexpected network") });
test("crossref-metadata-only",async()=>{let calls=0;const x=await fetchCrossref({doi:"10.1234/synthetic",title:"Synthetic",year:2020,family:"Example"},{allowed_actions:["network"],forbidden_actions:[],network_policy:"ALLOW",action_approvals:["network"]},{fetcher:async(url,options)=>{calls++;if(url!=="https://api.crossref.org/works/10.1234%2Fsynthetic"||options.redirect!=="error")throw Error("endpoint mismatch");return {ok:true,json:async()=>({message:{DOI:"10.1234/synthetic",title:["Synthetic"],author:[{family:"Example"}],issued:{"date-parts":[[2020]]}}})}}});if(calls!==1||x.status!=="METADATA_MATCH"||x.claim_support!=="UNVERIFIED"||x.access_level!=="METADATA_ONLY")throw Error("metadata claim mismatch "+JSON.stringify(x))});
test("crossref-404-unverified",async()=>{const x=await fetchCrossref({doi:"10.1234/synthetic"},{allowed_actions:["network"],forbidden_actions:[],network_policy:"ALLOW",action_approvals:["network"]},{fetcher:async()=>({ok:false,status:404})});if(x.status!=="UNVERIFIED"||x.http_status!==404)throw Error("incorrect failure")});
test("crossref-rate-limit-429-never-masquerades-as-empty",async()=>{const x=await fetchCrossref({doi:"10.1234/synthetic"},{allowed_actions:["network"],forbidden_actions:[],network_policy:"ALLOW",action_approvals:["network"]},{fetcher:async()=>({ok:false,status:429})});assert.equal(x.status,"UNVERIFIED");assert.equal(x.http_status,429)});
