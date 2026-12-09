import test from "node:test";
import assert from "node:assert/strict";
import {validateHostRows,validateRoutes} from "../scripts/v10_host_source_evidence.mjs";
const h={host:"x",package_kind:"native",build:"PASS",package_sha256:"a".repeat(64),isolated_stdio:"PASS",tools:39,calls:11,e2e:"NOT_RUN"};
const r={provider:"x",operation:"lookup",host:"node",category:"DIRECT_ADAPTER",implementation_path:"scripts/x.mjs",source_blob_sha:"a".repeat(40),live_status:"NOT_RUN",download:false,license_terms:"UNVERIFIED"};
test("host and source evidence cannot be promoted without corresponding proofs",()=>{assert.equal(validateHostRows([h]),1);assert.throws(()=>validateHostRows([{...h,package_sha256:null}]));assert.throws(()=>validateHostRows([{...h,e2e:"PASS"}]));assert.throws(()=>validateHostRows([h,h]));assert.equal(validateRoutes([r]),1);assert.throws(()=>validateRoutes([{...r,live_status:"PASS"}]));assert.throws(()=>validateRoutes([{...r,download:true}]));assert.throws(()=>validateRoutes([r,r]));});
