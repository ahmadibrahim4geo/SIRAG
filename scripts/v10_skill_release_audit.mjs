/* Read-only P01 instruction inventory and structural release preflight. */
export function skillInventory(content){
 const lines=content.split(/\r?\n/);if(lines.at(-1)==="")lines.pop();
 const modes=[],sections=[],seen=new Set(),duplicates=new Map();
 let current=null;
 for(const [i,line] of lines.entries()){
  const h=line.match(/^(#{1,4}) (.+)$/);if(h){if(current)current.end_line=i;current={level:h[1].length,heading:h[2],start_line:i+1,end_line:lines.length};sections.push(current)}
  const m=line.match(/^- \*\*([a-z0-9-]+)\*\* —/);if(m){if(seen.has(m[1]))throw Error("Duplicate mode: "+m[1]);seen.add(m[1]);modes.push(m[1]);}
  const v=line.trim();if(v.length>=40){const a=duplicates.get(v)||[];a.push(i+1);duplicates.set(v,a);}
 }
 const bytes=encodeURIComponent(content).replace(/%[0-9A-F]{2}/g,"x").length;
 return {utf8_bytes:bytes,logical_lines:lines.length,mode_ids:modes,sections,duplicate_exact_long_lines:[...duplicates.values()].filter(x=>x.length>1),token_count:null,tokenizer:null,token_status:"NOT_RUN"};
}

export function compareModes(a,b){if(a.mode_ids.length!==b.mode_ids.length||a.mode_ids.some((x,i)=>x!==b.mode_ids[i]))throw Error("Mode list drift");return a.mode_ids.length}

export function releaseEvidence(r){
 if(r.channel!=="development"&&r.channel!=="rc"&&r.channel!=="stable")throw Error("Invalid channel");
 if(!/^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$/.test(r.product_version))throw Error("Invalid product version");
 if(!/^[a-f0-9]{40}$/.test(r.commit))throw Error("Invalid commit");
 if(r.publish===true){
  if(r.phase!=="P11"||r.owner_approved!==true||r.critical_gates_pass!==true||r.ci?.sha!==r.commit||r.ci?.conclusion!=="success")throw Error("Publication not authorized");
  if(!r.tag||r.tag_commit!==r.commit||!Array.isArray(r.packages)||!r.packages.length||r.packages.some(p=>!/^[a-f0-9]{64}$/.test(p.sha256)||p.commit!==r.commit))throw Error("Release evidence incomplete");
 }
 return {status:r.publish===true?"STRUCTURAL_PREFLIGHT_ONLY":"NO_PUBLICATION_REQUESTED"};
}
