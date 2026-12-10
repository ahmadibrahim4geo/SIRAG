// SIRAG P13 reference implementation — Evidence Tier Ladder (addendum §2).
// Reference only: the executing agent moves this to core/quality-gates/evidence-tiers.mjs
// and wires it into knowledge-governance-v10.mjs / quality-max.mjs.

export const TIERS = Object.freeze({
  AUTOMATED_FIXTURE: { level: 0, human: false },
  EXTERNAL_GOLD_EVALUATED: { level: 1, human: false },
  SOURCE_ATTESTED: { level: 1, human: false },
  SOURCE_CORROBORATED: { level: 1, human: false },
  PUBLISHED_EXAMPLE_REPRODUCED: { level: 1, human: false },
  AI_CRITIC_REVIEWED: { level: 2, human: false, silver: true },
  AI_JURY_REVIEWED: { level: 2, human: false, silver: true },
  POINT_OF_USE_ACCEPTED: { level: 3, human: true },
  OWNER_CHECKED: { level: 4, human: true },
  INDEPENDENT_HUMAN_REVIEWED: { level: 5, human: true },
});

// Legacy vocabulary -> ladder (G1). OWNER_REVIEWED is mapped conservatively:
// it only becomes OWNER_CHECKED when the record proves the owner personally acted.
export const LEGACY_ALIASES = Object.freeze({
  AUTOMATED_VERIFIED: "AUTOMATED_FIXTURE",
  FIXTURE_ONLY: "AUTOMATED_FIXTURE",
  NUMERIC_ONLY: "AUTOMATED_FIXTURE",
  NUMERIC_VERIFIED_PENDING_PEER_REVIEW: "AUTOMATED_FIXTURE",
  PASS_AUTOMATED_FIXTURE: "AUTOMATED_FIXTURE",
  HUMAN_PILOT_REVIEW: "POINT_OF_USE_ACCEPTED",
  SILVER: "AI_CRITIC_REVIEWED",
});

export const BLOCKING_STATES = new Set(["CONFLICTED", "AWAITING_RESEARCHER_FEEDBACK"]);

export function normalizeTier(record) {
  const raw = String(record?.tier ?? "").toUpperCase();
  if (raw === "OWNER_REVIEWED") {
    return record?.actor?.kind === "human" && record?.actor?.role === "owner" ? "OWNER_CHECKED" : "AI_CRITIC_REVIEWED";
  }
  if (TIERS[raw]) return raw;
  if (LEGACY_ALIASES[raw]) return LEGACY_ALIASES[raw];
  throw new Error(`Unknown evidence tier: ${raw || "<empty>"}`);
}

/**
 * Validate a single evidence record. Returns { ok, errors, tier }.
 * Rules R-T1..R-T4 of the addendum.
 */
export function validateRecord(record, { currentInputSha256 } = {}) {
  const errors = [];
  let tier;
  try {
    tier = normalizeTier(record);
  } catch (e) {
    return { ok: false, errors: [e.message], tier: null };
  }
  const def = TIERS[tier];
  const actorKind = record?.actor?.kind;

  // R-T1: an AI actor can never grant a human tier.
  if (def.human && actorKind !== "human") {
    errors.push(`R-T1: tier ${tier} requires a human actor; got ${actorKind ?? "unknown"}`);
  }
  if (tier === "INDEPENDENT_HUMAN_REVIEWED") {
    const reviewers = Array.isArray(record.reviewers) ? record.reviewers.filter((r) => r?.kind === "human" && r?.id) : [];
    if (new Set(reviewers.map((r) => r.id)).size < 2) errors.push("R-T1: INDEPENDENT_HUMAN_REVIEWED needs >= 2 distinct human reviewers");
    if (typeof record.agreement !== "number") errors.push("R-T1: INDEPENDENT_HUMAN_REVIEWED needs an inter-rater agreement value");
  }
  if (tier === "AI_JURY_REVIEWED") {
    const models = new Set((record.models ?? []).map(String));
    if (models.size < 2) errors.push("AI_JURY_REVIEWED needs >= 2 distinct models");
    if (typeof record.agreement !== "number") errors.push("AI_JURY_REVIEWED needs Krippendorff alpha in record.agreement");
  }
  // G11: critic must not review inside the producing session.
  if (def.silver && record.producer_session_id && record.producer_session_id === record.critic_session_id) {
    errors.push("G11: critic_session_id must differ from producer_session_id");
  }
  // R-T2
  if (BLOCKING_STATES.has(String(record.state ?? "").toUpperCase())) {
    errors.push(`R-T2: record is ${record.state}; cannot count toward a gate`);
  }
  // R-T3
  for (const f of ["evidence_locator", "tool_version", "input_sha256"]) {
    if (!record[f]) errors.push(`R-T3: missing ${f}`);
  }
  // E-T1 grants cannot rest on model knowledge alone (§3.2-5).
  if (def.level === 1 && record.basis === "MODEL_KNOWLEDGE_ONLY") {
    errors.push("E-T1 tier cannot be based on MODEL_KNOWLEDGE_ONLY");
  }
  // R-T4: input changed -> tier void.
  if (currentInputSha256 && record.input_sha256 && currentInputSha256 !== record.input_sha256) {
    errors.push("R-T4: input hash changed; tier invalidated (back to AUTOMATED_FIXTURE)");
  }
  return { ok: errors.length === 0, errors, tier };
}

/** Highest valid tier among records for one capability (R-T5: report actual, not planned). */
export function highestActualTier(records, opts) {
  let best = null;
  for (const r of records) {
    const v = validateRecord(r, opts);
    if (!v.ok) continue;
    if (!best || TIERS[v.tier].level > TIERS[best].level) best = v.tier;
  }
  return best;
}

/**
 * Evaluate release readiness against a profile: { gateId: minimumTierName }.
 * capabilities: { gateId: [records...] }
 */
export function evaluateReleaseReadiness(capabilities, profile) {
  const results = {};
  let ready = true;
  for (const [gate, minTier] of Object.entries(profile)) {
    if (!TIERS[minTier]) throw new Error(`Profile uses unknown tier ${minTier}`);
    const actual = highestActualTier(capabilities[gate] ?? []);
    const pass = actual !== null && TIERS[actual].level >= TIERS[minTier].level;
    if (!pass) ready = false;
    results[gate] = { required: minTier, actual: actual ?? "NONE", status: pass ? "PASS" : "FAIL" };
  }
  return { ready, results };
}

// Addendum §6.2 stable profile (gate ids are illustrative; map to real gate ids on integration).
export const STABLE_PROFILE_V4_2 = Object.freeze({
  "S2-Q1-quran-false-positive": "EXTERNAL_GOLD_EVALUATED",
  "S2-Q2-diacritic-precision": "EXTERNAL_GOLD_EVALUATED",
  "S2-Q4-shawahid": "SOURCE_ATTESTED",
  "S3-WP14-retraction": "EXTERNAL_GOLD_EVALUATED",
  "S3-WP17-translation-tier1": "EXTERNAL_GOLD_EVALUATED",
  "S3-WP18-geolex-core": "SOURCE_ATTESTED",
  "S3-WP19-methods-core": "PUBLISHED_EXAMPLE_REPRODUCED",
  "S4-WP26-acr-silver": "AI_CRITIC_REVIEWED",
  "S5-WP21-visual": "AI_CRITIC_REVIEWED",
});
