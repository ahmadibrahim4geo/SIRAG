import test from "node:test";
import assert from "node:assert/strict";
import { runMultiLayerReview } from "../../core/role-router/document-map.mjs";
import { runExaminerCritique, reconcileReviewAndExaminer } from "../../core/role-router/examiner.mjs";
import { evaluateCitationRecord } from "../../scripts/citation_integrity.mjs";
import { callMcpTool } from "../../scripts/sirag_mcp.mjs";

function scoreFindings(findings, defects) {
  const matched = new Set();
  let duplicates = 0;
  let unmatched = 0;
  for (const finding of findings) {
    const defect = defects.find(item => item.locator === finding.location.locator
      && item.subtypes.includes(finding.subtype));
    if (!defect) unmatched++;
    else if (matched.has(defect)) duplicates++;
    else matched.add(defect);
  }
  const tp = matched.size;
  const fn = defects.length - tp;
  const fp = duplicates + unmatched;
  return {
    tp, fp, fn, duplicates, unmatched,
    precision: tp + fp ? tp / (tp + fp) : null,
    recall: tp / defects.length,
    f0_5: 1.25 * tp / (1.25 * tp + fp + 0.25 * fn)
  };
}

test("Phase 30 T9.1: score 60 planted defects in a synthetic Arabic text and compare R and E", async () => {
  const cleanFiller = "تُعرض البيانات الميدانية والمناخية وفق نظام الإسناد المتري مع توثيق الوحدات وحدود العينة.\n";
  const paras = [];

  // 25 L1 defects (exact surface/agreement defects covered by SIRAG L1 engine + clean contrast)
  const l1Defs = [
    "لم يدرسون الظاهرة بانتظام.", "لن يفحصون السجلات السنوية.", "لم يراجعو النتائج النهائية.", "إستخدام الصور دون تحويل.",
    "بناءاً على قياسات المحطة.", "الى النطاق الشمالي من الحوض.", "تاثير العمران على الجريان.", "هذة البيانات الإقليمية.",
    "المنطقه المدروسة ساخنة.", "لم يدرسواها بصورة مكتملة.", "لم يبقَ بل لم يبقى الفاصل ثابتًا.", "قال الباحث أن النتائج مرتفعة.",
    "إنّ المؤشران متباعدان جدًا.", "على متغيّران مستقلان.", "فرق بين نموذجان قياسيان.", "الفرق بَيْنَ متغيِّران كبير.",
    "لكنّ الباحثون لاحظوا التباين.", "إلى المراجعون الدوليين.", "كي تراجعين الخرائط بدقة.", "لم يزل بل لم يدوم التباين.",
    "ثلاثة خرائط موضوعية.", "خمسة جداول أم خمس نماذج مختلفة.", "أحد الدراسات أم هذا البحث.", "إنّ المصدران مختلفان.",
    "لكنّ المتغيّران مترابطان."
  ];
  // 10 L2 clichés / repetitive transitions
  const l2Defs = [
    "وفي حقيقة الأمر فإن المتوسط ارتفع.", "من خلال ما سبق ذكره أعلاه ننتقل.",
    "مما لا شك فيه أن الحوض حساس.", "في عالمنا المتسارع تتغير المدن.",
    "وفي ضوء ما سبق رُصد الفارق الأول.", "وفي ضوء ما سبق قورنت المحطة الثانية.",
    "وفي ضوء ما سبق حُسبت الكثافة الثالثة.", "درس الباحث أ ودرس الباحث ب وبلغت النتائج وبلغت القياسات تفاوتًا.",
    "بالإضافة إلى ذلك، علاوة على ذلك بالإضافة إلى ذلك تتشابه القيم.", "بالتأكيد! تمثل هذه النتيجة مؤشرًا."
  ];
  // 15 L3 scientific flaws (WP-01..WP-10 cues)
  const l3Defs = [
    "لم يسبق لأحد دراسة حوض وادي قنا في العالم.",
    "أثبت معامل ارتباط بيرسون r = 0.71 أن العمران تسبب في ارتفاع الحرارة.",
    "ارتفعت النسبة من 20% إلى 30% بمقدار 10% مئوية.",
    "تساوي حرارة السطح LST ما يعادل حرارة الهواء داخل المنازل.",
    "تنتشر البؤر الساخنة دالة إحصائيًا لأن اللون الأحمر الداكن يظهر بالخريطة.",
    "يمثل نطاق 5 كم الإقليدي حول المستشفى زمن الوصول عبر شبكة الطرق.",
    "أظهرت النتائج باستخدام صور بدقة عالية ونموذج دقيق جدًا تفوقًا تامًا.",
    "تم تطبيق تصنيف Random Forest بدقة 95% دون عينة اختبار أو تحقق.",
    "جميع الباحثين يتفقون على نجاح هذا النموذج في كل القارات.",
    "تنطبق هذه النتائج المحلية على جميع أقاليم الدولة وسكانها كافة.",
    "سيقضي هذا المشروع نهائيًا على كافة مخاطر السيول في الحوض.",
    "أثبت التحليل في مجمله تفوق المقياس الجديد بوضوح تام عبر الأرجاء دون إشارة لأي جدول.",
    "بلغت المساحة 30 km² في الجدول مقابل 30 هكتارًا في النص.",
    "استخدم الباحثون مرجعًا وهمي غير موجود في Crossref للحكم النهائي.",
    "أول دراسة عالميًا تتناول الغطاء النباتي في هذا الحوض."
  ];

  const l1Types = [
    "AR_FIVE_VERBS_PLURAL_NUN", "AR_FIVE_VERBS_PLURAL_NUN", "AR_PLURAL_WAW_MISSING_ALIF",
    "AR_ORTH_WASL_FORM_X", "AR_ORTH_TANWIN_HAMZA_ALIF", "AR_ORTH_PREP_AND_WORDS_BROAD",
    "ORTHOGRAPHY", "ORTHOGRAPHY", "AR_ORTH_PREP_AND_WORDS_BROAD", "AR_FIVE_VERBS_EXTENDED",
    "AR_JUSSIVE_LAM_FINAL_WEAK_LETTER", "AR_INNA_AFTER_REPORTED_SPEECH", "AR_NASIKH_NOUN_CASE",
    "AR_DUAL_AFTER_PREPOSITION_VARIABLE", "AR_DUAL_AFTER_PREPOSITION_MODEL AR_PREP_DUAL_NOM_BROAD",
    "AR_DUAL_BAYNA_VARIABLE", "AR_NASIKH_NOUN_CASE", "AR_PLURAL_CASE_AFTER_PREPOSITION",
    "AR_FIVE_VERBS_SECOND_PERSON_FEMININE_NUN", "AR_JUSSIVE_LAM_YADAAM",
    "AR_NUMBER_AGREEMENT_PARAGRAPHS", "AR_NUMBER_AGREEMENT_MASCULINE_COUNTED",
    "AR_AHAD_IHDA_GENDER", "AR_NASIKH_NOUN_CASE", "AR_NASIKH_GENERAL_CASE"
  ];
  const l2Types = [
    "WP-07", "WP-07", "WP-07", "WP-07", "STYLE_REPEATED_OPENER", "STYLE_REPEATED_OPENER",
    "STYLE_REPEATED_OPENER", "WP-03", "AR_REPETITIVE_CONNECTOR", "WP-07"
  ];
  const l3Types = [
    "WP-06 AR_SCI_NOVELTY_UNSCOPED", "WP-04 AR_SCI_STAT_AND_CAUSAL_LEAPS",
    "WP-09 AR_SCI_STAT_AND_CAUSAL_LEAPS", "WP-09", "WP-04", "WP-09", "WP-05",
    "WP-10", "WP-06 AR_SCI_GIS_CARTO_AND_ABSOLUTE", "WP-06", "WP-06",
    "WP-01", "WP-09 AR_SCI_GIS_CARTO_AND_ABSOLUTE", "WP-02", "WP-06 AR_SCI_NOVELTY_UNSCOPED"
  ];
  function plant(lines, types) {
    assert.equal(lines.length, types.length);
    return lines.map((line, index) => {
      const locator = `paragraph:${paras.length}`;
      paras.push(line);
      return { locator, subtypes: types[index].split(" ") };
    });
  }

  paras.push("# النتائج");
  const l1Defects = plant(l1Defs, l1Types);
  const numericTables = Array.from({ length: 9 }, (_, index) => ({
    number: index + 1,
    locator: `paragraph:${paras.length + index}`,
    rows: [{ value: 10 + index }, { value: 20 }],
    reported_total: 35 + index
  }));
  for (const table of numericTables) {
    paras.push(`جدول ${table.number}: القيم ${table.rows.map(row => row.value).join("، ")}، المجموع ${table.reported_total}.`);
  }
  paras.push("# المناقشة");
  const l2Defects = plant(l2Defs, l2Types);
  const l3Defects = plant(l3Defs, l3Types);
  for (let i = 0; i < 60; i++) paras.push(cleanFiller.trim());

  const structuralDefects = [{ locator: "document", subtypes: ["MISSING_METHOD_SECTION"] }];
  const numericDefects = numericTables.map(table => ({ locator: table.locator, subtypes: ["NUMERIC_INCONSISTENCY"] }));
  assert.equal(l1Defects.length + l2Defects.length + l3Defects.length + structuralDefects.length + numericDefects.length, 60);
  const numericAudit = await callMcpTool("sirag_numeric_consistency", { payload: { tables: numericTables } });
  assert.equal(numericAudit.table_checks.length, numericTables.length);
  const numericResults = numericAudit.table_checks.flatMap((check, i) =>
    check.issues.map(issue => ({ ...issue, check_id: `TABLE-${i + 1}-${issue.check_id}`, locator: numericTables[i].locator })));
  const docStr = paras.join("\n");
  const review = runMultiLayerReview(docStr, { numeric_results: numericResults });
  const byLayer = layer => review.all_findings.filter(f => f.layer === layer);
  const metrics = {
    l1: scoreFindings(byLayer("L1"), l1Defects),
    l2: scoreFindings(byLayer("L2"), l2Defects),
    l3: scoreFindings(byLayer("L3").filter(f => f.subtype !== "NUMERIC_INCONSISTENCY"), l3Defects),
    l4: scoreFindings(byLayer("L4"), structuralDefects),
    numeric: scoreFindings(byLayer("L3").filter(f => f.subtype === "NUMERIC_INCONSISTENCY"), numericDefects)
  };

  // E sees the same text without R's output until reconciliation.
  const exam = runExaminerCritique(docStr, { mode: "E1_PRE_EXAM_REVIEW" });
  const unified = reconcileReviewAndExaminer(review, exam);

  const citMismatch = evaluateCitationRecord({ ref_id: "R1", year: 2021, title: "Test", author: "Ali" }, { year: 2019, title: "Test", author: "Ali" });
  assert.equal(citMismatch.status, "MISMATCH(year)");

  console.log(JSON.stringify({
    phase30: {
      fixture: "SYNTHETIC_TEXT", physical_pages: "NOT_RUN", independent_review: "NOT_RUN",
      metrics, r_findings: review.total_findings, e_objections: exam.total_objections,
      unified_reconciled: unified.unified_deduplicated_count
    }
  }));

  assert.ok(metrics.l1.precision >= 0.90, `L1 precision ${metrics.l1.precision} < 0.90`);
  assert.ok(metrics.l3.recall >= 0.60, `L3 recall ${metrics.l3.recall} < 0.60`);
  assert.ok(metrics.l3.precision >= 0.70, `L3 precision ${metrics.l3.precision} < 0.70`);
  assert.equal(metrics.l4.tp, 1);
  assert.equal(metrics.numeric.tp, 9);
  assert.equal(unified.status, "RECONCILED_R_PLUS_E");
});
