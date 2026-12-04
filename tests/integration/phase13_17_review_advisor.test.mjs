import test from "node:test";
import assert from "node:assert/strict";

import { detectWeakParagraphs } from "../../core/role-router/weak-paragraph-detector.mjs";
import { buildDocumentMap, runMultiLayerReview, verifyPostEditDelta } from "../../core/role-router/document-map.mjs";
import { compareFormulations, adviseTerminologyQuestion } from "../../scripts/advisor_engine.mjs";
import { callMcpTool } from "../../scripts/sirag_mcp.mjs";

test("Phase 14: Weak Paragraph Detector flags WP-01..WP-10 accurately without numeric quality scores", () => {
  const sampleParas = [
    { locator: "paragraph:0", section: "introduction", text: "لم يسبق لأحد في العالم دراسة هذه الظاهرة الجغرافية على الإطلاق." }, // WP-06
    { locator: "paragraph:1", section: "discussion", text: "أثبت معامل ارتباط بيرسون r = 0.72 أن الطرق هي التي سببت النمو العمراني مباشرة في الإقليم." }, // WP-04
    { locator: "paragraph:2", section: "results", text: "ارتفعت النسبة من 20% إلى 30% بمقدار 10% مئوية، وبلغت حرارة السطح LST ما يعادل حرارة الهواء تمامًا." }, // WP-09
    { locator: "paragraph:3", section: "methodology", text: "استخدمنا صورًا بدقة عالية ونموذجًا دقيق جدًا في التصنيف الآلي دون ذكر خطأ." }, // WP-05
    { locator: "paragraph:4", section: "methodology", text: "تم تطبيق تصنيف Random Forest لخرائط الغطاء وبلغت النتيجة دقة 94% عبر أنحاء المنطقة بالكامل." }, // WP-10
    { locator: "paragraph:5", section: "results", text: "أثبتت النتائج في مجملها تفوق البديل الميداني بوضوح تام عبر جميع أرجاء الحوض المدروس." }, // WP-01
    { locator: "paragraph:6", section: "literature", text: "ترى الأدبيات السابقة وتؤكد الدراسات المتعددة اتجاهًا موحدًا في الإقليم." }, // WP-02
    { locator: "paragraph:7", section: "discussion", text: "درس الباحث الأول المحطات ودرس الباحث الثاني التربة وبلغت القيم وبلغت النتائج وبلغت المؤشرات تفاوتًا." }, // WP-03
    { locator: "paragraph:8", section: "discussion", text: "من خلال ما سبق ذكره أعلاه وفي حقيقة الأمر فإن النتائج متسقة." }, // WP-07
    { locator: "paragraph:9", section: "conclusion", text: "تقترح الدراسة إنشاء ميناء تجاري جديد وتوسيع شبكة القطارات الدولية عبر الحدود الشرقية خلال خمس سنوات." } // WP-08 vs hydrological objective
  ];
  const out = detectWeakParagraphs(sampleParas, { objectives: ["قياس تراكم الجريان السطحي في حوض وادي قنا"] });
  assert.equal(out.numeric_scores_emitted, false);
  const detectedTypes = new Set(out.findings.map(f => f.subtype));
  for (let i = 1; i <= 10; i++) {
    const code = `WP-${String(i).padStart(2, "0")}`;
    assert.ok(detectedTypes.has(code), `Missing weak paragraph detection for ${code}`);
  }
  assert.ok(out.findings.every(f => f.auto_apply === false && f.quote.length > 0 && f.why.length > 0 && f.missing.length > 0));
});

