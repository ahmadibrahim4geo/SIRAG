import {test} from "node:test";
import assert from "node:assert/strict";
import {verifyFixtures} from "../scripts/v10_p01_gate.mjs";
test("V10 P01 gate rejects missing or stale evidence and dependency drift",()=>assert.equal(verifyFixtures(),10));
