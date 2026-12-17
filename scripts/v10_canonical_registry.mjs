import {getSkillArchitecture,validateArchitecture} from "../core/role-router/skill-architecture.mjs";
/* Derive selected registry counts from authoritative source files. */
import {readFileSync,existsSync} from "node:fs";
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";
import {researchBoardRegistry} from "../core/role-router/academic-product.mjs";
import {routing} from "../core/role-router/router.mjs";
const parseModes=s=>[...s.matchAll(/^- \*\*([a-z0-9-]+)\*\* —/gm)].map(m=>m[1]);
function unique(values,label){if(new Set(values).size!==values.length)throw Error("Duplicate "+label);return values}
export function deriveRegistry(root="."){
 const read=p=>readFileSync(resolve(root,p),"utf8").replace(/\r\n/g,"\n"),json=p=>JSON.parse(read(p));
 const skills=unique(parseModes(read("SKILL.md")),"skill IDs"),portable=parseModes(read("standalone/SKILL.md"));
 if(JSON.stringify(skills)!==JSON.stringify(portable))throw Error("Portable/root skill drift");
 for(const id of skills)if(!existsSync(resolve(root,"skills",id,"SKILL.md")))throw Error("Missing skill "+id);
 const routes=Object.entries(routing).map(([mode,ids])=>({mode,skill_ids:ids}));
 for(const route of routes)if(route.skill_ids.some(id=>!skills.includes(id)))throw Error("Orphan route "+route.mode);
 const methods=unique([...json("reports/METHOD_ACCEPTANCE_MATRIX.json"),...json("reports/V2_METHOD_ACCEPTANCE_MATRIX.json")].map(x=>x.method_id),"method IDs");
 const source=read("scripts/sirag_mcp.mjs"),start=source.indexOf("export const MCP_TOOLS = ["),end=source.indexOf("\n];",start);
 if(start<0||end<0)throw Error("MCP array missing");
 const body=source.slice(start,end);
 const mcp=unique([...body.matchAll(/\bname\s*:\s*["'](sirag_[a-z0-9_]+)["']/g),...body.matchAll(/^\s*\["(sirag_[a-z0-9_]+)",/gm)].map(x=>x[1]),"MCP IDs").sort();
 const roles=researchBoardRegistry();
 const architecture=getSkillArchitecture();
 const branches=[...json("knowledge/branches/human_geography_branches.json").branches,...json("knowledge/branches/physical_geoscience_branches.json").branches].map(x=>x.branch_id).concat(json("knowledge/groundwater/research_field.json").branch_ref);
 validateArchitecture(architecture.skills,architecture.domains,architecture.functions,architecture.capabilities,skills,branches);
 const role_data=json("core/role-router/role-capabilities.json"),role_links=role_data.roles;
 const responsibilities=role_data.responsibilities;
 if(!Array.isArray(responsibilities)||new Set(responsibilities.map(x=>x.id)).size!==responsibilities.length||responsibilities.some(x=>!roles.some(r=>r.id===x.role_id)||!x.input||!x.output||!x.qa||!x.prohibition))throw Error("Invalid role responsibility crosswalk");
 validateRoleLinks(role_links,{roles,skills,mcp,methods},p=>existsSync(resolve(root,p)));
 return {skills,methods,mcp,roles,routes,architecture,role_links,responsibilities,counts:{skills:skills.length,methods:methods.length,mcp:mcp.length,board_roles:roles.length},status:"SOURCE_DERIVED_NOT_ACCEPTANCE"};
}

export function validateRoleLinks(links,registry,exists){
 const seen=new Set(),expected=new Set(registry.roles.map(r=>r.id));
 for(const row of links){
  if(!expected.has(row.role_id)||seen.has(row.role_id))throw Error("Invalid role link "+row.role_id);seen.add(row.role_id);
  for(const [key,known] of [["skill_ids",registry.skills],["mcp_candidate_ids",registry.mcp],["method_candidate_ids",registry.methods]]){
   const vals=row[key];if(!Array.isArray(vals)||new Set(vals).size!==vals.length||vals.some(x=>!known.includes(x))||(key!=="method_candidate_ids"&&!vals.length))throw Error("Orphan or empty link "+row.role_id+" "+key);
  }
  for(const key of ["contract_paths","knowledge_paths","related_test_paths"]){const values=row[key];if(!Array.isArray(values)||new Set(values).size!==values.length||values.some(x=>!exists(x))||(key!=="knowledge_paths"&&!values.length))throw Error("Missing file link "+row.role_id+" "+key)}
 }
 if(seen.size!==expected.size)throw Error("Missing role crosswalk");
 return seen.size;
}
export function renderRegistrySummary(r){
 return ["# SIRAG — سجل القدرات المستخرج آليًا","","هذا الملف ناتج عن السجل المركزي؛ الأعداد جرد للمعرفات وليست اعتمادًا علميًا أو تشغيليًا.","","| المؤشر | العدد |","|---|---:|","| المهارات | "+r.counts.skills+" |","| أدوار الهيئة القائمة | "+r.counts.board_roles+" |","| المناهج | "+r.counts.methods+" |","| أدوات MCP | "+r.counts.mcp+" |","| المجالات العلمية | "+r.architecture.counts.domains+" |","| الفروع الموروثة | "+r.architecture.counts.branches+" |","| روابط الأدوار المفهرسة | "+r.role_links.length+" |","","روابط الأدوات والمناهج والاختبارات مرشحة، ولا تثبت تشغيلها أو قبولها. لا تتغير الأذونات بسبب السجل.","","تستخدم استعلامات المصادر والتشكيل وتدقيق المراجع في المرحلة 15 الأدوات القائمة. راجع [دليل التشغيل](P15_ARABIC_AND_SOURCE_WORKFLOWS_AR.md) و[مصفوفة التحقق](../execution/P15/traceability_matrix.json).",""].join("\n");
}

/* Read-only deterministic docs drift checker (V9-R06 / V9-B05).
   Checks canonical counts, product version separation, and exact summary sync. */
export function checkCanonicalDocs(root=".",{productVersion="4.4.0",runtimeMcpCount=null}={}){
 const read=p=>readFileSync(resolve(root,p),"utf8").replace(/\r\n/g,"\n");
 const reg=deriveRegistry(root);
 const drift=[];
 const addDrift=(surface,code,detail)=>drift.push({surface,code,detail});
 if(runtimeMcpCount!==null&&runtimeMcpCount!==reg.counts.mcp){
  addDrift("scripts/sirag_mcp.mjs","MCP_RUNTIME_COUNT_MISMATCH",`declared=${reg.counts.mcp} runtime=${runtimeMcpCount}`);
 }
 const summaryPath="docs/V10_CAPABILITY_REGISTRY.md";
 if(!existsSync(resolve(root,summaryPath))){
  addDrift(summaryPath,"MISSING_GENERATED_SUMMARY","Registry summary file missing");
 }else if(read(summaryPath)!==renderRegistrySummary(reg)){
  addDrift(summaryPath,"SUMMARY_DRIFT","docs/V10_CAPABILITY_REGISTRY.md differs from renderRegistrySummary()");
 }
 const surfaces=[
  {path:"README.md",requireCounts:["skills","mcp","methods"],requireVersion:true},
  {path:"README.ar.md",requireCounts:["skills","mcp","methods"],requireVersion:true},
  {path:"SKILL.md",requireCounts:["skills","mcp","methods"],requireVersion:true},
  {path:"standalone/SKILL.md",requireCounts:["skills","mcp","methods"],requireVersion:true},
  {path:"index.html",requireCounts:["skills","mcp"],requireVersion:true},
  {path:"docs/KNOWLEDGE_INDEX.md",requireCounts:[],requireVersion:false}
 ];
 const checked=[];
 for(const s of surfaces){
  const full=resolve(root,s.path);
  if(!existsSync(full)){addDrift(s.path,"MISSING_SURFACE","Expected documentation surface missing");continue;}
  const text=read(s.path);
  if(/SIRAG\s+v?10\.0\b/i.test(text))addDrift(s.path,"PRODUCT_VERSION_CONFUSION","Surface declares SIRAG 10.0 as product version instead of plan version");
  if(s.requireVersion&&!text.includes(productVersion))addDrift(s.path,"MISSING_PRODUCT_VERSION",`Expected product version ${productVersion}`);
  for(const k of s.requireCounts){
   const expected=String(reg.counts[k]);
   if(!new RegExp(`(?<![\\d.])${expected}(?![\\d.])`).test(text))addDrift(s.path,"COUNT_DRIFT",`Missing derived ${k} count ${expected}`);
  }
  checked.push(s.path);
 }
 return {status:drift.length?"DRIFT_DETECTED":"IN_SYNC",product_version:productVersion,counts:reg.counts,checked_surfaces:checked,drift};
}

if(process.argv[1]&&import.meta.url===pathToFileURL(resolve(process.argv[1])).href){
 const check=process.argv.includes("--check");
 const rootIdx=process.argv.indexOf("--root");
 const root=rootIdx>=0&&process.argv[rootIdx+1]?process.argv[rootIdx+1]:".";
 if(check){
  const out=checkCanonicalDocs(root);
  console.log(JSON.stringify(out,null,2));
  if(out.status!=="IN_SYNC")process.exitCode=1;
 }else{
  console.log(renderRegistrySummary(deriveRegistry(root)));
 }
}
