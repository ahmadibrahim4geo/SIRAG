import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  INTERACTION_MODES_REGISTRY,
  NATURAL_HUMAN_WRITING_MANDATE,
  autoSelectModeForResearcher,
  buildStrictIntakeProtocol,
  compileActivationLedger,
  detectInvocationCommand,
  renderModeLauncher,
} from "../core/role-router/skill-control-plane.mjs";
import { classifyNaturalIntent } from "../core/role-router/router.mjs";
import { startSession, setSessionCharter } from "../core/role-router/advisory-session.mjs";
import {
  buildWriterSectionCard,
  createTutorSession,
  createWriterSession,
  invokeExpertChildCritique,
  lookupModelCards,
  probeCapabilityOrSource,
  recordWriterDecision,
  resumeTutorSession,
  resumeWriterSession,
  reviewWriterParagraph,
  runScopedLraInTutorOrWriter,
  selfAuditAgentProse,
  stepTutorSession,
  stepWriterSession,
  transitionTutorWriterMode,
  WRITER_SECTION_GUIDES,
} from "../core/role-router/tutor-writer-engine.mjs";
import { resolveModeStageExecutables } from "../core/role-router/integration-bridge.mjs";
import { callMcpTool, MCP_TOOLS } from "../scripts/sirag_mcp.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

