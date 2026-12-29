/**
 * Tests for SIRAG Skill Control Plane, Contextual Mode Launcher, Standalone Plan Mode,
 * Full Research Mode (وضع الباحث), Full-Activation Completeness Gate, and MCP integration.
 */
import test from "node:test";
import assert from "node:assert/strict";
import { classifyNaturalIntent, extractTaskContract } from "../core/role-router/router.mjs";
import {
  auditActivationCompleteness,
  auditReviewerChecklistCompleteness,
  autoSelectModeForResearcher,
  buildReviewerQuestionWizard,
  buildStrictIntakeProtocol,
  CANONICAL_PERSONAS_REGISTRY,
  CLEAN_RESEARCHER_LANGUAGE_POLICY,
  compileActivationLedger,
  detectInvocationCommand,
  DIRECT_SKILL_SHORTCUTS_REGISTRY,
  INTERACTION_MODES_REGISTRY,
  renderModeLauncher,
  renderSkillMenu,
  REVIEWER_MANDATORY_CHECKLIST,
  REVIEWER_THREE_FILE_PIPELINE,
  SKILL_MENU_GROUPS,
} from "../core/role-router/skill-control-plane.mjs";
import {
  approveResearchBlueprint,
  createResearchBlueprint,
  handOffBlueprintToResearch,
  reviseBlueprintOutline,
} from "../core/role-router/research-blueprint.mjs";
import { INTERACTION_MODES, MIX_PRESETS } from "../core/role-router/mix-planner.mjs";
import { callMcpTool, MCP_TOOLS } from "../scripts/sirag_mcp.mjs";

test("Bare 'سراج' / '/سراج' / 'SIRAG' / '/SIRAG' triggers 5-persona command launcher ordered by attachment state (Guided hidden)", () => {
  for (const bare of ["سراج", "/سراج", "يا سراج", "SIRAG", "/SIRAG", "شغل سراج"]) {
    const det = detectInvocationCommand(bare);
    assert.equal(det.kind, "LAUNCHER_MENU");
  }

  const newIdea = classifyNaturalIntent("/سراج", { hasAttachment: false });
  assert.equal(newIdea.mode_launcher_required, true);
  assert.equal(newIdea.launcher_menu.schema_version, "3.0");
  assert.equal(newIdea.launcher_menu.guided_behavior, "INVISIBLE_DEFAULT");
  assert.equal(newIdea.launcher_menu.modes.length, 5);
  assert.equal(newIdea.launcher_menu.personas.length, 5);
  assert.equal(newIdea.launcher_menu.skill_shortcuts.length, Object.keys(DIRECT_SKILL_SHORTCUTS_REGISTRY).length);
  assert.ok(!newIdea.launcher_menu.modes.some(m => m.id === "guided"), "Guided must be invisible default behavior, not a menu option");
  assert.equal(newIdea.launcher_menu.recommended_persona, "researcher");
  assert.equal(newIdea.launcher_menu.recommended_mode, "research");
  assert.equal(newIdea.launcher_menu.modes[1].id, "reviewer");
  assert.match(newIdea.launcher_menu.text_menu, /\/سراج باحث/);
  assert.match(newIdea.launcher_menu.text_menu, /\/SIRAG research/);
  assert.match(newIdea.launcher_menu.text_menu, /\/سراج ترجمة/);
  assert.match(newIdea.launcher_menu.text_menu, /\/SIRAG litreview/);

  const withFile = classifyNaturalIntent("سراج", { hasAttachment: true });
  assert.equal(withFile.mode_launcher_required, true);
  assert.equal(withFile.launcher_menu.recommended_persona, "reviewer");
  assert.equal(withFile.launcher_menu.recommended_mode, "mix");
  assert.equal(withFile.launcher_menu.modes[0].id, "reviewer");
  assert.equal(withFile.launcher_menu.modes[1].id, "examiner");
  assert.equal(withFile.launcher_menu.modes[2].id, "mentor_writer");
  assert.equal(withFile.launcher_menu.modes[3].id, "skill");
  assert.equal(withFile.launcher_menu.modes[4].id, "researcher");
  assert.ok(withFile.launcher_menu.modes[4].context_note);
});

