import test from "node:test";
import assert from "node:assert/strict";
import { verifyBibliographyBatch, verifyClaimSupport, checkReportingChecklist } from "../../scripts/citation_integrity.mjs";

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
  assert.deepEqual(result.results[0].providers_attempted, ["crossref", "datacite"]);
  const denied = await verifyBibliographyBatch([refs[0]], { contract: { ...contract, action_approvals: [] } }, {
    lookupCrossref: async () => assert.fail("Network lookup without approval")
  });
  assert.equal(denied.results[0].status, "UNCERTAIN");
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
