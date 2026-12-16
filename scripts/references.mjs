import {createHash} from "node:crypto";
import {renderWithCsl} from "./csl_processor.mjs";

const editionFields = {
  volume: ["volume", "VL", "volume"], issue: ["issue", "IS", "number"], pages: ["page", "SP", "pages"],
  edition: ["edition", "ET", "edition"], version: ["version", null, "version"],
  publisher: ["publisher", "PB", "publisher"], publisher_place: ["publisher-place", "CY", "address"],
  isbn: ["ISBN", "SN", "isbn"], issn: ["ISSN", "SN", "issn"],
  archive: ["archive", "DB", "archive"], archive_location: ["archive_location", "AN", "archive_location"],
  genre: ["genre", "M3", "type"],
};

const PUBLICATION_REVIEW_REQUIRED = new Set([
  "RETRACTED", "RETRACTED_NOTICE", "WITHDRAWN", "EXPRESSION_OF_CONCERN",
  "UPDATE_RELATION_REVIEW_REQUIRED", "UPDATE_NOTICE_REVIEW_REQUIRED",
]);

function cleanLine(value) {
  if (typeof value !== "string" || /[\u0000-\u001f\u007f]/u.test(value)) throw Error("Single-line bibliographic text required");
  return value.trim();
}

export function normalizeReference(record) {
  if (!record || typeof record.id !== "string" || !record.id.trim() || typeof record.title !== "string" ||
      !record.title.trim() || !Array.isArray(record.authors)) throw Error("Explicit reference ID, title and author array required");
  const id = cleanLine(record.id);
  if (!/^[A-Za-z0-9_.:-]+$/.test(id)) throw Error("Safe reference ID required");
  const authors = record.authors.map(author => {
    if (author.literal) return {literal:cleanLine(author.literal)};
    if (!author.family) throw Error("Author family or literal name required");
    return {family:cleanLine(author.family), given:author.given ? cleanLine(author.given) : ""};
  });
  const doi = record.doi ? cleanLine(record.doi).replace(/^https?:\/\/(?:dx\.)?doi\.org\//i, "").replace(/^doi:\s*/i, "").toLowerCase() : null;
  if (doi !== null && !/^10\.\d{4,9}\/[^\s?#]+$/.test(doi)) throw Error("Malformed DOI, retain separately for review");
  const year = record.year ?? null;
  if (year !== null && (!Number.isInteger(year) || year < 1 || year > 9999)) throw Error("Invalid year");
  const url = record.url ? cleanLine(record.url) : null;
  if (url && !/^https?:\/\/[^\s]+$/i.test(url)) throw Error("HTTP(S) source URL required");
  const status = record.verification_status ?? "UNVERIFIED";
  if (!["VERIFIED_METADATA", "UNVERIFIED", "MISMATCH", "REVIEWED_SOURCE"].includes(status)) throw Error("Unknown source verification status");
  const fields = {};
  for (const field of [...Object.keys(editionFields), "institution"]) {
    if (record[field] === undefined || record[field] === null) continue;
    const value = Number.isSafeInteger(record[field]) && record[field] >= 0 ? String(record[field]) : cleanLine(record[field]);
    if (value) fields[field] = value;
  }
  return {id, title:cleanLine(record.title), authors, doi, year, url,
    venue:record.venue ? cleanLine(record.venue) : null, language:record.language ? cleanLine(record.language) : null,
    kind:record.kind ?? "article-journal", verification_status:status, publication_status:record.publication_status ?? "UNVERIFIED",
    access_level:record.access_level ?? "METADATA_ONLY", source_locator:record.source_locator ?? null, ...fields};
}

export function exportReferences(records,opts={}){const {allowUnverified=false}=opts;if(!Array.isArray(records)||!records.length)throw Error("References required");const seen=new Set(),accepted=[],excluded=[];for(const raw of records){const x=normalizeReference(raw);if(seen.has(x.id))throw Error("Duplicate reference ID");seen.add(x.id);if(PUBLICATION_REVIEW_REQUIRED.has(x.publication_status)||x.verification_status==="MISMATCH"||!allowUnverified&&!["VERIFIED_METADATA","REVIEWED_SOURCE"].includes(x.verification_status)){excluded.push({id:x.id,reason:"Identity or publication status requires review"});continue}accepted.push(x)}
 const ris=accepted.map(x=>{const types={"article-journal":"JOUR",book:"BOOK",thesis:"THES",report:"RPRT",dataset:"DATA","paper-conference":"CONF"};return [`TY  - ${types[x.kind]??"GEN"}`,`ID  - ${x.id}`,`TI  - ${x.title}`,...x.authors.map(a=>`AU  - ${a.literal??[a.family,a.given].filter(Boolean).join(", ")}`),...(x.year?[`PY  - ${x.year}`]:[]),...(x.venue?[`JO  - ${x.venue}`]:[]),...(x.doi?[`DO  - ${x.doi}`]:[]),...(x.url?[`UR  - ${x.url}`]:[]),...(x.language?[`LA  - ${x.language}`]:[]),...risEditionFields(x),"ER  - "].join("\n")}).join("\n\n");
 const tex=s=>String(s).replace(/[\\{}%$&#_^~]/g,c=>({"\\":"\\textbackslash{}","{":"\\{","}":"\\}","%":"\\%","$":"\\$","&":"\\&","#":"\\#","_":"\\_","^":"\\textasciicircum{}","~":"\\textasciitilde{}"}[c]));
 const bibtex=accepted.map(x=>{const type={"article-journal":"article",book:"book",thesis:bibtexThesisType(x.genre),report:"techreport","paper-conference":"inproceedings"}[x.kind]??"misc";const fields=[["title",tex(x.title)],["author",x.authors.map(a=>a.literal?"{"+tex(a.literal)+"}":tex(a.family)+(a.given?", "+tex(a.given):"")).join(" and ")],["year",x.year],[x.kind==="paper-conference"?"booktitle":"journal",["article-journal","paper-conference"].includes(x.kind)&&x.venue?tex(x.venue):null],["doi",x.doi?tex(x.doi):null],["url",x.url?tex(x.url):null],["language",x.language?tex(x.language):null],...mappedFields(x,2).map(([key,value])=>[key,tex(value)]),...(x.institution?[[x.kind==="thesis"?"school":"institution",tex(x.institution)]]:[])].filter(([,v])=>v!==null&&v!=="");return `@${type}{${x.id},\n${fields.map(([k,v])=>`  ${k} = {${v}}`).join(",\n")}\n}`}).join("\n\n");
 const csl=accepted.map(x=>({id:x.id,type:x.kind,title:x.title,author:x.authors,...(x.year?{issued:{"date-parts":[[x.year]]}}:{}),...(x.venue?{"container-title":x.venue}:{}),...(x.doi?{DOI:x.doi}:{}),...(x.url?{URL:x.url}:{}),...(x.language?{language:x.language}:{}),...(x.institution?{publisher:x.institution}:{}),...Object.fromEntries(mappedFields(x,0))}));
 const formats = {ris:ris ? ris+"\n" : "", bibtex:bibtex ? bibtex+"\n" : "", csl};
 const sidecar = opts?.include_roundtrip_sidecar === true ? {
   schema_version:1, records:accepted,
   hashes:Object.fromEntries(Object.entries(formats).map(([kind,data]) => [kind, referenceExportDigest(kind,data)]))
 } : null;
 return {status:"EXPORT_DRAFT_REVIEW_REQUIRED",accepted:accepted.map(x=>({id:x.id,verification_status:x.verification_status,publication_status:x.publication_status})),excluded,...formats,
   ...(opts?.csl_style ? {rendered_bibliography:renderCslBibliography(records,{style:opts.csl_style,allowUnverified:opts.allowUnverified})} : {}),
   ...(opts?.csl_request ? {rendered_csl:renderWithCsl(csl,opts.csl_request)} : {}),
   ...(sidecar ? {roundtrip_sidecar:sidecar,roundtrip_sidecar_sha256:referenceExportDigest("csl",sidecar)} : {}),
   limitations:"Exports of supplied records only. No independent identity, publication or claim verification. Inspect formatted citations and imports in the target reference manager."}}

function referenceExportDigest(format, content) {
  const bytes = format === "csl" ? JSON.stringify(content) : content;
  return createHash("sha256").update(bytes).digest("hex");
}

export function restoreReferenceExport({format,content,sidecar,expected_sidecar_sha256}) {
  if (!["ris","bibtex","csl"].includes(format) || sidecar?.schema_version !== 1 ||
      !Array.isArray(sidecar.records) || !sidecar.records.length || sidecar.records.length > 5000 ||
      (format === "csl" ? !Array.isArray(content) : typeof content !== "string")) throw Error("Reference export and sidecar required");
  if (typeof expected_sidecar_sha256 !== "string" || referenceExportDigest("csl",sidecar) !== expected_sidecar_sha256) {
    throw Error("Reference sidecar differs from the recorded fingerprint");
  }
  if (referenceExportDigest(format,content) !== sidecar.hashes?.[format]) throw Error("Reference export differs from its sidecar");
  const records = sidecar.records.map(normalizeReference);
  const recomputed = exportReferences(records,{allowUnverified:true});
  if (referenceExportDigest(format,recomputed[format]) !== sidecar.hashes[format]) throw Error("Reference sidecar metadata differs from export");
  return {status:"RESTORED_EXPORT_DRAFT_REVIEW_REQUIRED",records,format};
}

const CSL_STYLES=new Set(["apa","chicago","ieee","arabic_academic"]);

export function renderCslBibliography(records,{style="apa",allowUnverified=false}={}){
 if(!CSL_STYLES.has(style))throw Error(`Unsupported CSL style '${style}'; expected apa, chicago, ieee, or arabic_academic`);
 if(!Array.isArray(records)||!records.length)throw Error("References required");
 const seen=new Set(),accepted=[],excluded=[];
 for(const raw of records){
  const x=normalizeReference(raw);
  if(seen.has(x.id))throw Error("Duplicate reference ID");
  seen.add(x.id);
  if(PUBLICATION_REVIEW_REQUIRED.has(x.publication_status)||x.verification_status==="MISMATCH"||(!allowUnverified&&!["VERIFIED_METADATA","REVIEWED_SOURCE"].includes(x.verification_status))){
   excluded.push({id:x.id,reason:"Identity or publication status requires review"});continue;
  }
  accepted.push(x);
 }
 const fmtAuthors=authors=>{
  if(!authors.length)return style==="arabic_academic"?"[بدون مؤلف]":"[No author]";
  const sep=style==="arabic_academic"?"، ":", ";
  const parts=authors.map(a=>a.literal?a.literal:(a.given?`${a.family}${sep}${style==="apa"?a.given[0]+".":a.given}`:a.family));
  return parts.join(sep);
 };
 const ordered=style==="ieee"?accepted:[...accepted].sort((a,b)=>fmtAuthors(a.authors).localeCompare(fmtAuthors(b.authors))||(a.year??0)-(b.year??0));
 const lines=ordered.map((x,idx)=>{
  const auth=fmtAuthors(x.authors);
  const yr=x.year??(style==="arabic_academic"?"د.ت.":"n.d.");
  const tail=x.doi?`https://doi.org/${x.doi}`:(x.url??"");
  if(style==="ieee")return `[${idx+1}] ${auth}, "${x.title}," ${x.venue?x.venue+", ":""}${yr}.${tail?" "+tail:""}`.trim();
  if(style==="chicago")return `${auth}. ${yr}. "${x.title}."${x.venue?" "+x.venue+".":""}${tail?" "+tail+"." : ""}`.trim();
  if(style==="arabic_academic")return `${auth} (${yr}). ${x.title}.${x.venue?" "+x.venue+".":""}${tail?" "+tail:""}`.trim();
  return `${auth} (${yr}). ${x.title}.${x.venue?" "+x.venue+".":""}${tail?" "+tail:""}`.trim();
 });
 return {status:"RENDERED_DRAFT_VERIFY_STYLE",style,count:lines.length,excluded,entries:lines,text:lines.join("\n"),limitations:"Deterministic draft CSL-style rendering of supplied records; verify institutional punctuation conventions."};
}
function mappedFields(record,index) {
  return Object.entries(editionFields).flatMap(([field, columns])=>record[field] && columns[index] ? [[columns[index],record[field]]] : []);
}

function bibtexThesisType(genre = "") {
  if (/master|ماجستير/iu.test(genre)) return "mastersthesis";
  if (/doctor|ph\.?d|دكتوراه/iu.test(genre)) return "phdthesis";
  return "misc";
}

function risEditionFields(record) {
  const fields = mappedFields(record,1).flatMap(([tag,value])=>{
    if (tag !== "SP") return [`${tag}  - ${value}`];
    const pages = /^(\d+)\s*[-–]\s*(\d+)$/.exec(value);
    return pages ? [`SP  - ${pages[1]}`, `EP  - ${pages[2]}`] : [`SP  - ${value}`];
  });
  if (record.institution && !record.publisher) fields.push(`PB  - ${record.institution}`);
  return fields;
}

export function citationNetwork(records){if(!Array.isArray(records)||!records.length)throw Error("Observed bibliographic records required");const ids=new Set(),years={},authors=new Map(),links=[],missingTargets=new Set();for(const r of records){if(typeof r.id!=="string"||!r.id||ids.has(r.id))throw Error("Unique work IDs required");ids.add(r.id)}for(const r of records){if(Number.isInteger(r.year))years[r.year]=(years[r.year]??0)+1;for(const a of r.authors??[]){if(!a.orcid&&!a.local_identity_verified)continue;const k=a.orcid??a.local_identity_verified;if(typeof k!=="string")throw Error("Explicit author identifier required");if(!authors.has(k))authors.set(k,new Set());authors.get(k).add(r.id)}for(const target of new Set(r.cites??[])){if(target===r.id)continue;if(!ids.has(target))missingTargets.add(target);else links.push({source:r.id,target})}}return{works:ids.size,year_counts:years,author_counts:[...authors].map(([id,works])=>({id,works:works.size})),observed_internal_links:links,external_cited_ids:[...missingTargets],coverage:"SUPPLIED_RECORDS_ONLY",limitations:"Missing citation links are not evidence of no citation. No name-only author merging, citation-quality ranking or database-wide inference."}}

export function reviewLedger(records){if(!Array.isArray(records))throw Error("Explicit screening records required");const seen=new Set(),counts={identified:0,duplicates:0,title_abstract_excluded:0,full_text_excluded:0,included:0,pending:0},entries=[];for(const r of records){if(typeof r.id!=="string"||!r.id||seen.has(r.id))throw Error("Unique screening ID required");seen.add(r.id);counts.identified++;let bucket;switch(r.decision){case "duplicate":if(!r.duplicate_of||r.duplicate_of===r.id||!r.reason)throw Error("Duplicate reason and original ID required");bucket="duplicates";break;case "exclude":if(!r.reason||!["title_abstract","full_text"].includes(r.stage))throw Error("Exclusion stage and reason required");bucket=r.stage+"_excluded";break;case "include":if(r.stage!=="full_text"||r.full_text_reviewed!==true)throw Error("Full-text review confirmation required for this protocol");bucket="included";break;case "pending":bucket="pending";break;default:throw Error("Unknown screening decision")}counts[bucket]++;entries.push({id:r.id,stage:r.stage??null,decision:r.decision,reason:r.reason??null,duplicate_of:r.duplicate_of??null})}
 for(const e of entries)if(e.duplicate_of&&!seen.has(e.duplicate_of))throw Error("Duplicate original not in ledger");return{counts,entries,reconciled:counts.identified===counts.duplicates+counts.title_abstract_excluded+counts.full_text_excluded+counts.included+counts.pending,limitations:"Explicit supplied decisions only; simplified mutually exclusive counts, not a complete PRISMA flow or quality assessment."}}