test("All Arabic & English aliases activate Research (وضع الباحث) and Plan (وضع التخطيط) cleanly", () => {
  const researchAliases = [
    "سراج بحث عن الجزر الحرارية في القاهرة",
    "سراج باحث: دراسة تأثير السيول في وادي دجلة",
    "سراج أنشئ تقرير علمي عن تغير خط الساحل",
    "وضع الباحث أريد إعداد ورقة عن المياه الجوفية",
    "SIRAG Research urban heat islands in Alexandria",
    "SIRAG Author flood susceptibility report",
    "SIRAG Create drought monitoring paper",
    "عايز أعمل بحث عن الزحف العمراني في الدلتا",
  ];
  for (const prompt of researchAliases) {
    const cls = classifyNaturalIntent(prompt);
    assert.equal(cls.autonomy, "Research", `Expected Research for: ${prompt}`);
    assert.equal(cls.mode, "research-creation", `Expected research-creation for: ${prompt}`);
    assert.ok(cls.roles.includes("P") && cls.roles.includes("R") && cls.roles.includes("E"));
    assert.equal(cls.activation_ledger.mode_id, "research");
    assert.deepEqual(cls.activation_ledger.auto_chains, ["plan", "mix_production", "self_critique_re", "assembly_qa"]);
  }

  const planAliases = [
    "سراج خطة لفصل المنهجية في رسالة ماجستير",
    "سراج بلان لتقرير هيدرولوجي",
    "وضع الخطة لمقترح دكتوراه في الاستشعار عن بعد",
    "SIRAG Plan literature review on desalination",
  ];
  for (const prompt of planAliases) {
    const cls = classifyNaturalIntent(prompt);
    assert.equal(cls.autonomy, "Plan", `Expected Plan for: ${prompt}`);
    assert.equal(cls.mode, "research-planning", `Expected research-planning for: ${prompt}`);
    assert.equal(cls.activation_ledger.mode_id, "plan");
  }
});

test("Standalone Plan mode builds 6-component blueprint, invalidates approval on edit, and hands off to Research+Mix", () => {
  const bp1 = createResearchBlueprint({
    title: "تحليل التغير المكاني للزحف العمراني في دلتا النيل",
    kind: "paper",
    depth: "full-blueprint",
    locale: "ar",
    data_strategy: "hybrid",
    source_folder: "Raw_Data",
    network_approved: true,
    objectives: [
      { id: "OBJ-01", text: "قياس معدل الزحف العمراني 2000–2025", data_source: "Landsat 5/8/9", method: "Random Forest + Post-classification", expected_output: "خريطة تغير وجدول مساحات", validation: "Confusion matrix + Kappa" },
    ],
    visual_plan: [
      { id: "MAP-01", kind: "map", title: "خريطة موقع منطقة الدراسة", owner: "researcher_owned", section_id: "sec-3", suggested_specs: "UTM Zone 36N / 1:500,000", source_note: "إعداد الباحث من حدود CAPMAS" },
      { id: "MAP-02", kind: "map", title: "خريطة التغير العمراني 2000–2025", owner: "sirag_measured", section_id: "sec-4" },
      { id: "IMG-01", kind: "photo", title: "صورة مرئية فضائية مرخّصة للدلتا", owner: "sirag_licensed_photo", section_id: "sec-1" },
    ],
  });
  assert.equal(bp1.status, "DRAFT_PENDING_APPROVAL");
  assert.equal(bp1.visual_plan[0].placeholder_reserved, true);
  assert.throws(() => handOffBlueprintToResearch(bp1), /APPROVED/);

  const bpApproved = approveResearchBlueprint(bp1, { decision_note: "موافق" });
  assert.equal(bpApproved.status, "APPROVED");

  // Revising after approval MUST invalidate prior approval
  const bpRevised = reviseBlueprintOutline(bpApproved, {
    note: "إضافة مبحث جديد للسياسات التخطيطية",
    sections: [...bpApproved.outline, { id: "sec-8", title: "السياسات التخطيطية المقترحة", level: 1 }],
  });
  assert.equal(bpRevised.revision, 2);
  assert.equal(bpRevised.status, "DRAFT_PENDING_APPROVAL");
  assert.throws(() => handOffBlueprintToResearch(bpRevised), /APPROVED/);

  const bpFinal = approveResearchBlueprint(bpRevised);
  const handoff = handOffBlueprintToResearch(bpFinal, { diacritization_mode: "D1", translation_mode: "abstract_and_terms" });
  assert.equal(handoff.status, "HANDOFF_READY");
  assert.equal(handoff.target_mode, "research");
  assert.equal(handoff.researcher_placeholders.length, 1);
  assert.equal(handoff.researcher_placeholders[0].id, "MAP-01");
  assert.equal(handoff.sirag_visuals.length, 2);
  assert.equal(handoff.mix_plan.valid, true);
  assert.equal(handoff.mix_plan.preset, "research-creation-full");
  assert.equal(handoff.mix_plan.single_select.diacritization_mode, "D1");
  assert.ok(handoff.mix_plan.selected_categories.includes("self_critique_re"));
  assert.ok(handoff.mix_plan.selected_categories.includes("translation"));
  assert.equal(handoff.initial_receipts[0].stage_id, "plan_approval");
});

