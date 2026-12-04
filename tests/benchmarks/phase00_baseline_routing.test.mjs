import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolveRoute, routing } from "../../core/role-router/router.mjs";
import { startSession, setAcademicProduct, academicProductionHandoff, manuscriptReviewHandoff } from "../../core/role-router/advisory-session.mjs";
import { academicProductRoute, academicBoard } from "../../core/role-router/academic-product.mjs";

const baseline120 = JSON.parse(readFileSync(new URL("../fixtures/routing-baseline-120.json", import.meta.url), "utf8"));

test("T5.0.5 Phase 00 baseline: 120-prompt dataset integrity and pre-NL-router baseline measurement", () => {
  assert.equal(baseline120.cases.length, 120);
  const ids = new Set(baseline120.cases.map(c => c.id));
  assert.equal(ids.size, 120);
  const locales = new Set(baseline120.cases.map(c => c.locale));
  assert.deepEqual([...locales].sort(), ["ar", "ar-EG", "ar-en", "en"]);

  // Verify every expected_mode exists in current 29-mode router
  for (const c of baseline120.cases) {
    assert.ok(Object.hasOwn(routing, c.expected_mode), `Unknown expected_mode ${c.expected_mode} for ${c.id}`);
    const skills = resolveRoute(c.expected_mode, c.locale === "ar-en" ? "ar" : c.locale);
    assert.ok(skills.length >= 1);
  }

  // Honest Phase 00 baseline measurement: the pre-Phase-12 router only accepts exact mode IDs
  // (no natural-language intake classifier yet). Measure exact-match baseline = 0/120 natural prompts.
  const exactNaturalHits = baseline120.cases.filter(c => Object.hasOwn(routing, c.prompt)).length;
  assert.equal(exactNaturalHits, 0);
});

test("T5.0.5 Phase 00 baseline: 12 structured behavioral scenarios (6 R + 6 P)", () => {
  const denyContract = {
    task_id: "t505-base",
    allowed_actions: ["read", "analyze", "draft", "create_output", "create_copy"],
    forbidden_actions: ["publish"],
    network_policy: "DENY",
    data_policy: "LOCAL_ONLY"
  };
  const sha = "a".repeat(64);
  const doc = { id: "doc-1", sha256: sha, title: "مسودة" };

  // 6 R-mode scenarios
  const rScenarios = [
    { id: "R1", categories: ["spelling", "grammar", "science", "structure", "sources"], locations: ["paragraph:0"], mode: "review-only", work: "review" },
    { id: "R2", categories: ["spelling", "grammar"], locations: ["paragraph:0"], mode: "edit", work: "edit" },
    { id: "R3", categories: ["sources", "claims"], locations: ["paragraph:1"], mode: "review-only", work: "review" },
    { id: "R4", categories: ["contradiction", "statistics"], locations: ["paragraph:2"], mode: "review-only", work: "review" },
    { id: "R5", categories: ["science", "methodology"], locations: ["paragraph:0"], mode: "review-only", work: "review" },
    { id: "R6", categories: ["formatting", "numbering"], locations: ["paragraph:0"], mode: "edit", work: "edit" }
  ];
  for (const r of rScenarios) {
    const s = startSession({
      id: r.id,
      contract: denyContract,
      mode: r.mode,
      categories: r.categories,
      entry: "manuscript",
      document: doc,
      locations: r.locations,
      product: { kind: "research-paper", work: r.work, extent: "part" }
    });
    const board = academicBoard(s, s.academic_product);
    assert.ok(board.some(role => role.id === "director"));
    const handoff = manuscriptReviewHandoff(s, { source_path: "sample.docx", mode: "audit", expected_sha256: sha }, ["spelling", "grammar", "punctuation", "style", "sources", "claims", "contradiction", "statistics", "science", "methodology", "formatting", "numbering"]);
    assert.equal(handoff.expected_sha256, sha);
  }

  // 6 P-mode scenarios
  const outline = [{ id: "sec-1", title: "المقدمة", level: 1 }];
  const pScenarios = [
    { id: "P1", kind: "research-proposal", categories: ["idea", "methodology"] },
    { id: "P2", kind: "source-report", categories: ["discovery", "sources"] },
    { id: "P3", kind: "scientific-report", categories: ["science", "data", "maps"] },
    { id: "P4", kind: "thesis-chapter", categories: ["science", "sources"] },
    { id: "P5", kind: "research-paper", categories: ["idea", "statistics", "charts"] },
    { id: "P6", kind: "source-table", categories: ["discovery"] }
  ];
  for (const p of pScenarios) {
    const s = startSession({
      id: p.id,
      contract: denyContract,
      mode: "create",
      categories: p.categories,
      entry: "idea",
      product: {
        kind: p.kind,
        work: "create",
        extent: "whole",
        outline: p.kind.startsWith("source-") ? undefined : { sections: outline, source_sha256: sha }
      }
    });
    const route = academicProductRoute(s.academic_product, "ar");
    assert.ok(route.stages.length >= 3);
    if (!p.kind.startsWith("source-")) {
      const docxSpec = academicProductionHandoff(s, { operation: "docx", spec: { genre: p.kind, title: "اختبار", approved_outline: outline } });
      assert.equal(docxSpec.genre, p.kind);
    }
  }
});
