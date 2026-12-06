import test from "node:test";
import assert from "node:assert/strict";
import { safeEquation } from "../../scripts/equations.mjs";

test("Phase 10 §6.1-6.6: Rational, NRCS-CN, and NSE equations validate hydrology physics & traps", () => {
  const rat = safeEquation("rational-peak-discharge", { c_runoff: 0.6, intensity_mm_hr: 50, area_km2: 1.5 });
  assert.ok(Math.abs(rat.value - 12.5) < 1e-9);
  assert.throws(() => safeEquation("rational-peak-discharge", { c_runoff: 75, intensity_mm_hr: 50, area_km2: 1.5 }), /HYD-02/);

  const ratBig = safeEquation("rational-peak-discharge", { c_runoff: 0.5, intensity_mm_hr: 40, area_km2: 8.0 });
  assert.match(ratBig.warning, /> 2 km²/);

  const cn = safeEquation("nrcs-cn-runoff-depth", { precip_mm: 80, curve_number: 75, ia_ratio: 0.2 });
  assert.ok(Math.abs(cn.value - 26.9222) < 0.05);
  assert.match(cn.warning, /AMC/);

  const nseBad = safeEquation("hydrologic-nse", { observed: [10, 20, 30, 40], simulated: [25, 45, 65, 85] });
  assert.ok(nseBad.value < 0.5);
  assert.match(nseBad.warning, /HYD-03/);
});
