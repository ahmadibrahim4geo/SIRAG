import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";

import { classifyNaturalIntent, extractTaskContract } from "../core/role-router/router.mjs";
import { startSession, recordIssue, decide, writeOptInDecisionLog, buildResearcherFeedbackBundle } from "../core/role-router/advisory-session.mjs";
import { buildDocumentContext, buildParagraphContext, evaluateContextGate, verifyPostEditIntegrity, chunkLongDocumentWithOverlap } from "../core/role-router/context-gate.mjs";
import { detectWeakParagraphs } from "../core/role-router/weak-paragraph-detector.mjs";
import { detectMergeCandidate } from "../core/acr/acr-engine-v12.mjs";
import { adaptArabicAcademicStyle } from "../scripts/quality_extensions.mjs";
import { summarizePointOfUseDecisions } from "../scripts/export_point_of_use_metrics.mjs";
import { STATUS_V14_VALUES, mapLegacyStatusToV14, validateStatusV14, reclassifyBlockedHuman } from "../core/quality-gates/status-v14.mjs";
import { MCP_TOOLS } from "../scripts/sirag_mcp.mjs";
import { toCanonicalETier, LEGACY_T_LADDER_TO_ET, LEGACY_E_LADDER_TO_ET } from "../core/quality-gates/evidence-tiers.mjs";
import { handleRpcMessage } from "../scripts/sirag_mcp.mjs";

const SHA_A = "a".repeat(64);

test("P14.01 / F-01: natural-language routing regression suite (MSA, Egyptian, English, negation, deliverable_profile)", () => {
  const c1 = classifyNaturalIntent("شيل الحشو والتكرار من الفصل ده");
  assert.equal(c1.mode, "content-reduction");
  assert.ok(c1.auto_excluded_pipelines.includes("similarity"));

  const c2 = classifyNaturalIntent("Remove redundancy without changing results");
  assert.equal(c2.mode, "content-reduction");
  assert.ok(c2.protected_constraints.includes("preserve_results"));

  const c3 = classifyNaturalIntent("راجع الفصل واكتب التصحيح تحته بالأحمر");
  assert.equal(c3.mode, "scientific-review");
  assert.equal(c3.deliverable_profile, "annotated-full-copy");

  const c4 = classifyNaturalIntent("احسب نسبة الاقتباس");
  assert.equal(c4.mode, "similarity");
  assert.equal(c4.deliverable_profile, "similarity-report");
  assert.equal(c4.subroute.corpus_policy, "LOCAL_ONLY");

  const c5 = classifyNaturalIntent("صحح الإملاء فقط");
  assert.equal(c5.mode, "proofreading");
  assert.ok(c5.auto_excluded_pipelines.includes("similarity"));
  assert.ok(c5.auto_excluded_pipelines.includes("content-reduction"));

  const c6 = classifyNaturalIntent("شيل الحشو من غير ما تغير النتائج");
  assert.equal(c6.mode, "content-reduction");
  assert.ok(c6.protected_constraints.includes("preserve_results"));

  const c7 = classifyNaturalIntent("احسب نسبة الاقتباس من المراجع المحلية فقط");
  assert.equal(c7.mode, "similarity");
  assert.ok(c7.protected_constraints.includes("local_corpus_only"));
  assert.equal(c7.subroute.corpus_policy, "LOCAL_ONLY");

  const c8 = classifyNaturalIntent("راجع فقط ولا تغير الملف");
  assert.equal(c8.mode, "scientific-review");
  assert.equal(c8.write_policy, "read_only");
  assert.equal(c8.deliverable_profile, "audit-report");

  const c9 = classifyNaturalIntent("علّم الأخطاء دون تصحيحها");
  assert.equal(c9.deliverable_profile, "marked-original-copy");

  const c10 = classifyNaturalIntent("اعمل لي نسخة نظيفة بعد قبول التعديلات دي");
  assert.equal(c10.deliverable_profile, "clean-revised-copy");

  const tc = extractTaskContract("شيل الحشو والتكرار من الفصل ده");
  assert.equal(tc.mode, "content-reduction");
  assert.equal(tc.scope_granularity, "chapter");
});

