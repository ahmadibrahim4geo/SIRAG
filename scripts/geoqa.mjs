export function inspectGeoJSON(doc,declaredCrs){if(!doc||doc.type!=="FeatureCollection"||!Array.isArray(doc.features))throw Error("FeatureCollection required");const types={},issues=[],fields=new Set();let bounds=[Infinity,Infinity,-Infinity,-Infinity],n=0;const expected=declaredCrs==="EPSG:4326";function scan(v){if(!Array.isArray(v)||!v.length){issues.push("empty coordinate array");return}if(typeof v[0]==="number"){if(v.length<2||!v.every(Number.isFinite)){issues.push("invalid coordinate");return}const [x,y]=v;n++;if(expected&&(Math.abs(x)>180||Math.abs(y)>90))issues.push("coordinate outside declared geographic range");bounds=[Math.min(bounds[0],x),Math.min(bounds[1],y),Math.max(bounds[2],x),Math.max(bounds[3],y)]}else for(const child of v)scan(child)}function geom(g){if(!g){issues.push("null geometry");return}types[g.type]=(types[g.type]??0)+1;if(g.type==="GeometryCollection"&&Array.isArray(g.geometries))g.geometries.forEach(geom);else if(["Point","MultiPoint","LineString","MultiLineString","Polygon","MultiPolygon"].includes(g.type))scan(g.coordinates);else issues.push("unsupported geometry type")}for(const f of doc.features){if(f?.type!=="Feature"){issues.push("not a Feature");continue}for(const k of Object.keys(f.properties??{}))fields.add(k);geom(f.geometry)}return {features:doc.features.length,coordinate_count:n,geometry_types:types,fields:[...fields].sort(),extent:n?bounds:null,crs:declaredCrs??null,issues:[...new Set(issues)],limitations:["Structural coordinate scan only; no topology or projection verification","CRS requires explicit verified declaration; no numeric inference"]}}

