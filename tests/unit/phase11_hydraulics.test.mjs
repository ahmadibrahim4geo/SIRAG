import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { safeEquation } from "../../scripts/equations.mjs";

test("Phase 11 §6.3-6.6: Country codes, Manning, Froude, and HGL surcharge math verified", () => {
  const cp = JSON.parse(readFileSync(new URL("../../knowledge/hydraulics/country_profiles.json", import.meta.url), "utf8"));
  assert.equal(cp.profiles.length, 9);
  assert.equal(cp.silent_default_prohibited, true);

  const vel = safeEquation("manning-open-channel-velocity", { hydraulic_radius_m: 0.5, bed_slope: 0.004, manning_n: 0.015 });
  assert.ok(Math.abs(vel.value - 2.6584) < 0.01);

  const fr = safeEquation("froude-number-open-channel", { velocity_m_s: 2.6584, hydraulic_depth_m: 0.8 });
  assert.ok(fr.value < 0.98);
  assert.match(fr.warning, /SUBCRITICAL/);

  const sur = safeEquation("pipe-hgl-surcharge-margin", { crown_elev_m: 12.0, hgl_elev_m: 12.35 });
  assert.ok(sur.value < 0);
  assert.match(sur.warning, /pressure surcharge/i);
});
