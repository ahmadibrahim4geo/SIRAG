import {test} from "node:test";
import assert from "node:assert/strict";
import {verifyFixtures} from "../scripts/v10_traceability_audit.mjs";
test("V10 traceability and rights fail-closed fixtures",()=>assert.equal(verifyFixtures(),9));
