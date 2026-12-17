/**
 * Tests for SIRAG Skill Control Plane, Contextual Mode Launcher, Standalone Plan Mode,
 * Full Research Mode (وضع الباحث), Full-Activation Completeness Gate, and MCP integration.
 */
import test from "node:test";
import assert from "node:assert/strict";
import { classifyNaturalIntent, extractTaskContract } from "../core/role-router/router.mjs";
import {
  auditActivationCompleteness,
  compileActivationLedger,
  detectInvocationCommand,
  INTERACTION_MODES_REGISTRY,
  renderModeLauncher,
} from "../core/role-router/skill-control-plane.mjs";
import {
  approveResearchBlueprint,
  createResearchBlueprint,
  handOffBlueprintToResearch,
  reviseBlueprintOutline,
} from "../core/role-router/research-blueprint.mjs";
import { INTERACTION_MODES, MIX_PRESETS } from "../core/role-router/mix-planner.mjs";
import { callMcpTool, MCP_TOOLS } from "../scripts/sirag_mcp.mjs";

test("Bare 'سراج' / 'SIRAG' triggers contextual 7-mode launcher ordered by attachment state", () => {
  for (const bare of ["سراج", "يا سراج", "SIRAG", "شغل سراج"]) {
    const det = detectInvocationCommand(bare);
    assert.equal(det.kind, "LAUNCHER_MENU");
  }

  const newIdea = classifyNaturalIntent("سراج", { hasAttachment: false });
  assert.equal(newIdea.mode_launcher_required, true);
  assert.equal(newIdea.launcher_menu.modes.length, 7);
  assert.equal(newIdea.launcher_menu.recommended_mode, "research");
  assert.equal(newIdea.launcher_menu.modes[1].id, "plan");

  const withFile = classifyNaturalIntent("سراج", { hasAttachment: true });
  assert.equal(withFile.mode_launcher_required, true);
  assert.equal(withFile.launcher_menu.recommended_mode, "mix");
  assert.equal(withFile.launcher_menu.modes.at(-1).id, "research");
  assert.ok(withFile.launcher_menu.modes.at(-1).context_note);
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
  const badSkip = auditActivationCompleteness(ledger, ledger.required_stages.map(s => ({
    stage_id: s.stage_id,
    status: s.stage_id === "visuals_coproduction_gate" ? "SKIPPED_BY_USER" : "EXECUTED_PASS",
  })));
  assert.equal(badSkip.complete, false);
  assert.equal(badSkip.invalid_receipts.length, 1);

  // All stages closed honestly (executed, justified skip, or disclosed blocker with remedy) -> PASS
  const fullAudit = auditActivationCompleteness(ledger, [
    { stage_id: "plan_approval", status: "EXECUTED_PASS", evidence_ref: "bp-sha" },
    { stage_id: "data_and_evidence_gate", status: "EXECUTED_PASS" },
    { stage_id: "visuals_coproduction_gate", status: "SKIPPED_BY_USER", decision_id: "DEC-TEXT-ONLY", reason: "Researcher chose text-only output" },
    { stage_id: "evidence_bound_drafting", status: "EXECUTED_PASS" },
    { stage_id: "mix_language_and_rigor_core", status: "EXECUTED_PASS" },
    { stage_id: "self_critique_re", status: "EXECUTED_PASS" },
    { stage_id: "assembly_and_delivery_qa", status: "EXECUTED_PASS" },
  ]);
  assert.equal(fullAudit.complete, true);
  assert.equal(fullAudit.can_declare_complete, true);
  assert.equal(fullAudit.status, "FULL_ACTIVATION_VERIFIED");
  assert.equal(fullAudit.skipped_by_user_count, 1);
});

test("MCP preserves canonical 44 tools while exposing launcher, blueprint lifecycle, and activation audit", async () => {
  assert.equal(MCP_TOOLS.length, 44);
  assert.equal(INTERACTION_MODES.length, 7);
  assert.ok(Object.hasOwn(MIX_PRESETS, "research-creation-full"));
  assert.equal(Object.keys(INTERACTION_MODES_REGISTRY).length, 7);

  const contract = await callMcpTool("sirag_extract_task_contract", { prompt: "سراج" });
  assert.equal(contract.mode_launcher_required, true);
  assert.equal(contract.launcher_menu.modes.length, 7);

  const launcher = await callMcpTool("sirag_advisory_session", {
    action: "mode_launcher",
    payload: { hasAttachment: false, locale: "ar" },
  });
  assert.equal(launcher.recommended_mode, "research");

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
