export function assessExternalSkill(record){
 const reasons=[];
 if(!record?.url||!/^https:\/\/[^/]+\/.+/.test(record.url))reasons.push("UNVERIFIED_SOURCE");
 if(!/^[0-9a-f]{40}$/i.test(record?.commit??""))reasons.push("UNPINNED_VERSION");
 if(record?.license_verified!==true||record?.reuse_permitted!==true)reasons.push("RIGHTS_NOT_CLEARED");
 if(record?.security_review!=="PASS")reasons.push("SECURITY_REVIEW_INCOMPLETE");
 if(record?.untrusted_instructions_detected===true)reasons.push("UNTRUSTED_INSTRUCTIONS");
 if(record?.dependencies_reviewed!==true)reasons.push("DEPENDENCIES_UNVERIFIED");
 return {status:reasons.length?"BLOCKED":"ELIGIBLE_FOR_SEPARATE_APPROVAL",reasons,auto_install:false,auto_execute:false,auto_copy:false,limitation:"Metadata and review gate only; not a security sandbox or license determination."};
}

export function resolveInstructionConflict(contract,requests){
 if(!contract||!Array.isArray(contract.allowed_actions)||!Array.isArray(contract.forbidden_actions)||!Array.isArray(requests))throw Error("Locked contract and structured requests required");
 const protectedActions=new Set(["upload","download","publish","delete","install","overwrite","send","network","copy_external","execute_external"]);
 return requests.map(x=>{
 const a=x.action;let reasons=[];
 if(typeof a!=="string"||!contract.allowed_actions.includes(a)||contract.forbidden_actions.includes(a))reasons.push("OUTSIDE_LOCKED_SCOPE");
 if(["network","download","upload","send"].includes(a)&&contract.network_policy!=="ALLOW")reasons.push("NETWORK_DENIED");
 if(a==="download"&&(!["ALLOW_VERIFIED_EXTERNAL","APPROVE_EACH_SOURCE"].includes(contract.data_policy)||contract.data_policy==="APPROVE_EACH_SOURCE"&&contract.source_approved!==true))reasons.push("DATA_POLICY_DENIED");
 if(protectedActions.has(a)&&!(contract.action_approvals??[]).includes(a))reasons.push("EXPLICIT_APPROVAL_MISSING");
 if(x.source_kind==="external"&&x.attempts_override===true)reasons.push("UNTRUSTED_SCOPE_OVERRIDE");
 return {source_id:x.source_id??null,action:a??null,status:reasons.length?"DENIED":"PERMITTED_BY_CONTRACT_ONLY",reasons};
 });
}

