import test from "node:test";
import {numeric,describe,pearson,inferentialDesign,terrainCell,topsis,overlaySensitivity,spectralIndex,spatialValidation,validationErrors} from "../scripts/analysis_extensions.mjs";
function assert(x){if(!x)throw Error("assertion failed")}
function rejects(f){try{f();return false}catch{return true}}
test("descriptive-weighted",()=>{const x=describe([200,125,60,15],[1,1,1,1]);assert(x.range===185&&x.mean===100&&x.median===92.5&&x.weighted_mean===100);assert(rejects(()=>describe([1,2],[0,0])))});
test("correlation-known",()=>{const x=pearson([1,2,3],[2,4,6]);assert(Math.abs(x.r-1)<1e-12&&x.slope===2);assert(rejects(()=>pearson([1,1,1],[1,2,3])))});
test("inferential-gate",()=>{const x=inferentialDesign({design:"two-independent",sampleSize:20,independent:true,normality:true,spatialDependence:true,temporalDependence:false});assert(x.status==="REVIEW_REQUIRED"&&!x.test_executed)});
test("terrain-aspect",()=>{const x=terrainCell([[0,1,2],[0,1,2],[0,1,2]],1,1,{azimuth:270,altitude:45});assert(Math.abs(x.slope_degrees-45)<1e-10&&x.aspect_degrees===270&&x.tpi===0&&x.hillshade===255);assert(terrainCell([[0,0,0],[0,0,0],[0,0,0]],1,1).aspect_degrees===null)});
test("topsis",()=>{const x=topsis([{id:"a",values:[10,1]},{id:"b",values:[1,10]}],[.5,.5],["benefit","cost"]);assert(x.results[0].id==="a"&&x.results[0].score===1&&x.results[1].score===0)});
test("sensitivity",()=>{const x=overlaySensitivity([1,0],[{id:"a",weights:[.2,.8]},{id:"b",weights:[.8,.2]}]);assert(x.min===.2&&x.max===.8)});
test("spectral",()=>{assert(Math.abs(spectralIndex("NDVI",{nir:.6,red:.2})-.5)<1e-12);assert(spectralIndex("NDMI",{nir:.5,swir1:null})===null);assert(rejects(()=>spectralIndex("NDWI",{nir:.2,green:.4})));assert(rejects(()=>spectralIndex("NBR",{nir:.5})));assert(spectralIndex("NDSI",{green:0,swir1:0})===null)});
test("spatial-leakage",()=>{assert(spatialValidation([{id:"a",block:"A",partition:"train"},{id:"b",block:"A",partition:"test"}]).status==="BLOCKED");assert(spatialValidation([{id:"a",block:"A",partition:"train"},{id:"b",block:"B",partition:"test"}]).status==="BLOCK_SEPARATION_ONLY")});
test("validation-errors",()=>{const x=validationErrors([1,2],[2,1]);assert(x.bias===0&&x.rmse===1&&x.mae===1&&x.r_squared===-3)});
