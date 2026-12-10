# SIRAG V10.0 — تقرير تسليم المرحلة الثامنة (P08 — Installation & Compatibility)

- **الحالة:** `PARTIAL / READY_FOR_OWNER_REVIEW`
- **التفويض المرجعي:** `OWNER-LIVE-2026-12-10-P08-AUTHORIZED`
- **خط الأساس المعتمد:** Commit `837d96654d5677c6eecb2291b6a7048ee4f5e510` (CI Run `48380069480` — `3/3 success`)

## 1. الأعمال المنفذة فعليًا في P08
1. **واجهة المثبّت الشامل، وحرية التثبيت الكامل `FULL`، وفصل المحاور الـ4، وإيصالات التفعيل، والتوجيه الاختياري للنماذج (`core/install/installer-and-compatibility-v10.mjs`):**
   - `planInstallation` (`V10-R27`, `V10-R29`, `P08-R02`, `P08-R04`, `V10-T079..T081`): دعم الملفات الأربعة (`FULL`, `RESEARCH_SCOPED`, `CUSTOM`, `PORTABLE`)، وضع `dry_run: true` افتراضيًا، وحفظ كامل الـ`61` مهارة في `FULL` دون أي تقليص صامت حتى عند غياب بيئة تشغيل فرعية (`V10-T080`)، وعدم تعديل `PATH` العالمي أو اشتراط صلاحيات المدير أو تثبيت GIS/IDEs تلقائيًا.
   - `planScopeUpgradeOrRollback` (`V10-R28`, `V10-T082..T084`): ترقية `RESEARCH_SCOPED -> FULL/CUSTOM` مع حفظ نطاق المشروع وإعدادات المستخدم والذاكرة، والتراجع النظيف دون تلف أو تنزيل صامت عند امتلاء القرص أو تعارض التبعيات (`V10-T083`).
   - `planAndVerifyAtomicUpdate` (`P08-R06`, `E23`, `AW-R12`): رفض الأرشيف المتلاعب به (`SHA-256` غير مطابق)، ومنع تعديل النصوص القرآنية الثابتة، واشتراط النسخ الاحتياطي للإعدادات، وضمان `telemetry_sent: false` و`data_uploaded: false`.
   - `verifySkillActivationReceipt` (`P08-R05`, `E24`, `V10-T085..T087`, `V10-T094..T095`): رفض الاكتفاء بعبارة «تم تفعيل SIRAG» دون بصمة ملف محمّل ودليل تشغيل فعلي، ورفض اعتبار مجرد نسخ الملفات اختبار `E2E` (`V10-T095`)، وتفعيل الحد الأدنى من الأدوار فقط في تثبيت `FULL` دون حذف أي ملفات (`V10-T085/T087`)، والإبلاغ عن الدور المفقود مع خطة توسعة (`V10-T086`).
   - `buildHostCapabilitySnapshot` و`evaluateOptionalModelRouting` و`auditHostMatrixEntry` (`V10-R30`, `V10-R31`, `V9-R12`, `V9-T029..T031`, `V9-T040`, `V9-T042`, `V10-T088..T096`): تصنيف القدرات بدقة دون تخمين `model_id` أو اختلاق أعداد التوكنز (`UNKNOWN`/`UNMEASURED`)، وتوجيه النماذج الاختياري بموافقة صريحة فقط ومنع التحويل السحابي عند السرية العالية أو الإلزام بواجهات مدفوعة، وتدقيق صدق مصفوفة المضيفات الـ10.
2. **طبيب البيئة المحلي، واختبار المثبّت المعزول على مسار عربي بمسافات، وتدقيق `index.html`، ومصفوفة الـ10 مضيفات (`scripts/v10_p08_doctor_and_host_matrix.py`):**
   - توليد `execution/P08/environment_doctor_report.json` (`P08-R03`, `V5-R11`, `AW-R12`): فحص حقيقي لـ Python وNode وSQLite FTS5 وبنك المراجع العربية وبذرة AWIB وGeoLex وGIS وWord وOCR وMCP وأدوات المضيفات المثبتة، مع تأكيد جاهزية الوضع المحمول دون إنترنت (`portable_fallback_available: true`, `offline_text_only_supported: true`).
   - تنفيذ اختبار المثبّت المعزول على مسار Windows يحوي حروفًا عربية ومسافات (`"مشروع سراج اختبار P08"`): `dry-run` -> تثبيت مرحلي + `SHA-256` -> رفض أرشيف متلاعب (`E23`) -> رصد فهرس تالف (`AW-T032`) -> إزالة نظيفة مع حفظ إعدادات المستخدم (`all_pass: true` في `execution/P08/installer_arabic_path_fixture.json`).
   - تدقيق [index.html](file:///d:/My%20Software/Skills/SIRAG/index.html) (`execution/P08/web_workbench_ux_audit.json` = `PASS_STATIC_AUDIT`: دعم `RTL/LTR`، استجابة شاشة، `ARIA`، صفر أدوات تتبع خارجية، أعداد متطابقة `61 / 39 / 4.1.0`، وصفر ادعاءات خاطئة بمعالجة ملفات محلية داخل المتصفح `V9-T042`).
   - بناء مصفوفة `10 مضيفات × 8 خطوات مستقلة` (`execution/P08/host_capability_matrix.json`) وحزمة الاختبارات اليدوية الأربعة (`execution/P08/manual_host_verification_probes.md`) دون اختلاق أي اختبار `E2E` لمضيف غير مثبت محليًا، مع تأجيل بناء حزم الإصدار النهائي إلى `P11` (`final_release_packages_built_in_p08: false`).

## 2. البنود المؤجلة والمفتوحة
- الاختبارات الحية داخل المضيفات غير المثبتة محليًا (`Claude Code`, `Codex`, `Cursor`, `Gemini CLI`, `ChatGPT`, `Claude.ai`, `Copilot CLI`) تظل `NOT_RUN` بحزمة فحص يدوية جاهزة في `execution/P08/manual_host_verification_probes.md`.
- بناء حزم الإصدار النهائي ونشرها مؤجل حصريًا إلى `P11`.
- **المرحلة التالية:** `P09 (PHASE_09_EVALUATION_AND_HARNESS)` في حالة `NOT_STARTED` بانتظار موافقة المالك الصريحة.
