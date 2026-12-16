# التقرير النهائي للمرحلة الرابعة عشرة (P14 + P14b) — SIRAG

تُتابع الأعمال اللاحقة وحالة `AUD-03` في [تقرير تنفيذ المرحلة 15](../P15/P15_FINAL_REPORT_AR.md).

- **الحالة القانونية الموحّدة (`status_v14`):** `PASS` (لجميع حزم P14 الـ 13 وبوابات القبول الـ 25 وسيناريوهات E2E الـ 21، مع الإبقاء الصادق على `AUD-03` بحالة `PARTIAL` دون خفض أهدافه).
- **أعلى مستوى دليل مُحقَّق (`evidence_tier`):** `E-T1` (أدلة آلية حية ومطابقات مستقلة وتنفيذ حقيقي على Word COM وTesseract OCR ومحركات GIS المكتبية؛ صفر ادعاء `E-T4` أو `E-T5` دون بيانات ميدانية/بشرية فعلية).
- **الأساس المرجعي قبل التطوير (`baseline_sha`):** `0d3fd2b7801a5ce2d3fa8a4663785752eec797f6` على فرع `main`.
- **الأعداد القانونية الموحّدة (`IN_SYNC`):** `61` مهارة · `128` منهجية · `41` أداة MCP · `16` دورًا في المجلس الاستشاري · `18` حزمة مبنية (`10` متعقّبة في `plugins/packages/` مع `SHA256SUMS`).
- **عوائق المراجعة البشرية النشطة:** `0` (صفر في الحالة الحالية؛ جرى إعادة تصنيف البنود الاختيارية طويلة الأمد إلى `DEFERRED_ROADMAP` وتفعيل قاعدة `owner_burden` الحرجة في `overclaim_lint.py`).

---

## 1. الإنجازات الجوهرية لمسار المنتج (`P14`)

### أ) التوجيه الطبيعي وملفات المخرجات (`P14.01` / `F-01`, `F-05`)
- توسيع `core/role-router/router.mjs` بمساري `content-reduction` و`similarity` (32 نمط توجيه مع ثبات `61` مهارة)، وإضافة استخراج `deliverable_profile` و`scope_granularity` و`operation_type` و`protected_constraints` و`auto_excluded_pipelines`.
- دعم الطلبات العربية الفصيحة والمصرية العامية والإنجليزية وحارس النفي (`راجع فقط ولا تغير الملف` → `read_only`).
- إضافة فئات `redundancy` و`padding` و`digression` و`similarity` إلى `core/role-router/advisory-session.mjs`.

### ب) بوابة السياق أولًا (`P14.02` / `F-07` / `G14-11`, `G14-15`)
- إنشاء `core/role-router/context-gate.mjs` بمسح من 5 مراحل (`SUFFICIENT_FOR_SCOPE` | `LOCAL_ONLY_SAFE` | `INSUFFICIENT_CONTEXT` | `BLOCKED_UNREADABLE`) وربطه بكلٍّ من `weak-paragraph-detector.mjs` و`acr_document_engine.py`.
- منع قرارات `MERGE` و`RELOCATE` و`APPENDIX` و`DELETE` البنيوية عند وجود فقرة معزولة، مع حماية الاستشهادات والشروط والفترات الزمنية المتباينة وتقسيم الوثائق الطويلة بتداخل مضبوط.

### ج) ترشيد المحتوى الأكاديمي (`ACR++` — `P14.03` / `F-03`, `AUD-07`)
- تنفيذ قرارات `ACR` الكاملة بنمط النسخة الآمنة (`copy-on-write`) في `scripts/acr_document_engine.py` (`KEEP`, `CONDENSE`, `REPHRASE`, `MERGE`, `RELOCATE`, `APPENDIX`, `DELETE`, `DEFER`, `SPLIT`, `ADD_CROSS_REFERENCE`, `REPLACE_WITH_*`, `ADD_SUPPORTED_CONTENT`) مع فصل `body_words_deleted_or_condensed` عن `appendix_relocated_words`.
- إصلاح دمج الجمل الآمن للأرقام العشرية في `core/acr/acr-engine-v12.mjs::detectMergeCandidate()`، ما رفع دقة `MERGE` من **12/25 إلى 25/25** ومجموعة `Silver-300` من **287/300 (95.67%) إلى 300/300** (كابا كوهين = `1.0`، صفر فقد حقائق، صفر تعديل قسري على 60 فقرة نظيفة؛ الدليل: `scripts/p13_wp26_acr_silver_eval.mjs`).