export function escapeXml(x){return String(x??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&apos;"}[c]))}

export function renderPointMap(features,spec){if(spec.crs!=="EPSG:4326"||!spec.title||!spec.source||!spec.units||!Array.isArray(features)||!features.length)throw Error("Explicit WGS84, title, source, units, and features required");const ext=spec.extent;if(!Array.isArray(ext)||ext.length!==4||!ext.every(Number.isFinite)||ext[0]>=ext[2]||ext[1]>=ext[3]||ext[0]<-180||ext[2]>180||ext[1]<-90||ext[3]>90)throw Error("Valid non-antimeridian extent required");const w=800,h=600,left=75,top=95,plotW=650,plotH=390,sc=Math.min(plotW/(ext[2]-ext[0]),plotH/(ext[3]-ext[1])),pw=(ext[2]-ext[0])*sc,ph=(ext[3]-ext[1])*sc,dx=left+(plotW-pw)/2,dy=top+(plotH-ph)/2;const cx=x=>dx+(x-ext[0])*sc,cy=y=>dy+(ext[3]-y)*sc;const pointSvg=features.map(f=>{const [x,y]=f.coordinates??[];if(!Number.isFinite(x)||!Number.isFinite(y)||x<ext[0]||x>ext[2]||y<ext[1]||y>ext[3])throw Error("Point outside specified extent");return `<circle cx="${cx(x)}" cy="${cy(y)}" r="4" fill="#165b86"><title>${escapeXml(f.name)}</title></circle>`}).join("");return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><rect width="800" height="600" fill="white"/><g font-family="sans-serif" fill="#172b3a"><text x="400" y="38" text-anchor="middle" font-size="22">${escapeXml(spec.title)}</text><text x="400" y="62" text-anchor="middle" font-size="13">Geographic coordinate plot (degrees; not equal-area or distance-preserving)</text><rect x="${dx}" y="${dy}" width="${pw}" height="${ph}" fill="#f5f7fa" stroke="#465968"/>${pointSvg}<text x="${dx}" y="${dy+ph+18}" font-size="11">${ext[0]}°</text><text x="${dx+pw}" y="${dy+ph+18}" font-size="11" text-anchor="end">${ext[2]}°</text><text x="${dx-6}" y="${dy+10}" font-size="11" text-anchor="end">${ext[3]}°</text><text x="${dx-6}" y="${dy+ph}" font-size="11" text-anchor="end">${ext[1]}°</text><text x="55" y="520" font-size="13">● ${escapeXml(spec.units)} | ${features.length} features</text><text x="55" y="545" font-size="12">Source: ${escapeXml(spec.source)} | EPSG:4326</text><text x="55" y="568" font-size="11">No metric scale: degrees vary in ground distance. Verify rendering and label layout before publication.</text></g></svg>`}

export function guardArchiveNames(names){for(const name of names){if(typeof name!=="string"||!name||name.includes("\\")||name.startsWith("/")||/^[A-Za-z]:/.test(name)||name.split("/").includes("..")||name.includes("\0"))throw Error("Unsafe archive entry")}return true}

export function checkDelivery(records){return records.map(r=>({artifact_id:r.artifact_id,status:r.status==="PASS"&&(!r.checksum||!r.path)?"UNVERIFIED":r.status,limitation:r.status==="PASS"&&(!r.checksum||!r.path)?"Missing checksum/path":null}))}

/**
 * ح09: Strictly separate dataset readiness tiers (CANDIDATE vs INSPECTED vs FIT_FOR_QUESTION).
 * Never promotes unknown CRS or NoData-coerced-to-zero datasets to FIT_FOR_QUESTION.
 */
export function classifyDatasetReadiness(datasets=[]){
 if(!Array.isArray(datasets))throw Error("datasets array required");
 return datasets.map(d=>{
  const id=String(d?.id||"").trim();
  if(!id)throw Error("Each dataset requires an id");
  const blockers=[];
  const physicallyInspected=d.physically_inspected===true;
  const hasCrs=typeof d.crs==="string"&&d.crs.trim().length>0&&d.crs.trim().toUpperCase()!=="UNKNOWN";
  const nodataPreserved=d.nodata_coerced_to_zero!==true;
  const licenseCleared=d.license_verified===true;
  const questionMatched=d.units_and_period_matched===true;
  if(!physicallyInspected)blockers.push("NOT_PHYSICALLY_INSPECTED");
  if(!hasCrs)blockers.push("UNKNOWN_CRS_MUST_REMAIN_UNKNOWN");
  if(!nodataPreserved)blockers.push("NODATA_COERCED_TO_ZERO");
  if(!licenseCleared)blockers.push("LICENSE_NOT_VERIFIED");
  if(!questionMatched)blockers.push("UNITS_OR_PERIOD_UNMATCHED");
  const readiness=!physicallyInspected
   ?"CANDIDATE"
   :(blockers.length===0?"FIT_FOR_QUESTION":"INSPECTED_NOT_FIT");
  return {
   id,
   readiness,
   crs:hasCrs?d.crs.trim():"UNKNOWN",
   nodata_preserved:nodataPreserved,
   blockers,
  };
 });
}

const KNOWN_OCR_ENGINES=new Set(["Waraqa","PaddleOCR-VL-1.8","Tesseract","TEXT_LAYER_DIRECT","NONE"]);

/**
 * ح10: Build host/engine/version/file/language OCR & native-render receipt matrix,
 * enforcing OCR evidence review before citation and invalidating page-index evidence after layout changes.
 */
export function buildOcrAndRenderReceiptMatrix({
 host_id="local-host",
 ocr_runs=[],
 native_word_available=false,
 native_refresh_executed=false,
 layout_changed_after_index_check=false,
}={}){
 const rows=(Array.isArray(ocr_runs)?ocr_runs:[]).map(r=>{
  const engine=KNOWN_OCR_ENGINES.has(r?.engine)?r.engine:"NONE";
  const usedOcr=["Waraqa","PaddleOCR-VL-1.8","Tesseract"].includes(engine);
  return {
   file:r?.file||null,
   language:r?.language||"unknown",
   engine,
   engine_version:r?.engine_version||"UNSPECIFIED",
   pages_total:Number.isSafeInteger(r?.pages_total)?r.pages_total:0,
   pages_read:Number.isSafeInteger(r?.pages_read)?r.pages_read:0,
   unreadable_regions:Array.isArray(r?.unreadable_regions)?r.unreadable_regions:[],
   status:r?.status||(engine==="NONE"?"BLOCKED_EXTERNAL":"EXECUTED"),
   numeric_and_table_review_required:usedOcr,
  };
 });
 const wordStatus=!native_word_available
  ?"NATIVE_NOT_RUN"
  :(native_refresh_executed
    ?(layout_changed_after_index_check?"INDEX_EVIDENCE_STALE_LAYOUT_CHANGED":"NATIVE_REFRESH_EXECUTED_VERIFY_RENDERED_PDF")
    :"NATIVE_AVAILABLE_NOT_RUN");
 return {
  schema_version:"1.0",
  host_id,
  ocr_matrix:rows,
  native_word_status:wordStatus,
  index_evidence_valid:wordStatus==="NATIVE_REFRESH_EXECUTED_VERIFY_RENDERED_PDF"&&!layout_changed_after_index_check,
  limitations:"Host- and file-specific OCR/render matrix; OCR-extracted numbers and tables require human/source verification before serving as scientific evidence.",
 };
}