test("R01-R22: 5-persona v3.0 launcher, legacy v2.0/v1.1 snapshots, Arabic/Persian digits, menu+remainder, direct shortcuts, dual-intent, and NL routing", () => {
  assert.equal(Object.keys(INTERACTION_MODES_REGISTRY).length, 9);

  const arOpen = renderModeLauncher({ hasAttachment: false, locale: "ar" });
  const enAttached = renderModeLauncher({ hasAttachment: true, locale: "en" });
  assert.equal(arOpen.schema_version, "3.0");
  assert.ok(arOpen.menu_id);
  assert.equal(arOpen.guided_behavior, "INVISIBLE_DEFAULT");
  assert.equal(arOpen.modes.length, 5);
  assert.equal(arOpen.mapping["1"], "researcher");
  assert.equal(arOpen.mapping["2"], "reviewer");
  assert.equal(arOpen.mapping["3"], "examiner");
  assert.equal(arOpen.mapping["4"], "mentor_writer");
  assert.equal(arOpen.mapping["5"], "skill");
  assert.equal(enAttached.mapping["1"], "reviewer");
  assert.equal(enAttached.mapping["2"], "examiner");
  assert.equal(enAttached.mapping["3"], "mentor_writer");
  assert.equal(enAttached.mapping["4"], "skill");
  assert.equal(enAttached.mapping["5"], "researcher");

  // Intake protocol references 5-persona command launcher + invisible Guided behavior
  const intake = buildStrictIntakeProtocol({ locale: "ar", hasAttachment: false });
  assert.ok(intake.steps[2].required_action.includes("5-persona"));

  // v3.0 Arabic-Indic digits pick from the 5 personas cleanly
  assert.equal(detectInvocationCommand("٤", { launcher_context: arOpen }).persona, "mentor_writer");
  assert.equal(detectInvocationCommand("٢", { launcher_context: arOpen }).persona, "reviewer");
  assert.equal(detectInvocationCommand("3", { launcher_context: arOpen }).persona, "examiner");
  const v3WithRem = detectInvocationCommand("4: علمني المنهج الجغرافي", { launcher_context: arOpen });
  assert.equal(v3WithRem.kind, "EXPLICIT_MODE");
  assert.equal(v3WithRem.persona, "mentor_writer");
  assert.equal(v3WithRem.remainder, "علمني المنهج الجغرافي");

  // Legacy v2.0 snapshot backward compatibility (8=tutor, 9=writing_coach, 10=auto_select)
  const legacyV2Snapshot = {
    schema_version: "2.0",
    modes: [
      { number: 1, id: "research" }, { number: 2, id: "plan" }, { number: 3, id: "guided" },
      { number: 4, id: "mix" }, { number: 5, id: "quick" }, { number: 6, id: "expert" },
      { number: 7, id: "delegated" }, { number: 8, id: "tutor" }, { number: 9, id: "writing_coach" },
    ],
    auto_select_option: { number: 10, id: "auto_select" },
  };
  assert.equal(detectInvocationCommand("٨", { launcher_context: legacyV2Snapshot }).mode, "tutor");
  assert.equal(detectInvocationCommand("٩", { launcher_context: legacyV2Snapshot }).mode, "writing_coach");
  assert.equal(detectInvocationCommand("۱۰", { launcher_context: legacyV2Snapshot }).kind, "AUTO_SELECT_REQUEST");
  const opt9Rem = detectInvocationCommand("option 9 introduction Kom Ombo", { launcher_context: legacyV2Snapshot });
  assert.equal(opt9Rem.kind, "EXPLICIT_MODE");
  assert.equal(opt9Rem.mode, "writing_coach");
  assert.equal(opt9Rem.remainder, "introduction Kom Ombo");

  // Direct Skill Shortcuts & /سراج مراجع vs /سراج توثيق disambiguation + Research Board
  const revCmd = detectInvocationCommand("/سراج مراجع: الفصل الأول");
  assert.equal(revCmd.kind, "EXPLICIT_MODE");
  assert.equal(revCmd.persona, "reviewer");
  assert.equal(revCmd.mode, "mix");
  assert.ok(revCmd.research_board?.independent_reviewer?.length >= 1);

  const citCmd = detectInvocationCommand("/سراج توثيق: مراجع الرسالة");
  assert.equal(citCmd.kind, "EXPLICIT_SKILL");
  assert.equal(citCmd.persona, "skill");
  assert.equal(citCmd.skill_shortcut, "citations");
  assert.ok(citCmd.research_board?.independent_reviewer?.length >= 1);

  const trCmd = classifyNaturalIntent("/سراج ترجمة: EPSG:32636 coastal geomorphology");
  assert.equal(trCmd.persona, "skill");
  assert.equal(trCmd.skill_shortcut, "translate");
  assert.equal(trCmd.invocation.remainder, "EPSG:32636 coastal geomorphology");
  assert.ok(trCmd.research_board?.independent_reviewer?.length >= 1);

  const lraCmd = classifyNaturalIntent("/SIRAG litreview flood hazard in Nile Delta");
  assert.equal(lraCmd.persona, "skill");
  assert.equal(lraCmd.skill_shortcut, "litreview");
  assert.equal(lraCmd.integration_id, "literature-review-assistant");
  assert.equal(lraCmd.workflow_steps.length, 8);

  const exCmd = classifyNaturalIntent("/سراج محكم: راجع هذه الرسالة");
  assert.equal(exCmd.persona, "examiner");
  assert.equal(exCmd.write_policy, "read_only");

  // Legacy v1.1 snapshot: Option 8 MUST stay AUTO_SELECT_REQUEST
  const legacySnapshot = {
    schema_version: "1.1",
    modes: [{ number: 1, id: "research" }],
    auto_select_option: { number: 8, id: "auto_select" },
  };
  assert.equal(detectInvocationCommand("8", { launcher_context: legacySnapshot }).kind, "AUTO_SELECT_REQUEST");
  assert.equal(detectInvocationCommand("٨", { launcher_context: legacySnapshot }).selected_via, "LAUNCHER_MENU_OPTION_8");

  // Numbers inside prose must NOT trigger mode switching
  assert.equal(detectInvocationCommand("8 مراجع حديثة عن الجفاف", { launcher_context: arOpen }).kind, "NATURAL_LANGUAGE");
  assert.equal(detectInvocationCommand("10 دراسات سابقة في EPSG:32636", { launcher_context: arOpen }).kind, "NATURAL_LANGUAGE");

  // Aliases, mid-sentence English, negation, comparison, and quotes
  assert.equal(detectInvocationCommand("سراج مُعلّم").mode, "tutor");
  assert.equal(detectInvocationCommand("SIRAG Writing Coach").mode, "writing_coach");
  assert.equal(detectInvocationCommand("switch to Writing Coach Mode").mode, "writing_coach");
  assert.equal(detectInvocationCommand("SIRAG Author").mode, "research");
  assert.equal(detectInvocationCommand("لا سراج كاتب").guard_triggered, "NEGATION");
  assert.equal(detectInvocationCommand("مش سراج معلم").guard_triggered, "NEGATION");
  assert.equal(detectInvocationCommand("أيهما أفضل: سراج معلم أم سراج كاتب؟").guard_triggered, "COMPARISON");
  assert.equal(detectInvocationCommand("ما الفرق بين سراج معلم وسراج كاتب؟").guard_triggered, "COMPARISON");
  assert.equal(detectInvocationCommand("راجع عبارة «سراج كاتب» في الدليل").guard_triggered, "QUOTED_MENTION");

  // Auto-select intents including Standard Arabic Writing Coach, dual intent, and attachment+full research
  assert.equal(autoSelectModeForResearcher({ prompt: "عندي فهرس جاهز ومعايا مصادر ومش عارف أبدأ أكتب المقدمة", hasAttachment: true }).selected_mode, "writing_coach");
  assert.equal(autoSelectModeForResearcher({ prompt: "لدي فهرس ومصادر وأريد كتابة المقدمة", hasAttachment: false }).selected_mode, "writing_coach");
  assert.equal(autoSelectModeForResearcher({ prompt: "علّمني إزاي أستخرج المنهج من الإجراءات الفعلية" }).selected_mode, "tutor");
  assert.equal(autoSelectModeForResearcher({ prompt: "اعمل بحث كامل", hasAttachment: true }).selected_mode, "research");
  const dual = autoSelectModeForResearcher({ prompt: "علّمني كيف أكتب وعندي فهرس جاهز ومش عارف أبدأ" });
  assert.equal(dual.dual_intent, true);
  assert.ok(dual.clarifying_question);

  // Natural-language router routing for Tutor & Writing Coach + SessionCharter support
  const nlTutor = classifyNaturalIntent("علّمني إزاي أستخرج المنهج من الإجراءات");
  assert.equal(nlTutor.autonomy, "Tutor");
  const nlWriter = classifyNaturalIntent("عندي فهرس جاهز ومش عارف أبدأ كتابة المقدمة");
  assert.equal(nlWriter.autonomy, "Writing Coach");

  const adv = startSession({
    id: "sess-tw-1",
    contract: { task_id: "t1", allowed_actions: ["read"], forbidden_actions: [], network_policy: "DENY", data_policy: "LOCAL_ONLY" },
    mode: "advise",
    dialogue_mode: "tutor",
    categories: ["style", "authenticity"],
    entry: "proposal",
  });
  const withTutorCharter = setSessionCharter(adv, { autonomy_mode: "Tutor" });
  assert.equal(withTutorCharter.session_charter.autonomy_mode, "Tutor");
  const withWriterCharter = setSessionCharter(adv, { autonomy_mode: "Writing Coach" });
  assert.equal(withWriterCharter.session_charter.autonomy_mode, "Writing Coach");
});

