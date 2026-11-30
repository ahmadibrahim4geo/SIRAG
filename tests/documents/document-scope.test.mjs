import test from "node:test";import assert from "node:assert/strict";import {sourceSupport} from "../../scripts/core.mjs";
test("abstract not evidence of full-text finding",()=>{assert.equal(sourceSupport({verified_metadata:true,access_level:"ABSTRACT_ONLY"},{requires_full_text:true,locator:"p1",evidence_summary:"x"}),"UNVERIFIED")});
