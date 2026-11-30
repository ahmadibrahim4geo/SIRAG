import test from "node:test";
import {normalizeDoi,normalizeText,verifyReference,matchCitations,screenStudies,protectFacts,applyScopedEdits,haversine,nearestDirect,ndvi,rasterAlign,mapRepresentation,classify,safeCsvCell,checkReadiness,reviewRecommendation,validateWeightsMatrix} from "../scripts/research.mjs";
function assert(x){if(!x)throw Error("assertion failed")}
function rejects(f){try{f();return false}catch{return true}}
test("doi-identity",()=>{assert(normalizeDoi("https://doi.org/10.1234/ABC")==="10.1234/abc"&&normalizeDoi("wrong")===null);const rec={DOI:"10.1234/abc",title:["Other"],author:[{family:"A"}],issued:{"date-parts":[[2021]]}};assert(verifyReference({doi:"10.1234/abc",title:"Expected",year:2021,family:"A"},rec).status==="MISMATCH");assert(verifyReference({title:"Other",year:2021,family:"A"},rec).claim_support==="UNVERIFIED")});
test("citation-matching",()=>{const x=matchCitations(["Ali 2020","K 2021"],["Ali 2020","Ali 2020","B 2019"]);assert(x.missing[0]==="k 2021"&&x.unused[0]==="b 2019"&&x.duplicate.length===1)});
test("screening-accounting",()=>{const x=screenStudies([{id:"a",doi:"10.1234/x",decision:"include"},{id:"b",doi:"10.1234/x",decision:"include"},{id:"c",decision:"exclude",reason:"not geography"},{id:"d"}]);assert(x.accounted===4&&x.included.length===1&&x.excluded.length===2&&x.pending.length===1)});
test("scoped-arabic-edit",()=>{const s="بإرتفاع 20 مم";assert(applyScopedEdits(s,[{start:0,end:7,original:"بإرتفاع",replacement:"بارتفاع",category:"spelling"}],"spelling")==="بارتفاع 20 مم");assert(rejects(()=>applyScopedEdits(s,[{start:8,end:10,original:"20",replacement:"30",category:"spelling"}],"spelling")))});
test("geographic-distance",()=>{assert(Math.abs(haversine([0,0],[1,0])-111195)<1);assert(nearestDirect([{id:"v",coordinates:[0,0]}],[{id:"a",coordinates:[0.01,0]},{id:"b",coordinates:[1,0]}])[0].nearest[0].id==="a");assert(rejects(()=>haversine([200,0],[0,0])))});
test("spectral-index",()=>{assert(Math.abs(ndvi(.6,.2)-.5)<1e-12&&ndvi(0,0)===null&&ndvi(null,1)===null)});
test("raster-grid",()=>{const g={crs:"EPSG:32636",width:3,height:3,origin_x:0,origin_y:0,pixel_x:30,pixel_y:-30,rotation_x:0,rotation_y:0,kind:"categorical"};assert(rasterAlign(g,g).aligned&&!rasterAlign(g,{...g,origin_x:15}).aligned&&rasterAlign(g,g).resampling==="nearest")});
test("map-classification",()=>{assert(mapRepresentation("count",false).method==="proportional-symbols"&&mapRepresentation("density",false).method==="BLOCKED");assert(JSON.stringify(classify([0,5,10,null],[0,5,10]))==="[0,1,1,null]")});
test("csv-injection",()=>{assert(safeCsvCell(" =SUM(1,2)").startsWith("'")&&safeCsvCell("normal")==="normal")});
test("readiness",()=>{assert(checkReadiness([{id:"roads",role:"ESSENTIAL",readiness:"MISSING"}]).essential_blockers[0]==="roads")});
test("review-critical",()=>{assert(reviewRecommendation([{severity:"CRITICAL"}])==="NOT_READY")});
test("ahp",()=>{const x=validateWeightsMatrix([[1,2],[.5,1]]);assert(Math.abs(x.weights[0]-2/3)<1e-12&&x.consistency_ratio===0);assert(rejects(()=>validateWeightsMatrix([[1,2],[1,1]])))});
