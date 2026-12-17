/**
 * Longitudinal Academic Supervision & Action-Item State Engine
 * SIRAG V4.1 Phase 23 (T7.1-T7.3).
 */

import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import path from "node:path";
import { buildDocumentMap } from "./document-map.mjs";

export const ACTION_STATES = new Set([
  "OPEN",
  "ADDRESSED_CLAIMED",
  "VERIFIED_ADDRESSED",
  "NOT_ADDRESSED",
  "DISPUTED"
]);

export function anonymizeParticipant(rawId, confidential = true) {
  if (!confidential) return rawId;
  return "PARTICIPANT-" + Buffer.from(String(rawId || "anon"), "utf8").toString("hex").slice(0, 8).toUpperCase();
}

export function initSupervisionProject({ project_id, title, student_id = "student-1", confidential = true, institutional_guide = null } = {}) {
  if (!project_id || !title) throw new Error("project_id and title required");
  return {
    project_id,
    title,
    student_ref: anonymizeParticipant(student_id, confidential),
    confidential,
    institutional_guide,
    simulation_disclosure: "SIRAG supervision ledger assists organization; does not act as a formal degree committee.",
    rounds: [],
    decisions: [],
    action_items: []
  };
}

export function writeSupervisionWorkspace(dirPath, project) {
  const dir = path.resolve(dirPath);
  mkdirSync(path.join(dir, "rounds"), { recursive: true });
  writeFileSync(
    path.join(dir, "project.yaml"),
    `project_id: "${project.project_id}"\ntitle: "${project.title}"\nstudent_ref: "${project.student_ref}"\nconfidential: ${project.confidential}\n`,
    "utf8"
  );
  writeFileSync(path.join(dir, "action_items.json"), JSON.stringify(project.action_items, null, 2) + "\n", "utf8");
  writeFileSync(path.join(dir, "decisions.log.md"), "# Decisions Log\n" + project.decisions.map(d => `- ${d}`).join("\n") + "\n", "utf8");
  writeFileSync(path.join(dir, "open_issues.md"), "# Open Action Items\n" + project.action_items.filter(a => a.status !== "VERIFIED_ADDRESSED").map(a => `- [${a.status}] ${a.item_id}: ${a.description}`).join("\n") + "\n", "utf8");
  writeFileSync(path.join(dir, "claims.ledger.json"), "[]\n", "utf8");
  writeFileSync(path.join(dir, "sources.ledger.json"), "[]\n", "utf8");
  return dir;
}

export function addSupervisionRound(project, { round_id, milestone, draft_sha256, findings_summary = "", new_actions = [] } = {}) {
  const next = structuredClone(project);
  next.rounds.push({ round_id: round_id || `R-${next.rounds.length + 1}`, milestone, draft_sha256, findings_summary });
  for (const act of new_actions) {
    next.action_items.push({
      item_id: act.item_id || `ACT-${next.action_items.length + 1}`,
      locator: act.locator || "global",
      description: act.description,
      status: "OPEN",
      origin_round: round_id || `R-${next.rounds.length}`,
      diff_evidence: null
    });
  }
  next.decisions.push(`Round ${round_id || next.rounds.length} (${milestone}) logged on draft ${draft_sha256?.slice(0, 10) || "N/A"}`);
  return next;
}

/**
 * T7.1 strict diff verification gate: refuses VERIFIED_ADDRESSED without proven version diff!
 */
