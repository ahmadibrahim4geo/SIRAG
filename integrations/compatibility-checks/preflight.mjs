import {assessExternalSkill} from "../../scripts/governance_extensions.mjs";
export function integrationPreflight(record,review){
 if(!record||!review||record.canonical_url!==review.url||record.version_or_commit!==review.commit)return{status:"BLOCKED",reasons:["SOURCE_OR_PIN_MISMATCH"],auto_execute:false};
 return assessExternalSkill({...review,license_verified:record.license_verified===true&&review.license_verified===true});
}
