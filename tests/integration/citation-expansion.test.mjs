import test from "node:test";
import assert from "node:assert/strict";
import {
  buildLocalReadingMap,
  expandCitationNetworkBounded,
  inferReferenceRole,
} from "../../scripts/citation_expansion.mjs";

test("S2 local reading map preserves multi-path shared references, prevents cycles, and reports exact coverage", () => {
  // A and B cite C; D cites A; A and B also form a cycle A -> B -> A; Arabic thesis has university_repo without DOI
  const works = [
    {
      id: "A",
      doi: "10.1000/paper-a",
      title: "Urban Heat Islands in Greater Cairo",
      year: 2024,
      references: ["C", "B", "THESIS_AR"],
      reference_roles: {
        C: { citation_context_kind: "table_row", table_kind: "results", locator: "Table 2" },
        THESIS_AR: { citation_context_kind: "related_work", topic_overlap: 0.4, locator: "Section 2" },
      },
      verification_status: "VERIFIED_METADATA",
    },
    {
      id: "B",
      doi: "10.1000/paper-b",
      title: "Surface vs Air Temperature in Nile Delta",
      year: 2024,
      references: ["C", "A"],
      reference_roles: { C: { citation_context_kind: "comparison_sentence", sentence: "Compared with C, our model improves RMSE." } },
    },
    {
      id: "C",
      doi: "10.1000/paper-c",
      title: "ERA5 Reanalysis Validation Across Egypt",
      year: 2021,
      references: [],
      code_repo: { url: "https://github.com/example/era5-egypt", verified: true, stars: 45, docs_score: 4 },
    },
    {
      id: "D",
      doi: "10.1000/paper-d",
      title: "Follow-up Evaluation of Cairo Urban Heat",
      year: 2025,
      months_old: 6,
      citations: 12,
      references: ["A"],
    },
    {
      id: "THESIS_AR",
      title: "الجزر الحرارية في إقليم القاهرة الكبرى",
      year: 2022,
      university_repo: "https://eulc.edu.eg/thesis/12345",
      language: "ar",
      references: [],
    },
  ];

  const map = buildLocalReadingMap({ seeds: ["A", "B"], works, profile: "academic_geo_arabic" });
  assert.equal(map.coverage.seed_reference_lists_inspected, 2);
  assert.equal(map.coverage.seeds_total, 2);

  // C appears ONCE in A1 with TWO distinct discovery paths (from A and B)
  const cEntries = map.reading_map.A1_compared_and_backward.filter(x => x.id === "C");
  assert.equal(cEntries.length, 1);
  assert.equal(cEntries[0].path_count, 2);
  assert.equal(cEntries[0].role, "baseline");

  // D appears in follow-ups B
  assert.equal(map.reading_map.B_follow_ups.some(x => x.id === "D"), true);

  // Arabic non-DOI thesis preserved with university_repo
  const arThesis = map.reading_map.A1_compared_and_backward.find(x => x.id === "THESIS_AR");
  assert.ok(arThesis);
  assert.equal(arThesis.university_repo, "https://eulc.edu.eg/thesis/12345");
  assert.equal(arThesis.doi, null);

  // Code link reported as metadata only (never executed)
  assert.equal(map.code_links.length, 1);
  assert.equal(map.code_links[0].executed, false);
});

test("S2 reports partial seed coverage when a seed lacks reference list and flags title-only duplicates", () => {
  const works = [
    { id: "A", title: "Delta NDVI Study", year: 2024, references: ["C"] },
    { id: "B", title: "Delta NDVI Study", year: 2024 }, // missing references AND same title without DOI
    { id: "C", title: "Baseline Sensor Study", year: 2020, references: [] },
  ];
  const map = buildLocalReadingMap({ seeds: ["A", "B"], works });
  assert.equal(map.coverage.seed_reference_lists_inspected, 1);
  assert.deepEqual(map.coverage.seeds_missing_reference_lists, ["B"]);
  assert.match(map.coverage.coverage_statement, /1 of 2/);
  assert.equal(map.ambiguous_matches.length, 1);
  assert.equal(map.ambiguous_matches[0].status, "REVIEW_REQUIRED");
  assert.equal(inferReferenceRole({ sentence: "We use ERA5 as a backbone", citation_context_kind: "comparison_sentence" }), "background");
});

test("S3 bounded OpenAlex expansion enforces network gate, request budget, resume without duplicates, and partial 429 handling", async () => {
  // Blocked without approval
  const blocked = await expandCitationNetworkBounded({
    seeds: [{ id: "oa:W1", openalex_id: "W1", title: "Seed 1" }],
    contract: { network_policy: "DENY", action_approvals: [], query_contains_private_data: false },
    fetcher: async () => { throw new Error("must not call network"); },
  });
  assert.equal(blocked.status, "BLOCKED");
  assert.equal(blocked.requests_used, 0);

  // Authorized run with 429 on forward direction -> partial explained map + clean resume
  const contract = { network_policy: "ALLOW", action_approvals: ["network"], query_contains_private_data: false };
  const calls = [];
  const fetcher1 = async (url) => {
    calls.push(url);
    if (url.includes("/works/W1")) {
      return { ok: true, status: 200, json: async () => ({ id: "https://openalex.org/W1", referenced_works: ["https://openalex.org/W10", "https://openalex.org/W11"] }) };
    }
    return { ok: false, status: 429, json: async () => ({}) };
  };
  const first = await expandCitationNetworkBounded({
    seeds: [{ id: "oa:W1", openalex_id: "W1", title: "Seed 1" }],
    contract,
    fetcher: fetcher1,
    max_requests: 5,
  });
  assert.equal(first.status, "PARTIAL");
  assert.equal(first.budget.requests_used, 2);
  assert.deepEqual(first.resume_state.completed_keys, ["W1:backward"]);
  assert.equal(first.errors.some(e => e.kind === "RATE_LIMITED_429"), true);

  // Resume skips W1:backward and only calls forward
  const resumeCalls = [];
  const fetcher2 = async (url) => {
    resumeCalls.push(url);
    return {
      ok: true,
      status: 200,
      json: async () => ({ results: [{ id: "https://openalex.org/W99", title: "Citing Study", publication_year: 2025, cited_by_count: 5 }] }),
    };
  };
  const resumed = await expandCitationNetworkBounded({
    seeds: [{ id: "oa:W1", openalex_id: "W1", title: "Seed 1" }],
    contract,
    fetcher: fetcher2,
    resume_state: first.resume_state,
    max_requests: 5,
  });
  assert.equal(resumeCalls.length, 1);
  assert.match(resumeCalls[0], /filter=cites:W1/);
  assert.equal(resumed.status, "COMPLETE_WITHIN_BUDGET");
  assert.deepEqual(resumed.resume_state.completed_keys, ["W1:backward", "W1:forward"]);
});