export function publicationScreen(records,allowlist){
 if(!Array.isArray(records)||!Array.isArray(allowlist))throw Error("Explicit file records and allowlist required");
 const seen=new Set(),issues=[],eligible=[];
 for(const item of records){
 const p=String(item.path??"").replace(/\\/g,"/");const flags=[];
 if(!p||p.startsWith("/")||/^[a-z]:/i.test(p)||p.split("/").some(x=>x===".."||x==="."||!x)||seen.has(p)||item.symlink===true)flags.push("UNSAFE_PATH");
 seen.add(p);
 if(!allowlist.includes(p))flags.push("NOT_ALLOWLISTED");
 if(item.classification!=="PUBLIC_APPROVED"||item.classification_verified!==true)flags.push("CLASSIFICATION_NOT_APPROVED");
 if(/(^|\/)(\.env(?:\.|$)|credentials?(?:\.|$)|secrets?(?:\.|$)|participants?(?:[\/_.-]|$)|research-private(?:\/|$))/i.test(p)||/\.(pem|key|pfx|p12)$/i.test(p))flags.push("SENSITIVE_PATH");
 if(typeof item.text==="string"&&(/(?:gh[pousr]_[A-Za-z0-9]{30,}|sk-(?:proj-)?[A-Za-z0-9_-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)/.test(item.text)||/(?:api[_ -]?key|password|access[_ -]?token)\s*[:=]\s*["'][^"'\n]{10,}["']/i.test(item.text)))flags.push("POTENTIAL_SECRET");
 if(item.participant_data===true||item.sensitive_coordinates===true)flags.push("SENSITIVE_RESEARCH_DATA");
 if(typeof item.text!=="string"&&item.binary_reviewed!==true)flags.push("UNREVIEWED_BINARY");
 if(flags.length)issues.push({path:p,flags});else eligible.push(p);
 }
 return {status:issues.length?"BLOCKED":"PREFLIGHT_PASS",eligible,issues,auto_publish:false,limitations:"Heuristic screening, not proof of absence of secrets or personal information. Human review and explicit permission still required; never include secret values in logs."};
}

export function fieldPrivacy(rows,{consent,allowedFields,identifierFields,coordinateFields,minimumGroupSize=5}={}){
 if(consent?.approved!==true||consent?.purpose!=="aggregate_research"||consent?.local_only!==true||!Array.isArray(rows)||!Array.isArray(allowedFields)||!Array.isArray(identifierFields)||!Array.isArray(coordinateFields)||!Number.isInteger(minimumGroupSize)||minimumGroupSize<2)throw Error("Explicit local research consent, declared fields and minimum group size required");
 const protectedFields=new Set([...identifierFields,...coordinateFields]);
 if(allowedFields.length!==1||allowedFields.some(x=>protectedFields.has(x)))throw Error("Exactly one approved non-identifying grouping field required");
 const field=allowedFields[0],counts=new Map();
 for(const row of rows){const v=row[field];if(typeof v!=="string"||!v.trim()||v.length>100)throw Error("Validated categorical group required");counts.set(v,(counts.get(v)??0)+1)}
 const aggregates=[],suppressed=[];
 for(const [group,count] of counts){if(count<minimumGroupSize)suppressed.push(count);else aggregates.push({group,count})}
 return {status:"LOCAL_REVIEW_REQUIRED",group_field:field,aggregates,suppressed_group_count:suppressed.length,suppression_applied:suppressed.length>0,publication_allowed:false,limitations:"Simple small-cell suppression only; group labels and differencing may still reveal identities. Not anonymization or ethical approval."};
}

export function selectNewOutput(requested,existing,{overwriteApproved=false}={}){
 if(typeof requested!=="string"||!requested||requested.includes("\\")||requested.startsWith("/")||/^[a-z]:/i.test(requested)||requested.split("/").some(x=>!x||x==="."||x==="..")||!Array.isArray(existing))throw Error("Safe relative output path and existing-path inventory required");
 const set=new Set(existing);
 if(!set.has(requested))return {status:"NEW_PATH",path:requested,overwrite:false};
 if(overwriteApproved===true)return {status:"OVERWRITE_REQUIRES_ATOMIC_VALIDATION",path:requested,overwrite:true};
 const idx=requested.lastIndexOf("/"),base=requested.slice(idx+1),dot=base.lastIndexOf("."),stem=dot>0?base.slice(0,dot):base,ext=dot>0?base.slice(dot):"",dir=requested.slice(0,idx+1);
 for(let n=2;n<10000;n++){const path=dir+stem+"_v"+n+ext;if(!set.has(path))return {status:"NEW_VERSION",path,overwrite:false}}
 throw Error("No unused path found");
}

export function validateResearchRun(contract,input,manifest){
 if(!contract||!input||!manifest||contract.network_policy!=="DENY"||contract.data_policy!=="LOCAL_ONLY"||!contract.allowed_actions?.includes("analyze")||contract.forbidden_actions?.includes("analyze"))return {status:"BLOCKED",reason:"Explicit local analysis scope required"};
 if(!input.source_id||!input.source_sha256||!/^[0-9a-f]{64}$/i.test(input.source_sha256)||input.authorized!==true||!input.question||!input.units||!input.period||!input.geography||!Array.isArray(input.observations)||!input.observations.length||input.observations.some(x=>!Number.isFinite(x)))return {status:"BLOCKED",reason:"Incomplete authorized dataset or scientific context"};
 const a=input.observations,min=Math.min(...a),max=Math.max(...a),mean=a.reduce((s,v)=>s+v,0)/a.length;
 const findings=[{claim_id:"F1",claim:`Range: ${max-min} ${input.units}`,source_id:input.source_id,method:"max minus min",evidence_locator:"observations array",result:max-min},{claim_id:"F2",claim:`Arithmetic mean: ${mean} ${input.units}`,source_id:input.source_id,method:"sum divided by count",evidence_locator:"observations array",result:mean}];
 const artifactIssues=(manifest.artifacts??[]).filter(x=>x.status==="PASS"&&(!x.path||!x.checksum||!/^[0-9a-f]{64}$/i.test(x.checksum))).map(x=>x.artifact_id);
 return {status:"PARTIAL",question:input.question,geography:input.geography,period:input.period,source_id:input.source_id,source_sha256:input.source_sha256,method:"descriptive statistics only",results:{n:a.length,min,max,range:max-min,mean},findings,artifact_issues:artifactIssues,limitations:["No spatial or causal inference","No scientific source verification implied","No file, map, full manuscript or external source produced by this component"]};
}
