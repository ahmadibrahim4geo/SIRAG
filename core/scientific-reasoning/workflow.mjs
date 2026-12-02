import {createHash} from "node:crypto";
import {allowAction} from "../../scripts/core.mjs";
import {operations} from "../../scripts/operation_registry.mjs";
// Explicit, audited pure operations only. This list governs executable adapters,
// never the universe of possible research questions or scientific methods.
export const LOCAL_OPERATIONS=Object.freeze(["summary","compare","overlay","network","join","nearest","ndvi","raster","classes","readiness","ahp","describe","pearson","inferentialDesign","terrainCell","topsis","sensitivity","spectral","spatialValidation","validationErrors","equation","datacite","powerDaily","landsatScale","sampleSize","allocateStrata","codebook","cronbachAlpha","networkCosts","weakComponents","quadrat","localMoran","serviceCoverage","dailyClimate","categoricalChange","landscapePatches","d8Catchment","planarDistance","nearestNeighbors","distanceBand","giStar","fuzzyOverlay","rusle","populationDistribution","serviceEfficiency","capacityAllocation","singleSite","equityGroups","precipitationAnomaly","urbanGrowth","temporalPanel","landsat89Quality","systematicReviewFlow","academicEvidence","referenceExport"]);
const safeName=s=>typeof s==="string"&&/^[A-Za-z][A-Za-z0-9_-]{0,63}$/.test(s)&&!["constructor","prototype","__proto__"].includes(s);
function serial(value){const s=JSON.stringify(value);if(typeof s!=="string"||Buffer.byteLength(s)>20*1024*1024)throw Error("Bounded JSON result required");return s}
function hash(value){return createHash("sha256").update(serial(value)).digest("hex")}
function inspect(value,depth=0,budget={n:0}){if(++budget.n>200000||depth>30)throw Error("Input complexity limit");if(value===null||typeof value==="string"||typeof value==="boolean")return;if(typeof value==="number"){if(!Number.isFinite(value))throw Error("Nonfinite number");return}if(Array.isArray(value)){for(const v of value)inspect(v,depth+1,budget);return}if(typeof value!=="object"||Object.getPrototypeOf(value)!==Object.prototype&&Object.getPrototypeOf(value)!==null)throw Error("JSON values only");for(const [k,v] of Object.entries(value)){if(["__proto__","constructor","prototype"].includes(k))throw Error("Unsafe key");inspect(v,depth+1,budget)}}
function resolve(value,outputs,inputs){if(Array.isArray(value))return value.map(v=>resolve(v,outputs,inputs));if(value!==null&&typeof value==="object"){
 if(Object.hasOwn(value,"$ref")){if(Object.keys(value).length!==1||typeof value.$ref!=="string")throw Error("Invalid reference");const [kind,name,...path]=value.$ref.split(".");if(!["input","step"].includes(kind)||!safeName(name)||path.length>12)throw Error("Invalid reference path");const map=kind==="input"?inputs:outputs;if(!map.has(name))throw Error("Unknown or forward reference: "+name);let current=map.get(name);for(const key of path){if(!key||["__proto__","constructor","prototype"].includes(key)||current===null||typeof current!=="object"||!Object.hasOwn(current,key))throw Error("Reference field unavailable");current=current[key]}return structuredClone(current)}
 return Object.fromEntries(Object.entries(value).map(([k,v])=>[k,resolve(v,outputs,inputs)]));
 }return value}
export async function runWorkflow(spec){
 inspect(spec);serial(spec);
 if(!spec||!safeName(spec.id)||typeof spec.question!=="string"||!spec.question.trim()||spec.question.length>4000||!spec.contract||spec.contract.network_policy!=="DENY"||spec.contract.data_policy!=="LOCAL_ONLY"||!allowAction(spec.contract,"read")||!allowAction(spec.contract,"analyze"))throw Error("Explicit local-only read/analyze contract and question required");
 if(!spec.inputs||Array.isArray(spec.inputs)||typeof spec.inputs!=="object"||!Array.isArray(spec.steps)||!spec.steps.length||spec.steps.length>32)throw Error("Inputs and 1–32 ordered steps required");
 const inputs=new Map(Object.entries(spec.inputs));for(const [key,v] of inputs){if(!safeName(key))throw Error("Invalid input ID");if(!v||typeof v.source_id!=="string"||!v.source_id||typeof v.description!=="string"||!v.description||!Object.hasOwn(v,"value"))throw Error("Input requires explicit source and value")}
 const values=new Map([...inputs].map(([k,v])=>[k,v.value]));const outputs=new Map();const records=[];const ids=new Set();
 // Validate the entire operation/ID envelope before the first operation.
 for(const s of spec.steps){if(!s||!safeName(s.id)||ids.has(s.id)||!LOCAL_OPERATIONS.includes(s.operation)||typeof s.method_id!=="string"||!s.method_id||typeof s.purpose!=="string"||!s.purpose||!s.args||Array.isArray(s.args)||typeof s.args!=="object")throw Error("Unsupported operation or invalid step declaration; discover a suitable method rather than substitute one");ids.add(s.id)}
 for(const s of spec.steps){
  try{
   const args=resolve(s.args,outputs,values);inspect(args);
   const result=await operations[s.operation](args);inspect(result);serial(result);
   const blocked=s.operation==="academicEvidence"&&result.status==="BLOCKED_REVIEW";
   records.push({step_id:s.id,operation:s.operation,method_id:s.method_id,purpose:s.purpose,status:blocked?"FAIL":"PARTIAL",input_sha256:hash(args),output_sha256:hash(result),result});
   if(blocked)break;
   outputs.set(s.id,result);
  }
  catch(e){records.push({step_id:s.id,operation:s.operation,method_id:s.method_id,status:"FAIL",reason:String(e.message).slice(0,500)});break}
 }
 for(const s of spec.steps.slice(records.length))records.push({step_id:s.id,operation:s.operation,method_id:s.method_id,status:"NOT_RUN",reason:"Prior step failed"});
 const result={workflow_id:spec.id,question:spec.question,contract_sha256:hash(spec.contract),inputs:[...inputs].map(([id,v])=>({id,source_id:v.source_id,description:v.description,sha256:hash(v.value)})),steps:records,status:records.some(s=>s.status==="FAIL")?"FAIL":"PARTIAL",publication_allowed:false,scientific_acceptance:"NOT_RUN",limitations:"Pure local component execution only; source identity, method suitability, assumptions and scientific/host validation require separate review."};serial(result);return result;
}
