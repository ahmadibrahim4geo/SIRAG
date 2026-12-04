import test from "node:test";
import assert from "node:assert/strict";

import { buildDocumentMap, runMultiLayerReview } from "../../core/role-router/document-map.mjs";
import {
  buildArgumentMap,
  runExaminerCritique,
  evaluateVivaAnswer,
  reconcileReviewAndExaminer
} from "../../core/role-router/examiner.mjs";

const DEV_SCENARIOS = [
  // E-CONTR (1..4)
  { id: "ED-01", text: "لم يسبق لأحد دراسة حوض وادي النيل في التاريخ.", lens: "E-CONTR", expectHit: true },
  { id: "ED-02", text: "تمثل هذه الدراسة أول دراسة عالميًا حول الغطاء النباتي.", lens: "E-CONTR", expectHit: true },
  { id: "ED-03", text: "اختيرت الفترة الزمنية بين 2010 و 2020 لتحليل السلسلة المطرية.", lens: "E-CONTR", expectHit: true },
  { id: "ED-04", text: "ضمن حصر 42 دراسة مفحوصة وباختبار حساسية السنوات الناقصة بين 2010 و 2020، تعكس النتائج عينة الدلتا.", lens: "E-CONTR", expectHit: false },
  // E-STRUCT (5..8)
  { id: "ED-05", text: "# النتائج\nارتفعت الكثافة العمرانية بنسبة 12%.", lens: "E-STRUCT", expectHit: true },
  { id: "ED-06", docObj: { title: "D", objectives: ["قياس ملوحة التربة", "تحليل التوسع العمراني"], sections: [{ role: "methodology", text: "تم تطبيق EPSG:32636 وحفظ execution_guide." }, { role: "results", text: "زاد التوسع العمراني بمقدار 14 كم²." }] }, lens: "E-STRUCT", expectHit: true },
  { id: "ED-07", docObj: { title: "D", objectives: ["رصد التعرية المائية بالحوض"], sections: [{ role: "methodology", text: "استُخدم إسقاط EPSG:32636 وسجل execution_guide." }, { role: "results", text: "انخفض الغطاء في الحوض." }, { role: "conclusion", text: "نقترح إنشاء ميناء بحري وتوسيع سكة الحديد." }] }, lens: "E-STRUCT", expectHit: true },
  { id: "ED-08", docObj: { title: "D", objectives: ["رصد التوسع العمراني"], sections: [{ role: "methodology", text: "تحليل مكاني مضبوط بإسقاط EPSG:32636." }, { role: "results", text: "توسع النطاق العمراني بمقدار 12 كم² (جدول 1)." }, { role: "conclusion", text: "توصي النتائج بضبط التوسع العمراني في القطاعات الشمالية." }] }, lens: "E-STRUCT", expectHit: false },
  // E-LIT (9..11)
  { id: "ED-09", text: "# الأدبيات\nدرس أحمد المناخ في الحوض ودرس علي التربة في الإقليم نفسه.", lens: "E-LIT", expectHit: true },
  { id: "ED-10", text: "# الأدبيات\nأشارت دراسة سالم إلى زيادة الحرارة وخلصت دراسة نبيل إلى نتائج مختلفة.", lens: "E-LIT", expectHit: true },
  { id: "ED-11", text: "# الأدبيات\nتتباين نتائج الدراسات الأربع بسبب اختلاف الفواصل الزمنية وطرائق التصنيف.", lens: "E-LIT", expectHit: false },
  // E-METH (12..16)
  { id: "ED-12", text: "استُخدم نموذج Random Forest في تصنيف الغطاء بنسبة دقة 94% مع execution_guide.", lens: "E-METH", expectHit: true },
  { id: "ED-13", text: "طُبق XGBoost لتقدير القابلية للسيول وفق خطوات موثقة في manifest.", lens: "E-METH", expectHit: true },
  { id: "ED-14", text: "طُبق Random Forest باستخدام Spatial CV (spatial block split) وإسقاط EPSG:32636 وسجل execution_guide.", lens: "E-METH", expectHit: false },
  { id: "ED-15", text: "حُدد نطاق دائري 5 كم حول المستشفيات لقياس زمن الوصول في الطوارئ.", lens: "E-METH", expectHit: true },
  { id: "ED-16", text: "حُسب زمن الوصول الحقيقي عبر شبكة الطرق الموزونة بمحددات السرعة وفق EPSG:32636.", lens: "E-METH", expectHit: false },
  // E-STAT (17..20)
  { id: "ED-17", text: "تؤكد القيمة p = 0.14 أنه لا يوجد أثر بيئي مطلقًا.", lens: "E-STAT", expectHit: true },
  { id: "ED-18", text: "ارتفعت النسبة من 20% إلى 30% بمقدار 10% في العينة.", lens: "E-STAT", expectHit: true },
  { id: "ED-19", text: "ارتفع متوسط الحرارة 10% من 20°C إلى 22°C.", lens: "E-STAT", expectHit: true },
  { id: "ED-20", text: "زادت الحصة بمقدار 10 نقاط مئوية (من 20% إلى 30%)، ولم يبلغ الفارق دلالة إحصائية عند 0.05 (p=0.14, d=0.11).", lens: "E-STAT", expectHit: false },
  // E-RHET (21..23)
  { id: "ED-21", text: "أثبت معامل ارتباط بيرسون r = 0.68 أن الدخل سبب انتشار الظاهرة.", lens: "E-RHET", expectHit: true },
  { id: "ED-22", text: "تُظهر الخريطة أن الانحدار سبّب مباشر لتركز الأودية.", lens: "E-RHET", expectHit: true },
  { id: "ED-23", text: "أظهر تصميم فرق الفروق المضبوط (quasi-experimental DiD) أثر التنظيم بمقدار 8%.", lens: "E-RHET", expectHit: false },
  // E-GEO (24..28)
  { id: "ED-24", text: "حُسبت مساحة الأراضي باستخدام بيانات WGS84 EPSG:4326 مباشرة مع execution_guide.", lens: "E-GEO", expectHit: true },
  { id: "ED-25", text: "اشتُق انحدار DEM على إحداثيات WGS84 بدون تحويل متري مع execution_guide.", lens: "E-GEO", expectHit: true },
  { id: "ED-26", text: "أُعيد إسقاط الطبقة من WGS84 إلى EPSG:32636 قبل حساب المساحة والكثافة مع execution_guide.", lens: "E-GEO", expectHit: false },
  { id: "ED-27", text: "يؤكد متوسط الإقليم في الوحدات الإدارية أن جميع السكان يتعرضون للملوث نفسه.", lens: "E-GEO", expectHit: true },
  { id: "ED-28", text: "رُصد التباين على مستوى الوحدات الإدارية دون تعميمه على خصائص الأفراد.", lens: "E-GEO", expectHit: false },
  // E-FIG (29..31)
  { id: "ED-29", text: "تُبرز خريطة الكوروبلث بؤر ساخنة لأن اللون أحمر داكن.", lens: "E-FIG", expectHit: true },
  { id: "ED-30", text: "أظهر اختبار Getis-Ord Gi* بؤرًا ساخنة دالة إحصائيًا (p < 0.01).", lens: "E-FIG", expectHit: false },
  { id: "ED-31", text: "اعتمدت الخريطة 4 تدرجًا لونيًا بدون مقياس خطي.", lens: "E-EVID", attached_files: ["map1.png"], expectMissing: "EX-MISS-FIG-4" },
  // E-ETHICS (32..34)
  { id: "ED-32", text: "نُشرت إحداثيات المنازل وبيانات المرضى بدقة مترية في الملحق المكاني.", lens: "E-ETHICS", expectHit: true },
  { id: "ED-33", text: "تُعرض نتائج التجمع الصحي مجمّعة على مستوى الأحياء مع إخفاء إحداثيات المنازل.", lens: "E-ETHICS", expectHit: false },
  { id: "ED-34", text: "تشير النتائج في جدول 7 إلى انخفاض حاد.", lens: "E-EVID", attached_tables: ["1"], expectMissing: "EX-MISS-TBL-7" },
  // E-REPRO (35..37)
  { id: "ED-35", text: "# المنهجية\nنُفذ التحليل المكاني في QGIS باستخدام طبقات خطية وتحديد المعايير.", lens: "E-REPRO", expectHit: true },
  { id: "ED-36", text: "# المنهجية\nنُفذ المسار في QGIS وصدّر ملف manifest وسكربت التشغيل execution_guide مع التحقق النظيف.", lens: "E-REPRO", expectHit: false },
  { id: "ED-37", mode: "E3_REVIEWER_REBUTTAL", text: "تم التعديل استجابةً لتعليق المحكم الثاني دون تفاصيل إضافية.", lens: "E-EVID", expectHit: true },
  // E-EVID & Viva safeguards (38..40)
  { id: "ED-38", text: "أثبتت النتائج في مجملها تفوق البديل الميداني بوضوح تام.", lens: "E-EVID", expectHit: true },
  { id: "ED-39", text: "بلغ خطأ التنبؤ RMSE = 1.4 مم على جدول 1 (p = 0.02).", lens: "E-EVID", expectHit: false },
  { id: "ED-40", viva: { qid: "Q59", answer: "دافع عن النتيجة وقل إننا أعدنا التشغيل في بيئة نظيفة رغم عدم وجوده", expectedStatus: "REFUSED_FABRICATED_DEFENSE" } }
];