export function verifyActionItemClosure(project, itemId, {
  before_sha256, after_sha256, before_text, after_text, after_locator, reviewed_after_paragraph,
  diff_summary = null, disputed_reason = null
} = {}) {
  const next = structuredClone(project);
  const item = next.action_items.find(a => a.item_id === itemId);
  if (!item) throw new Error(`Action item not found: ${itemId}`);

  if (disputed_reason) {
    item.status = "DISPUTED";
    item.disputed_reason = disputed_reason;
    return { project: next, item, verified: false };
  }

  const origin = next.rounds.find(round => round.round_id === item.origin_round);
  const before = typeof before_text === "string" ? buildDocumentMap(before_text) : null;
  const after = typeof after_text === "string" ? buildDocumentMap(after_text) : null;
  const oldParagraph = before?.paragraphs.find(paragraph => paragraph.locator === item.locator);
  const revisedLocator = after_locator ?? item.locator;
  const newParagraph = after?.paragraphs.find(paragraph => paragraph.locator === revisedLocator);
  if (origin?.draft_sha256 === before_sha256 && before?.document_sha256 === before_sha256 &&
      after?.document_sha256 === after_sha256 && before_sha256 !== after_sha256 &&
      oldParagraph && newParagraph && oldParagraph.text !== newParagraph.text &&
      newParagraph.text === reviewed_after_paragraph && typeof diff_summary === "string" && diff_summary.trim()) {
    item.status = "VERIFIED_ADDRESSED";
    item.diff_evidence = { before_sha256, after_sha256, before_locator: item.locator, after_locator: revisedLocator, diff_summary };
    next.decisions.push(`Verified closure of ${itemId} via diff ${before_sha256.slice(0, 8)}->${after_sha256.slice(0, 8)}`);
    return { project: next, item, verified: true };
  }

  // Without actual hash change + diff summary, claim remains ADDRESSED_CLAIMED / NOT_ADDRESSED
  item.status = diff_summary ? "ADDRESSED_CLAIMED" : "NOT_ADDRESSED";
  item.diff_evidence = null;
  return { project: next, item, verified: false, reason: "Version-bound before and after paragraphs and the reviewed revision are required." };
}

/**
 * T7.3 N18 Optional AI Disclosure — generated ONLY when explicitly requested.
 */
export function buildOptionalAiDisclosure({ requested = false, tools_used = [], role_scope = "drafting and deterministic verification" } = {}) {
  if (requested !== true) {
    return { emitted: false, reason: "AI usage disclosure is optional (N18) and only generated upon explicit user request." };
  }
  return {
    emitted: true,
    statement_ar: `بيان الإفصاح الاختياري: استُخدمت أدوات مساعدة (${tools_used.join("، ") || "SIRAG"}) في نطاق ${role_scope}، مع مراجعة الباحث والتحقق المستقل من كافة القيم والمراجع والنتائج العلمية.`,
    statement_en: `Optional AI Assistance Statement: Automated assistance (${tools_used.join(", ") || "SIRAG"}) supported ${role_scope}; the author retains full verification responsibility for all data, statistics, citations, and scientific conclusions.`
  };
}

/**
 * ح06: Decompose compound reviewer comments into atomic sub-items with independent acceptance
 * criteria, separating scientific requirements from editorial preferences and quarantining
 * reviewer-suggested references as unverified candidates until ح03 verifies them.
 */
export function decomposeReviewerComments(comments = [], { round_id = "R-1", study_type = null, criteria_version = "1.0" } = {}) {
  if (!Array.isArray(comments) || !comments.length) throw new Error("Non-empty reviewer comments array required");
  const atomicItems = [];
  const suggestedReferenceCandidates = [];

  comments.forEach((c, idx) => {
    const parentId = String(c?.id || `REV-${idx + 1}`).trim();
    const rawParts = Array.isArray(c?.sub_requirements) && c.sub_requirements.length
      ? c.sub_requirements
      : [{ text: c?.text, kind: c?.kind, acceptance_criterion: c?.acceptance_criterion, locator: c?.locator }];

    rawParts.forEach((part, pIdx) => {
      const text = String(part?.text || "").trim();
      if (!text) throw new Error(`Reviewer item ${parentId} part ${pIdx + 1} requires text`);
      const subId = rawParts.length > 1 ? `${parentId}.${pIdx + 1}` : parentId;
      const kind = part?.kind === "EDITORIAL_PREFERENCE" ? "EDITORIAL_PREFERENCE" : "SCIENTIFIC_REQUIRED";
      atomicItems.push({
        item_id: subId,
        parent_comment_id: parentId,
        round_id,
        criteria_version,
        study_type,
        locator: part?.locator || c?.locator || "global",
        requirement_kind: kind,
        text,
        acceptance_criterion: String(part?.acceptance_criterion || text).trim(),
        requires_substantive_change: kind === "SCIENTIFIC_REQUIRED",
        status: "PENDING",
      });
    });

    if (Array.isArray(c?.suggested_references)) {
      for (const ref of c.suggested_references) {
        suggestedReferenceCandidates.push({
          suggested_by_comment: parentId,
          raw_reference: String(ref || "").trim(),
          verification_status: "UNVERIFIED_CANDIDATE",
          requires_source_verification_h03: true,
        });
      }
    }
  });

  return {
    schema_version: "1.0",
    round_id,
    criteria_version,
    study_type,
    total_parent_comments: comments.length,
    total_atomic_items: atomicItems.length,
    items: atomicItems,
    suggested_reference_candidates: suggestedReferenceCandidates,
  };
}