test("P14.01 / F-05 & F-08: advisory-session supports redundancy/padding/digression/similarity + E-T3 decision writer & privacy-safe feedback bundle", () => {
  const contract = {
    task_id: "P14-SESS-01",
    allowed_actions: ["read", "analyze", "create_copy"],
    forbidden_actions: ["overwrite_source"],
    network_policy: "DENY",
    data_policy: "LOCAL_ONLY",
  };
  let sess = startSession({
    id: "sess-p14",
    contract,
    mode: "edit",
    categories: ["redundancy", "padding", "digression", "similarity", "spelling"],
    entry: "manuscript",
    document: { id: "ch3.docx", sha256: SHA_A },
    locations: ["paragraph:0", "paragraph:1", "paragraph:2", "paragraph:3", "paragraph:4"],
  });
  for (let i = 0; i < 5; i++) {
    sess = recordIssue(sess, {
      id: `ISS-RED-${i}`,
      category: "redundancy",
      locator: `paragraph:${i}`,
      original: `نص أصلي سري رقم ${i} يحتوي بيانات غير منشورة`,
      proposed: `نص مختصر رقم ${i}`,
      classification: "improvement",
      severity: "MINOR",
      explanation: "إزالة حشو لفظي",
    });
    sess = decide(sess, `ISS-RED-${i}`, i < 4 ? "accepted" : "rejected", undefined, { reason: i === 4 ? "يحفظ تمهيدًا مقصودًا" : "موافق" });
  }

  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "sirag-p14-et3-"));
  const logPath = path.join(tmpDir, "decisions.jsonl");
  const wRes = writeOptInDecisionLog(sess, logPath);
  assert.equal(wRes.records_written, 5);
  assert.equal(wRes.manuscript_text_included, false);

  const rawLog = fs.readFileSync(logPath, "utf8");
  assert.ok(!rawLog.includes("بيانات غير منشورة"), "Decision log must NEVER leak manuscript text");
  const rows = rawLog.trim().split(/\r?\n/).map((l) => JSON.parse(l));
  const summary = summarizePointOfUseDecisions(rows);
  assert.equal(summary.capabilities.redundancy.status, "AGGREGATED");
  assert.equal(summary.capabilities.redundancy.acceptance_rate, 0.8);

  const bundle = buildResearcherFeedbackBundle(sess, { explicitConsentForExcerpts: false });
  assert.equal(bundle.manuscript_text_included, false);
  assert.equal(bundle.total_decisions, 5);
  assert.ok(!JSON.stringify(bundle).includes("بيانات غير منشورة"));
  fs.rmSync(tmpDir, { recursive: true, force: true });
});