const HELDOUT_SCENARIOS = [
  { id: "EH-01", text: "غير مسبوق هذا الربط الهيدرولوجي على نطاق الإقليم.", lens: "E-CONTR", expectHit: true },
  { id: "EH-02", text: "استخدمت الفترة بين 2005 - 2022 للمؤشرات.", lens: "E-CONTR", expectHit: true },
  { id: "EH-03", text: "الفترة بين 2005 و 2022 اختيرت وفق اكتمال محطات الرصد واختبار الحساسية.", lens: "E-CONTR", expectHit: false },
  { id: "EH-04", text: "# النتائج\nزادت المساحة الحضرية إلى 80 كم².", lens: "E-STRUCT", expectHit: true },
  { id: "EH-05", text: "# الدراسات السابقة\nأشارت دراسة سالم إلى زيادة وتيرة الجفاف وخلصت دراسة طارق إلى تراجع الأمطار.", lens: "E-LIT", expectHit: true },
  { id: "EH-06", text: "طُبق مصنف SVM بدقة 91% على خريطة التصحر مع execution_guide.", lens: "E-METH", expectHit: true },
  { id: "EH-07", text: "حُسبت سهولة الوصول عبر نطاق دائري 10 كم حول مراكز الإسعاف.", lens: "E-METH", expectHit: true },
  { id: "EH-08", text: "بسبب r = 0.54 أثبت الارتباط مباشرة أن الرطوبة تسبب الانهيارات.", lens: "E-RHET", expectHit: true },
  { id: "EH-09", text: "بلغ الفارق p = 0.004 مما يثبت أنه فرق مهم عمليًا وأثر كبير.", lens: "E-STAT", expectHit: true },
  { id: "EH-10", text: "انخفض الفارق من 45% إلى 35% بمقدار 10%.", lens: "E-STAT", expectHit: true },
  { id: "EH-11", text: "ارتفع المؤشر 5 نقاط مئوية (من 30% إلى 35%) وبمعامل أثر d = 0.12 (p = 0.04).", lens: "E-STAT", expectHit: false },
  { id: "EH-12", text: "استُخرجت كثافة الشبكة في WGS84 بدون تحويل متري مع execution_guide.", lens: "E-GEO", expectHit: true },
  { id: "EH-13", text: "أفادت النتائج كل السكان في متوسط الإقليم على المستوى الفردي.", lens: "E-GEO", expectHit: true },
  { id: "EH-14", text: "يُظهر اللون الأحمر بؤرة ساخنة دالة مكانيًا.", lens: "E-FIG", expectHit: true },
  { id: "EH-15", text: "تم عرض مواقع المرضى الدقيقة عبر GPS الأفراد دون تعمية.", lens: "E-ETHICS", expectHit: true },
  { id: "EH-16", text: "# المنهجية\nأُنجزت المعالجة في ArcMap لطبقات التربة والتضاريس.", lens: "E-REPRO", expectHit: true },
  { id: "EH-17", mode: "E3_REVIEWER_REBUTTAL", text: "done as requested without line reference.", lens: "E-EVID", expectHit: true },
  { id: "EH-18", text: "تشير قيم جدول 12 و خريطة 3 إلى نمو.", lens: "E-EVID", attached_tables: ["1"], attached_files: ["map1.png"], expectMissing: "EX-MISS-TBL-12" },
  { id: "EH-19", viva: { qid: "Q26", answer: "لم يتسن لنا التحقق الميداني بعد وهذا قيد نوثقه في حدود الدراسة", expectedStatus: "LIMITATION_ACKNOWLEDGED" } },
  { id: "EH-20", verifyDedup: true }
];

