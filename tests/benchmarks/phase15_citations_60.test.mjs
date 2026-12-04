import test from "node:test";
import assert from "node:assert/strict";
import { verifyBibliographyBatch, verifyClaimSupport, checkReportingChecklist } from "../../scripts/citation_integrity.mjs";

test("Phase 15 T5.2.6: 60-reference N6 benchmark (30 verified, 10 mismatch, 8 not found, 6 regional unindexed, 3 retracted, 3 theses)", async () => {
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
  // 8 Not Found in indexed store (simulated live query empty)
  for (let i = 1; i <= 8; i++) {
    refs.push({ ref_id: `NF-${i}`, doi: `10.9999/ghost.${i}`, author: "Unknown", title: `Missing External Record ${i}`, year: 2020 });
  }
  // 6 Non-indexed Arabic Regional Journals/Ministry Reports (no DOI -> MUST be NOT_INDEXED, NOT fabricated!)
  for (let i = 1; i <= 6; i++) {
    refs.push({ ref_id: `REG-${i}`, author: "أحمد علي", title: `التغير المناخي في دلتا النيل التقرير الإقليمي ${i}`, year: 2022 });
  }
  // 3 Retracted papers
  for (let i = 1; i <= 3; i++) {
    const doi = `10.1000/ret.${i}`;
    refs.push({ ref_id: `RET-${i}`, doi, author: "Smith", title: `Retracted Flood Study ${i}`, year: 2017 });
    indexed[doi] = { provider: "crossref-crossmark", retracted: true, author: "Smith", title: `Retracted Flood Study ${i}`, year: 2017 };
  }
  // 3 University Theses (no DOI -> MUST be NOT_INDEXED)
  for (let i = 1; i <= 3; i++) {
    refs.push({ ref_id: `TH-${i}`, type: "thesis", author: "حسن محمود", title: `Master Thesis on Wadi Hydrology ${i}`, year: 2023 });
  }

  assert.equal(refs.length, 60);
  const res = await verifyBibliographyBatch(refs, { indexed_records: indexed });
  assert.equal(res.total, 60);
  assert.equal(res.status_counts["VERIFIED"], 30);
  assert.equal((res.status_counts["MISMATCH(year)"] || 0) + (res.status_counts["MISMATCH(author)"] || 0), 10);
  assert.equal(res.status_counts["NOT_FOUND"], 8);
  assert.equal(res.status_counts["NOT_INDEXED"], 9); // 6 regional Arabic + 3 theses
  assert.equal(res.status_counts["RETRACTED"], 3);
  assert.ok(res.results.filter(r => r.status === "NOT_INDEXED").every(r => r.is_fabricated_proof === false));
});

test("Phase 15 T5.2.7-8: N7 claim-support check and N8 reporting checklist abstention gates", () => {
  assert.equal(verifyClaimSupport("Temperature increased by 2.1°C.", { access: "UNAVAILABLE" }).status, "CANNOT_VERIFY");
  assert.equal(verifyClaimSupport("Temperature increased by 2.1°C.", { access: "ABSTRACT_ONLY", passage: "Temperature increased", locator: "abs" }).status, "PARTIALLY_SUPPORTED");
  assert.equal(verifyClaimSupport("Coastal inundation doubled across low deltas.", { access: "FULL_TEXT", passage: "Observed coastal inundation doubled across low deltas during 2010-2020.", locator: "p.12" }).status, "SUPPORTED");
  assert.equal(verifyClaimSupport("Rainfall increased by 20%.", { access: "FULL_TEXT", passage: "Rainfall decreased.", contradicts: true, locator: "p.4" }).status, "NOT_SUPPORTED");

  assert.equal(checkReportingChecklist("PRISMA_2020", null, {}).status, "SOURCE_REQUIRED");
  const spatial = checkReportingChecklist("SPATIAL_REPRODUCIBILITY", "Official Checklist v1", { crs: "EPSG:32636", spatial_resolution: "30m", data_source: "USGS", software_versions: "QGIS 4.2.3", random_seed: 42, units: "m" });
  assert.equal(spatial.status, "CHECKLIST_SATISFIED");
});
