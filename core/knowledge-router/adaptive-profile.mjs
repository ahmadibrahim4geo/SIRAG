/**
 * Adaptive Researcher Academic & Cartographic Style Profile Engine (SIRAG V4.1 Phase 09 / §13-§15).
 * Enforces strict local-only opt-in consent, cross-user isolation, rollback/export/delete,
 * institutional precedence conflict detection, and §15.3 anti-cliche repetition checks.
 */

import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import path from "node:path";

const PROFILE_ID_RE = /^[a-zA-Z0-9_-]{1,64}$/;

const FORBIDDEN_PALETTES = new Set(["jet", "rainbow", "AntiPattern-Forbidden-Jet"]);

const DEFAULT_REPEATED_OPENERS = [
  "وفي ضوء ما سبق",
  "من الجدير بالذكر",
  "في إطار",
  "بالإضافة إلى ذلك",
  "علاوة على ذلك",
  "ويرى الباحث",
  "وبناءً على ما تقدم"
];

function validateProfileId(profileId) {
  if (typeof profileId !== "string" || !PROFILE_ID_RE.test(profileId)) {
    throw new Error("Invalid profile_id: must match ^[a-zA-Z0-9_-]{1,64}$");
  }
  return profileId;
}

function normalizeArabicAnalysis(text) {
  return String(text || "")
    .replace(/[\u064b-\u065f\u0670]/gu, "")
    .replace(/[أإآ]/gu, "ا")
    .replace(/ى/gu, "ي")
    .trim();
}

/**
 * Create a clean researcher profile defaulting strictly to consent-off (ephemeral).
 */
export function createProfile(options = {}) {
  const profileId = validateProfileId(options.profile_id || "default-researcher");
  const consent = options.consent || {};
  return {
    profile_version: 1,
    profile_id: profileId,
    scope: consent.persist_preferences === true ? "researcher_private" : "session_ephemeral",
    language: options.language || "ar",
    discipline: options.discipline || "geography",
    voice: options.voice || "institution_policy_or_author_choice",
    preferred_terms: { ...(options.preferred_terms || {}) },
    avoid_repeated_openers: Array.isArray(options.avoid_repeated_openers) ? [...options.avoid_repeated_openers] : [],
    sentence_length_preference: options.sentence_length_preference || "balanced",
    hedging: options.hedging || "evidence_calibrated",
    map_layout_preferences: {
      default_page_size: options.map_layout_preferences?.default_page_size || "A4_landscape",
      preferred_palette_sequential: options.map_layout_preferences?.preferred_palette_sequential || "cividis",
      preferred_palette_diverging: options.map_layout_preferences?.preferred_palette_diverging || "RdBu",
      font_family_ar: options.map_layout_preferences?.font_family_ar || "Arial",
      export_dpi: options.map_layout_preferences?.export_dpi ?? 300,
      legend_position_ar: options.map_layout_preferences?.legend_position_ar || "bottom_left"
    },
    consent: {
      persist_preferences: consent.persist_preferences === true,
      store_raw_text: consent.store_raw_text === true,
      share: consent.share === true
    },
    provenance: Array.isArray(options.provenance) ? structuredClone(options.provenance) : [],
    feedback_log: [],
    revision: 1
  };
}

/**
 * Persist an opted-in researcher profile strictly inside an authorized store directory.
 * Throws if consent.persist_preferences is not explicitly true (silence != consent).
 */
export function saveProfile(storeDir, profile) {
  if (!storeDir || typeof storeDir !== "string") throw new Error("Authorized local storeDir is required");
  if (!profile?.consent || profile.consent.persist_preferences !== true) {
    throw new Error("Consent required: persist_preferences must be explicitly true before writing profile");
  }
  const pid = validateProfileId(profile.profile_id);
  const userDir = path.join(path.resolve(storeDir), pid);
  const histDir = path.join(userDir, ".history");
  mkdirSync(histDir, { recursive: true });

  const toSave = structuredClone(profile);
  toSave.scope = "researcher_private";
  const filePath = path.join(userDir, "profile.json");
  if (existsSync(filePath)) {
    const prev = JSON.parse(readFileSync(filePath, "utf8"));
    writeFileSync(path.join(histDir, `rev-${prev.revision}.json`), JSON.stringify(prev, null, 2) + "\n", "utf8");
    toSave.revision = Math.max(Number(prev.revision || 1) + 1, Number(profile.revision || 1));
  }
  writeFileSync(filePath, JSON.stringify(toSave, null, 2) + "\n", "utf8");
  return { status: "SAVED", profile_id: pid, revision: toSave.revision, path: filePath };
}

/**
 * Load an isolated researcher profile strictly by profile_id; never leaks cross-user records.
 */