test("TUT01-TUT08: Tutor enforces anti-false-mastery, rubric 0-3, adaptive levels, pause/resume/block, and opt-out", () => {
  // Adaptive levels: beginner vs intermediate vs advanced
  const beg = createTutorSession({ learner_goal: "صياغة سؤال البحث", skill_topic: "research-question", assistance_level: "beginner" });
  const intm = createTutorSession({ learner_goal: "مصفوفة الالتباس", skill_topic: "confusion-matrix", assistance_level: "intermediate" });
  const adv = createTutorSession({ learner_goal: "نقد المنهج", skill_topic: "result-interpretation", assistance_level: "advanced" });
  assert.equal(stepTutorSession(beg, { action: "diagnose" }).response_kind, "DIAGNOSE_AND_MODEL");
  assert.equal(stepTutorSession(intm, { action: "diagnose" }).response_kind, "GUIDED_CHECKLIST_PRACTICE");
  assert.equal(stepTutorSession(adv, { action: "diagnose" }).response_kind, "CRITICAL_CHALLENGE");

  // Anti-false-mastery: cannot jump straight to transfer on attempt #1!
  const blockedTransfer = stepTutorSession(beg, {
    action: "transfer",
    learner_text: "تبحث الدراسة تغير الغطاء الأرضي في كوم أمبو بين 2015 و2025 وفق مرئيات موثقة.",
  });
  assert.equal(blockedTransfer.response_kind, "TRANSFER_PREREQUISITE_REQUIRED");
  assert.equal(blockedTransfer.mastery_claimed, false);

  // Score 0 on trivially short attempt
  const tooShort = stepTutorSession(beg, { action: "submit_attempt", learner_text: "مثال قصير." });
  assert.equal(tooShort.feedback.rubric_score_0_3, 0);
  assert.equal(tooShort.feedback.mastery_claimed, false);

  // Attempt with causal overclaim -> score 1, FEEDBACK -> retry -> TRANSFER -> distinct transfer -> mastery!
  const att1 = stepTutorSession(beg, {
    action: "submit_attempt",
    learner_text: "يثبت الارتباط بين الكثافة العمرانية وحرارة سطح الأرض أن التوسع العمراني يسبب الارتفاع الحراري في كل المناطق.",
  });
  assert.equal(att1.feedback.rubric_score_0_3, 1);
  assert.equal(att1.session.state, "FEEDBACK");
  assert.equal(att1.feedback.mastery_claimed, false);

  const retryOk = stepTutorSession(att1.session, {
    action: "retry",
    learner_text: "كيف تغيّر الغطاء الأرضي في مركز كوم أمبو بين 2015 و2025 وفق مرئيات Landsat 8، وما حدود الاستدلال دون جزم سببي؟",
  });
  assert.equal(retryOk.session.state, "TRANSFER");
  assert.ok(retryOk.independent_transfer_task?.prompt_ar);
  assert.equal(retryOk.feedback.mastery_claimed, false);

  // Copying prior practice text into transfer MUST fail mastery
  const copyTransfer = stepTutorSession(retryOk.session, {
    action: "transfer",
    learner_text: "كيف تغيّر الغطاء الأرضي في مركز كوم أمبو بين 2015 و2025 وفق مرئيات Landsat 8، وما حدود الاستدلال دون جزم سببي؟",
  });
  assert.equal(copyTransfer.feedback.mastery_claimed, false);
  assert.equal(copyTransfer.session.state, "RETRY");

  // Genuine distinct transfer achieves score 3 and REFLECT
  const goodTransfer = stepTutorSession(copyTransfer.session, {
    action: "transfer",
    learner_text: "ما مدى تباين جودة المياه الجوفية في واحة الخارجة خلال الفترة 2018–2024 استنادًا إلى عينات الآبار الموثقة، ضمن حدود القياس؟",
  });
  assert.equal(goodTransfer.feedback.rubric_score_0_3, 3);
  assert.equal(goodTransfer.feedback.mastery_claimed, true);
  assert.equal(goodTransfer.session.state, "REFLECT");

  // TUT07 pause & hash-checked resume without doubling progress; BLOCKED state
  const paused = stepTutorSession(retryOk.session, { action: "pause" });
  assert.equal(paused.session.state, "PAUSED");
  const resumed = resumeTutorSession(paused.session, { document_hash: "new-hash-123" });
  assert.equal(resumed.progress_preserved_without_duplication, true);
  assert.equal(resumed.attempts_count, paused.session.learner_attempts.length);
  const blocked = stepTutorSession(beg, { action: "block", blocker_reason: "ملف PDF مشفر" });
  assert.equal(blocked.session.state, "BLOCKED");
  assert.equal(blocked.status, "BLOCKED_EXTERNAL");

  // TUT03 method lesson + TUT08 immediate explanation opt-out
  const meth = stepTutorSession(beg, { action: "method_lesson", method_question: "مقارنة صورتين في تاريخين" });
  assert.equal(meth.discovery.network_performed, false);
  const direct = stepTutorSession(beg, { immediate_explanation: true });
  assert.equal(direct.mastery_claimed, false);
  assert.equal(direct.session.skill_profile.basis, "EXPLANATION_ONLY_NO_INDEPENDENT_ATTEMPT");
});

