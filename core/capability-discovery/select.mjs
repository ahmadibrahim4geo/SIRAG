import {createHash} from "node:crypto";
import {getSkillArchitecture} from "../role-router/skill-architecture.mjs";
// Capability claims must be backed by observed probes and execution evidence.
import { readFileSync, realpathSync, lstatSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
let cachedExtras = null;

export function loadExtrasRegistry() {
  if (!cachedExtras) {
    cachedExtras = JSON.parse(
      readFileSync(path.join(ROOT, "core/capability-discovery/extras.json"), "utf8")
    );
  }
  return cachedExtras;
}

const desktopEngineIds = new Set(["arcmap", "arcmap_10x", "arcgis-pro", "arcgis_pro", "qgis", "pyqgis", "arcpy"]);

export function selectEngine(requirement, engines) {
  if (!requirement || typeof requirement.algorithm !== "string" || !requirement.algorithm || !Array.isArray(requirement.formats) || !Array.isArray(engines)) {
    throw Error("Explicit algorithm and formats required");
  }
  if (requirement.required_engine !== undefined && (typeof requirement.required_engine !== "string" || !requirement.required_engine)) {
    throw Error("Explicit engine ID required");
  }
  const seen = new Set();
  const assessed = engines.map(e => {
    if (typeof e.id !== "string" || !e.id || seen.has(e.id)) throw Error("Unique engine IDs required");
    seen.add(e.id);
    const blockers = [];
    if (requirement.required_engine && e.id !== requirement.required_engine) blockers.push("REQUIRED_ENGINE_MISMATCH");
    if ((e.kind === "DESKTOP" || desktopEngineIds.has(e.id.toLowerCase())) && e.id !== requirement.required_engine) {
      blockers.push("DESKTOP_NOT_REQUESTED");
    }
    if (e.available !== true) blockers.push("UNAVAILABLE");
    if (!e.version) blockers.push("VERSION_UNKNOWN");
    if (e.license_status !== "CLEARED") blockers.push("LICENSE_UNVERIFIED");
    if (!e.algorithms?.includes(requirement.algorithm)) blockers.push("ALGORITHM_UNVERIFIED");
    if (requirement.formats.some(x => !e.formats?.includes(x))) blockers.push("FORMAT_UNVERIFIED");
    if (e.local_execution !== true) blockers.push("LOCAL_EXECUTION_UNVERIFIED");
    return { id: e.id, blockers, status: blockers.length ? "BLOCKED" : "CANDIDATE", free: e.free === true };
  });
  const candidates = assessed.filter(x => x.status === "CANDIDATE").sort((a, b) => Number(b.free) - Number(a.free));
  return {
    status: candidates.length ? "CANDIDATES_ONLY" : "BLOCKED",
    candidates,
    assessed,
    auto_execute: false,
    auto_install: false,
    limitations: "Caller-supplied probe records are not independent verification; confirm license, algorithm parameters and test the actual environment."
  };
}

/**
 * Evaluate compute tier (T0/T1/T2) and enforce no auto-install / bounded resources.
 */
export function evaluateComputeTier(contract, availableExtras = []) {
  const reg = loadExtrasRegistry();
  const requestedTier = contract?.compute_tier || "T0";
  const netAllowed = contract?.network_policy === "ALLOW" &&
    Array.isArray(contract?.action_approvals) &&
    contract.action_approvals.includes("network");

  if (requestedTier === "T2" && !netAllowed) {
    return {
      effective_tier: "T0",
      requested_tier: "T2",
      blocked: true,
      blocker: "T2_NETWORK_APPROVAL_REQUIRED",
      auto_install: false,
      elevated_privileges: false,
      compute_budget: { ...reg.tiers.T0, allow_network: false, auto_install: false, elevated_privileges: false },
      manual_fallback: "External/cloud compute denied without explicit network approval and cost/license review; falling back to T0 local guidance."
    };
  }

  const requiredExtras = Array.isArray(contract?.extras_required) ? contract.extras_required : [];
  const availSet = new Set(availableExtras);
  const missingExtras = requiredExtras.filter(x => x !== "core" && !x.startsWith("language-") && x !== "geolex" && !availSet.has(x));
  const tierDef = reg.tiers[requestedTier] || reg.tiers.T0;
  const fallbacks = missingExtras.map(id => ({
    extra: id,
    status: "UNAVAILABLE_FALLBACK",
    manual_fallback: reg.extras[id]?.manual_fallback || "Provide analytical/manual instructions marked NOT_RUN."
  }));

  return {
    effective_tier: missingExtras.length && requestedTier === "T1" ? "T0" : requestedTier,
    requested_tier: requestedTier,
    blocked: false,
    auto_install: false,
    elevated_privileges: false,
    missing_extras: missingExtras,
    fallbacks,
    compute_budget: {
      max_memory_mb: contract?.compute_budget?.max_memory_mb ?? tierDef.max_memory_mb,
      max_runtime_s: contract?.compute_budget?.max_runtime_s ?? tierDef.max_runtime_s,
      allow_gpu: Boolean(contract?.compute_budget?.allow_gpu && tierDef.allow_gpu),
      allow_network: requestedTier === "T2" && netAllowed,
      auto_install: false,
      elevated_privileges: false
    }
  };
}

/**
 * Determine which modules/extras to load and which to explicitly exclude for a TaskContract (§3.1).
 */
export function selectModulesForIntent({ task_profile, input_language, output_language, execution_requested = false } = {}) {
  const langKey = code => {
    const base = String(code || "en").split("-")[0].toLowerCase();
    return ["ar", "en", "fr", "es", "de", "ru", "zh"].includes(base) ? `language-${base}` : `language-${base}`;
  };
  switch (task_profile) {
    case "arabic_text_proofreading":
      return {
        loaded_modules: ["language", "terminology", "text-protection"],
        excluded_modules: ["geoai", "gis", "modflow", "iot"],
        extras_required: ["core", "language-ar"]
      };
    case "foreign_paper_review":
      return {
        loaded_modules: [langKey(input_language), "integrity", "language-rules"],
        excluded_modules: ["gpu", "gis-engines", "modflow", "iot"],
        extras_required: ["core", langKey(input_language)]
      };
    case "flood_report_translation":
      return {
        loaded_modules: ["language", "geolex-hydrology", "numeric-unit-verifier"],
        excluded_modules: execution_requested ? [] : ["hec-ras", "swmm", "hec-hms", "geoai", "modflow"],
        extras_required: execution_requested ? ["core", "geolex", "hydrology", "hydraulics"] : ["core", "geolex", langKey(input_language), langKey(output_language)]
      };
    case "well_report_review":
      return {
        loaded_modules: ["hydrogeology", "documents", "references"],
        excluded_modules: execution_requested ? [] : ["modflow", "geoai", "iot"],
        extras_required: execution_requested ? ["core", "documents", "groundwater"] : ["core", "documents", "geolex"]
      };
    case "groundwater_research":
      return {
        loaded_modules: ["groundwater-research", "literature", "geolex-groundwater", "language"],
        excluded_modules: ["gis", "modflow", "geoai", "iot"],
        extras_required: ["core", "geolex", langKey(output_language || input_language || "ar")]
      };
    case "groundwater_modeling":
      return {
        loaded_modules: ["modflow-or-authorized-alt", "groundwater-hydraulics", ...(execution_requested ? ["gis-if-needed"] : [])],
        excluded_modules: ["cloud-services", "field-controllers"],
        extras_required: ["core", "groundwater"]
      };
    case "spatial_analysis":
      return {
        loaded_modules: ["gis-selected-available"],
        excluded_modules: ["unrelated-gis-engines", "gfm-training", "modflow"],
        extras_required: ["core", "geo"]
      };
    case "imagery_classification":
      return {
        loaded_modules: ["eo", "ml-baseline"],
        excluded_modules: ["gfm-training", "modflow", "iot"],
        extras_required: ["core", "eo", "geoai"]
      };
    case "medical_study_review":
      return {
        loaded_modules: ["sources", "statistics", "medical-geography"],
        excluded_modules: ["patient-data-network", "modflow", "iot"],
        extras_required: ["core", "geolex"]
      };
    default:
      return {
        loaded_modules: ["core-router"],
        excluded_modules: ["geoai", "gis", "modflow", "iot"],
        extras_required: ["core"]
      };
  }
}


/* Prepare only the canonical entry and selected skill files. This reads local project
   resources, not research data, and does not assert that a model loaded the payload. */
export function prepareContextPayload(contract,{installed_ids,available_ids,max_bytes}={}){
 const known=new Map(getSkillArchitecture().skills.map(s=>[s.id,s.canonical_path]));
 const checked=(v,label)=>{if(!Array.isArray(v)||new Set(v).size!==v.length||v.some(id=>!known.has(id)))throw Error("Invalid "+label);return [...v]};
 const installed=checked(installed_ids,"installed IDs"),available=checked(available_ids,"available IDs"),selected=checked(contract.skills??[],"selected IDs");
 if(available.some(id=>!installed.includes(id)))throw Error("Available ID not installed");
 if(!Number.isSafeInteger(max_bytes)||max_bytes<1)throw Error("Explicit positive context byte budget required");
 const missing=selected.filter(id=>!available.includes(id));
 const manifest={schema_version:"1.0",installed_ids:installed,available_ids:available,selected_ids:selected,selected_modules:[...new Set(contract.loaded_modules??[])],payload_ids:[],loaded_ids:[],executed_ids:[],rule_coverage_ids:[],loaded_bytes:null,tokens:null,tokenizer:null,payload_bytes:0,base_included:false,files:[],status:"BLOCKED",missing_ids:missing,reason:null,limits:"Caller reports installation/availability; verified file bytes are not model-context or execution receipts."};
 if(missing.length){manifest.reason="SELECTED_SKILL_UNAVAILABLE";return {manifest,payload:[]}}
 const requested=[["canonical-entry","SKILL.md"],...selected.map(id=>[id,known.get(id)])];
 const payload=[];
 for(const [id,relative] of requested){
  let bytes;
  try{
   const root=realpathSync(ROOT),full=path.resolve(root,relative),real=realpathSync(full),rel=path.relative(root,real);
   if(!rel||path.isAbsolute(rel)||rel===".."||rel.startsWith(".."+path.sep)||real!==full||!lstatSync(full).isFile())throw Error("Unsafe canonical resource");
   bytes=readFileSync(full);
  }catch{
   manifest.reason="CANONICAL_RESOURCE_MISSING_OR_UNSAFE";manifest.payload_bytes=0;return {manifest,payload:[]};
  }
  manifest.payload_bytes+=bytes.length;
  if(manifest.payload_bytes>max_bytes){manifest.reason="BUDGET_EXCEEDED_NO_RULE_TRUNCATION";manifest.payload_bytes=0;return {manifest,payload:[]}}
  payload.push({id,path:relative,text:new TextDecoder("utf-8",{fatal:true}).decode(bytes),bytes:bytes.length,sha256:createHash("sha256").update(bytes).digest("hex")});
 }
 manifest.status="PAYLOAD_PREPARED_NOT_HOST_LOADED";manifest.base_included=true;manifest.payload_ids=payload.map(x=>x.id);
 manifest.files=payload.map(({text,...row})=>row);
 return {manifest,payload};
}

/**
 * P16.01: Assess optional GIS Development Skills engineering provider.
 * Missing or incompatible provider never blocks SIRAG core offline execution.
 */
export function assessEngineeringSkillProvider({
  present = false,
  version = null,
  min_version = "0.5.0",
  commit_sha = null,
  complete_suite = false,
  trust_verified = false,
  skill_count = 0,
} = {}) {
  if (!present) {
    return {
      provider_id: "ahmadibrahim4geo/GIS-Development-Skills",
      status: "missing",
      required_for_core: false,
      sirag_director_authority: "UNCHANGED",
      fallback: "SIRAG core library-first engines & built-in adapters remain active.",
      status_v14: "NOT_RUN",
    };
  }
  if (!complete_suite || skill_count < 41) {
    return {
      provider_id: "ahmadibrahim4geo/GIS-Development-Skills",
      status: "rejected",
      reason: "UNSUPPORTED_PARTIAL: Complete GIS Development Skills suite required (single-skill copy forbidden).",
      required_for_core: false,
      sirag_director_authority: "UNCHANGED",
      status_v14: "FAIL",
    };
  }
  if (trust_verified !== true || !commit_sha) {
    return {
      provider_id: "ahmadibrahim4geo/GIS-Development-Skills",
      status: "rejected",
      reason: "UNTRUSTED_OR_UNPINNED_PROVIDER: Explicit commit SHA and trust verification required.",
      required_for_core: false,
      sirag_director_authority: "UNCHANGED",
      status_v14: "FAIL",
    };
  }
  const parseSemver = v => String(v || "0.0.0").split(".").slice(0, 3).map(n => Number.parseInt(n, 10) || 0);
  const [majA, minA, patA] = parseSemver(version);
  const [majB, minB, patB] = parseSemver(min_version);
  const compatible = majA > majB || (majA === majB && (minA > minB || (minA === minB && patA >= patB)));
  if (!compatible) {
    return {
      provider_id: "ahmadibrahim4geo/GIS-Development-Skills",
      status: "rejected",
      reason: `INCOMPATIBLE_VERSION: Found ${version}, require >= ${min_version}.`,
      required_for_core: false,
      sirag_director_authority: "UNCHANGED",
      status_v14: "FAIL",
    };
  }
  return {
    provider_id: "ahmadibrahim4geo/GIS-Development-Skills",
    status: "compatible",
    installed_status: "installed",
    version,
    commit_sha,
    skill_count,
    required_for_core: false,
    sirag_director_authority: "UNCHANGED",
    role_boundary: "Engineering adapter/QA consultant only; cannot override SIRAG scientific method or expand L0-L3 permissions.",
    status_v14: "PASS",
  };
}