### د) مراجعة Word الموحّدة وأسلوب الباحث وأدوات MCP (`P14.04`–`P14.05` / `F-02`, `F-04`)
- دعم أنماط `annotated-full-copy` (حفظ الأصل بالأسود + إدراج المقترح غير العنواني RTL بلون `#C00000` وسبب `#8B0000` أسفل كل فقرة + تعليق Word حقيقي مربوط في `word/comments.xml` + فصل `original_locator` عن `review_output_locator` دون اختراع أرقام صفحات)، و`clean-revised-copy` و`red-corrected-copy` و`comments-only` والمرور المركّب متعدد الفئات في `scripts/unified_docx_review.py`.
- إضافة قوالب الخطاب الأكاديمي العربي الصريحة (`SYNTHETIC_TEMPLATE`) وتكييف أسلوب الباحث بموافقة محلية صريحة وتصفية الأخطاء اللغوية في `scripts/quality_extensions.mjs`.
- إتاحة أداتَي `sirag_reduce_content` و`sirag_similarity_audit` في `scripts/sirag_mcp.mjs` (`41` أداة MCP) مع اجتياز الشريحة الرأسية الأولى عبر MCP الحي (`tests/p14_core_and_mcp_e2e.test.mjs`).

### هـ) فهرس المصادر المحلي وOCR وبطاقة الفحص المسبق للتشابه (`P14.06`–`P14.08` / `F-06`)
- إنشاء `scripts/source_index_and_ocr.py` لفهرسة مجلد المصادر المحلي في SQLite/FTS5 مع إزالة التكرار بـ SHA-256، ومستويات النفاذ (`FULLTEXT_COMPARED` / `ABSTRACT_ONLY` / `METADATA_ONLY` / `SOURCE_INACCESSIBLE`)، وأمر مسح الفهرس، وجسر `Tesseract` المحلي.
- إنشاء `scripts/similarity_engine.py` ببطاقة فحص مسبق رباعية مفصولة: (1) نسبة الاقتباس المباشر، (2) نسبة التكرار الذاتي الداخلي مع فصل الوظيفي عن غير الوظيفي، (3) حصة النص المُسنَد لمراجع مع إقرار `is_similarity_or_plagiarism_ratio: false`، (4) التداخل مع المصادر وتغطية المصادر مع إرجاع `NOT_COMPUTABLE_NO_CORPUS` عند غياب مدونة مراجع (وعدم إرجاع `0%` أبدًا) وإبقاء `turnitin_ithenticate: NOT_RUN`، مع استبعاد كتل مراجعة SIRAG الحمراء وقائمة المراجع ووسم `OCR_LOW_CONFIDENCE`.
- إنشاء بوابة جاهزية الإنتاج البحثي الكامل `scripts/research_production_gate.py` (`FULL_RESEARCH_READY` | `THEORETICAL_OR_LITERATURE_ONLY` | `PROPOSAL_OR_SKELETON_ONLY`).

---

## 2. البنية التحتية والحوكمة والتغطية الميدانية (`P14b`)

