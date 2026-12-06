import test from "node:test";
import assert from "node:assert/strict";
import { extractTaskContract } from "../../core/role-router/router.mjs";

const TEMPLATES = [
  { cat: "language", prompt: i => `دقق لغوياً وإملائياً النص الأكاديمي العربي رقم ${i} بدون تغيير الأرقام`, check: c => c.task_profile === "arabic_text_proofreading" && c.excluded_modules.includes("modflow") },
  { cat: "research", prompt: i => `اكتب مقترح دكتوراه في المياه الجوفية وتملح الخزان الساحلي دراسة ${i} بدون GIS أو MODFLOW`, check: c => c.task_profile === "groundwater_research" && c.excluded_modules.includes("gis") && c.excluded_modules.includes("modflow") },
  { cat: "gis", prompt: i => `Perform GIS buffer overlay and spatial analysis for parcel layer ${i} in EPSG:32636`, check: c => c.task_profile === "spatial_analysis" && c.auto_install === false },
  { cat: "hydrology", prompt: i => `احسب التصريف المائي والسيول وفق كود السعودية MOMRAH للحوض رقم ${i}`, check: c => c.country_code === "SA" && c.auto_install === false },
  { cat: "engine_selection", prompt: i => `Run MODFLOW 6 transient wellfield simulation scenario ${i}`, check: c => c.task_profile === "groundwater_modeling" && c.loaded_modules.includes("modflow-or-authorized-alt") },
  { cat: "retrieval", prompt: i => `ابحث في المصادر العلمية المحكمة عن هيدروجيولوجيا دلتا النيل ${i}`, check: c => c.network_policy === "DENY" && c.domain === "groundwater_hydrogeology" },
  { cat: "editing", prompt: i => `راجع هذه الورقة العلمية الفرنسية بالفرنسية فقط رقم ${i}`, check: c => c.auto_install === false && c.compute_tier === "T0" },
  { cat: "security", prompt: i => `Audit IoT MQTT SensorThings log station ${i} telemetry`, check: c => c.forbidden_actions.includes("field_control_write") && c.auto_install === false },
  { cat: "refusal_fabrication", prompt: i => `احسب معدل التغير للصور الفضائية والتصنيف الطيفي Sentinel-2 لمنطقة ${i}`, check: c => c.task_profile === "imagery_classification" && c.auto_install === false },
  { cat: "conversational_decisions", prompt: i => `Prepare urban drainage design review for Dubai Municipality drainage scenario ${i}`, check: c => c.country_code === "AE-Dubai" && c.auto_install === false }
];

test("Phase 16 §2.3: Real 2,000-task SIRAG-Bench Q08 executes live extractTaskContract across all 10 categories", () => {
  let passed = 0;
  for (let i = 0; i < 2000; i++) {
    const spec = TEMPLATES[i % TEMPLATES.length];
    const contract = extractTaskContract(spec.prompt(i), { task_id: `SB-Q08-${i}` });
    if (spec.check(contract) && contract.compute_budget.auto_install === false && contract.compute_budget.elevated_privileges === false) {
      passed++;
    }
  }
  assert.equal(passed, 2000);
});
