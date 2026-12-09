/* P04 Language Orchestrator, Scoped Role Routing, Selective Bank Retrieval & Corpus Rights Audit
 * Covers P04-R01..R04, V5-R04..R06, AW-R04..R08, V10-R15, V10-R16, V10-T043..T048, E07, E27.
 */
import { assessLanguageSource, verifyProtectedEdits } from "../contracts/language-policy-v10.mjs";
import { canonicalLanguage } from "../../scripts/multilingual.mjs";

const NON_ARABIC_RTL = new Set(["fa", "ur", "he", "ps"]);
const SCOPE_TO_ROLES = Object.freeze({
  spelling: ["orthography"],
  orthography: ["orthography"],
  grammar: ["morphology", "syntax"],
  morphology: ["morphology"],
  syntax: ["syntax"],
  punctuation: ["punctuation"],
  diacritization: ["diacritization"],
  translation: ["translation"],
  style: ["balagha_style"],
  comprehensive_review: ["orthography", "morphology", "syntax", "punctuation", "balagha_style"]
});

const FORBIDDEN_EXPANSIONS_BY_SCOPE = Object.freeze({
  spelling: ["methodology_rewrite", "results_rewrite", "style_rewrite", "syntax_rewrite", "diacritization"],
  orthography: ["methodology_rewrite", "results_rewrite", "style_rewrite", "syntax_rewrite", "diacritization"],
  grammar: ["methodology_rewrite", "results_rewrite"],
  diacritization: ["base_letter_edit", "spelling_edit", "methodology_rewrite", "results_rewrite"],
  translation: ["methodology_rewrite", "results_fabrication", "hidden_english_pivot"]
});

const nonblank = v => typeof v === "string" && v.trim().length > 0;

/**
 * Plan scoped language roles enforcing strict non-expansion (V10-R15 / V10-T043..T045).
 */
export function planLanguageRoles(request = {}) {
  const scope = String(request.scope || "spelling").toLowerCase();
  if (!Object.hasOwn(SCOPE_TO_ROLES, scope)) throw Error(`Unsupported language scope: ${scope}`);
  const outputLang = canonicalLanguage(request.output_language || request.locale || "ar");
  const sourceLang = canonicalLanguage(request.source_language || outputLang);
  const searchLang = canonicalLanguage(request.search_language || outputLang);
  const primaryOut = outputLang.split("-")[0].toLowerCase();

  // Strict non-Arabic RTL isolation: never apply Arabic grammar/diacritization rules to fa/ur/he/ps
  if (NON_ARABIC_RTL.has(primaryOut) && (scope === "diacritization" || request.apply_arabic_rules === true)) {
    throw Error(`Arabic grammar/diacritization rules forbidden for non-Arabic RTL language: ${outputLang}`);
  }

  const roles = [...SCOPE_TO_ROLES[scope]];
  if (request.compound_translate_and_diacritize === true) {
    if (primaryOut !== "ar") throw Error("Compound translate+diacritize requires Arabic target language");
    if (!roles.includes("translation")) roles.unshift("translation");
    if (!roles.includes("diacritization")) roles.push("diacritization");
  }

  const forbidden = FORBIDDEN_EXPANSIONS_BY_SCOPE[scope] ?? ["methodology_rewrite", "results_rewrite"];
  if (Array.isArray(request.requested_actions)) {
    const illegal = request.requested_actions.filter(a => forbidden.includes(a));
    if (illegal.length) {
      throw Error(`Scope '${scope}' forbids requested expansion: ${illegal.join(", ")}`);
    }
  }

  return {
    schema_version: "1.0",
    scope,
    locale_separation: {
      source_language: sourceLang,
      search_language: searchLang,
      output_language: outputLang
    },
    roles,
    forbidden_expansions: forbidden,
    hidden_english_pivot_allowed: false,
    protected_spans_mandatory: true,
    execution_status: "PLANNED_NOT_EXECUTED"
  };
}

/**
 * Apply and verify an exact-span linguistic edit while guaranteeing zero drift outside the span
 * and 100% preservation of all protected spans (V10-R15 / V10-T043 / A18 / E07).
 */