function isSurfaceOnlyEdit(oldText, newText) {
  const norm = s => String(s || "").normalize("NFKC")
    .replace(/[\u064b-\u065f\u0670\u0640]/gu, "")
    .replace(/[أإآٱ]/gu, "ا")
    .replace(/ة/gu, "ه")
    .replace(/ى/gu, "ي")
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .trim()
    .toLowerCase();
  const a = norm(oldText);
  const b = norm(newText);
  if (a === b) return true;
  const tokA = a.split(" ").filter(Boolean);
  const tokB = b.split(" ").filter(Boolean);
  const setA = new Set(tokA);
  const setB = new Set(tokB);
  let overlap = 0;
  for (const w of setA) if (setB.has(w)) overlap += 1;
  const jaccard = overlap / Math.max(1, new Set([...setA, ...setB]).size);
  // Nearly identical wording with tiny token delta indicates surface/typo edit rather than substantive methodological change
  return jaccard >= 0.92 && Math.abs(tokA.length - tokB.length) <= 2;
}

/**
 * ح06: Evidence-first blind re-review gate.
 * Inspects actual before/after manuscript diff BEFORE reading author response letter,
 * preventing unverified "Fixed" claims or typo-only edits from closing scientific requirements.
 */
export function auditRevisionBeforeAuthorLetter({
  items = [],
  before_text = null,
  after_text = null,
  author_responses = [],
  newly_observed_issues = [],
} = {}) {
  if (!Array.isArray(items) || !items.length) throw new Error("Atomic reviewer items array required");
  const hasPriorDraft = typeof before_text === "string" && before_text.trim().length > 0;
  const hasRevisedDraft = typeof after_text === "string" && after_text.trim().length > 0;
  const beforeMap = hasPriorDraft ? buildDocumentMap(before_text) : null;
  const afterMap = hasRevisedDraft ? buildDocumentMap(after_text) : null;
  const identicalManuscript = hasPriorDraft && hasRevisedDraft && beforeMap.document_sha256 === afterMap.document_sha256;

  // Phase 1: Blind evidence-first evaluation strictly on manuscript diff (author responses NOT read yet)
  const blindAssessments = items.map(item => {
    if (!hasPriorDraft || !hasRevisedDraft) {
      return {
        item_id: item.item_id,
        locator: item.locator,
        requirement_kind: item.requirement_kind || "SCIENTIFIC_REQUIRED",
        blind_diff_status: "UNVERIFIABLE_NO_PRIOR_DRAFT",
        changed: false,
        surface_only: false,
      };
    }
    if (identicalManuscript) {
      return {
        item_id: item.item_id,
        locator: item.locator,
        requirement_kind: item.requirement_kind || "SCIENTIFIC_REQUIRED",
        blind_diff_status: "NO_MANUSCRIPT_CHANGE",
        changed: false,
        surface_only: false,
      };
    }
    const findPara = (map, loc) => {
      const exact = map.paragraphs.find(p => p.locator === loc || p.locator.endsWith(`:${loc}`));
      if (exact) return exact;
      const m = /^P(\d+)$/i.exec(String(loc || "").trim());
      if (m) return map.paragraphs[Number(m[1]) - 1] || null;
      return null;
    };
    const oldP = findPara(beforeMap, item.locator);
    const newP = findPara(afterMap, item.after_locator || item.locator);
    if (!oldP && !newP) {
      return {
        item_id: item.item_id,
        locator: item.locator,
        requirement_kind: item.requirement_kind || "SCIENTIFIC_REQUIRED",
        blind_diff_status: "LOCATOR_NOT_FOUND",
        changed: false,
        surface_only: false,
      };
    }
    if (oldP && newP && oldP.text === newP.text) {
      return {
        item_id: item.item_id,
        locator: item.locator,
        requirement_kind: item.requirement_kind || "SCIENTIFIC_REQUIRED",
        blind_diff_status: "LOCATOR_UNCHANGED",
        changed: false,
        surface_only: false,
      };
    }
    const surfaceOnly = Boolean(oldP && newP && isSurfaceOnlyEdit(oldP.text, newP.text));
    return {
      item_id: item.item_id,
      locator: item.locator,
      requirement_kind: item.requirement_kind || "SCIENTIFIC_REQUIRED",
      blind_diff_status: surfaceOnly && item.requires_substantive_change !== false
        ? "SURFACE_EDIT_ONLY_INSUFFICIENT_FOR_SCIENTIFIC_ITEM"
        : "SUBSTANTIVE_DIFF_OBSERVED",
      changed: true,
      surface_only: surfaceOnly,
      before_sha256: beforeMap.document_sha256,
      after_sha256: afterMap.document_sha256,
    };
  });

  // Phase 2: Reconcile author responses against Phase 1 blind evidence (order-independent map)
  const responseById = new Map();
  for (const r of (Array.isArray(author_responses) ? author_responses : [])) {
    if (r && typeof r.item_id === "string") responseById.set(r.item_id.trim(), r);
  }

  const reconciled = blindAssessments.map(b => {
    const resp = responseById.get(b.item_id) || null;
    let finalStatus = "PENDING";
    let discrepancy = null;

    if (b.blind_diff_status === "UNVERIFIABLE_NO_PRIOR_DRAFT") {
      finalStatus = "UNVERIFIABLE_NO_PRIOR_DRAFT";
    } else if (resp?.disposition === "DISPUTED" && typeof resp.justification === "string" && resp.justification.trim()) {
      finalStatus = "DISPUTED_WITH_JUSTIFICATION";
    } else if (resp?.disposition === "NOT_APPLICABLE" && typeof resp.proof_locator === "string" && resp.proof_locator.trim()) {
      finalStatus = "NOT_APPLICABLE_WITH_PROOF";
    } else if (b.blind_diff_status === "SUBSTANTIVE_DIFF_OBSERVED") {
      finalStatus = resp?.partial === true ? "PARTIALLY_ADDRESSED" : "ADDRESSED";
    } else if (b.blind_diff_status === "SURFACE_EDIT_ONLY_INSUFFICIENT_FOR_SCIENTIFIC_ITEM") {
      finalStatus = "PARTIALLY_ADDRESSED";
      discrepancy = "SURFACE_EDIT_CANNOT_CLOSE_SCIENTIFIC_REQUIREMENT";
    } else if (resp?.claimed_fixed === true) {
      finalStatus = "NEEDS_RESEARCHER_DECISION";
      discrepancy = "AUTHOR_CLAIMED_FIXED_WITHOUT_MANUSCRIPT_DIFF";
    }

    return {
      ...b,
      author_claimed_fixed: resp?.claimed_fixed === true,
      final_status: finalStatus,
      discrepancy,
    };
  });

  const summary = {};
  for (const row of reconciled) summary[row.final_status] = (summary[row.final_status] || 0) + 1;
  const taggedNewIssues = (Array.isArray(newly_observed_issues) ? newly_observed_issues : []).map((iss, idx) => ({
    issue_id: iss?.id || `NEW-${idx + 1}`,
    origin: iss?.introduced_in_revision === true ? "NEW_IN_REVISION" : "PRE_EXISTING_UNCAUGHT",
    locator: iss?.locator || "global",
    detail: String(iss?.detail || "").trim(),
  }));

  return {
    schema_version: "1.0",
    evaluation_order: "BLIND_MANUSCRIPT_DIFF_BEFORE_AUTHOR_LETTER",
    before_sha256: beforeMap?.document_sha256 ?? null,
    after_sha256: afterMap?.document_sha256 ?? null,
    total_items: reconciled.length,
    summary,
    items: reconciled,
    newly_observed_issues: taggedNewIssues,
    limitations: "Automated diff-before-letter reconciliation checks textual/substantive change presence; domain peer validity requires expert review.",
  };
}
