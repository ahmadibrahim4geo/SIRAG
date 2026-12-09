/* V10-R14 Local Evidence Memory with freshness TTL, retraction & hash invalidation.
 * Never stores unlicensed full-text bodies; metadata, locator, and digest only.
 */
const SHA256 = /^[a-f0-9]{64}$/;
const RIGHTS = new Set(["CLEARED", "REFERENCE_ONLY", "UNKNOWN", "RESTRICTED"]);
const ACCESS = new Set(["FULL_TEXT", "ABSTRACT_AVAILABLE", "METADATA_ONLY", "LINK_ONLY", "UNAVAILABLE"]);
const PUB_STATUS = new Set(["CURRENT", "CORRECTED", "RETRACTED", "WITHDRAWN", "EXPRESSION_OF_CONCERN", "UNVERIFIED"]);
const BAD_PUB = new Set(["RETRACTED", "WITHDRAWN", "EXPRESSION_OF_CONCERN"]);

const nonblank = v => typeof v === "string" && v.trim().length > 0;
function parseTs(ts) {
  if (typeof ts !== "string" || !Number.isFinite(Date.parse(ts))) throw Error("Valid ISO timestamp required");
  return Date.parse(ts);
}

export function createEvidenceMemory({ project_id, consent }) {
  if (!nonblank(project_id) || consent !== true) throw Error("Explicit project_id and consent=true required");
  return { schema_version: "1.0", project_id: project_id.trim(), consent: true, records: [] };
}

export function upsertEvidenceRecord(memory, project_id, record) {
  if (!memory || memory.schema_version !== "1.0" || memory.project_id !== project_id || memory.consent !== true) {
    throw Error("Evidence memory project mismatch or consent missing");
  }
  if (!record || typeof record !== "object") throw Error("Evidence record object required");
  // V10-T042: Never store unlicensed full-text bodies in evidence memory
  if (("full_text_body" in record || "raw_text" in record) && record.rights_status !== "CLEARED") {
    throw Error("Unlicensed full-text body cannot be stored in evidence memory (V10-R14)");
  }
  if (!nonblank(record.source_id) || !nonblank(record.version) || !SHA256.test(record.sha256 ?? "") || !nonblank(record.locator)) {
    throw Error("source_id, version, sha256, and locator required");
  }
  if (!RIGHTS.has(record.rights_status) || !ACCESS.has(record.access_status) || !PUB_STATUS.has(record.publication_status)) {
    throw Error("Invalid rights_status, access_status, or publication_status");
  }
  parseTs(record.checked_at);
  if (!Number.isSafeInteger(record.freshness_ttl_days) || record.freshness_ttl_days < 1 || record.freshness_ttl_days > 3650) {
    throw Error("freshness_ttl_days integer 1..3650 required");
  }

  const clean = {
    source_id: record.source_id.trim(),
    version: record.version.trim(),
    sha256: record.sha256,
    rights_status: record.rights_status,
    access_status: record.access_status,
    publication_status: record.publication_status,
    checked_at: record.checked_at,
    freshness_ttl_days: record.freshness_ttl_days,
    locator: record.locator.trim(),
    title: record.title ?? null,
    doi: record.doi ?? null,
    invalidated: BAD_PUB.has(record.publication_status),
    invalidation_reason: BAD_PUB.has(record.publication_status) ? `PUBLICATION_STATUS:${record.publication_status}` : null
  };

  const next = structuredClone(memory);
  const idx = next.records.findIndex(r => r.source_id === clean.source_id);
  if (idx >= 0) next.records[idx] = clean;
  else next.records.push(clean);
  return next;
}

export function queryEvidenceMemory(memory, project_id, source_id, { now, observed_sha256 = null, observed_publication_status = null } = {}) {
  if (!memory || memory.schema_version !== "1.0" || memory.project_id !== project_id || memory.consent !== true) {
    throw Error("Evidence memory project mismatch or consent missing");
  }
  const nowMs = parseTs(now);
  const rec = memory.records.find(r => r.source_id === source_id);
  if (!rec) return { status: "NOT_FOUND", usable: false, record: null, reason: "SOURCE_NOT_IN_MEMORY" };

  const reasons = [];
  if (rec.invalidated) reasons.push(rec.invalidation_reason || "INVALIDATED");
  if (observed_sha256 !== null && observed_sha256 !== rec.sha256) reasons.push("SOURCE_HASH_CHANGED");
  const effPub = observed_publication_status ?? rec.publication_status;
  if (BAD_PUB.has(effPub)) reasons.push(`PUBLICATION_STATUS:${effPub}`);
  const ageDays = (nowMs - parseTs(rec.checked_at)) / 86_400_000;
  if (ageDays < 0 || ageDays > rec.freshness_ttl_days) reasons.push("FRESHNESS_EXPIRED");

  if (reasons.length) {
    return { status: "WITHHOLD_REVALIDATE", usable: false, record: structuredClone(rec), reasons };
  }
  return { status: "VALID_CACHED_IDENTITY_AND_LOCATOR", usable: true, record: structuredClone(rec), reasons: [] };
}

export function invalidateEvidenceRecord(memory, project_id, source_id, reason) {
  if (!memory || memory.project_id !== project_id) throw Error("Project mismatch");
  if (!nonblank(reason)) throw Error("Invalidation reason required");
  const next = structuredClone(memory);
  const rec = next.records.find(r => r.source_id === source_id);
  if (!rec) throw Error("Unknown source_id: " + source_id);
  rec.invalidated = true;
  rec.invalidation_reason = reason.trim();
  return next;
}
