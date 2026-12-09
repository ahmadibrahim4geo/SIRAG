import test from "node:test";
import assert from "node:assert/strict";
import {inspectRightsEvidence} from "../scripts/v10_rights_evidence.mjs";
test("declared source license and present evidence never grant distribution rights",()=>{const s={source_id:"x",evidence_path:"LICENSE",redistribution_allowed:true};const r=inspectRightsEvidence([s],[{source_id:"x"}],new Set(["LICENSE"]),["LICENSE"])[0];assert.equal(r.evidence_path_exists,true);assert.equal(r.evidence_in_bundle,true);assert.equal(r.attribution_record_present,true);assert.equal(r.new_redistribution_authorized,false);assert.equal(inspectRightsEvidence([{...s,evidence_path:"missing"}],[],new Set(),[])[0].evidence_path_exists,false);assert.throws(()=>inspectRightsEvidence([s,s],[],new Set(),[]));});
