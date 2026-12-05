import test from "node:test";
import assert from "node:assert/strict";
import { catalogCandidates } from "../../scripts/geodata_discovery.mjs";

test("V4 domain discovery routes all DP-01..DP-10 & geology sources while keeping UNVERIFIED compliance", () => {
  const queries = [
    ["جيولوجيا طباقية معادن", "macrostrat-v2"],
    ["مصر ثروة معدنية خرائط جيولوجية", "emra-egypt"],
    ["جغرافيا طبية وبائيات مستشفيات", "healthsites-io"],
    ["agriculture crops phenology", "faostat"],
    ["marine unclos maritime boundaries", "marine-regions"],
    ["biodiversity species gbif", "gbif"],
    ["طاقة شمسية رياح اقتصاد", "global-solar-atlas"],
    ["جغرافيا تاريخية hgis pleiades", "pleiades-hgis"],
    ["تراث عالمي اثار سياحة", "unesco-whc"],
    ["جليد كرايوسفير snow permafrost", "nsidc-cryosphere"],
  ];

  for (const [q, expectedId] of queries) {
    const res = catalogCandidates(q, 20);
    assert.ok(
      res.records.some((r) => r.id === expectedId),
      `Expected ${expectedId} for query '${q}', got ${res.records.map((r) => r.id).join(", ")}`
    );
    assert.ok(
      res.records.every((r) => r.access === "UNVERIFIED" && r.rights === "UNVERIFIED"),
      "All catalog candidates must preserve UNVERIFIED live-rights discipline"
    );
  }

  const protectedRes = catalogCandidates("محميات طبيعية wdpa", 15);
  const wdpa = protectedRes.records.find((r) => r.id === "wdpa-quarantined");
  assert.ok(wdpa && wdpa.access_tier === "PAID_RESTRICTED" && wdpa.note.includes("BLOCKED_MIT_REDISTRIBUTION"));
});