| البند | المعيار / الفجوة | النتيجة المُحقَّقة | الدليل |
| --- | --- | --- | --- |
| توحيد الحالات والأدلة | `F-10`, `F-11`, `F-12` | معجم `status_v14` (8 قيم)، سلم `E-T0..E-T5` موحّد، صفر عوائق مراجعة بشرية نشطة، تفعيل `owner_burden` | `core/quality-gates/status-v14.mjs`, `scripts/overclaim_lint.py`, `execution/P14/CONSOLIDATED_BLOCKERS_MASTER.json` |
| التغذية الراجعة الاختيارية `E-T3` | `F-08` / `ج-2` | تسجيل قرارات الباحث اختياريًا محليًا + حزمة `sirag_feedback_<date>.json` + أتمتة الفحص وإعادة الإنتاج في `feedback_intake.py` مع إخفاء الخلايا الصغيرة (`n < 5`) | `scripts/feedback_intake.py`, `core/role-router/advisory-session.mjs` |
| ضغط `SKILL.md` وحماية المرجع | `F-09` | تقليص بنسبة **74.43%** (`69,528 B → 17,775 B`، والمستقلة `17,483 B`) مع حفظ 61/61 مهارة و10/10 قواعد عقد التشغيل والمرجع الكامل حرفيًا | `docs/SKILL_FULL_REFERENCE.md`, `scripts/verify_compact_skill_gate.py` |
| فهرس الوثائق الموحّد | `F-13` | فهرسة `83` وثيقة في `docs/INDEX.md` (`69 CURRENT`, `3 SUPERSEDED_BY`, `11 HISTORICAL`) مع اختبار انعدام الانحراف | `docs/INDEX.md`, `scripts/generate_docs_index.py` |
| إغلاق تحذيرات المبالغة | `F-14` | تقليص تحذيرات `overclaim_lint.py` من `22` إلى **`0` تحذيرات و`0` أخطاء حرجة** تحت `--strict --strict-critical` | `scripts/overclaim_lint.py` |
| تحسين PRISMA-27 (`AUD-06`) | `AUD-06` | رفع كابا كوهين من `0.5107` إلى **`0.6067`** (`>= 0.60`)، توافق خام `89.63%`، `PABAK = 0.7926` على نفس المقام الثابت (10 أوراق / 270 زوجًا) | `execution/P14/receipt_aud06_prisma27_v14.json` |
| تسوية بنوك `ACR` المعرفية | `P14.10` | توثيق دقيق: `600` سجل بذرة (12 بنكًا) + `25` قاعدة + `35` سجل مصدر = `660` سجل JSONL داخل المستودع + `125` خارجي خارج MIT | `execution/P14/receipt_p14_10_knowledge_audit.json` |
| ضبط التشكيل العربي (`AUD-03`) | `AUD-03` | اختبارات الوحدة 5/5 `PASS`؛ الإبقاء الصادق على تغطية النص الكامل بحالة `PARTIAL` دون خفض السقف المستهدف | `tests/test_aud03_diacritization_and_qac.py` |

---

## 3. التحقق الحي على سطح المكتب وOCR والخرائط العربية ومصفوفة CI (`P14-CI-01..05`)

