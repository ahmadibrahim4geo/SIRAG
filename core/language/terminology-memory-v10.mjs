/* V10-R17 Project-Isolated Terminology Decision & Glossary Lock Store + Translation Parity Audit.
 * Covers V10-T049, V10-T050, V10-T051, P04-R06, A20, E08.
 */
import { createHash } from "node:crypto";
import { translationCheck } from "../../scripts/multilingual.mjs";

const nonblank = v => typeof v === "string" && v.trim().length > 0;
const CLAIM_STRENGTH_RANK = Object.freeze({
  exploratory: 1,
  tentative: 2,
  hedged: 2,
  moderate: 3,
  strong: 4,
  absolute: 5
});

const NEGATION_EN = /\b(?:no|not|never|none|neither|nor|without|insignificant|non-significant|absence|lack of)\b/i;
const NEGATION_AR = /(?:لا\s+يوجد|لا\s+توجد|لم\s+|لن\s+|ليس|ليست|غير\s+دال|غير\s+معنوي|دون\s+|انعدام|عدم\s+)/u;

export function createTermStore({ project_id, consent }) {
  if (!nonblank(project_id) || consent !== true) throw Error("Explicit project_id and consent=true required");
  return { schema_version: "1.0", project_id: project_id.trim(), consent: true, version: 0, entries: [], history: [] };
}

/**
 * Lock or update an approved project term with explicit researcher decision, source locator, and version bump.
 * Never silently overwrites; foreign-project updates are strictly rejected (V10-T050).
 */
export function lockProjectTerm(store, project_id, entry) {
  if (!store || store.schema_version !== "1.0" || store.project_id !== project_id || store.consent !== true) {
    throw Error("Terminology store project mismatch or missing consent");
  }
  if (!entry || !nonblank(entry.term_id) || !nonblank(entry.source_lang) || !nonblank(entry.target_lang) ||
      !nonblank(entry.source_term) || !nonblank(entry.approved_target) ||
      !nonblank(entry.decision_id) || !nonblank(entry.source_locator)) {
    throw Error("term_id, languages, source_term, approved_target, decision_id, and source_locator required");
  }
  if (entry.researcher_approved !== true) {
    throw Error("Explicit researcher_approved=true required to lock or update a project term (no silent write)");
  }
  if (entry.origin_project_id && entry.origin_project_id !== project_id) {
    throw Error("Foreign-project term cannot override locked project terminology (V10-T050)");
  }

  const next = structuredClone(store);
  const existingIdx = next.entries.findIndex(e => e.term_id === entry.term_id);
  if (existingIdx >= 0 && entry.expected_prior_version !== next.entries[existingIdx].version) {
    throw Error("Conflicting term update requires matching expected_prior_version and explicit superseding decision");
  }

  const itemVersion = existingIdx >= 0 ? next.entries[existingIdx].version + 1 : 1;
  const record = {
    term_id: entry.term_id.trim(),
    project_id,
    version: itemVersion,
    source_lang: entry.source_lang.toLowerCase(),
    target_lang: entry.target_lang.toLowerCase(),
    source_term: entry.source_term.trim(),
    approved_target: entry.approved_target.trim(),
    forbidden_targets: Array.isArray(entry.forbidden_targets) ? [...new Set(entry.forbidden_targets.filter(nonblank))] : [],
    decision_id: entry.decision_id.trim(),
    source_locator: entry.source_locator.trim(),
    researcher_approved: true,
    receipt_sha256: createHash("sha256").update(JSON.stringify({
      project_id, term_id: entry.term_id.trim(), version: itemVersion,
      source_term: entry.source_term.trim(), approved_target: entry.approved_target.trim(),
      decision_id: entry.decision_id.trim()
    })).digest("hex")
  };

  if (existingIdx >= 0) next.entries[existingIdx] = record;
  else next.entries.push(record);
  next.version += 1;
  next.history.push({ store_version: next.version, term_id: record.term_id, term_version: itemVersion, decision_id: record.decision_id });
  return next;
}

/**
 * Audit a translated pair against project-locked terms, numeric/DOI/unit parity, negation preservation,
 * and claim-strength fidelity (V10-T049..T051 / A20 / E08).
 */
export function checkTranslationTermsAndParity(store, project_id, {
  direction = "en-ar",
  source_text,
  target_text,
  claim_strength_source = null,
  claim_strength_target = null,
  used_hidden_pivot = false
} = {}) {
  if (!store || store.project_id !== project_id) throw Error("Project isolation mismatch");
  if (!nonblank(source_text) || !nonblank(target_text)) throw Error("source_text and target_text required");
  if (used_hidden_pivot === true) throw Error("Hidden English pivot is forbidden (P04-R06 / V10-R16)");

  const [srcLang, tgtLang] = direction.toLowerCase().split("-");
  const issues = [];
  const matchedLockedTerms = [];

  for (const e of store.entries) {
    if (e.source_lang !== srcLang || e.target_lang !== tgtLang) continue;
    if (!source_text.toLowerCase().includes(e.source_term.toLowerCase())) continue;
    const hasApproved = target_text.includes(e.approved_target);
    const badHit = e.forbidden_targets.find(f => target_text.includes(f));
    if (hasApproved) {
      matchedLockedTerms.push({ term_id: e.term_id, approved_target: e.approved_target, version: e.version, decision_id: e.decision_id });
    } else {
      issues.push({
        code: "LOCKED_TERM_MISSING_OR_REPLACED",
        term_id: e.term_id,
        expected: e.approved_target,
        found_forbidden: badHit ?? null,
        decision_id: e.decision_id
      });
    }
  }

  // Numeric/DOI/URL/percentage token parity
  const parity = translationCheck(source_text, target_text);
  if (parity.status !== "TOKENS_PRESERVED_REVIEW_REQUIRED") {
    issues.push({ code: "PROTECTED_TOKEN_PARITY_MISMATCH", detail: parity });
  }

  // Negation polarity guard (catches flipped negation in EN<->AR)
  const srcHasNeg = srcLang === "ar" ? NEGATION_AR.test(source_text) : NEGATION_EN.test(source_text);
  const tgtHasNeg = tgtLang === "ar" ? NEGATION_AR.test(target_text) : NEGATION_EN.test(target_text);
  if (srcHasNeg !== tgtHasNeg) {
    issues.push({ code: "NEGATION_POLARITY_MISMATCH", source_negated: srcHasNeg, target_negated: tgtHasNeg });
  }

  // Claim-strength fidelity guard (hedged source cannot be inflated to absolute target)
  if (claim_strength_source && claim_strength_target) {
    const rSrc = CLAIM_STRENGTH_RANK[claim_strength_source] ?? 0;
    const rTgt = CLAIM_STRENGTH_RANK[claim_strength_target] ?? 0;
    if (rSrc > 0 && rTgt > rSrc) {
      issues.push({ code: "CLAIM_STRENGTH_INFLATED", source: claim_strength_source, target: claim_strength_target });
    }
  }

  return {
    status: issues.length ? "TRANSLATION_AUDIT_FAILED" : "TRANSLATION_AUDIT_PASS_AUTOMATED",
    direction,
    project_id,
    matched_locked_terms: matchedLockedTerms,
    token_parity: parity.status,
    issues,
    human_review: "NOT_RUN"
  };
}
