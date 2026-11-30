import test from "node:test";
import {networkCosts,weakComponents,quadratCounts,localMoran,serviceCoverage} from "../scripts/spatial_services.mjs";
function assert(x){if(!x)throw Error("assertion failed")}
function rejects(f){try{f();return false}catch{return true}}
test("od-directed",()=>{const x=networkCosts(["A","B","C"],[["A","B",2],["B","C",3]],["A","C"],["A","C"],{unit:"m"});assert(x.matrix[0].destinations[1].cost===5&&x.matrix[1].destinations[0].status==="UNREACHABLE");assert(networkCosts(["A","B"],[["A","B",5]],["A"],["B"],{unit:"m",cutoff:4}).matrix[0].destinations[0].status==="NOT_REACHED_WITHIN_CUTOFF");assert(rejects(()=>networkCosts(["A"],[["A","B",1]],["A"],["A"],{unit:"m"})))});
test("connectivity",()=>{const x=weakComponents(["a","b","c","d"],[["a","b"],["c","c"]]);assert(x.component_count===3&&x.isolates.join(",")==="c,d"&&x.degree[0].distinct_neighbors===1)});
test("quadrat-boundary",()=>{const x=quadratCounts([[0,0],[1,1],[1.5,1.5],[2,1],[-.1,0]],{xmin:0,ymin:0,width:1,height:1,cols:2,rows:2,metricCrsConfirmed:true});assert(x.inside===3&&x.outside===2&&x.counts[1][1]===2&&x.cell_area_m2===1)});
test("local-moran",()=>{const x=localMoran([1,1,3,3],[[0,1,0,0],[1,0,0,0],[0,0,0,1],[0,0,1,0]]);assert(x.results.every(y=>y.statistic===1)&&x.results[0].quadrant==="LL"&&x.results[2].quadrant==="HH"&&x.inference==="NOT_RUN")});
test("service-coverage",()=>{const x=serviceCoverage([{id:"A",population:60,cost:3},{id:"B",population:20,cost:7},{id:"C",population:20,cost:null}],{unit:"m",threshold:5});assert(x.covered_share===.6&&x.unknown_or_unreachable_population===20&&x.outside_threshold_population===20)});
