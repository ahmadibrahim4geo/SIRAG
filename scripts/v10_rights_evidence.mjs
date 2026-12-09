/* Check presence of source rights evidence without authorizing redistribution. */
export function inspectRightsEvidence(sources,attributions,paths,bundle){
 const seen=new Set(),attrib=new Set(attributions.map(x=>x.source_id)),pkg=new Set(bundle);
 return sources.map(s=>{
  if(typeof s.source_id!=="string"||!s.source_id||seen.has(s.source_id))throw Error("Invalid source ID");seen.add(s.source_id);
  const path=s.evidence_path??null;
  return {source_id:s.source_id,declared_license:s.license_spdx_or_custom??null,disposition:s.disposition??null,declared_redistribution:s.redistribution_allowed??null,evidence_path:path,evidence_path_exists:typeof path==="string"&&paths.has(path),evidence_in_bundle:typeof path==="string"&&pkg.has(path),attribution_record_present:attrib.has(s.source_id),new_redistribution_authorized:false,review:"ITEM_AND_UPSTREAM_REVIEW_REQUIRED"};
 });
}
