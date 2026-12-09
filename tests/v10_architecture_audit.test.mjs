import {test} from "node:test";
import assert from "node:assert/strict";
import {verifyFixtures} from "../scripts/v10_architecture_audit.mjs";
test("V10 reuse and relative path audit fixtures",()=>assert.equal(verifyFixtures(),7));