- **تسوية CI التاريخية (`P14-CI-01`):** عبر جميع التشغيلات الـ `419` على GitHub Actions (`351` نجاح، `67` إخفاق، `1` ملغى `#253`)، سبب الفرق بين `66` و`67` هو أن استعلام `status=failure` يستبعد التشغيل الصفري لتحليل YAML رقم **`#88` (`id: 46431056847`، `SHA: 34bb1e6`)**. كما جرى توثيق فرق التخطي بين Python 3.14.7 المحلي (20 تخطيًا) وبيئة CI الدنيا Python 3.13 (75 تخطيًا في `offline` مقابل 0 تخطٍ غير متوقع في `native-fixtures`).
- **خريطة عربية على Windows (`P14-CI-02`):** نجاح الواجهة البديلة (`arabic_reshaper` + `python-bidi` + `Pillow`/`Tahoma` بدقة `300 DPI` وحروف متصلة وأرقام سليمة) في `examples/p14_review_showcase/arabic_choropleth_win_300dpi.png` (`PASS`)، مع الإبقاء الصادق على `original_pillow_raqm_status: SKIPPED_NO_LIBRAQM_ON_WINDOWS_WHEEL`.
- **التحقق الحي على Microsoft Word 16.0 COM (`P14-CI-03`):** تحويل وفحص ملفي `annotated-full-copy` و`clean-revised-copy` عبر Word COM + `PyMuPDF` (`PASS`, `execution/P14/receipt_p14_ci03_word_com.json`).
- **التحقق الحي على محركات GIS المكتبية (`P14-CI-03`):** اجتياز `tests/test_phase18_22_gri_engines.py` بالكامل (**5/5 PASS** في `132.3s` على `ArcGIS Pro 3.6.0` و`ArcMap 10.9.1` و`QGIS 4.2.3-Riga` و`Python Geo`).
- **التحقق الحي على Tesseract OCR (`P14-CI-04`):** `tesseract v5.4.0.20240606` — `eng` (`CER=0.0`, ثقة `0.9568`)، `fra` (`CER=0.0`, ثقة `0.9628`)، `ara` (`CER=0.0`, ثقة `0.9244`)، `degraded_eng` (`CER=0.0185`, ثقة `0.912`)، فهرسة SQLite FTS5 (`4/4`) وتطابق تشابه OCR (`0.7143`).
- **مصفوفة المضيفين العشرة (`P14-CI-05`):** موثّقة في `execution/P14/host_verification_matrix.json` بست طبقات منفصلة؛ مضيف `antigravity` المحلي يجتاز `6/6`، بينما المضيفات السحابية غير المصادق عليها مُثبتة بصدق كـ `NOT_RUN` في طبقة التثبيت التفاعلي.

---

## 4. جرد الحزم المبنية والمتعقّبة (`P14.11`)

- **إجمالي الحزم المبنية والتحقق منها خارج المستودع (`--built-only`):** `18` حزمة (`built_only_exit: 0`).
- **الحزم المتعقّبة المتطابقة بايتًا ببايت (`--tracked-only`):** `10` حزمة مع `plugins/packages/SHA256SUMS` (`tracked_only_exit: 0`).
- **نماذج العرض التركيبية (`examples/p14_review_showcase/`):** 8 ملفات تشمل الأصل، النسخة الموسومة، المصححة بالأحمر، المراجعة الكاملة المشروحة، التعليقات فقط، النسخة النهائية النظيفة، تقرير بطاقة التشابه المسبق، والخريطة العربية 300 DPI.

---

## 5. حدود الصدق والشفافية

- لا يطلب هذا المشروع أو تقريره من المالك إحضار مراجعين بشريين أو خبراء لتحكيم المشروع؛ التحقق الذاتي والمؤسسي مغطّى آليًا حتى `E-T1`، وأي معيار ذهبي بشري اختياري طويل الأمد مصنّف بوضوح تحت `DEFERRED_ROADMAP` ولا يُعيق التسليم.
- لا يدّعي SIRAG تشغيل `Turnitin` أو `iThenticate` (حالتهما دائمًا `NOT_RUN`)، ولا يعادل التداخل مع مدونة محلية أو حصة النص الموثّق بنسبة استلال عالمية.
- بيئات سطح المكتب المرخّصة (Word COM / ArcGIS / QGIS) مُحقّقة حيًّا على محطة Windows المحلية، وتُعلن بوضوح كمُؤجَّلة/خارجية على خوادم GitHub السحابية (`SKIP`/`BLOCKED_EXTERNAL` هناك وليس `PASS`).

---

## 6. ملخص مصفوفة التتبع (`execution/P14/traceability_matrix.json`)

- **حزم العمل:** `13/13` `PASS`
- **بوابات القبول (`G14-01..G14-25`):** `25/25` `PASS`
- **سيناريوهات الاختبار الشاملة (`E14-01..E14-21`):** `21/21` `PASS`
- **سجل الفجوات (`execution/P14/gap_register.json`):** `23` فجوة (`22` `PASS`، `1` `PARTIAL` وهي `AUD-03` الصادقة).
