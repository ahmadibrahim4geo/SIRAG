import test from "node:test";
import assert from "node:assert/strict";
import {parseCsv,findCatalog} from "../scripts/catalog.mjs";
const fixture="Source Name,Description,Category,Coverage,Original URL,Updated URL,License Type,Last Checked\r\n\"مصدر\",\"مناخ, أمطار\",Climate,Egypt,https://example.invalid,https://example.invalid,Unknown,2020\r\n";
test("Arabic quoted CSV and unverified status",()=>{const x=findCatalog(parseCsv(fixture),"مناخ Egypt");assert.equal(x.length,1);assert.equal(x[0].source_name,"مصدر");assert.equal(x[0].live_access,"UNVERIFIED");assert.equal(x[0].download_performed,false)});
test("Malformed CSV fails closed",()=>assert.throws(()=>parseCsv('a,b\n"x,2')));