export function applyVerifiedExactSpanEdit(before, edit, protectedSpans = []) {
  if (typeof before !== "string" || !edit || !Number.isInteger(edit.start) || !Number.isInteger(edit.end) ||
      edit.start < 0 || edit.end <= edit.start || edit.end > before.length || typeof edit.replacement !== "string") {
    throw Error("Valid text and exact [start, end) replacement span required");
  }
  const actualOriginal = before.slice(edit.start, edit.end);
  if (edit.expected_original !== undefined && actualOriginal !== edit.expected_original) {
    throw Error("Stale span: expected_original does not match text");
  }
  // Refuse any overlap with protected spans
  for (const s of protectedSpans) {
    if (edit.start < s.end && edit.end > s.start) {
      return { status: "BLOCKED", reason: "EDIT_OVERLAPS_PROTECTED_SPAN", kind: s.kind, text: before };
    }
  }
  // Refuse placeholder leakage in final output
  if (/\[PLACEHOLDER[^\]]*\]|\{\{[^}]+\}\}/i.test(edit.replacement)) {
    return { status: "BLOCKED", reason: "PLACEHOLDER_FORBIDDEN_IN_OUTPUT", text: before };
  }

  const after = before.slice(0, edit.start) + edit.replacement + before.slice(edit.end);
  const protCheck = verifyProtectedEdits(before, after, protectedSpans);
  if (protCheck.status !== "PASS_DECLARED_SPANS_ONLY") {
    return { status: "BLOCKED", reason: protCheck.reason, kind: protCheck.kind, text: before };
  }
  const prefixUnchanged = after.slice(0, edit.start) === before.slice(0, edit.start);
  const suffixUnchanged = after.slice(edit.start + edit.replacement.length) === before.slice(edit.end);
  if (!prefixUnchanged || !suffixUnchanged) {
    return { status: "BLOCKED", reason: "OUTSIDE_SPAN_MODIFIED", text: before };
  }
  return {
    status: "EXACT_SPAN_EDIT_VERIFIED",
    original_span: actualOriginal,
    replacement: edit.replacement,
    text: after,
    protected_spans_checked: protectedSpans.length
  };
}

/**
 * Selective contextual language/AWIB retrieval (V10-R16 / V10-T046..T048 / AW-R05 / P04-R02).
 * Never loads entire bank; enforces register separation, rights, review status, and max distinct families.
 */
export function retrieveLanguageBank(query, { rules = [], awibCards = [], maxResults = 5, approvedOnly = false } = {}) {
  if (!query || typeof query !== "object") throw Error("Structured retrieval query required");
  const locale = canonicalLanguage(query.locale || "ar");
  const targetRegister = query.register || "MODERN_ACADEMIC";
  const targetFunction = query.function_id || null;
  const targetDomain = query.domain_id || null;
  const targetSection = query.section || null;
  const limit = Math.min(Math.max(1, Number(maxResults) || 5), 8);

  const selectedRules = [];
  const rejectedRules = [];
  for (const r of rules) {
    if (!r || !nonblank(r.rule_id)) continue;
    const reg = r.register || "MODERN_ACADEMIC";
    // P04-R02 / V5-A05: Classical or sacred register must NEVER force correction on modern academic prose
    if (targetRegister === "MODERN_ACADEMIC" && (reg === "SACRED_TEXT" || reg === "CLASSICAL_LANGUAGE") && r.force_modern_correction === true) {
      rejectedRules.push({ id: r.rule_id, reason: "REGISTER_MISMATCH_CLASSICAL_OR_SACRED_CANNOT_FORCE_MODERN" });
      continue;
    }
    if (r.locale && canonicalLanguage(r.locale).split("-")[0] !== locale.split("-")[0]) continue;
    if (approvedOnly && r.review_status !== "APPROVED") {
      rejectedRules.push({ id: r.rule_id, reason: "UNREVIEWED_OR_DRAFT_RULE_CANNOT_FORCE_CORRECTION" });
      continue;
    }
    if (r.source && assessLanguageSource(r.source, "language_rule").status === "BLOCKED") {
      rejectedRules.push({ id: r.rule_id, reason: "SOURCE_RIGHTS_OR_KIND_BLOCKED" });
      continue;
    }
    if (!query.category || r.category === query.category) {
      selectedRules.push({
        rule_id: r.rule_id,
        category: r.category,
        register: reg,
        review_status: r.review_status || "DRAFT",
        mandatory_correction: r.review_status === "APPROVED" && reg === targetRegister,
        explanation: r.explanation || null,
        source_locator: r.source_locator || null
      });
    }
  }

  const selectedCards = [];
  const seenFamilies = new Set();
  const rejectedCards = [];
  for (const c of awibCards) {
    if (!c || !nonblank(c.id)) continue;
    if (canonicalLanguage(c.locale).split("-")[0] !== locale.split("-")[0]) continue;
    if (c.private_content === true || c.license_status === "RESTRICTED" || c.license_status === "UNKNOWN") {
      rejectedCards.push({ id: c.id, reason: "RIGHTS_OR_PRIVACY_BLOCKED" });
      continue;
    }
    if (approvedOnly && c.review_status !== "APPROVED") {
      rejectedCards.push({ id: c.id, reason: "DRAFT_CARD_NOT_APPROVED" });
      continue;
    }
    if (targetFunction && c.function_id !== targetFunction) continue;
    if (targetSection && c.section && c.section !== targetSection) continue;
    if (targetDomain && Array.isArray(c.domain_ids) && !c.domain_ids.includes(targetDomain) && !c.domain_ids.includes("general")) continue;
    if (seenFamilies.has(c.family_id)) continue;
    seenFamilies.add(c.family_id);
    selectedCards.push({
      id: c.id,
      primary_type: c.primary_type,
      locale: c.locale,
      function_id: c.function_id,
      family_id: c.family_id,
      review_status: c.review_status,
      license_status: c.license_status,
      evidence_condition: c.evidence_condition,
      claim_strength: c.claim_strength,
      text_original: c.text_original
    });
    if (selectedCards.length >= limit) break;
  }

  const hasMatches = selectedRules.length > 0 || selectedCards.length > 0;
  return {
    schema_version: "1.0",
    locale,
    register: targetRegister,
    arabic_direct_no_english_pivot: locale.split("-")[0].toLowerCase() === "ar",
    status: hasMatches ? "SELECTIVE_CANDIDATES_RETRIEVED" : "FALLBACK_ORIGINAL_FORMULATION_REQUIRED",
    full_bank_loaded: false,
    rules: selectedRules.slice(0, limit),
    cards: selectedCards,
    rejected: [...rejectedRules, ...rejectedCards],
    style_is_not_scientific_evidence: true
  };
}