test("Full-Activation Completeness Gate blocks silent partial activation and accepts explicit skips/blockers", () => {
  const ledger = compileActivationLedger("research");
  assert.equal(ledger.required_stages.length, 7);

  // Missing mandatory stages (e.g., skipped self_critique_re silently) -> PARTIAL_ACTIVATION_DETECTED
  const partialAudit = auditActivationCompleteness(ledger, [
    { stage_id: "plan_approval", status: "EXECUTED_PASS" },
    { stage_id: "evidence_bound_drafting", status: "EXECUTED_PASS" },
  ]);
  assert.equal(partialAudit.complete, false);
  assert.equal(partialAudit.can_declare_complete, false);
  assert.equal(partialAudit.status, "PARTIAL_ACTIVATION_DETECTED");
  assert.ok(partialAudit.missing_mandatory.includes("self_critique_re"));

  // SKIPPED_BY_USER without decision_id/reason must fail
  const badSkip = auditActivationCompleteness(ledger, ledger.required_stages.map(s => (
    s.stage_id === "visuals_coproduction_gate"
      ? { stage_id: s.stage_id, status: "SKIPPED_BY_USER" }
      : { stage_id: s.stage_id, status: "EXECUTED_PASS", evidence_ref: `ev-${s.stage_id}` }
  )));
  assert.equal(badSkip.complete, false);
  assert.equal(badSkip.invalid_receipts.length, 1);

  // Missing evidence_ref on EXECUTED_PASS must fail (ف03 hardening)
  const unverifiedPass = auditActivationCompleteness(ledger, ledger.required_stages.map(s => ({
    stage_id: s.stage_id,
    status: "EXECUTED_PASS",
  })));
  assert.equal(unverifiedPass.complete, false);
  assert.equal(unverifiedPass.can_declare_complete, false);
  assert.equal(unverifiedPass.status, "PARTIAL_ACTIVATION_DETECTED");
  assert.equal(unverifiedPass.invalid_receipts.length, ledger.required_stages.length);

  // All stages closed honestly with verifiable evidence or justified skip -> PASS
  const fullAudit = auditActivationCompleteness(ledger, [
    { stage_id: "plan_approval", status: "EXECUTED_PASS", evidence_ref: "bp-sha", ledger_sha256: ledger.ledger_sha256, mode_id: "research" },
    { stage_id: "data_and_evidence_gate", status: "EXECUTED_PASS", evidence_ref: "inv-receipt-1" },
    { stage_id: "visuals_coproduction_gate", status: "SKIPPED_BY_USER", decision_id: "DEC-TEXT-ONLY", reason: "Researcher chose text-only output" },
    { stage_id: "evidence_bound_drafting", status: "EXECUTED_PASS", evidence_ref: "draft-sha-1" },
    { stage_id: "mix_language_and_rigor_core", status: "EXECUTED_PASS", evidence_ref: "mix-receipt-1" },
    { stage_id: "self_critique_re", status: "EXECUTED_PASS", evidence_ref: "re-receipt-1" },
    { stage_id: "assembly_and_delivery_qa", status: "EXECUTED_PASS", evidence_ref: "delivery-manifest-v2" },
  ]);
  assert.equal(fullAudit.complete, true);
  assert.equal(fullAudit.can_declare_complete, true);
  assert.equal(fullAudit.execution_outcome, "PASS");
  assert.equal(fullAudit.status, "FULL_ACTIVATION_VERIFIED");
  assert.equal(fullAudit.skipped_by_user_count, 1);

  // Duplicate stage receipt and mismatched ledger_sha256 / mode_id must fail
  const dupAudit = auditActivationCompleteness(compileActivationLedger("quick"), [
    { stage_id: "scope_lock", status: "EXECUTED_PASS", evidence_ref: "ref-1" },
    { stage_id: "scope_lock", status: "EXECUTED_PASS", evidence_ref: "ref-2" },
    { stage_id: "direct_execution", status: "EXECUTED_PASS", evidence_ref: "ref-3" },
  ]);
  assert.equal(dupAudit.complete, false);
  assert.deepEqual(dupAudit.duplicate_stages, ["scope_lock"]);

  const staleAudit = auditActivationCompleteness(
    compileActivationLedger("quick", { task_id: "T-1", input_scope_hash: "h-new" }),
    [
      { stage_id: "scope_lock", status: "EXECUTED_PASS", evidence_ref: "ref-1", input_scope_hash: "h-old" },
      { stage_id: "direct_execution", status: "EXECUTED_PASS", evidence_ref: "ref-2", mode_id: "expert" },
    ],
  );
  assert.equal(staleAudit.complete, false);
  assert.equal(staleAudit.invalid_receipts.length, 2);

  // BLOCKED_EXTERNAL closes accounting honestly while refusing can_declare_complete=true
  const blockedAudit = auditActivationCompleteness(compileActivationLedger("quick"), [
    { stage_id: "scope_lock", status: "EXECUTED_PASS", evidence_ref: "ref-1" },
    { stage_id: "direct_execution", status: "BLOCKED_EXTERNAL", reason: "Word COM unavailable", remedy: "Run native refresh on Windows host" },
  ]);
  assert.equal(blockedAudit.all_stages_accounted, true);
  assert.equal(blockedAudit.can_declare_complete, false);
  assert.equal(blockedAudit.execution_outcome, "BLOCKED_EXTERNAL");
  assert.equal(blockedAudit.status, "COMPLETE_WITH_DISCLOSED_BLOCKERS");
});

