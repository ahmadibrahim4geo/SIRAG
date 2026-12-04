import test from "node:test";
import assert from "node:assert/strict";
import {inspectGeoJSON,renderPointMap,guardArchiveNames,checkDelivery} from "../scripts/geoqa.mjs";
import {resolveRoute,routing} from "../core/role-router/router.mjs";
const fixture={"type":"FeatureCollection","features":[{"type":"Feature","properties":{"name":"نقطة"},"geometry":{"type":"Point","coordinates":[30,29]}},{"type":"Feature","properties":{"name":"B"},"geometry":{"type":"Point","coordinates":[31,30]}}]};
const spec={"crs":"EPSG:4326","title":"Synthetic & sample points","source":"Synthetic fixture, not observed locations","units":"Sample point","extent":[29,28,32,31]};
test("route scope",()=>{assert.deepEqual(resolveRoute("proofreading","ar"),["arabic-proofreading"]);assert.equal(Object.keys(routing).length,30)});
test("GeoJSON extent and unknown CRS",()=>{assert.deepEqual(inspectGeoJSON(fixture,"EPSG:4326").extent,[30,29,31,30]);assert.equal(inspectGeoJSON(fixture,null).crs,null)});
test("SVG two features and escaped title",()=>{const svg=renderPointMap(fixture.features.map(f=>({name:f.properties.name,coordinates:f.geometry.coordinates})),spec);assert.equal(svg.match(/<circle /g).length,2);assert.ok(svg.includes("Synthetic &amp; sample"))});
test("archive traversal",()=>assert.throws(()=>guardArchiveNames(["../evil"])));
test("delivery guard",()=>assert.equal(checkDelivery([{artifact_id:"a",status:"PASS",path:"a"}])[0].status,"UNVERIFIED"));

test("multilingual proofreading routing",()=>{assert.deepEqual(resolveRoute("proofreading","ar-EG"),["arabic-proofreading"]);assert.deepEqual(resolveRoute("proofreading","en-GB"),["english-proofreading"]);assert.deepEqual(resolveRoute("proofreading","fr-FR"),["academic-translation"]);assert.deepEqual(resolveRoute("proofreading","zh-Hant"),["academic-translation"])});
