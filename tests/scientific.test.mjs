import test from "node:test";
import {finiteArray,idw,moranI,slopeHorn,normalizedDifference,temporalChange,confusionMatrix,overlayGrid,linearTrend} from "../scripts/scientific.mjs";
function check(x){if(!x)throw Error("Assertion failed")}
test("idw",()=>check(idw([{xy:[0,0],value:10},{xy:[2,0],value:20}],[1,0])===15));
test("moran",()=>check(moranI([1,2],[[0,1],[1,0]]).statistic===-1));
test("slope",()=>check(Math.abs(slopeHorn([[0,1,2],[0,1,2],[0,1,2]],1,1).degrees-45)<1e-10));
test("spectral",()=>check(Math.abs(normalizedDifference(.6,.2)-.5)<1e-12&&normalizedDifference(0,0)===null));
test("change",()=>check(temporalChange(0,2).percent===null&&temporalChange(10,15).percent===50));
test("confusion",()=>check(confusionMatrix(["a","b","a"],["a","b","b"],["a","b"]).overall_accuracy===2/3));
test("grid-overlay",()=>check(JSON.stringify(overlayGrid([[[2,null]],[[4,6]]],[.5,.5]))==="[[3,null]]"));
test("trend",()=>check(linearTrend([1,2,3],[2,4,6]).slope===2));