export function loadProfile(storeDir, profileId) {
  const pid = validateProfileId(profileId);
  const filePath = path.join(path.resolve(storeDir), pid, "profile.json");
  if (!existsSync(filePath)) return null;
  return JSON.parse(readFileSync(filePath, "utf8"));
}

/**
 * Roll back a saved profile to an earlier local revision snapshot.
 */
export function rollbackProfile(storeDir, profileId, targetRevision) {
  const pid = validateProfileId(profileId);
  const userDir = path.join(path.resolve(storeDir), pid);
  const snapPath = path.join(userDir, ".history", `rev-${Number(targetRevision)}.json`);
  if (!existsSync(snapPath)) throw new Error(`Revision snapshot rev-${targetRevision} not found for ${pid}`);
  const restored = JSON.parse(readFileSync(snapPath, "utf8"));
  const current = loadProfile(storeDir, pid);
  restored.revision = Number(current?.revision || targetRevision) + 1;
  restored.provenance = [...(restored.provenance || []), { action: "rollback", from_revision: targetRevision, at: new Date().toISOString() }];
  writeFileSync(path.join(userDir, "profile.json"), JSON.stringify(restored, null, 2) + "\n", "utf8");
  return restored;
}

/**
 * Delete all locally persisted data and history for a single researcher profile.
 */
export function deleteProfile(storeDir, profileId) {
  const pid = validateProfileId(profileId);
  const userDir = path.join(path.resolve(storeDir), pid);
  if (!existsSync(userDir)) return { status: "NOT_FOUND", profile_id: pid };
  rmSync(userDir, { recursive: true, force: true });
  return { status: "DELETED", profile_id: pid };
}

/**
 * Reset preferences on a profile object cleanly while keeping schema contract.
 */
export function resetProfile(profile) {
  return createProfile({
    profile_id: profile?.profile_id || "default-researcher",
    language: profile?.language || "ar",
    discipline: profile?.discipline || "geography",
    consent: profile?.consent || { persist_preferences: false, store_raw_text: false, share: false }
  });
}

/**
 * Export researcher profile safely (deep copy with explicit privacy boundary metadata).
 */
export function exportProfile(profile) {
  const out = structuredClone(profile);
  out.export_note = "Private researcher preferences only; contains no raw manuscript bodies by policy.";
  return out;
}

/**
 * Record structured user feedback without automatically promoting an individual preference into a global rule.
 */
export function recordFeedback(profile, feedback = {}) {
  const updated = structuredClone(profile);
  const fb = {
    feedback_id: feedback.feedback_id || `FB-${Date.now()}`,
    decision: feedback.decision || "accepted",
    scope: feedback.persist_authorized && updated.consent?.persist_preferences ? "researcher_private" : "current_document",
    kind: feedback.kind || "terminology_preference",
    rule_id: feedback.rule_id ?? null,
    preference_key: feedback.preference_key || "",
    preference_value: feedback.preference_value ?? null,
    reason: feedback.reason || "chosen by researcher",
    persist_authorized: Boolean(feedback.persist_authorized && updated.consent?.persist_preferences),
    raw_text_stored: false,
    promotion_status: "not_a_general_rule"
  };
  updated.feedback_log = [...(updated.feedback_log || []), fb];
  if (fb.decision === "accepted" || fb.decision === "accepted_with_modification") {
    if (fb.kind === "terminology_preference" && fb.preference_key.startsWith("preferred_terms.") && typeof fb.preference_value === "string") {
      const termKey = fb.preference_key.slice("preferred_terms.".length);
      updated.preferred_terms[termKey] = fb.preference_value;
    } else if (fb.kind === "avoid_opener" && typeof fb.preference_value === "string" && !updated.avoid_repeated_openers.includes(fb.preference_value)) {
      updated.avoid_repeated_openers.push(fb.preference_value);
    } else if (fb.kind === "map_layout_preference" && fb.preference_key.startsWith("map_layout_preferences.") && fb.preference_value !== null) {
      const mKey = fb.preference_key.slice("map_layout_preferences.".length);
      updated.map_layout_preferences[mKey] = fb.preference_value;
    }
  }
  updated.revision = Number(updated.revision || 1) + 1;
  return { profile: updated, feedback: fb };
}

/**
 * Check V4.1 precedence hierarchy: Scientific Evidence -> Grammar Soundness -> Institutional Policy -> Researcher Preference.
 */