test("P14.02 / F-07 / G14-11 & G14-15: Context-First Gate blocks unsafe structural edits, preserves cross-paragraph citations/conditions/distinct periods, and chunks long docs", () => {
  // §4.2 adversarial cases:
  const paras = [
    // P0: statement whose citation is in P1
    { paragraph_id: "P-0000", section_path: "results", text: "أثبتت النتائج ارتفاع ملوحة المياه الجوفية في القطاع الشرقي بصورة واضحة خلال موسم الجفاف الممتد." },
    // P1: supplies citation for P0
    { paragraph_id: "P-0001", section_path: "results", text: "ويستند ذلك إلى قياسات الآبار الميدانية الموثقة في (أحمد، 2024) والجدول (3)." },
    // P2: condition sentence needed by P3 (pronoun/exception)
    { paragraph_id: "P-0002", section_path: "methods", text: "في حقيقة الأمر فإن النموذج يعمل شريطة ثبات معامل النفاذية عند 14.2 م/يوم وفق EPSG:32636." },
    // P3: depends on P2
    { paragraph_id: "P-0003", section_path: "methods", text: "وهذا يفسر محدودية التعميم خارج النطاق الصخري المدروس، إلا أن النتائج تبقى صالحة للمقارنة." },
    // P4 & P5: similar wording for DIFFERENT years (2015 vs 2024) -> must NOT merge destructively!
    { paragraph_id: "P-0004", section_path: "results", text: "سجلت محطة وادي العريش معدل أمطار سنوي بلغ 42 مم/سنة خلال عام 2015 وفق بيانات الأرصاد." },
    { paragraph_id: "P-0005", section_path: "results", text: "سجلت محطة وادي العريش معدل أمطار سنوي بلغ 28 مم/سنة خلال عام 2024 وفق بيانات الأرصاد." },
  ];

  // Weak paragraph detector with mandatory context gate should suppress false WP-01 on P0 and WP-07 on P2
  const wp = detectWeakParagraphs(paras);
  assert.equal(wp.context_gate_enforced, true);
  assert.ok(!wp.findings.some((f) => f.id === "WP-F-0-WP-01"), "Next-paragraph citation must suppress WP-01 false positive");
  assert.ok(!wp.findings.some((f) => f.id === "WP-F-2-WP-07"), "Condition/antecedent for next paragraph must suppress WP-07");

  const docCtx = buildDocumentContext(paras);
  const p2Ctx = buildParagraphContext(docCtx, 2);
  const gDelP2 = evaluateContextGate(p2Ctx, "DELETE", docCtx);
  assert.equal(gDelP2.allowed, false);
  assert.ok(gDelP2.counterfactual_loss.includes("NEXT_PARAGRAPH_DEPENDS_ON_CONDITION_OR_ANTECEDENT"));

  const p4Ctx = buildParagraphContext(docCtx, 4);
  const gMergeP4 = evaluateContextGate(p4Ctx, "MERGE", docCtx, { targetParagraphId: "P-0005" });
  assert.equal(gMergeP4.allowed, false);
  assert.ok(gMergeP4.counterfactual_loss.some((c) => c.includes("DISTINCT_FACTUAL_SCOPE")));

  // Partial manuscript excerpt -> LOCAL_ONLY_SAFE blocks structural DELETE/MERGE
  const partialCtx = buildDocumentContext(paras, { is_partial_excerpt: true, unread_sections: ["chapter_4"] });
  const partialP0 = buildParagraphContext(partialCtx, 0);
  const gPartialDel = evaluateContextGate(partialP0, "DELETE", partialCtx);
  assert.equal(gPartialDel.context_gate, "LOCAL_ONLY_SAFE");
  assert.equal(gPartialDel.allowed, false);

  // Pass 5 post-edit verification rejects dropped number/CRS/negation
  const postFail = verifyPostEditIntegrity(p2Ctx, "يعمل النموذج بكفاءة عالية.");
  assert.equal(postFail.passed, false);
  assert.equal(postFail.rollback_required, true);
  assert.ok(postFail.violations.some((v) => v.includes("FACT_NUMBER_LOST")));

  // Long document chunking preserves 100% paragraph coverage
  const longDoc = Array.from({ length: 40 }, (_, i) => ({ paragraph_id: `LP-${i}`, text: `الفقرة رقم ${i} تتناول تحليل الخصائص الهيدروجيولوجية للمنطقة ${i} بمعدل ${10 + i} م/يوم.` }));
  const chunked = chunkLongDocumentWithOverlap(longDoc, { maxChunkWords: 120, overlapParagraphs: 2 });
  assert.equal(chunked.coverage_map.covered_paragraphs, 40);
  assert.ok(chunked.chunks.length >= 3);
});

