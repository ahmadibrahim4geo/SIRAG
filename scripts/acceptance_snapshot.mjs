// Read-only plan inventory. Never infer fulfillment from file presence.
import {readFileSync,existsSync} from "node:fs";
import {join} from "node:path";
import {fileURLToPath} from "node:url";
const root=fileURLToPath(new URL("../",import.meta.url));
const read=p=>readFileSync(join(root,p),"utf8");
const tally=(rows,key)=>Object.fromEntries([...new Set(rows.map(x=>x[key]??"UNSPECIFIED"))].sort().map(k=>[k,rows.filter(x=>(x[key]??"UNSPECIFIED")===k).length]));
export function snapshot(){
 const methods=JSON.parse(read("reports/METHOD_ACCEPTANCE_MATRIX.json")),cards=JSON.parse(read("knowledge/methodologies/plan-method-index.json")),integrations=JSON.parse(read("integrations/registry.json")),structure=JSON.parse(read("docs/repository-structure.json"));
 const planRows=read("docs/REQUIREMENTS_TRACEABILITY.md").split("\n").filter(x=>/^\| R-\d+-\d+ /.test(x)).map(x=>{const p=x.split("|");return {id:p[1].trim(),status:p[5]?.trim()??"UNKNOWN"}});
 const cases=read("reports/06_TEST_MATRIX_AND_EVIDENCE.md").split("\n").filter(x=>/^\| T\d+ /.test(x)).map(x=>{const p=x.split("|");return {id:p[1].trim(),status:p[3].trim()}});
 for(const rows of [planRows,cases,methods.map(x=>({id:x.method_id})),cards.map(x=>({id:x.method_id}))])if(new Set(rows.map(x=>x.id)).size!==rows.length)throw Error("Duplicate tracking ID");
 if(methods.length!==cards.length||methods.some(x=>!cards.some(y=>y.method_id===x.method_id)))throw Error("Method inventory divergence");
 const missing=structure.filter(x=>!existsSync(join(root,x.path))).map(x=>x.path);
 const addenda=["SIRAG_ACADEMIC_NUMBERING_AND_INDEXING_EXPANSION_PLAN.md","SIRAG_EXISTING_DOCUMENT_NUMBERING_REPAIR_PLAN.md","SIRAG_INTERACTIVE_RESEARCH_ADVISORY_EXPANSION_PLAN.md","SIRAG_DIALOGUE_STYLE_AND_PAGINATION_ADDENDUM.md","SIRAG_INTERACTIVE_VISUALIZATION_AND_ACADEMIC_QUALITY_ADDENDUM.md","SIRAG_Independent_Advanced_Research_Methodology_Addendum.md"];
 return {status:"TRACKING_INVENTORY_ONLY",requirement_rows:planRows.length,requirement_status:tally(planRows,"status"),scenario_rows:cases.length,scenario_status:tally(cases,"status"),methods:methods.length,method_components:tally(methods,"component_status"),method_fixture_evidence:tally(methods.map(x=>x.fixture??{}),"status"),full_method_acceptance:tally(methods,"full_method_acceptance"),integration_records:integrations.length,integration_modes:tally(integrations,"integration_mode"),security_review:tally(integrations,"security_review"),structure_entries:structure.length,missing_paths:missing,addenda:addenda.map(name=>({name,present:existsSync(join(root,"docs",name)),acceptance:"REQUIRES_INDEPENDENT_REVIEW"})),limitations:"Read-only counts from current tracking records; not a fresh acceptance test, completion percentage, or substitute for review of each normative requirement. Missing dist is generated (gitignored); project source uses the MIT License."}
}
if(process.argv[1]&&fileURLToPath(import.meta.url)===process.argv[1])console.log(JSON.stringify(snapshot(),null,2));
