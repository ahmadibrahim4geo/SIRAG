// Capability claims must be backed by observed probes and execution evidence.
const desktopEngineIds = new Set(["arcmap", "arcmap_10x", "arcgis-pro", "arcgis_pro", "qgis", "pyqgis", "arcpy"]);
export function selectEngine(requirement, engines){
 if(!requirement||typeof requirement.algorithm!=="string"||!requirement.algorithm||!Array.isArray(requirement.formats)||!Array.isArray(engines))throw Error("Explicit algorithm and formats required");
 if(requirement.required_engine!==undefined&&(typeof requirement.required_engine!=="string"||!requirement.required_engine))throw Error("Explicit engine ID required");
 const seen=new Set(); const assessed=engines.map(e=>{
 if(typeof e.id!=="string"||!e.id||seen.has(e.id))throw Error("Unique engine IDs required");seen.add(e.id);
 const blockers=[];
 if(requirement.required_engine&&e.id!==requirement.required_engine)blockers.push("REQUIRED_ENGINE_MISMATCH");
 if((e.kind==="DESKTOP"||desktopEngineIds.has(e.id.toLowerCase()))&&e.id!==requirement.required_engine)blockers.push("DESKTOP_NOT_REQUESTED");
 if(e.available!==true)blockers.push("UNAVAILABLE");
 if(!e.version)blockers.push("VERSION_UNKNOWN");
 if(e.license_status!=="CLEARED")blockers.push("LICENSE_UNVERIFIED");
 if(!e.algorithms?.includes(requirement.algorithm))blockers.push("ALGORITHM_UNVERIFIED");
 if(requirement.formats.some(x=>!e.formats?.includes(x)))blockers.push("FORMAT_UNVERIFIED");
 if(e.local_execution!==true)blockers.push("LOCAL_EXECUTION_UNVERIFIED");
 return{id:e.id,blockers,status:blockers.length?"BLOCKED":"CANDIDATE",free:e.free===true};
 });
 const candidates=assessed.filter(x=>x.status==="CANDIDATE").sort((a,b)=>Number(b.free)-Number(a.free));
 return {status:candidates.length?"CANDIDATES_ONLY":"BLOCKED",candidates,assessed,auto_execute:false,limitations:"Caller-supplied probe records are not independent verification; confirm license, algorithm parameters and test the actual environment."};
}
