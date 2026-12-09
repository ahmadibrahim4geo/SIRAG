import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {deriveRegistry,validateRoleLinks,renderRegistrySummary} from "../scripts/v10_canonical_registry.mjs";
test("role crosswalk covers existing board and validates canonical IDs",()=>{const r=deriveRegistry();assert.equal(r.role_links.length,16);assert.throws(()=>validateRoleLinks(r.role_links.slice(1),r,()=>true));const bad=structuredClone(r.role_links);bad[0].mcp_candidate_ids.push("unknown");assert.throws(()=>validateRoleLinks(bad,r,()=>true));assert.throws(()=>validateRoleLinks(r.role_links,r,()=>false));assert.equal(readFileSync("docs/V10_CAPABILITY_REGISTRY.md","utf8"),renderRegistrySummary(r));});
