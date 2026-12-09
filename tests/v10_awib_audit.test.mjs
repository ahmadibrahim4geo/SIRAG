import {test} from "node:test";
import assert from "node:assert/strict";
import {verifyFixtures} from "../scripts/v10_awib_audit.mjs";
test("V10 AWIB counts, unknowns and source linkage",()=>assert.equal(verifyFixtures(),10));
