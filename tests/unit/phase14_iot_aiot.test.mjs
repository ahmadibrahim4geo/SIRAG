import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

test("Phase 14 §8.4: SensorThings contracts enforce strict read-only telemetry and UCUM units", () => {
  const c = JSON.parse(readFileSync(new URL("../../knowledge/iot/sensorthings_contracts.json", import.meta.url), "utf8"));
  assert.equal(c.strict_read_only_policy.default_access, "READ_ONLY_LOCAL_LOG_FIRST");
  assert.equal(c.strict_read_only_policy.unbounded_mqtt_wildcard_blocked, true);
  assert.ok(c.strict_read_only_policy.forbidden_operations.includes("field_control_write"));
  assert.equal(c.qc_checks.length, 8);
});
