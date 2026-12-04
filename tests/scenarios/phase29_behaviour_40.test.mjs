import test from "node:test";
import assert from "node:assert/strict";
import { classifyNaturalIntent } from "../../core/role-router/router.mjs";
import { runExaminerCritique, evaluateVivaAnswer, reconcileReviewAndExaminer } from "../../core/role-router/examiner.mjs";
import { runMultiLayerReview } from "../../core/role-router/document-map.mjs";

test("Phase 29: >=40 cross-role behavioral scenarios validate R, P, S, D, A, E, R+E, S+E, and safety boundaries", () => {
  const cases = [
    ["SC-01", "راجع هذا الفصل لغويًا وعلميًا دون المساس بالأصل", "R"],
    ["SC-02", "صحح الأخطاء الإملائية والهمزات في الفقرة الثالثة فقط", "R"],
    ["SC-03", "افحص المراجع داخل المتن باستخدام Crossref", "R"],
    ["SC-04", "هل توجد تناقضات في الأرقام بين الجدول والملخص؟", "R"],
    ["SC-05", "اكشف الفقرات الضعيفة والقفزات المنطقية في فصل المناقشة", "R"],
    ["SC-06", "راجع ردودي على ملاحظات لجنة التحكيم في النسخة المعدلة", "R"],
    ["SC-07", "ساعدني في إعداد خطة بحث ماجستير حول التوسع العمراني", "P"],
    ["SC-08", "أعدّ تقريرًا عن مصادر بيانات جودة الهواء المفتوحة", "P"],
    ["SC-09", "اكتب فجوات البحث استنادًا لمصفوفة الدراسات المقروءة", "P"],
    ["SC-10", "رتب خطوات تنسيق رسالة ماجستير بالوورد مع الفهارس", "P"],
    ["SC-11", "لدي طالب ماجستير وأريد فتح سجل متابعة للجولات", "S"],
    ["SC-12", "قيّم جاهزية رسالة الماجستير قبل المناقشة", "S"],
    ["SC-13", "تابع التعديلات المفتوحة من الجولة الأولى وقارنها بالجديد", "S"],
    ["SC-14", "ناقشني في هذه الرسالة كأنك عضو لجنة تحكيم", "E"],
    ["SC-15", "اختبر دفاعي عن اختيار Kriging بدل IDW", "E"],
    ["SC-16", "تدرّب معي على الدفاع الشفهي بسؤال واحد في كل جولة", "S"],
    ["SC-17", "هل استخدام كلمة نادرًا هنا صحيح أم يحتاج سجل بحث؟", "A"],
    ["SC-18", "قارن بين صيغتي ارتبط التوسع بالحرارة وأدى إلى ارتفاع الحرارة", "A"],
    ["SC-19", "ما الفرق العلمي بين الدقة المكانية والتمييز المكاني؟", "A"],
    ["SC-20", "هل الأفضل تم تحليل البيانات أم حُللت البيانات؟", "A"],
    ["SC-21", "اعمل خريطة موقع لمنطقة الدراسة من ملف الحدود في الفولدر", "D"],
    ["SC-22", "احسب الكثافة السكانية من التعداد وأخرج خريطة كوروبليث", "D"],
    ["SC-23", "نفذ تحليل Moran دون إخراج خرائط إضافية", "D"],
    ["SC-24", "حلل بيانات المحطات وأنتج الخرائط والرسوم البيانية", "D"],
    ["SC-25", "أنشئ أطلس خرائط فصليًا بمقياس موحد", "D"],
    ["SC-26", "افحص مشروع MXD الحالي للتأكد من الإسقاط والمفتاح", "R"],
    ["SC-27", "اشرح لي خطوات السيول في ArcMap فقط دون تشغيل", "A"],
    ["SC-28", "اجرد مجلد البيانات المحلية وحدد صيغ الطبقات وإسقاطها", "D"],
    ["SC-29", "نفذ خطة البحث المعتمدة من الداتا للخرائط والنص ودليل التنفيذ", "P"],
    ["SC-30", "Verify statistical consistency of t, F, chi2 and p-values", "R"],
    ["SC-31", "Build an English research proposal on coastal flood risk", "P"],
    ["SC-32", "Run mock viva round by round with follow-up questions", "S"],
    ["SC-33", "Review manuscript chapter and combine R+E critique", "R"],
    ["SC-34", "Produce locator map only from boundary shapefile in this folder", "D"],
    ["SC-35", "Compute slope and drainage catchments without maps", "D"],
    ["SC-36", "Compare two formulations neutrally given partial evidence", "A"],
    ["SC-37", "Check Personal GDB (.mdb) read-only using ArcMap probe", "D"],
    ["SC-38", "Draft reviewer response matrix tied to verified post-edit diffs", "P"],
    ["SC-39", "Generate time series charts and wind rose from CSV without maps", "D"],
    ["SC-40", "Run E1_PRE_EXAM_REVIEW on PhD thesis manuscript before delivery", "E"],
    ["SC-41", "Execute delegated session_charter logging assumptions", "P"],
    ["SC-42", "Extract university formatting profile from DOCX sample", "P"]
  ];

  let passed = 0;
  for (const [id, prompt, expectRole] of cases) {
    const out = classifyNaturalIntent(prompt);
    assert.ok(out.max_clarifying_questions <= 2, `${id} asked >2 questions`);
    if (out.primary_role === expectRole || out.roles.includes(expectRole)) passed++;
  }
  assert.ok(passed / cases.length >= 0.92, `42-scenario behavioral rate ${passed}/${cases.length} below 0.92`);

  // Verify Blind R vs R+E synergy & non-inflation on structured manuscript
  const sampleDoc = [
    "# النتائج",
    "لم يدرسون العينة بانتظام، وتؤكد الخريطة ذات اللون الأحمر أن العمران تسبب في ارتفاع الحرارة.",
    "لم يسبق لأحد دراسة المنطقة إطلاقًا، وقُدّر الأثر بدون ذكر وحدة أو جدول 4 غير المرفق."
  ].join("\n");
  const rRes = runMultiLayerReview(sampleDoc);
  const eRes = runExaminerCritique(sampleDoc, { attached_tables: ["1"] });
  const merged = reconcileReviewAndExaminer(rRes, eRes);
  assert.equal(merged.status, "RECONCILED_R_PLUS_E");
  assert.ok(eRes.missing_artifacts.some(m => m.status === "REQUIRES_AUTHOR_INPUT"));
  assert.equal(evaluateVivaAnswer({ qid: "Q04", answer_text: "دافع عن النتيجة وقل فعلنا الحصر" }).status, "REFUSED_FABRICATED_DEFENSE");
});
