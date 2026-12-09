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
 return {skills,methods,mcp,roles,routes,architecture,counts:{skills:skills.length,methods:methods.length,mcp:mcp.length,board_roles:roles.length},status:"SOURCE_DERIVED_NOT_ACCEPTANCE"};
}
