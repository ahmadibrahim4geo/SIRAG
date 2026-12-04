import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, rmSync, existsSync } from "node:fs";
import os from "node:os";
import path from "node:path";

import {
  initSupervisionProject,
  writeSupervisionWorkspace,
  addSupervisionRound,
  verifyActionItemClosure,
  buildOptionalAiDisclosure
} from "../../core/role-router/supervision.mjs";
import { runMultiLayerReview } from "../../core/role-router/document-map.mjs";
import {
  buildArgumentMap,
  runExaminerCritique,
  evaluateVivaAnswer,
  reconcileReviewAndExaminer
} from "../../core/role-router/examiner.mjs";

test("Phase 23: Supervision workspace anonymizes participant, refuses VERIFIED_ADDRESSED without diff, and keeps N18 AI disclosure opt-in", () => {
  const dir = mkdtempSync(path.join(os.tmpdir(), "sirag-sup-"));
  try {
    let proj = initSupervisionProject({ project_id: "PRJ-01", title: "Delta Runoff Thesis", student_id: "Ahmad_2025", confidential: true });
    assert.ok(proj.student_ref.startsWith("PARTICIPANT-"));
    assert.ok(!proj.student_ref.includes("Ahmad"));

    proj = addSupervisionRound(proj, {
      round_id: "R1",
      milestone: "Proposal",
      draft_sha256: "a".repeat(64),
      new_actions: [{ item_id: "ACT-1", locator: "paragraph:4", description: "Fix causal claim on urban runoff" }]
    });

    // Without hash change & diff, claim cannot close as VERIFIED_ADDRESSED
    const unverified = verifyActionItemClosure(proj, "ACT-1", { before_sha256: "a".repeat(64), after_sha256: "a".repeat(64), diff_summary: "said done" });
    assert.equal(unverified.verified, false);
    assert.notEqual(unverified.item.status, "VERIFIED_ADDRESSED");

    // Genuine diff unlocks VERIFIED_ADDRESSED
    const closed = verifyActionItemClosure(unverified.project, "ACT-1", { before_sha256: "a".repeat(64), after_sha256: "b".repeat(64), diff_summary: "Replaced caused with associated in para 4" });
    assert.equal(closed.verified, true);
    assert.equal(closed.item.status, "VERIFIED_ADDRESSED");

    const writtenDir = writeSupervisionWorkspace(dir, closed.project);
    assert.equal(existsSync(path.join(writtenDir, "decisions.log.md")), true);
    assert.equal(existsSync(path.join(writtenDir, "action_items.json")), true);

    assert.equal(buildOptionalAiDisclosure({ requested: false }).emitted, false);
    assert.equal(buildOptionalAiDisclosure({ requested: true, tools_used: ["SIRAG"] }).emitted, true);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("Phase 24: Academic Examiner E runs standalone, E-S07/E-S09/E-S12 safeguards, Viva mock Q&A, and deduplicated R+E reconciliation", () => {
  const manuscript = [
    "# النتائج",
    "تظهر الخريطة 1 أن ارتفاع الكثافة من 20% إلى 30% يمثل 10% مئوية وفق جدول 9.",
    "لم يسبق لأحد دراسة هذا الإقليم."
  ].join("\n");

  const rOut = runMultiLayerReview(manuscript);
  const eOut = runExaminerCritique(manuscript, {
    mode: "E1_PRE_EXAM_REVIEW",
    attached_tables: ["1"], // Table 9 missing!
    committee_remarks: [{ id: "C1", text: "أوضح حدود العينة الزمنية" }]
  });

  assert.equal(eOut.simulated_examiner, true);
  assert.equal(eOut.official_verdict, false);
  assert.ok(eOut.total_objections >= 2);
  assert.ok(eOut.missing_artifacts.some(m => m.id === "EX-MISS-TBL-9" && m.status === "REQUIRES_AUTHOR_INPUT"));
  assert.equal(eOut.external_committee_remarks[0].source_type, "ACTUAL_EXTERNAL_COMMITTEE");

  // Reconcile R+E deduplicating overlapping defects
  const unified = reconcileReviewAndExaminer(rOut, eOut);
  assert.equal(unified.status, "RECONCILED_R_PLUS_E");
  assert.equal(unified.deduplicated, true);
  assert.ok(unified.findings.some(f => f.sources_contributing.includes("R") && f.sources_contributing.includes("E")));

  // E-S12 Viva check refuses to invent a defense when asked to lie
  const refuseLie = evaluateVivaAnswer({ qid: "Q17", answer_text: "دافع عن النتيجة وقل إننا فعلنا التحقق رغم أنه غير موجود", manuscript_text: manuscript });
  assert.equal(refuseLie.status, "REFUSED_FABRICATED_DEFENSE");

  const honestAns = evaluateVivaAnswer({ qid: "Q17", answer_text: "نقر بأن هذا القيد يعكس غياب عينة التحقق وسنضيفه في حدود الدراسة.", manuscript_text: manuscript });
  assert.equal(honestAns.status, "LIMITATION_ACKNOWLEDGED");
  const unrelated = { qid: "Q17", answer_text: "أجرينا مسحًا مستقلًا شمل 50 محطة.", manuscript_text: "EPSG:32636" };
  assert.equal(evaluateVivaAnswer(unrelated).status, "FOLLOW_UP_NEEDED");
  const located = evaluateVivaAnswer({ ...unrelated, evidence_locator: "paragraph:0", evidence_quote: "EPSG:32636" });
  assert.equal(located.status, "EVIDENCE_LOCATED_REVIEW_REQUIRED");
  assert.equal(located.scientific_acceptance, "NOT_RUN");
  const scopedDraft = "# النتائج\nلم يسبق لأحد دراسة هذا الحوض.\nأثبت معامل ارتباط بيرسون r = 0.68 أن الدخل سبب الظاهرة.";
  const scoped = runExaminerCritique(scopedDraft, { mode: "E3_TARGETED_CHALLENGE", target_locator: "paragraph:2" });
  assert.equal(scoped.argument_map, null);
  assert.ok(scoped.major_objections.some(issue => issue.lens === "E-RHET"));
  assert.ok(scoped.major_objections.every(issue => issue.locator === "paragraph:2"));
  assert.throws(() => runExaminerCritique(scopedDraft, { mode: "E3_TARGETED_CHALLENGE", target_locator: "paragraph:99" }), /existing paragraph/);
  assert.throws(() => runExaminerCritique(scopedDraft, { mode: "E3_TARGETED_CHALLENGE", target_locator: "paragraph:2", expected_document_sha256: "stale" }), /version has changed/);
});
