import {test} from "node:test";
import assert from "node:assert/strict";
import {verifyFixtures} from "../scripts/v10_claims_audit.mjs";
test("V10 canonical claim and taxonomy validation",()=>assert.equal(verifyFixtures(),10));
