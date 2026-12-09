import {getSkillArchitecture,validateArchitecture} from "../core/role-router/skill-architecture.mjs";
/* Derive selected registry counts from authoritative source files. */
import {readFileSync,existsSync} from "node:fs";
import {resolve} from "node:path";
import {researchBoardRegistry} from "../core/role-router/academic-product.mjs";
import {routing} from "../core/role-router/router.mjs";
const parseModes=s=>[...s.matchAll(/^- \*\*([a-z0-9-]+)\*\* —/gm)].map(m=>m[1]);
function unique(values,label){if(new Set(values).size!==values.length)throw Error("Duplicate "+label);return values}
export function deriveRegistry(root="."){
 const read=p=>readFileSync(resolve(root,p),"utf8"),json=p=>JSON.parse(read(p));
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
 return ["# SIRAG — سجل القدرات المستخرج آليًا","","هذا الملف ناتج عن السجل المركزي؛ الأعداد جرد للمعرفات وليست اعتمادًا علميًا أو تشغيليًا.","","| المؤشر | العدد |","|---|---:|","| المهارات | "+r.counts.skills+" |","| أدوار الهيئة القائمة | "+r.counts.board_roles+" |","| المناهج | "+r.counts.methods+" |","| أدوات MCP | "+r.counts.mcp+" |","| المجالات العلمية | "+r.architecture.counts.domains+" |","| الفروع الموروثة | "+r.architecture.counts.branches+" |","| روابط الأدوار المفهرسة | "+r.role_links.length+" |","","روابط الأدوات والمناهج والاختبارات مرشحة، ولا تثبت تشغيلها أو قبولها. لا تتغير الأذونات بسبب السجل.",""].join("\n");
}
