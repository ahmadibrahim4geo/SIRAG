import test from "node:test";
import assert from "node:assert/strict";
import {getSkillArchitecture,describeSelectedSkillArchitecture,validateArchitecture} from "../core/role-router/skill-architecture.mjs";
import {deriveRegistry} from "../scripts/v10_canonical_registry.mjs";
import {extractTaskContract} from "../core/role-router/router.mjs";
test("multi-axis coverage retains every original skill and branch; groundwater remains independent",()=>{
 const r=deriveRegistry(),a=r.architecture;
 assert.equal(a.skills.length,61);
 assert.equal(a.counts.branches,30);
 assert.equal(a.domains.GROUNDWATER.axis_id,"Q15");
 assert.deepEqual(a.domains.GROUNDWATER.branch_ids,["BR-24"]);
 assert.equal(a.domains.GROUNDWATER.independent,true);
 assert.ok(a.skills.every(s=>s.function_ids.length&&s.domain_links.length&&s.capability_ids.length));
 assert.ok(a.skills.some(s=>s.group_ids.includes("GR06")));
 assert.ok(a.skills.some(s=>s.group_ids.includes("GR07")&&s.group_ids.includes("GR09")));
});
test("multi-axis registry rejects duplicates, orphan IDs and invalid groundwater axis",()=>{
 const a=getSkillArchitecture(),ids=a.skills.map(x=>x.id),branches=Object.values(a.domains).flatMap(x=>x.branch_ids);
 assert.throws(()=>validateArchitecture([...a.skills,a.skills[0]],a.domains,a.functions,a.capabilities,ids,branches));
 assert.throws(()=>validateArchitecture(a.skills,{...a.domains,GROUNDWATER:{...a.domains.GROUNDWATER,independent:false}},a.functions,a.capabilities,ids,branches));
 assert.throws(()=>describeSelectedSkillArchitecture(["nonexistent"]));
 assert.throws(()=>describeSelectedSkillArchitecture(["research-planning","research-planning"]));
 const first=describeSelectedSkillArchitecture(["research-planning"]);first[0].function_ids.length=0;
 assert.ok(describeSelectedSkillArchitecture(["research-planning"])[0].function_ids.length);
});
test("optional router architecture does not activate more skills or broaden permissions",()=>{
 const base=extractTaskContract("صحح الأخطاء الإملائية فقط",{task_id:"V10-T",locale:"ar"});
 const enriched=extractTaskContract("صحح الأخطاء الإملائية فقط",{task_id:"V10-T",locale:"ar",include_skill_architecture:true});
 const {skill_architecture,...rest}=enriched;
 assert.deepEqual(rest,base);
 assert.deepEqual(skill_architecture.map(s=>s.id),base.skills);
 assert.equal(base.network_policy,"DENY");
});