test("WR01-WR10: Stateful Writer, all 11 section roles, AWT-PRE, WR04/WR06/WR08/WR09, and permission-safe transition", () => {
  assert.equal(Object.keys(WRITER_SECTION_GUIDES).length, 11);

  // Canonical lookupModelCards honors auto_apply=false & rights warnings
  const cards = lookupModelCards({ model_id: "RM-011", limit: 1 });
  assert.equal(cards[0].model_id, "RM-011");
  assert.equal(cards[0].auto_apply, false);

  // WR01 + WR04: Full stateful session with foreign source, no Plan rerun, AWT-PRE wired
  const ws = createWriterSession({
    research_title: "تغير الغطاء الأرضي في كوم أمبو 2015–2025",
    section_heading: "1. المقدمة",
    section_role: "introduction",
    approved_outline: ["المقدمة", "المنهجية", "النتائج"],
    discipline: "remote-sensing",
    aoi: "كوم أمبو",
    period: "2015–2025",
    available_sources: [{ id: "S1", language: "en", title: "Remote Sensing Urban Change 2022" }],
    permissions: { edit: true, network: true },
  });
  assert.equal(ws.state, "SECTION_READY");
  assert.equal(ws.section_card.plan_rerun_required, false);
  assert.equal(ws.section_card.awt_pre_context.stage, "AWT_PRE");
  assert.equal(ws.section_card.foreign_source_notes.length, 1);

  const s1 = stepWriterSession(ws, { action: "check_evidence" });
  assert.equal(s1.state, "EVIDENCE_READY");
  const s2 = stepWriterSession(s1.session, { action: "first_step" });
  assert.equal(s2.state, "FIRST_STEP");
  const s3 = stepWriterSession(s2.session, {
    action: "submit_draft",
    paragraph_text: "الدراسات نادرة جدًا، وتراجعت المساحة المزروعة بنحو 12.4% خلال 2017–2020 في كوم أمبو.",
  });
  assert.equal(s3.state, "DRAFT");

  // WR06 rarity overclaim + WR09 docx_findings
  const s4 = stepWriterSession(s3.session, { action: "review" });
  assert.equal(s4.state, "REVIEW");
  assert.equal(s4.review.rarity_overclaim_flagged, true);
  assert.ok(Array.isArray(s4.review.docx_findings));

  // WR08: Reject proposal -> resume -> reject protection prevents silent re-apply!
  const rej = stepWriterSession(s4.session, {
    action: "decide",
    decision_payload: { finding_id: "AWT-F-0001", decision: "reject", reason: "أفضل الصياغة الأصلية" },
  });
  const resumed = resumeWriterSession(rej.session, { document_hash: "changed-hash-999" });
  assert.equal(resumed.hash_changed, true);
  assert.ok(resumed.rejected_finding_ids_preserved.includes("AWT-F-0001"));
  const reApplyBlocked = stepWriterSession(resumed.session, {
    action: "decide",
    decision_payload: { finding_id: "AWT-F-0001", decision: "accept_apply", original_text: "a", proposed_text: "b" },
  });
  assert.equal(reApplyBlocked.decision_result.status, "PRIOR_REJECTION_PRESERVED");

  // WR09: Resolve vs Apply + H07 verification block
  const resOnly = recordWriterDecision({ finding_id: "F-1", decision: "resolve", reason: "تم التوثيق في الجدول 2" });
  assert.equal(resOnly.text_modified, false);
  assert.equal(resOnly.status, "CLOSED_NO_EDIT");
  const badApply = recordWriterDecision({
    finding_id: "F-2",
    decision: "accept_apply",
    original_text: "تراجعت المساحة 12.4% خلال 2017–2020.",
    proposed_text: "تراجعت المساحة كثيرًا مؤخرًا.",
  });
  assert.equal(badApply.text_modified, false);
  assert.equal(badApply.status, "BLOCKED_BY_H07_VERIFY");

  // WR10: Transition preserves full outline & decisions and ALWAYS resets edit/network permissions to false
  const tr = transitionTutorWriterMode(rej.session, "tutor", { reason: "تدريب على المنهج" });
  assert.equal(tr.permissions_escalated, false);
  assert.deepEqual(tr.permissions_after_transition, { edit: false, network: false });
  assert.deepEqual(tr.preserved_context.approved_outline, ["المقدمة", "المنهجية", "النتائج"]);
  assert.equal(tr.next_state.permissions.edit, false);
  assert.equal(tr.next_state.permissions.network, false);
});

