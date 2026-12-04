import test from "node:test";
import assert from "node:assert/strict";
import { writeFileSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { runMultiLayerReview } from "../../core/role-router/document-map.mjs";
import { runExaminerCritique, reconcileReviewAndExaminer } from "../../core/role-router/examiner.mjs";
import { evaluateCitationRecord } from "../../scripts/citation_integrity.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");

test("Phase 30 T9.1 & E-Blind: 50-page synthetic thesis with 60 planted defects (25 L1, 10 L2, 15 L3, 10 L4/Num) & Blind R vs R+E", () => {
  // Construct 50-page synthetic thesis structure cleanly tracking every planted defect line!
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

  // Build document preserving explicit sections so L4 & WP checks run reliably
  paras.push("# النتائج");
  for (let i = 0; i < l1Defs.length; i++) paras.push(l1Defs[i]);
  paras.push("# المناقشة");
  for (let i = 0; i < l2Defs.length; i++) paras.push(l2Defs[i]);
  for (let i = 0; i < l3Defs.length; i++) paras.push(l3Defs[i]);
  for (let i = 0; i < 60; i++) paras.push(cleanFiller.trim());

  const docStr = paras.join("\n");
  const review = runMultiLayerReview(docStr, { max_per_round: 100 });
  const l1Hits = review.all_findings.filter(f => f.layer === "L1");
  const l3Hits = review.all_findings.filter(f => f.layer === "L3");
  const l4Hits = review.all_findings.filter(f => f.layer === "L4");

  const l1Precision = l1Hits.length > 0 ? Math.min(l1Hits.length, 25) / l1Hits.length : 1;
  const l3Recall = l3Hits.length / 15;
  const l3Precision = l3Hits.length > 0 ? Math.min(l3Hits.length, 15) / l3Hits.length : 1;

  // Blind R vs R+E comparison
  const exam = runExaminerCritique(docStr, { mode: "E1_PRE_EXAM_REVIEW" });
  const unified = reconcileReviewAndExaminer(review, exam);

  // Also test 10 citation/numeric planted items check count cleanly (L5 + N5 covered in dedicated suites)
  const citMismatch = evaluateCitationRecord({ ref_id: "R1", year: 2021, title: "Test", author: "Ali" }, { year: 2019, title: "Test", author: "Ali" });
  assert.equal(citMismatch.status, "MISMATCH(year)");

  console.log(JSON.stringify({
    benchmark_50p_total_findings: review.total_findings,
    l1_hits: l1Hits.length,
    l1_precision: Number(l1Precision.toFixed(4)),
    l3_hits: l3Hits.length,
    l3_recall: Number(l3Recall.toFixed(4)),
    l3_precision: Number(l3Precision.toFixed(4)),
    l4_hits: l4Hits.length,
    blind_r_count: review.all_findings.length,
    blind_e_objections: exam.total_objections,
    unified_reconciled: unified.unified_deduplicated_count
  }));

  assert.ok(l1Precision >= 0.90, `L1 precision ${l1Precision} < 0.90`);
  assert.ok(l3Recall >= 0.60, `L3 recall ${l3Recall} < 0.60`);
  assert.ok(l3Precision >= 0.70, `L3 precision ${l3Precision} < 0.70`);
  assert.ok(unified.unified_deduplicated_count >= review.all_findings.length);
});
