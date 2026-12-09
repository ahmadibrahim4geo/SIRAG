/* Read-only V10 architecture audit. No runtime import of product code. */
export function checkCrosswalk(rows,paths){
 const targets=new Set(),allowed=new Set(["REUSE","EXTEND","ADAPTER","NEW","DEFER"]);
 for(const r of rows){if(!r.target||targets.has(r.target))throw Error("Duplicate or missing target");targets.add(r.target);
 if(!allowed.has(r.decision)||!r.reason?.trim())throw Error("Invalid mapping");
 if(["REUSE","EXTEND","ADAPTER"].includes(r.decision)&&(!r.paths?.length||r.paths.some(p=>!paths.has(p))))throw Error("Unresolved reuse path");
 if(r.decision==="NEW"&&!r.overlap_reviewed)throw Error("New component without overlap review");}
 return {mapped:targets.size,status:"STRUCTURAL_ONLY"};
}

export function localImports(file,content,paths){
 const results=[];const re=/\b(?:import|export)\s+(?:[\s\S]*?\s+from\s+)?["'](\.[^"'\r\n]+)["']/g;
 for(const m of content.matchAll(re)){const pieces=file.split("/").slice(0,-1);for(const p of m[1].split("/")){if(p===".."){if(!pieces.length)throw Error("Path escape");pieces.pop()}else if(p!==".")pieces.push(p)}const target=pieces.join("/");results.push({from:file,to:target,specifier:m[1],status:paths.has(target)?"PATH_EXISTS":"UNRESOLVED"});}
 return results;
}

export function verifyFixtures(){let n=0;const ok=x=>{if(!x)throw Error("Fixture");n++},rejects=fn=>{let t=false;try{fn()}catch{t=true}ok(t)};const paths=new Set(["core/router","scripts/a.mjs"]);ok(checkCrosswalk([{target:"router",decision:"REUSE",reason:"existing",paths:["core/router"]}],paths).mapped===1);rejects(()=>checkCrosswalk([{target:"router",decision:"REUSE",reason:"existing",paths:["missing"]}],paths));rejects(()=>checkCrosswalk([{target:"router",decision:"NEW",reason:"new"}],paths));rejects(()=>checkCrosswalk([{target:"router",decision:"REUSE",reason:"",paths:["core/router"]}],paths));ok(localImports("core/b.mjs",'import {x} from "../scripts/a.mjs";',paths)[0].status==="PATH_EXISTS");ok(localImports("core/b.mjs",'import "./missing.mjs";',paths)[0].status==="UNRESOLVED");rejects(()=>localImports("core/b.mjs",'import "../../outside.mjs";',paths));return n;}