test("INT01-INT04: LRA without forced Research, Expert child call keeping Writer mode, blocked honesty, 61-skill map, and 45 MCP tools", async () => {
  assert.ok(MCP_TOOLS.length >= 45, "Canonical MCP tool count must remain complete");
  assert.equal(new Set(MCP_TOOLS.map(t => t.name)).size, MCP_TOOLS.length);

  // INT01: Scoped LRA inside Writing Coach without forcing Research mode
  const lraOut = await runScopedLraInTutorOrWriter("writing_coach", { network_approved: false });
  assert.equal(lraOut.receipt.parent_mode, "writing_coach");
  assert.equal(lraOut.receipt.forced_research_mode, false);
  assert.equal(lraOut.status, "BLOCKED_EXTERNAL");

  // INT02: Expert child critique keeps Writing Coach as parent mode & human_reviewed=false
  const ws = createWriterSession({ research_title: "كوم أمبو", approved_outline: ["المنهجية"] });
  const exp = invokeExpertChildCritique(ws, "# النتائج\nبلغت المساحة 12 كم².");
  assert.equal(exp.parent_mode, "writing_coach");
  assert.equal(exp.parent_mode_preserved, true);
  assert.equal(exp.human_reviewed, false);
  assert.equal(exp.session.mode, "writing_coach");

  // INT03: Honest BLOCKED_EXTERNAL when file or engine missing
  const missingFile = probeCapabilityOrSource({ mode: "writing_coach", file_path: path.join(ROOT, "nonexistent_source_12345.pdf") });
  assert.equal(missingFile.status, "BLOCKED_EXTERNAL");
  assert.ok(missingFile.remedy);

  // 61-skill integration map covers tutor & writing_coach
  const sim = JSON.parse(readFileSync(path.join(ROOT, "core/role-router/skill-integration-map.json"), "utf8"));
  assert.equal(sim.internal_skills.length, 61);
  assert.ok(sim.internal_skills.every(s => s.modes.includes("tutor") && s.modes.includes("writing_coach")));
  const tutorExecs = resolveModeStageExecutables("tutor");
  assert.ok(tutorExecs.stage_bindings.some(s => s.executable_integrations.length >= 1 && s.local_executable_modules.length >= 1));
  const writerExecs = resolveModeStageExecutables("writing_coach");
  assert.ok(writerExecs.stage_bindings.some(s => s.executable_integrations.length >= 1 && s.local_executable_modules.length >= 1));

  // MCP actions execute cleanly
  const awtMcp = await callMcpTool("sirag_advisory_session", {
    action: "awt_review",
    payload: { text: "تؤكد الدراسات أن دقة النموذج ترتبط بالوضوح.", include_docx_findings: true },
  });
  assert.equal(awtMcp.ai_probability, null);
  assert.ok(awtMcp.docx_findings.length >= 1);

  const wsMcp = await callMcpTool("sirag_advisory_session", {
    action: "writer_session_start",
    payload: { research_title: "تغير الغطاء الأرضي", approved_outline: ["المقدمة", "النتائج"] },
  });
  assert.equal(wsMcp.writer_session.mode, "writing_coach");
});

