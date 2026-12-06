import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { extractTaskContract } from "../../core/role-router/router.mjs";

test("Phase 08 §7.6: Groundwater research routes without forcing GIS or MODFLOW", () => {
  const negPrompt = "اكتب مقترح دكتوراه في المياه الجوفية وتملح الخزان الساحلي بدون GIS أو MODFLOW";
  const c1 = extractTaskContract(negPrompt);
  assert.equal(c1.domain, "groundwater_hydrogeology");
  assert.equal(c1.task_profile, "groundwater_research");
  assert.ok(c1.excluded_modules.includes("gis"));
  assert.ok(c1.excluded_modules.includes("modflow"));
  assert.ok(c1.loaded_modules.includes("groundwater-research"));

  const modPrompt = "Run MODFLOW 6 transient pumping simulation for wellfield";
  const c2 = extractTaskContract(modPrompt);
  assert.equal(c2.domain, "groundwater_hydrogeology");
  assert.equal(c2.task_profile, "groundwater_modeling");
  assert.ok(c2.loaded_modules.includes("modflow-or-authorized-alt"));

  const idx = JSON.parse(readFileSync(new URL("../../knowledge/indexes/master_indexes.json", import.meta.url), "utf8"));
  assert.equal(idx.groundwater_research_indexes.index_count, 9);
});
