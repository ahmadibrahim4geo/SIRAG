/**
 * Longitudinal Academic Supervision & Action-Item State Engine
 * SIRAG V4.1 Phase 23 (T7.1-T7.3).
 */

import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import path from "node:path";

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
export function verifyActionItemClosure(project, itemId, { before_sha256, after_sha256, diff_summary = null, disputed_reason = null } = {}) {
  const next = structuredClone(project);
  const item = next.action_items.find(a => a.item_id === itemId);
  if (!item) throw new Error(`Action item not found: ${itemId}`);

  if (disputed_reason) {
    item.status = "DISPUTED";
    item.disputed_reason = disputed_reason;
    return { project: next, item, verified: false };
  }

  const realDiffExists = Boolean(before_sha256 && after_sha256 && before_sha256 !== after_sha256 && diff_summary && String(diff_summary).trim().length >= 5);
  if (realDiffExists) {
    item.status = "VERIFIED_ADDRESSED";
    item.diff_evidence = { before_sha256, after_sha256, diff_summary };
    next.decisions.push(`Verified closure of ${itemId} via diff ${before_sha256.slice(0, 8)}->${after_sha256.slice(0, 8)}`);
    return { project: next, item, verified: true };
  }

  // Without actual hash change + diff summary, claim remains ADDRESSED_CLAIMED / NOT_ADDRESSED
  item.status = diff_summary ? "ADDRESSED_CLAIMED" : "NOT_ADDRESSED";
  return { project: next, item, verified: false, reason: "Missing verified version SHA-256 change + locator diff evidence." };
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