test("Natural Human Academic Prose Mandate is Always-ON across all 9 modes (including Tutor & Writing Coach) with AWT self-audit", () => {
  const all9 = ["research", "plan", "mix", "quick", "guided", "expert", "delegated", "tutor", "writing_coach"];
  assert.equal(NATURAL_HUMAN_WRITING_MANDATE.enforced_across_all_modes, true);
  assert.deepEqual([...NATURAL_HUMAN_WRITING_MANDATE.applies_to_modes], all9);
  assert.equal(NATURAL_HUMAN_WRITING_MANDATE.honesty_invariants.ai_probability, null);
  assert.equal(NATURAL_HUMAN_WRITING_MANDATE.honesty_invariants.evasion_supported, false);

  const intake = buildStrictIntakeProtocol({ locale: "ar" });
  assert.equal(intake.human_writing_mandate.enforced_across_all_modes, true);

  for (const modeId of all9) {
    assert.ok(
      INTERACTION_MODES_REGISTRY[modeId].always_on_capabilities.includes("natural_human_academic_writing"),
      `${modeId} must include natural_human_academic_writing in always_on_capabilities`,
    );
    const ledger = compileActivationLedger(modeId);
    assert.ok(ledger.always_on_capabilities.includes("natural_human_academic_writing"));
    assert.equal(ledger.human_writing_mandate.enforced_across_all_modes, true);
  }

  // Tutor and Writing Coach embed the mandate and Writing Coach self-audits all 11 starters cleanly
  const ts = createTutorSession({ learner_goal: "كتابة المنهجية", skill_topic: "research-question" });
  assert.equal(ts.human_writing_mandate.enforced_across_all_modes, true);
  const diag = stepTutorSession(ts, { action: "diagnose" });
  assert.equal(diag.human_writing_mandate.enforced_across_all_modes, true);

  for (const role of Object.keys(WRITER_SECTION_GUIDES)) {
    const card = buildWriterSectionCard({
      research_title: "التمدد العمراني في دلتا النيل",
      section_heading: role,
      section_role: role,
      aoi: "دلتا النيل",
      period: "2015–2024",
      available_sources: [{ id: "S1", title: "مرجع محلي 2023" }],
      available_results: ["تغيّر العمران بنسبة 4.2%"],
    });
    assert.equal(card.human_writing_mandate.enforced_across_all_modes, true);
    assert.equal(card.first_step_draft.prose_self_audit.clean, true, `Starter for ${role} must pass AWT self-audit cleanly`);
    assert.equal(card.first_step_draft.prose_self_audit.ai_probability, null);
  }

  // Self-audit catches synthetic AI-cliché Arabic prose without claiming detector evasion
  const aiLike = "في عالم يتسارع فيه التطور التكنولوجي بشكل غير مسبوق، يُعد التمدد العمراني من أهم الظواهر الحيوية في العصر الحديث. علاوة على ذلك، ومن الجدير بالذكر أن هذه الظاهرة تلعب دورًا محوريًا وجوهريًا لا غنى عنه. وفي الختام يتضح جليًا أن هذا الموضوع بالغ الأهمية.";
  const audit = selfAuditAgentProse(aiLike, { section_hint: "introduction", discipline: "geography" });
  assert.equal(audit.clean, false);
  assert.ok(audit.ai_tell_count >= 1);
  assert.equal(audit.ai_probability, null);
  assert.equal(audit.evasion_supported, false);
});
