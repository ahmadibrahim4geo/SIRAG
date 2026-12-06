import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";

const ROOT = process.cwd();

test("Phase 03 §4/§11: Master indexes, GeoLex summary & R01-R60 source registry are synchronized", () => {
  const summary = JSON.parse(readFileSync(path.join(ROOT, "knowledge/geolex/summary.json"), "utf8"));
  const master = JSON.parse(readFileSync(path.join(ROOT, "knowledge/indexes/master_indexes.json"), "utf8"));
  assert.ok(summary.total_unique_concepts >= 20225);
  assert.ok(summary.concepts_jsonl_size_mb < 20);
  assert.equal(master.facets.by_concept.total_unique_concepts, summary.total_unique_concepts);
  assert.equal(master.facets.by_acronym.count, summary.acronyms_count);
  assert.ok(master.facets.by_source_with_update_date.r_sources.length === 60);
});
