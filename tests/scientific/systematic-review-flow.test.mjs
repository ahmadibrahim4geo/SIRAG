import test from "node:test";import assert from "node:assert/strict";import {reviewFlow} from "../../scripts/systematic_review_flow.mjs";
const fixture=()=>({protocol_id:"P1",criteria_version:"1",searches:[{id:"a",source:"Synthetic database",query:"test",date:"2020-01-01",kind:"database",retrieved_count:6}],records:[
{id:"r1",search_id:"a",decision:"seek_report",report_id:"a1",reviewed:true,reviewer:"R"},
{id:"r2",search_id:"a",decision:"seek_report",report_id:"a2",reviewed:true,reviewer:"R"},
{id:"r3",search_id:"a",decision:"seek_report",report_id:"a3",reviewed:true,reviewer:"R"},
{id:"r4",search_id:"a",decision:"duplicate",duplicate_of:"r1",reviewed:true,reason:"Same report"},
{id:"r5",search_id:"a",decision:"exclude",reviewed:true,reviewer:"R",reason:"Scope"},
{id:"r6",search_id:"a",decision:"seek_report",report_id:"a4",reviewed:true,reviewer:"R"}],
reports:[{id:"a1",status:"included",study_id:"s1",full_text_locator:"fixture",reviewer:"R",full_text_reviewed:true},{id:"a2",status:"included",study_id:"s1",full_text_locator:"fixture",reviewer:"R",full_text_reviewed:true},{id:"a3",status:"not_retrieved",reason:"Unavailable",attempt_locator:"fixture"},{id:"a4",status:"excluded",reason:"Wrong method",full_text_locator:"fixture",reviewer:"R",full_text_reviewed:true}],studies:[{id:"s1",identity_basis:"Two reports from one synthetic study"}]});
test("separate records reports and studies",()=>{const r=reviewFlow(fixture());assert.equal(r.counts.identified,6);assert.equal(r.counts.reports_included,2);assert.equal(r.counts.studies_included,1);assert.equal(r.counts.reports_not_retrieved,1);assert.equal(r.publication_allowed,false)});
test("duplicate cycles and inconsistent search counts refused",()=>{let f=fixture();f.records[3].duplicate_of="r4";assert.throws(()=>reviewFlow(f));f=fixture();f.searches[0].retrieved_count=7;assert.throws(()=>reviewFlow(f))});
test("missing full text never becomes included",()=>{let f=fixture();f.reports[0].full_text_reviewed=false;assert.throws(()=>reviewFlow(f));f=fixture();f.reports[3].status="eligibility_pending";assert.equal(reviewFlow(f).status,"PARTIAL_PENDING")});
