import test from "node:test";
import assert from "node:assert/strict";
import { callMcpTool } from "../../scripts/sirag_mcp.mjs";
import { verifyBibliographyBatch, verifyClaimSupport, checkReportingChecklist } from "../../scripts/citation_integrity.mjs";

test("Reporting checks are version-bound and leave untouched items unreviewed", async () => {
  const guides=[["PRISMA_2020","systematic-review",42],["STROBE","cross-sectional",32],
    ["COREQ","interviews",32],["SRQR","qualitative",21]];
  for (const [type,research_design,count] of guides) {
    const sections=[{id:"methods",text:"The search covered two indexed collections on 9 April 2025."}];
    const run = metadata => callMcpTool("sirag_review_reporting",{spec:{type,metadata}});
    const initial=await run({research_design,sections});
    assert.equal(initial.status_counts.NOT_REVIEWED,count);
    assert.equal(new Set(initial.items.map(item=>item.id)).size,count);
    assert.match(initial.guide.url,/^https:\/\//);
    assert.ok(initial.items.every(item=>Number.isInteger(item.guide_pdf_page)));
    const reviewed_manuscript_sha256=initial.manuscript_sha256;
    const review={item_id:initial.items[0].id,section_id:"methods",reason:"Fixture for section anchoring",
      status:"PARTLY_REPORTED",excerpt:"two indexed collections"};
    const result=await run({research_design,sections,reviewed_manuscript_sha256,reviews:[review]});
    assert.equal(result.items[0].status,"PARTLY_REPORTED");
    assert.equal(result.status_counts.NOT_REVIEWED,count-1);
    assert.equal(result.scientific_validity,"NOT_ASSESSED");
    await assert.rejects(run({research_design,sections,reviewed_manuscript_sha256,reviews:[{...review,excerpt:"other"}]}),/quote the reviewed section/);
    await assert.rejects(run({research_design,sections,reviewed_manuscript_sha256:"stale",reviews:[review]}),/current manuscript/);
  }
  const cohort=checkReportingChecklist("STROBE",null,{research_design:"cohort"});
  const cases=checkReportingChecklist("STROBE",null,{research_design:"case-control"});
  assert.equal(cohort.items.length,34);
  assert.equal(cases.items.length,33);
  assert.ok(cohort.items.some(item=>item.id==="14c" && item.guide_pdf_page===1));
  assert.match(cases.items.find(item=>item.id==="12d").focus,/الحالات والضوابط/u);
  assert.equal(checkReportingChecklist("STROBE",null,{research_design:"other"}).status,"DESIGN_NOT_COVERED");
});

test("Each reporting design accepts a full item ledger and rejects it after manuscript changes", async () => {
  const designs = [
    ["PRISMA_2020", "systematic-review", 42], ["STROBE", "cross-sectional", 32],
    ["STROBE", "cohort", 34], ["STROBE", "case-control", 33],
    ["COREQ", "interviews", 32], ["SRQR", "qualitative", 21],
  ];
  const excerpt = "The study used two interviews.";
  const sections = [{id: "methods", text: excerpt}];
  for (const [type, research_design, total] of designs) {
    const run = metadata => callMcpTool("sirag_review_reporting", {spec: {type, metadata: {research_design, ...metadata}}});
    const initial = await run({sections});
    const statuses = ["REPORTED", "PARTLY_REPORTED", "MISSING_IN_REVIEWED_SCOPE", "NOT_APPLICABLE"];
    const reviews = initial.items.map(({id}, index) => ({
      item_id: id, section_id: "methods", status: statuses[index % statuses.length],
      reason: "Synthetic ledger decision for checklist coverage testing",
      ...(index % statuses.length < 2 && {excerpt}),
    }));
    const submission = {sections, reviews, reviewed_manuscript_sha256: initial.manuscript_sha256};
    const result = await run(submission);
    assert.equal(result.status, "ITEM_REVIEW_COMPLETE", research_design);
    assert.equal(result.items.length, total);
    assert.equal(Object.values(result.status_counts).reduce((sum, count) => sum + count, 0), total);
    assert.deepEqual(result.items.map(item => item.status), reviews.map(review => review.status));
    assert.equal(result.scientific_validity, "NOT_ASSESSED");
    await assert.rejects(run({...submission, sections: [{id: "methods", text: `${excerpt} Revised.`}]}), /current manuscript/);
  }
});

test("explicit public arXiv records match exact versions and bibliography annotations preserve records", async () => {
  const contract={allowed_actions:["network"],forbidden_actions:[],action_approvals:["network"],
    network_policy:"ALLOW",query_contains_private_data:false};
  const refs=[{id:"preprint",arxiv_id:"arXiv:1706.03762v2"},{id:"different-version",arxiv_id:"1706.03762v3"}];
  let calls=0;
  const audit=await verifyBibliographyBatch(refs,{contract,annotate:true},{fetcher:async request=>{
    calls++;
    assert.equal(new URL(request).searchParams.get("id_list"),"1706.03762v2,1706.03762v3");
    return {ok:true,text:async()=>`<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>http://arxiv.org/abs/1706.03762v2</id><title>Attention Is All You Need</title><author><name>Ashish Vaswani</name></author><published>2017-06-12T00:00:00Z</published></entry></feed>`};
  }});
  assert.equal(calls,1);
  assert.equal(audit.results[0].verified_scope,"ARXIV_RECORD");
  assert.equal(audit.results[1].status,"UNCERTAIN");
  assert.deepEqual(audit.annotated_references[0].reference,refs[0]);
  assert.notEqual(audit.annotated_references[0].reference,refs[0]);
});

test("Phase 15 T5.2.6: 60-reference offline benchmark abstains on records outside the local inventory", async () => {
  const refs = [];
  const indexed = {};

  // 30 Verified (mixed Arabic normalized transliterated & English with DOIs/ISBNs)
  for (let i = 1; i <= 30; i++) {
    const doi = `10.1000/geo.${i}`;
    refs.push({ ref_id: `V-${i}`, doi, author: i % 2 === 0 ? "Mansour" : "إبراهيم", title: `Spatial Hydrology Assessment ${i}`, year: 2018 + (i % 6) });
    indexed[doi] = { provider: i % 3 === 0 ? "openalex" : "crossref", author: i % 2 === 0 ? "A. Mansour" : "ابراهيم", title: `Spatial Hydrology Assessment ${i}`, year: 2018 + (i % 6) };
  }
  // 10 Metadata Mismatch (year or author mismatch)
  for (let i = 1; i <= 10; i++) {
    const doi = `10.1000/mis.${i}`;
    refs.push({ ref_id: `M-${i}`, doi, author: "Ali", title: `Urban Heat Island Study ${i}`, year: 2021 });
    indexed[doi] = { provider: "crossref", author: i <= 5 ? "Ali" : "Kamel", title: `Urban Heat Island Study ${i}`, year: i <= 5 ? 2019 : 2021 };
  }
  // 8 absent from the local fixture, without an authorized provider search.
  for (let i = 1; i <= 8; i++) {
    refs.push({ ref_id: `NF-${i}`, doi: `10.9999/ghost.${i}`, author: "Unknown", title: `Missing External Record ${i}`, year: 2020 });
  }
  // 6 Arabic regional publications without a local indexed match.
  for (let i = 1; i <= 6; i++) {
    refs.push({ ref_id: `REG-${i}`, author: "أحمد علي", title: `التغير المناخي في دلتا النيل التقرير الإقليمي ${i}`, year: 2022 });
  }
  // 3 Retracted papers
  for (let i = 1; i <= 3; i++) {
    const doi = `10.1000/ret.${i}`;
    refs.push({ ref_id: `RET-${i}`, doi, author: "Smith", title: `Retracted Flood Study ${i}`, year: 2017 });
    indexed[doi] = { provider: "crossref-crossmark", retracted: true, author: "Smith", title: `Retracted Flood Study ${i}`, year: 2017 };
  }
  // 3 university theses without a local indexed match.
  for (let i = 1; i <= 3; i++) {
    refs.push({ ref_id: `TH-${i}`, type: "thesis", author: "حسن محمود", title: `Master Thesis on Wadi Hydrology ${i}`, year: 2023 });
  }

  assert.equal(refs.length, 60);
  const res = await verifyBibliographyBatch(refs, { indexed_records: indexed });
  assert.equal(res.total, 60);
  assert.equal(res.status_counts["VERIFIED"], 30);
  assert.equal((res.status_counts["MISMATCH(year)"] || 0) + (res.status_counts["MISMATCH(author)"] || 0), 10);
  assert.equal(res.status_counts["UNCERTAIN"], 17);
  assert.equal(res.status_counts["NOT_FOUND"], undefined);
  assert.equal(res.status_counts["RETRACTED"], 3);
  assert.ok(res.results.filter(r => r.status === "UNCERTAIN")
    .every(r => r.is_fabricated_proof === false && r.providers_attempted.length === 0));
});

test("Phase 15 N6: authorized lookup distinguishes provider absence, a failed query and a retraction", async () => {
  const refs = [1, 2, 3, 4].map(n => ({ id: `R${n}`, doi: `10.1000/example.${n}` }));
  const contract = { allowed_actions: ["network"], forbidden_actions: [], action_approvals: ["network"], network_policy: "ALLOW" };
  const lookupCrossref = async ref => ({
    R1: { http_status: 404 },
    R2: { http_status: 503 },
    R3: { doi: ref.doi, publication_status: "RETRACTED_NOTICE", mismatches: [] },
    R4: { doi: "10.1000/different", publication_status: "RETRACTED_NOTICE", mismatches: ["DOI"] }
  })[ref.id];
  const fetcher = async () => ({ ok: false, status: 404 });
  const result = await verifyBibliographyBatch(refs, { contract }, { lookupCrossref, fetcher });
  assert.deepEqual(result.results.map(row => row.status), ["NOT_FOUND", "UNCERTAIN", "RETRACTED", "MISMATCH(doi)"]);
  assert.deepEqual(result.results[0].providers_attempted, ["crossref", "datacite", "openalex"]);
  const denied = await verifyBibliographyBatch([refs[0]], { contract: { ...contract, action_approvals: [] } }, {
    lookupCrossref: async () => assert.fail("Network lookup without approval")
  });
  assert.equal(denied.results[0].status, "UNCERTAIN");
});

test("DOI fallback and ISBN lookup require matching provider identifiers", async () => {
  const doi="10.1000/example";
  const isbn="9780980200447";
  const contract={allowed_actions:["network"],forbidden_actions:[],action_approvals:["network"],
    network_policy:"ALLOW",query_contains_private_data:false};
  const options={lookupCrossref:async()=>({http_status:404}),fetcher:async request=>{
    const url=new URL(request);
    if (url.hostname==="api.datacite.org") return {ok:false,status:404};
    if (url.hostname==="api.openalex.org") return {ok:true,json:async()=>({doi:"https://doi.org/"+doi,
      title:"Example",is_retracted:true})};
    assert.equal(url.searchParams.get("bibkeys"),"ISBN:"+isbn);
    return {ok:true,json:async()=>({["ISBN:"+isbn]:{title:"Slow Reading",identifiers:{isbn_13:[isbn]}}})};
  }};
  const references=[{id:"doi",doi},{id:"isbn",isbn:"978-0-9802004-4-7"},{id:"invalid",isbn:"9780980200448"}];
  const result=await verifyBibliographyBatch(references,{contract},options);
  assert.deepEqual(result.results.map(record=>record.status),["RETRACTED","VERIFIED","UNCERTAIN"]);
  assert.equal(result.results[1].verified_scope,"ISBN_EDITION");
  assert.deepEqual(result.results[2].providers_attempted,[]);
  const privateBook=await verifyBibliographyBatch([references[1]],{contract:{...contract,query_contains_private_data:true}},options);
  assert.deepEqual(privateBook.results[0].providers_attempted,[]);
});

test("Phase 15 T5.2.7-8: N7 claim-support check and N8 reporting checklist abstention gates", () => {
  const claim = "Temperature increased by 2.1°C.";
  const reviewed = { exact_claim: claim, passage: "Temperature increased by 2.1°C.", locator: "p.4",
    reviewed: true, evidence_summary: "Reported change, direction and unit match.", support_status: "SUPPORTED" };
  assert.equal(verifyClaimSupport(claim, { ...reviewed, access: "UNAVAILABLE" }).status, "CANNOT_VERIFY");
  assert.equal(verifyClaimSupport(claim, { ...reviewed, access: "METADATA_ONLY" }).status, "CANNOT_VERIFY");
  assert.equal(verifyClaimSupport(claim, { ...reviewed, access: "ABSTRACT_ONLY" }).status, "PARTIALLY_SUPPORTED");
  assert.equal(verifyClaimSupport(claim, { ...reviewed, access: "FULL_TEXT" }).status, "SUPPORTED");
  const contradiction = { ...reviewed, passage: "Temperature did not increase by 2.1°C.", access: "FULL_TEXT" };
  assert.equal(verifyClaimSupport(claim, { ...contradiction, reviewed: false }).status, "CANNOT_VERIFY");
  assert.equal(verifyClaimSupport(claim, { ...contradiction, support_status: "CONTRADICTED", evidence_summary: "The source explicitly negates the claimed increase." }).status, "NOT_SUPPORTED");
  assert.equal(verifyClaimSupport("Temperature increased by 7.1°C.", { ...reviewed, access: "FULL_TEXT" }).status, "CANNOT_VERIFY");

  assert.equal(checkReportingChecklist("PRISMA_2020", null, {}).status, "SOURCE_REQUIRED");
  const incomplete = checkReportingChecklist("PRISMA_2020", "placeholder", { title: "Wadi hydrology", methods: "Survey", limitations: "Local coverage" });
  assert.equal(incomplete.status, "PARTIAL");
  assert.equal(incomplete.enabled, false);
  assert.equal(checkReportingChecklist("SRQR", null, {}).status, "SOURCE_REQUIRED");
  const spatial = checkReportingChecklist("SPATIAL_REPRODUCIBILITY", "SIRAG spatial metadata fixture", { crs: "EPSG:32636", spatial_resolution: "30m", data_source: "USGS", software_versions: "QGIS 4.2.3", random_seed: 0, units: "m" });
  assert.equal(spatial.status, "CHECKLIST_SATISFIED");
  assert.equal(spatial.coverage, "SIRAG_SPATIAL_METADATA_PRESENCE_ONLY");
});
