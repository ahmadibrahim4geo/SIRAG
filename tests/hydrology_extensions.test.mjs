import test from "node:test";
import {d8Catchment} from "../scripts/hydrology_extensions.mjs";
function assert(x){if(!x)throw Error("assertion failed")}
function rejects(f){try{f();return false}catch{return true}}
test("known-catchment",()=>{const x=d8Catchment([[3,2,1]],{dx:10,dy:10,metricElevationConfirmed:true,outlets:[{id:"end",row:0,col:2}],streamThresholdCells:2});assert(x.accumulation[0].join(",")==="1,2,3"&&x.basins[0].area_m2===300&&x.stream_mask[0].join(",")==="0,1,1"&&x.terminal_cells===1)});
test("nodata-and-flat",()=>{const x=d8Catchment([[3,null,1],[3,null,1]],{dx:1,dy:1,metricElevationConfirmed:true,outlets:[{id:"a",row:0,col:2}],streamThresholdCells:2});assert(x.basins[0].contributing_cells===1&&x.accumulation[0][1]===null&&x.terminal_cells===4)});
test("outlet-and-units-refusal",()=>{const a={dx:1,dy:1,metricElevationConfirmed:true,outlets:[{id:"a",row:0,col:1}],streamThresholdCells:1};assert(rejects(()=>d8Catchment([[1,null]],a)));assert(rejects(()=>d8Catchment([[1,0]],{...a,metricElevationConfirmed:false})))});
