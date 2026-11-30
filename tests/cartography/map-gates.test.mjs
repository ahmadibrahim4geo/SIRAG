import test from "node:test";import assert from "node:assert/strict";import {styleCompatibility} from "../../scripts/quality_extensions.mjs";
test("stylx not native ArcMap",()=>{assert.equal(styleCompatibility("stylx","arcmap").status,"INCOMPATIBLE_NATIVE");assert.equal(styleCompatibility("qml","qgis").status,"CANDIDATE_NATIVE_FORMAT")});