test("P14.03 & P14.04 & P14b governance: decimal-safe MERGE, style adaptation without learning errors, unified status_v14 & E-T0..E-T5", () => {
  // Decimal-safe MERGE fix (AUD-07)
  const m = detectMergeCandidate("رُصدت النفاذية الهيدروليكية في دلتا النيل الشرقية. بلغت القيمة 14.2 م/يوم. استُخدم المرجع EPSG:32636.");
  assert.equal(m.should_merge, true);
  assert.ok(m.proposed_text.includes("14.2"));
  assert.ok(m.proposed_text.includes("EPSG:32636"));

  // Style adaptation filters out known spelling/redundancy errors and never imitates Quran
  const sty = adaptArabicAcademicStyle(
    ["تتسم المنطقة بإرتفاع درجات الحرارة وفقًا للبيانات، ﴿وَجَعَلْنَا مِنَ الْمَاءِ كُلَّ شَيْءٍ حَيٍّ﴾، بيد أن التباين الموسمي قد يفسر الفروق."],
    { consent: { approved: true, local_only: true }, projectId: "proj-hydro-1" }
  );
  assert.equal(sty.cross_project_persistence, false);
  assert.equal(sty.quranic_imitation_forbidden, true);
  assert.ok(sty.filtered_errors_never_learned.length >= 1);

  // Unified status_v14 & E-T0..E-T5
  assert.equal(STATUS_V14_VALUES.length, 8);
  assert.equal(mapLegacyStatusToV14("BLOCKED_HUMAN"), "DEFERRED_ROADMAP");
  assert.equal(validateStatusV14("PASS").ok, true);
  assert.equal(validateStatusV14("BLOCKED_HUMAN").ok, false);
  assert.equal(reclassifyBlockedHuman({ item_id: "HR-P02-01", category: "COMPACT_SKILL" }).owner_blocker, false);
  assert.equal(toCanonicalETier("T0"), "E-T0");
  assert.equal(toCanonicalETier("E5"), "E-T5");
  assert.equal(LEGACY_T_LADDER_TO_ET.T3, "E-T3");
  assert.equal(LEGACY_E_LADDER_TO_ET.E2, "E-T1");
});

