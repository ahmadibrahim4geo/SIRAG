import test from "node:test";
import {planarDistance,nearestNeighbors,distanceBand,giStar,fuzzyOverlay} from "../scripts/spatial_weights_extensions.mjs";
const m={metricCrsConfirmed:true};
function ok(x){if(!x)throw Error("assertion failed")}
function near(a,b){ok(Math.abs(a-b)<1e-10)}
function reject(f){try{f();return false}catch{return true}}
test("planar-known-and-crs",()=>{near(planarDistance([0,0],[3,4],m).distance_m,5);ok(reject(()=>planarDistance([0,0],[3,4],{})));ok(reject(()=>planarDistance([NaN,0],[3,4],m)))});
test("nearest-ties-and-coincidence",()=>{const r=nearestNeighbors([[0,0],[1,0],[-1,0]],m);ok(r.rows[0].neighbor_indices.join(",")==="1,2");near(r.mean_distance_m,1);ok(nearestNeighbors([[0,0],[0,0]],m).rows[0].coincident);ok(r.inference==="NOT_RUN")});
test("binary-band-and-islands",()=>{const r=distanceBand([[0,0],[1,0],[3,0]],{...m,threshold_m:1,standardization:"binary",includeSelf:false});ok(JSON.stringify(r.weights)==="[[0,1,0],[1,0,0],[0,0,0]]");ok(r.islands.join(",")==="2")});
test("row-standardization-and-self",()=>{const r=distanceBand([[0,0],[1,0],[4,0]],{...m,threshold_m:1,standardization:"row",includeSelf:true});near(r.weights[0][0],.5);near(r.weights[2][2],1);ok(r.islands[0]===2);ok(reject(()=>distanceBand([[0,0],[1,0]],{...m,threshold_m:1,standardization:"row"})))});
test("gi-star-known-and-degenerate",()=>{const w=[[1,1,0,0],[1,1,0,0],[0,0,1,1],[0,0,1,1]],r=giStar([1,1,3,3],w);near(r.rows[0].z,-Math.sqrt(3));near(r.rows[3].z,Math.sqrt(3));ok(r.inference==="NOT_RUN");ok(giStar([1,1,1,1],w).rows.every(x=>x.z===null));ok(reject(()=>giStar([1,2,3],[[0,1,1],[1,1,1],[1,1,1]])))});
test("fuzzy-operators",()=>{near(fuzzyOverlay([.2,.5],"and").value,.2);near(fuzzyOverlay([.2,.5],"or").value,.5);near(fuzzyOverlay([.2,.5],"product").value,.1);near(fuzzyOverlay([.2,.5],"sum").value,.6);near(fuzzyOverlay([.2,.5],"gamma",.5).value,Math.sqrt(.06))});
test("fuzzy-endpoints-nodata-invalid",()=>{near(fuzzyOverlay([0,1],"gamma",0).value,0);near(fuzzyOverlay([0,1],"gamma",1).value,1);ok(fuzzyOverlay([null,.5],"sum").value===null);ok(reject(()=>fuzzyOverlay([1.2],"and")));ok(reject(()=>fuzzyOverlay([.5],"gamma",2)))});