export function detectPreferenceConflict(profile, institutionalPolicy = {}) {
  const conflicts = [];
  if (institutionalPolicy.voice && profile.voice !== "institution_policy_or_author_choice" && profile.voice !== institutionalPolicy.voice) {
    conflicts.push({
      conflict_id: "PREF-CONF-VOICE",
      precedence_winner: "INSTITUTIONAL_POLICY",
      researcher_preference: profile.voice,
      institutional_requirement: institutionalPolicy.voice,
      action: "Apply documented institutional guide while explaining alternatives cleanly."
    });
  }
  const palSeq = profile.map_layout_preferences?.preferred_palette_sequential;
  if (palSeq && FORBIDDEN_PALETTES.has(palSeq)) {
    conflicts.push({
      conflict_id: "PREF-CONF-PALETTE",
      precedence_winner: "CARTOGRAPHIC_INTEGRITY",
      researcher_preference: palSeq,
      action: "Reject perceptually distorting jet/rainbow scale; offer cividis or viridis alternatives."
    });
  }
  if (institutionalPolicy.mandatory_terms) {
    for (const [k, v] of Object.entries(institutionalPolicy.mandatory_terms)) {
      if (profile.preferred_terms?.[k] && profile.preferred_terms[k] !== v) {
        conflicts.push({
          conflict_id: `PREF-CONF-TERM-${k}`,
          precedence_winner: "INSTITUTIONAL_POLICY",
          researcher_preference: profile.preferred_terms[k],
          institutional_requirement: v,
          action: "Use institutional glossary term in final copy unless exemption documented."
        });
      }
    }
  }
  return { status: conflicts.length ? "CONFLICT_DETECTED" : "NO_CONFLICT", conflicts };
}

/**
 * Analyze paragraphs for repeated openers, formulaic transition clichés, and monotonous sentence lengths (§15.3).
 * Never alters original text, ignores protected spans, and explicitly warns against using AI-detector heuristics.
 */
export function detectRepetitionAndCliches(input, options = {}) {
  const paragraphs = Array.isArray(input)
    ? input.filter(p => typeof p === "string" && p.trim())
    : String(input || "").split(/\r?\n\s*\r?\n|\r?\n/u).filter(p => p.trim());

  const openerThreshold = Number(options.opener_threshold ?? 3);
  const windowSize = Number(options.window_size ?? 10);
  const watchedOpeners = [...new Set([...DEFAULT_REPEATED_OPENERS, ...(options.extra_openers || [])])];

  const openerHits = new Map();
  const sentenceLengths = [];
  const alerts = [];

  for (let idx = 0; idx < paragraphs.length; idx++) {
    const clean = paragraphs[idx].replace(/«[^»]*»|﴿[^﴾]*﴾|`[^`\n]*`|https?:\/\/\S+/gu, " ");
    const normPara = normalizeArabicAnalysis(clean);
    for (const opener of watchedOpeners) {
      const normOp = normalizeArabicAnalysis(opener);
      if (normPara.startsWith(normOp) || normPara.includes(`. ${normOp}`) || normPara.includes(`، ${normOp}`)) {
        if (!openerHits.has(opener)) openerHits.set(opener, []);
        openerHits.get(opener).push(idx);
      }
    }
    const sents = clean.split(/[.!؟?]+/u).map(s => s.trim()).filter(s => s.length > 5);
    for (const s of sents) {
      sentenceLengths.push(s.split(/\s+/u).filter(Boolean).length);
    }
  }

  for (const [opener, positions] of openerHits.entries()) {
    // Sliding window check across windowSize paragraphs
    for (let i = 0; i < positions.length; i++) {
      const inWindow = positions.filter(p => p >= positions[i] && p < positions[i] + windowSize);
      if (inWindow.length >= openerThreshold) {
        alerts.push({
          code: "STYLE_REPEATED_OPENER",
          classification: "STYLE_SUGGESTION",
          auto_apply: false,
          opener,
          paragraph_indices: inWindow,
          suggestion: `Repeated formulaic opener "${opener}" (${inWindow.length} times within ${windowSize} paragraphs); diversify argument structure rather than swapping random synonyms.`
        });
        break;
      }
    }
  }

  if (sentenceLengths.length >= 6) {
    const mean = sentenceLengths.reduce((a, b) => a + b, 0) / sentenceLengths.length;
    const std = Math.sqrt(sentenceLengths.reduce((s, n) => s + (n - mean) ** 2, 0) / sentenceLengths.length);
    if (std < 2.2) {
      alerts.push({
        code: "STYLE_UNIFORM_RHYTHM",
        classification: "STYLE_SUGGESTION",
        auto_apply: false,
        sentence_count: sentenceLengths.length,
        mean_words: Number(mean.toFixed(1)),
        std_words: Number(std.toFixed(2)),
        suggestion: "Low sentence-length variance detected; combine/split analytical sentences naturally while preserving exact facts and numbers."
      });
    }
  }

  return {
    status: alerts.length ? "REPETITION_REVIEW_SUGGESTED" : "STYLE_DIVERSITY_OK",
    paragraph_count: paragraphs.length,
    sentence_count: sentenceLengths.length,
    alerts,
    ai_detector_claim: false
  };
}