test("ح01 routing fixes (ف01/ف02): all 7 Arabic modes, raw case/DOI/EPSG preservation, negation/comparison/quote guards, and strict intake protocol", () => {
  const arabicModes = [
    ["سراج بحث: الجزر الحرارية", "research", "الجزر الحرارية"],
    ["سراج خطة: مقترح رسالة", "plan", "مقترح رسالة"],
    ["سراج ميكس: راجع الإملاء في EPSG:32636", "mix", "راجع الإملاء في EPSG:32636"],
    ["سراج سريع: صحح هذه الفقرة", "quick", "صحح هذه الفقرة"],
    ["سراج موجّه: أريد تحليل بيانات المطر", "guided", "أريد تحليل بيانات المطر"],
    ["سراج خبير: راجع المنهجية والمراجع", "expert", "راجع المنهجية والمراجع"],
    ["سراج مفوّض: جهز مصفوفة المصادر المحلية", "delegated", "جهز مصفوفة المصادر المحلية"],
  ];
  for (const [prompt, expectedMode, expectedRemainder] of arabicModes) {
    const det = detectInvocationCommand(prompt);
    assert.equal(det.kind, "EXPLICIT_MODE", `Failed for ${prompt}`);
    assert.equal(det.mode, expectedMode, `Wrong mode for ${prompt}`);
    assert.equal(det.remainder, expectedRemainder, `Remainder corrupted for ${prompt}`);
  }

  // Exact case, DOI, and EPSG preservation
  const tech = detectInvocationCommand("SIRAG Quick: EPSG:4326 / DOI 10.1/SoMe");
  assert.equal(tech.kind, "EXPLICIT_MODE");
  assert.equal(tech.mode, "quick");
  assert.equal(tech.remainder, "EPSG:4326 / DOI 10.1/SoMe");

  // Negation, comparison, and quotation guards must NOT trigger EXPLICIT_MODE
  const neg = detectInvocationCommand("مش عايز سراج بحث، عايز مراجعة فقط");
  assert.equal(neg.kind, "NATURAL_LANGUAGE");
  assert.equal(neg.guard_triggered, "NEGATION");

  const cmp = detectInvocationCommand("أريد مقارنة بين سراج بحث وسراج خطة");
  assert.equal(cmp.kind, "NATURAL_LANGUAGE");
  assert.equal(cmp.guard_triggered, "COMPARISON");

  const quoted = detectInvocationCommand('اشرح لي ماذا يفعل "سراج بحث" في المشروع');
  assert.equal(quoted.kind, "NATURAL_LANGUAGE");
  assert.equal(quoted.guard_triggered, "QUOTED_MENTION");

  // Contextual menu number works ONLY with active launcher_context
  const noCtx = detectInvocationCommand("2");
  assert.equal(noCtx.kind, "NATURAL_LANGUAGE");
  assert.equal(noCtx.guard_triggered, "NO_MENU_CONTEXT");

  const enLauncher = renderModeLauncher({
    hasAttachment: true,
    locale: "en",
    understandingSummary: "Attached Arabic/English manuscript draft for review.",
    declaredCapabilities: ["spelling/grammar check", "Mix checklist", "citation audit"],
  });
  assert.equal(enLauncher.locale, "en");
  assert.match(enLauncher.text_menu, /Understanding Summary:/);
  assert.match(enLauncher.text_menu, /What I can actually execute here:/);
  const picked = detectInvocationCommand("1", { launcher_context: enLauncher });
  assert.equal(picked.kind, "EXPLICIT_MODE");
  assert.equal(picked.mode, "mix");

  // Strict intake protocol enforces inspect -> understand+capabilities -> modes in user language -> Plan-before-Research
  const openEn = classifyNaturalIntent("I have a GIS dataset and want help with my thesis", { hasAttachment: true, require_mode_choice: true });
  assert.equal(openEn.intake_protocol.enforced, true);
  assert.equal(openEn.intake_protocol.no_freelancing, true);
  assert.equal(openEn.intake_protocol.response_language, "en");
  assert.equal(openEn.intake_protocol.mode_selection_required, true);
  assert.equal(openEn.intake_protocol.research_requires_plan_first, true);
  assert.equal(openEn.launcher_menu.locale, "en");
});

