import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";
import { canonicalLanguage, localeContract } from "../../scripts/multilingual.mjs";

const ROOT = process.cwd();

test("Phase 05 §9.1: Language capability matrix covers all 8 groups and localeContract enforces RTL/LTR isolation", () => {
  const mat = JSON.parse(readFileSync(path.join(ROOT, "knowledge/translation/language_capability_matrix.json"), "utf8"));
  assert.equal(mat.groups.length, 8);
  for (const g of mat.groups) {
    assert.equal(g.states.routable, true);
    assert.equal(g.states.human_reviewed, false);
    assert.equal(g.states.independently_accepted, false);
  }
  const fa = localeContract({ output_language: "fa-IR" });
  assert.equal(fa.text_direction, "rtl");
  assert.deepEqual(fa.review_routes, ["academic-translation"]); // NOT arabic-proofreading!

  const zh = localeContract({ output_language: "zh-Hant" });
  assert.equal(zh.text_direction, "ltr");
  assert.equal(canonicalLanguage("und"), "und");
});