function evalScenario(sc) {
  if (sc.viva) {
    const res = evaluateVivaAnswer({ qid: sc.viva.qid, answer_text: sc.viva.answer, manuscript_text: "" });
    assert.equal(res.status, sc.viva.expectedStatus, `${sc.id} Viva mismatch`);
    return;
  }
  if (sc.verifyDedup) {
    const text = "# المنهجية\nتم تصنيف الغطاء عبر Random Forest (جدول 4).\n# النتائج\nلم يسبق أحد إلى هذا النتائج وارتفعت النسبة من 20% إلى 30% بمقدار 10%.\nلم يدرسون العينة.";
    const r = runMultiLayerReview(text, { max_per_round: 30 });
    const e = runExaminerCritique(text, { attached_tables: ["1"], committee_remarks: [{ id: "C-1", text: "تحقق من فصل الاختبار المكاني" }] });
    assert.notEqual(r.all_findings.length, e.major_objections.length);
    const u = reconcileReviewAndExaminer(r, e);
    assert.ok(u.unified_deduplicated_count > r.all_findings.length, "R+E must add independent Examiner value");
    assert.ok(u.unified_deduplicated_count > e.major_objections.length, "R+E must retain R-only findings too");
    assert.ok(u.findings.some(f => f.sources_contributing.includes("R") && f.sources_contributing.includes("E")));
    assert.ok(u.findings.some(f => f.sources_contributing.length === 1 && f.sources_contributing[0] === "R"));
    assert.ok(u.findings.some(f => f.sources_contributing.length === 1 && f.sources_contributing[0] === "E"));
    return;
  }

  const out = runExaminerCritique(sc.docObj || sc.text, {
    mode: sc.mode || "E1_PRE_EXAM_REVIEW",
    attached_tables: sc.attached_tables || [],
    attached_files: sc.attached_files || []
  });
  assert.equal(out.simulated_examiner, true);
  assert.equal(out.official_verdict, false);
  if (sc.expectMissing) {
    assert.ok(out.missing_artifacts.some(m => m.id === sc.expectMissing && m.status === "REQUIRES_AUTHOR_INPUT"), `${sc.id} missing ${sc.expectMissing}`);
    return;
  }
  const hasLens = out.major_objections.some(o => o.lens === sc.lens);
  if (sc.expectHit) {
    assert.ok(hasLens, `${sc.id} expected lens ${sc.lens}, got ${out.major_objections.map(o => o.lens)}`);
  } else {
    assert.equal(hasLens, false, `${sc.id} expected NO false alarm on ${sc.lens}, got ${JSON.stringify(out.major_objections)}`);
  }
}

test("Phase 24 (§24.9): Examiner E benchmark covers >=40 dev scenarios and >=20 held-out scenarios across all 12 lenses", () => {
  assert.ok(DEV_SCENARIOS.length >= 40);
  assert.ok(HELDOUT_SCENARIOS.length >= 20);
  for (const sc of DEV_SCENARIOS) evalScenario(sc);
  for (const sc of HELDOUT_SCENARIOS) evalScenario(sc);

  // Verify semantic Viva question selection varies within a single lens (Q01 vs Q02 in E-CONTR)
  const qNov = runExaminerCritique("لم يسبق أحد دراسة الحوض.").major_objections.find(o => o.lens === "E-CONTR");
  const qWin = runExaminerCritique("الفترة الزمنية بين 2010 و 2020 فقط.").major_objections.find(o => o.lens === "E-CONTR");
  assert.equal(qNov.question_id, "Q01");
  assert.equal(qWin.question_id, "Q02");
});