test("P14 First Vertical Slice via live MCP (F-02): sirag_reduce_content -> annotated-full-copy -> clean-revised-copy -> sirag_similarity_audit (E14-17/21)", async () => {
  const listRes = await handleRpcMessage({ jsonrpc: "2.0", id: 1, method: "tools/list", params: {} });
  const toolNames = listRes.result.tools.map((t) => t.name);
  assert.equal(toolNames.length, MCP_TOOLS.length);
  assert.ok(toolNames.includes("sirag_reduce_content"));
  assert.ok(toolNames.includes("sirag_similarity_audit"));

  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "sirag-p14-vslice-"));
  try {
    const srcDocx = path.join(tmp, "chapter_ar.docx");
    const annDocx = path.join(tmp, "chapter_ar_annotated.docx");
    const cleanDocx = path.join(tmp, "chapter_ar_clean.docx");

    const pyCreate = spawnSync(
      "python",
      [
        "-c",
        "import sys; from docx import Document; d=Document(); d.add_heading('الفصل الثالث: التحليل الهيدروجيولوجي', level=1); d.add_paragraph('ومن الجدير بالإشارة في هذا الصدد أن منطقة الدراسة تتسم بإرتفاع درجات الحرارة بمقدار 2.4 °C خلال الفترة 2000-2024 (أحمد، 2024).'); d.add_paragraph('فيما يتعلق بموضوع الدراسة الحالية، فإن الدراسة الحالية تتناول العدد الإجمالي الكلي للآبار البالغ 45 بئرًا وفق EPSG:32636، وقد لا تثبت العلاقة السببية.'); d.add_paragraph('يستشهد الباحث بالآية الكريمة ﴿وَجَعَلْنَا مِنَ الْمَاءِ كُلَّ شَيْءٍ حَيٍّ﴾ دون تعديل.'); d.save(sys.argv[1])",
        srcDocx,
      ],
      { encoding: "utf8" }
    );
    assert.equal(pyCreate.status, 0, pyCreate.stderr);

    // 1. ACR analysis over MCP
    const rAcr = await handleRpcMessage({
      jsonrpc: "2.0",
      id: 2,
      method: "tools/call",
      params: { name: "sirag_reduce_content", arguments: { source_path: srcDocx, action: "analyze", allow_temp: true } },
    });
    assert.ok(!rAcr.error, JSON.stringify(rAcr.error));
    const acrData = JSON.parse(rAcr.result.content[0].text);
    const actions = acrData.proposals.proposals.map((p) => p.action);
    assert.ok(actions.includes("CONDENSE"));
    assert.ok(actions.includes("KEEP"));

    // 2. Annotated full copy (original black + red #C00000 proposal below + Word comments) over MCP
    const rAnn = await handleRpcMessage({
      jsonrpc: "2.0",
      id: 3,
      method: "tools/call",
      params: {
        name: "sirag_review_manuscript",
        arguments: {
          source_path: srcDocx,
          target_path: annDocx,
          mode: "annotated-full-copy",
          categories: ["spelling", "redundancy", "padding"],
          write_approved: true,
          allow_temp: true,
        },
      },
    });
    assert.ok(!rAnn.error, JSON.stringify(rAnn.error));
    const annData = JSON.parse(rAnn.result.content[0].text);
    assert.equal(annData.mode, "annotated-full-copy");
    assert.equal(annData.original_text_preserved, true);
    assert.ok(annData.annotated_paragraphs_count >= 2);
    assert.ok(fs.existsSync(annDocx));

    // 3. Clean revised copy (multi-category single pass, zero red proposals) over MCP
    const rClean = await handleRpcMessage({
      jsonrpc: "2.0",
      id: 4,
      method: "tools/call",
      params: {
        name: "sirag_review_manuscript",
        arguments: {
          source_path: srcDocx,
          target_path: cleanDocx,
          mode: "clean-revised-copy",
          categories: ["spelling", "redundancy", "padding"],
          write_approved: true,
          edits_approved: true,
          allow_temp: true,
        },
      },
    });
    assert.ok(!rClean.error, JSON.stringify(rClean.error));
    const cleanData = JSON.parse(rClean.result.content[0].text);
    assert.equal(cleanData.mode, "clean-revised-copy");
    assert.equal(cleanData.contains_sirag_proposals, false);
    assert.ok(cleanData.applied_count >= 3);
    assert.ok(Object.keys(cleanData.category_evidence_summary).length >= 2);

    // 4. Similarity audit on the ANNOTATED copy over MCP (E14-17 + E14-21):
    // must exclude SIRAG red proposal paragraphs and return NOT_COMPUTABLE_NO_CORPUS for source_overlap_ratio!
    const rSim = await handleRpcMessage({
      jsonrpc: "2.0",
      id: 5,
      method: "tools/call",
      params: { name: "sirag_similarity_audit", arguments: { source_path: annDocx, allow_temp: true } },
    });
    assert.ok(!rSim.error, JSON.stringify(rSim.error));
    const simData = JSON.parse(rSim.result.content[0].text);
    assert.equal(simData.denominators.total_body_paragraphs, 4, "SIRAG red proposals must be excluded from body paragraph count (E14-17)");
    assert.ok(simData.denominators.protected_quran_words_separated >= 5);
    assert.equal(simData.pre_similarity_audit_card["3_cited_text_share"].is_similarity_or_plagiarism_ratio, false);
    assert.equal(simData.pre_similarity_audit_card["4_source_overlap_and_coverage"].source_overlap_ratio, "NOT_COMPUTABLE_NO_CORPUS");
    assert.equal(simData.pre_similarity_audit_card["4_source_overlap_and_coverage"].global_commercial_index_status.turnitin_ithenticate, "NOT_RUN");
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});