/**
 * Audit language source corpus rights and block noncommercial/unknown/copyrighted bundle imports (P04-R01, V5-R04, E27, A17, A24).
 */
export function auditLanguageCorpusRights(registry) {
  const sources = Array.isArray(registry?.sources) ? registry.sources : Array.isArray(registry) ? registry : null;
  if (!sources) throw Error("Language source registry array required");
  const clearedForBundle = [];
  const metadataReferenceOnly = [];
  const blockedFromImport = [];

  for (const s of sources) {
    const id = s?.source_id || "UNKNOWN";
    const lic = String(s?.license_state || s?.license_status || "UNKNOWN").toLowerCase();
    const storage = String(s?.allowed_storage || "").toLowerCase();
    const isNc = lic.includes("noncommercial") || /(?:^|[-_\s])nc(?:$|[-_\s0-9])/i.test(lic);
    if (isNc || lic === "unknown" || lic.includes("restricted") || lic.includes("gpl")) {
      blockedFromImport.push({ source_id: id, license_state: lic, decision: "BLOCKED_BUNDLE_IMPORT_UNTIL_CLEARANCE" });
    } else if (lic.includes("copyright") || storage.includes("metadata_and_original_notes_only") || lic === "reference_only") {
      metadataReferenceOnly.push({ source_id: id, license_state: lic, decision: "METADATA_AND_ORIGINAL_NOTES_ONLY_NO_TEXT_COPY" });
    } else if (lic === "cleared" || lic === "mit" || lic === "cc0" || lic === "cc-by-4.0" || lic === "public_domain") {
      clearedForBundle.push({ source_id: id, license_state: lic, decision: "CLEARED_WITH_ATTRIBUTION" });
    } else {
      blockedFromImport.push({ source_id: id, license_state: lic, decision: "BLOCKED_UNRECOGNIZED_LICENSE" });
    }
  }

  return {
    schema_version: "1.0",
    total_sources: sources.length,
    cleared_for_bundle_count: clearedForBundle.length,
    metadata_reference_only_count: metadataReferenceOnly.length,
    blocked_from_import_count: blockedFromImport.length,
    cleared_for_bundle: clearedForBundle,
    metadata_reference_only: metadataReferenceOnly,
    blocked_from_import: blockedFromImport
  };
}
