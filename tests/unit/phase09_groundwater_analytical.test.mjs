import test from "node:test";
import assert from "node:assert/strict";
import { safeEquation } from "../../scripts/equations.mjs";

test("Phase 09 §7.1-7.5: Analytical groundwater equations match Theis/Cooper-Jacob/Thiem/CBE/SAR/Ghyben-Herzberg oracles", () => {
  const th = safeEquation("theis-well-drawdown", { Q_m3_day: 1000, T_m2_day: 200, S: 2e-4, r_m: 50, t_day: 2.0 });
  assert.ok(Math.abs(th.value - 2.9818) < 0.02);

  const thEarly = safeEquation("theis-well-drawdown", { Q_m3_day: 1000, T_m2_day: 200, S: 0.1, r_m: 50, t_day: 0.01 });
  assert.match(thEarly.warning, /u=.*> 0.05/i);

  const cj = safeEquation("cooper-jacob-transmissivity", { Q_m3_day: 1000, delta_s_m: 0.916, logarithm_base: "log10" });
  assert.ok(cj.value > 199 && cj.value < 201);

  const thiem = safeEquation("thiem-confined-transmissivity", { Q_m3_day: 500, r1_m: 10, r2_m: 100, h1_m: 18, h2_m: 20 });
  assert.ok(Math.abs(thiem.value - 91.617) < 0.05);

  const cbe = safeEquation("hydrochemical-cbe-percent", { sum_cations_meq: 6.2, sum_anions_meq: 6.2 });
  assert.equal(cbe.value, 0);
  const cbeBad = safeEquation("hydrochemical-cbe-percent", { sum_cations_meq: 10, sum_anions_meq: 6 });
  assert.match(cbeBad.warning, /REJECT_UNBALANCED_LAB/);

  const sar = safeEquation("sodium-adsorption-ratio-sar", { na_meq: 3, ca_meq: 2, mg_meq: 1 });
  assert.ok(Math.abs(sar.value - (3 / Math.sqrt(1.5))) < 1e-9);

  const gh = safeEquation("ghyben-herzberg-interface-depth", { water_table_elev_m_msl: 2.0 });
  assert.equal(gh.value, 80.0);
  assert.match(gh.warning, /sharp-interface/i);
});