test("Phase 13 & 16: Multi-layer L1-L5 review limits rounds <=10, verifies delta post-edit, and calls MCP N5+review tools", async () => {
  const draft = [
    "# النتائج",
    "لم يدرسون البيانات بدقة، وفي حقيقة الأمر فإن البيانات من 20% إلى 30% تعني 10% مئوية.",
    "لم يسبق لأحد دراسة حوض وادي قنا."
  ].join("\n");

  const docMap = buildDocumentMap(draft);
  assert.equal(docMap.paragraph_count, 3);
  assert.match(docMap.document_sha256, /^[a-f0-9]{64}$/);

  const review = runMultiLayerReview(draft, { round: 1, max_per_round: 10 });
  assert.equal(review.status, "REVIEW_FINDINGS_READY");
  assert.ok(review.round_findings.length <= 10);
  assert.ok(review.counts_by_layer.L1 >= 1 && review.counts_by_layer.L3 >= 1 && review.counts_by_layer.L4 >= 1);

  const numericResults = [{ status: "CONFIRMED_INCONSISTENCY", locator: "paragraph:1" }];
  const l1Only = runMultiLayerReview(draft, { layers: ["L1"], numeric_results: numericResults });
  assert.ok(l1Only.all_findings.length > 0 && l1Only.all_findings.every(f => f.layer === "L1"));
  const l2Only = runMultiLayerReview(draft, { layers: ["L2"], numeric_results: numericResults });
  assert.ok(l2Only.all_findings.some(f => f.subtype === "WP-07"));
  assert.ok(l2Only.all_findings.every(f => f.layer === "L2"));
  assert.deepEqual(l2Only.paragraph_health_map.flatMap(p => p.flags), ["WP-07"]);
  const l3Only = runMultiLayerReview(draft, { layers: ["L3"], numeric_results: numericResults });
  assert.ok(l3Only.all_findings.some(f => f.subtype === "AR_SCI_NOVELTY_UNSCOPED"));
  assert.ok(l3Only.all_findings.some(f => f.subtype === "NUMERIC_INCONSISTENCY"));
  assert.ok(l3Only.all_findings.every(f => f.layer === "L3"));

  // Delta check on untouched draft must NOT resolve findings
  const sameDelta = verifyPostEditDelta(review, draft);
  assert.equal(sameDelta.document_changed, false);
  assert.equal(sameDelta.resolved_count, 0);

  // Fixed draft resolves grammar & priority flaws
  const fixed = [
    "# المنهجية",
    "اعتمدنا نظام الإحداثيات المتري.",
    "# النتائج",
    "لم يدرسوا البيانات بدقة، وبلغ الفارق 10 نقاط مئوية.",
    "تستهدف الدراسة فحص حوض وادي قنا وفق السجلات المتاحة."
  ].join("\n");
  const fixedDelta = verifyPostEditDelta(review, fixed);
  assert.equal(fixedDelta.document_changed, true);
  assert.ok(fixedDelta.resolved_count >= 2);

  const movedDraft = "# النتائج\nأضيفت مقدمة لهذه الفقرة.\n" + draft.split("\n").slice(1).join("\n");
  const moved = verifyPostEditDelta(review, movedDraft);
  assert.equal(moved.resolved_count, 0);
  const omittedLayer = verifyPostEditDelta(review, fixed, { layers: ["L4"] });
  assert.ok(omittedLayer.unverified.some(issue => issue.id.startsWith("L1-")));
  const numericReview = runMultiLayerReview(draft, { numeric_results: numericResults });
  const noNumericRetest = verifyPostEditDelta(numericReview, fixed);
  assert.ok(noNumericRetest.unverified.some(issue => issue.id.startsWith("L3-NUM-")));

  // MCP integration for N5 + multi-layer review
  const numMcp = await callMcpTool("sirag_numeric_consistency", {
    payload: {
      text: "t(18) = 2.10, p = 0.001",
      grim: [{ mean: 2.55, n: 10, decimals: 2 }]
    }
  });
  assert.equal(numMcp.overall_status, "CONFIRMED_INCONSISTENCY");

  const revMcp = await callMcpTool("sirag_multi_layer_review", { doc: draft });
  assert.equal(revMcp.status, "REVIEW_FINDINGS_READY");
});

test("Phase 17: Advisor Engine (Role A) separates permissible variants, evidence strength, and lexical scarcity cleanly", () => {
  const varComp = compareFormulations("مسؤول الوحدة", "مسئول الوحدة");
  assert.equal(varComp.both_grammatically_acceptable, true);
  assert.equal(varComp.auto_replace, false);

  const causalComp = compareFormulations("أدى التوسع إلى ارتفاع الحرارة", "ارتبط التوسع بارتفاع الحرارة", { design: "observational" });
  assert.equal(causalComp.verdict, "EVIDENCE_CALIBRATION_DIFFERENCE");
  assert.equal(causalComp.preferred_for_evidence, "ارتبط التوسع بارتفاع الحرارة");

  const scarceComp = compareFormulations("درست الظاهرة نادرًا", "درست الظاهرة قليلًا");
  assert.equal(scarceComp.verdict, "LEXICAL_VS_EMPIRICAL_BOUNDARY");

  const termAdv = adviseTerminologyQuestion("Spatial resolution");
  assert.equal(termAdv.status, "CONCEPT_ADVICE_READY");
  assert.ok(termAdv.entries[0].ar_preferred.includes("التمييز المكاني"));
});
