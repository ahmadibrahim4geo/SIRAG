export function findCandidates(registry,query){
 if(!Array.isArray(registry)||typeof query!=="string"||!query.trim())throw Error("Registry and query required");
 const q=query.toLowerCase().trim();return registry.filter(r=>[r.id,r.canonical_url,r.plan_context].some(x=>typeof x==="string"&&x.toLowerCase().includes(q))).map(r=>({id:r.id,url:r.canonical_url,status:r.status,mode:r.integration_mode,version:r.version_or_commit,license_verified:r.license_verified===true,automatic_execution:false}));
}

export function inspectAtlasCatalog(records, { topic } = {}) {
 const staged = records?.format === "sirag-easi-staging-v1";
 if (staged) records = records.candidates;
 if (!Array.isArray(records) || records.length > 20000) throw Error("Expected a bounded Atlas JSON catalog");
 if (topic !== undefined && (typeof topic !== "string" || !topic.trim())) throw Error("Expected an exact topic");
 const seen = new Set(), candidates = [], counts = new Map();
 for (const row of records) {
  if (!row || typeof row.atlas_id !== "string" || !/^[a-f0-9]{24}$/u.test(row.atlas_id) || seen.has(row.atlas_id)) {
   throw Error("Expected unique 24-character Atlas IDs");
  }
  if (typeof row.title !== "string" || !row.title.trim() || row.title.length > 300 || /[\p{Cc}\p{Cf}]/u.test(row.title)) {
   throw Error("Invalid Atlas title");
  }
  const url = "https://agentskillsatlas.com/skill/?id=" + row.atlas_id;
  if ((staged ? row.discovery_url : row.atlas_url) !== url) throw Error("Unexpected Atlas listing URL");
  if (row.topics !== undefined && typeof row.topics !== "string") throw Error("Invalid Atlas topics");
  const topics = row.topics === undefined ? [row.topic] : row.topics.split(";");
  if (topics.some(label => typeof label !== "string" || !/^[A-Za-z0-9_]{1,100}$/u.test(label)) || new Set(topics).size !== topics.length) {
   throw Error("Expected structured Atlas topic identifiers");
  }
  seen.add(row.atlas_id);
  for (const label of topics) counts.set(label, (counts.get(label) ?? 0) + 1);
  if (topic === undefined || topics.includes(topic)) {
   candidates.push({ id: row.atlas_id, title: row.title, listing_url: url, topics, status: "CANDIDATE", source_verified: false, license_verified: false, automatic_execution: false });
  }
 }
 return { status: "REFERENCE_CATALOG_ONLY", total: seen.size, topic_counts: Object.fromEntries(counts), candidates };
}
