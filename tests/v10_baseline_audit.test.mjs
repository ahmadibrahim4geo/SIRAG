import { test } from "node:test";
import assert from "node:assert/strict";
import { verifyFixtures } from "../scripts/v10_baseline_audit.mjs";
test("V10 audit accounting: 12 positive, negative and integrity assertions", () => { assert.equal(verifyFixtures(), 12); });