test("MCP preserves canonical 45 tools while exposing 5-persona launcher, skill menu, reviewer wizard/checklist, blueprint lifecycle, and activation audit", async () => {
  assert.ok(MCP_TOOLS.length >= 45);
  assert.equal(new Set(MCP_TOOLS.map(t => t.name)).size, MCP_TOOLS.length);
  assert.equal(INTERACTION_MODES.length, 9);
  assert.equal(Object.keys(CANONICAL_PERSONAS_REGISTRY).length, 5);
  assert.equal(Object.keys(DIRECT_SKILL_SHORTCUTS_REGISTRY).length, 8);
  assert.equal(REVIEWER_MANDATORY_CHECKLIST.length, 10);
  assert.equal(REVIEWER_THREE_FILE_PIPELINE.stages.length, 3);
  assert.ok(Object.hasOwn(MIX_PRESETS, "research-creation-full"));
  assert.ok(Object.hasOwn(MIX_PRESETS, "reviewer-full-3stage"));
  assert.equal(Object.keys(INTERACTION_MODES_REGISTRY).length, 9);

  const contract = await callMcpTool("sirag_extract_task_contract", { prompt: "/سراج" });
  assert.equal(contract.mode_launcher_required, true);
  assert.equal(contract.launcher_menu.modes.length, 5);

  const launcher = await callMcpTool("sirag_advisory_session", {
    action: "mode_launcher",
    payload: { hasAttachment: false, locale: "ar" },
  });
  assert.equal(launcher.recommended_mode, "research");
  assert.equal(launcher.recommended_persona, "researcher");

  const skillMenu = await callMcpTool("sirag_advisory_session", {
    action: "skill_menu",
    payload: { locale: "ar" },
  });
  assert.equal(skillMenu.groups.length, SKILL_MENU_GROUPS.length);

  const wizard = await callMcpTool("sirag_advisory_session", {
    action: "reviewer_wizard",
    payload: {
      locale: "ar",
      hasArabicText: true,
      detectedCitationStyles: ["APA", "Harvard"],
      dominantCitationStyle: "APA",
      wantsCitationStyleChoice: true,
      manuscriptReferences: [{ author: "السعيد، أحمد", year: 2024, title: "الزحف العمراني في الدلتا", venue: "المجلة الجغرافية", volume: "12", issue: "1", pages: "10–32" }],
      stage: "all",
    },
  });
  assert.equal(wizard.presentation_policy, "SEQUENTIAL_ONE_QUESTION_AT_A_TIME");
  const citQ = wizard.questions.find(q => q.id === "citation_style");
  assert.ok(citQ);
  assert.equal(citQ.examples.from_researcher_manuscript, true);
  assert.ok(citQ.examples.styles.some(s => s.in_text.includes("السعيد") && s.bibliography.includes("الزحف العمراني")));

  const badCheck = await callMcpTool("sirag_advisory_session", {
    action: "reviewer_checklist_audit",
    payload: { items: [{ id: "language", status: "EXECUTED_PASS" }] },
  });
  assert.equal(badCheck.can_declare_complete, false);
  assert.equal(badCheck.missing_items.length, 9);

  const goodCheck = await callMcpTool("sirag_advisory_session", {
    action: "reviewer_checklist_audit",
    payload: {
      items: REVIEWER_MANDATORY_CHECKLIST.map(it =>
        it.id === "maps_figures"
          ? { id: it.id, status: "NOT_APPLICABLE", reason: "No maps or figures in manuscript" }
          : { id: it.id, status: "EXECUTED_PASS", findings_count: 1 }
      ),
    },
  });
  assert.equal(goodCheck.can_declare_complete, true);
  assert.equal(goodCheck.status, "ALL_10_REVIEWER_ITEMS_ACCOUNTED");

  const created = await callMcpTool("sirag_advisory_session", {
    action: "create_blueprint",
    payload: { title: "دراسة تطبيقية تجريبية", kind: "scientific-report", locale: "ar" },
  });
  assert.equal(created.blueprint.status, "DRAFT_PENDING_APPROVAL");

  const approved = await callMcpTool("sirag_advisory_session", {
    action: "approve_blueprint",
    payload: { blueprint: created.blueprint },
  });
  assert.equal(approved.blueprint.status, "APPROVED");

  const handoff = await callMcpTool("sirag_advisory_session", {
    action: "handoff_to_research",
    payload: { blueprint: approved.blueprint, options: { diacritization_mode: "D2" } },
  });
  assert.equal(handoff.status, "HANDOFF_READY");

  const audit = await callMcpTool("sirag_advisory_session", {
    action: "audit_activation",
    payload: { ledger: handoff.activation_ledger, receipts: handoff.initial_receipts },
  });
  assert.equal(audit.status, "PARTIAL_ACTIVATION_DETECTED");
});

test("Clean Researcher-Facing Language Layer is bound across control plane and kept clean in launcher menus", () => {
  assert.equal(CLEAN_RESEARCHER_LANGUAGE_POLICY.enforced_across_all_modes, true);
  assert.equal(CLEAN_RESEARCHER_LANGUAGE_POLICY.keep_internal_codes_in_audit_only, true);
  assert.equal(CLEAN_RESEARCHER_LANGUAGE_POLICY.audit_artifacts_retain_codes, true);
  assert.ok(CLEAN_RESEARCHER_LANGUAGE_POLICY.internal_codes_to_hide_in_chat.includes("E-T0..E-T5"));
  assert.ok(CLEAN_RESEARCHER_LANGUAGE_POLICY.scientific_standards_always_preserved.includes("EPSG"));

  const intake = buildStrictIntakeProtocol({ locale: "ar", hasAttachment: true });
  assert.equal(intake.clean_researcher_language_policy.enforced_across_all_modes, true);

  const autoExpert = autoSelectModeForResearcher({ prompt: "أحتاج تحكيم علمي صارم للرسالة", locale: "ar", hasAttachment: true });
  assert.equal(autoExpert.clean_researcher_language_policy.keep_internal_codes_in_audit_only, true);
  assert.doesNotMatch(autoExpert.reason, /Role R|R\+E|E-T[0-5]|ALKP|ACR\+\+|AWT-/);

  const ledger = compileActivationLedger("expert");
  assert.equal(ledger.clean_researcher_language_policy.keep_internal_codes_in_audit_only, true);

  for (const locale of ["ar", "en"]) {
    for (const hasAttachment of [false, true]) {
      const menu = renderModeLauncher({ locale, hasAttachment });
      assert.doesNotMatch(menu.text_menu, /Role R|R\+E|E-T[0-5]|ALKP|ACR\+\+|\bAWT\b|AWT-PRE|AWT-REV|DEFERRED_ROADMAP|EXECUTED_PASS|status_v14/);
    }
  }
});
