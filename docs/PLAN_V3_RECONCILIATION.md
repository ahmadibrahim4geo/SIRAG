<!-- SIRAG-LIFECYCLE: SUPERSEDED_BY -->
> **Lifecycle Notice (`SUPERSEDED_BY`):** Replaced for active execution by `docs/V10_CAPABILITY_REGISTRY.md & execution/P14/traceability_matrix.json`. Historical V3 reconciliation superseded by V4.1/P13/P14 unified governance.

# مطابقة قدرات V3 وV4 مع نواة سِراج القائمة

توضيح المالك واعتماد المكتبات البرمجية في التنفيذ الجغرافي الافتراضي موثّقان في [سياسة GRI الحالية](GEOSPATIAL_RESEARCH_INTELLIGENCE.md). يوسّع [جدول المطابقة التفصيلية](../reports/V41_REQUIREMENT_CROSSWALK.ar.md) تدقيق التحقق العلمي واللغوي والمناقش والبوابات الجغرافية على مستوى الشروط.

حالات العمل أدناه تعود إلى نقاط المتابعة المسجلة. [إعادة تدقيق V4.1](../reports/V41_IMPLEMENTATION_REAUDIT.ar.md) تعرض نتيجة القبول الأحدث لكل مرحلة والاختبارات الجديدة والفجوات التي ما زالت مفتوحة.

مرجع الصفوف V4.1 §16 و§29 وملحق [المنتجات والتحرير العربي](SIRAG_ACADEMIC_PRODUCTS_AND_ARABIC_REVIEW_EXPANSION.ar.md). خط الأساس `d01d534dd8cad4a244211eda50d2f3f49ff87837`. نتائج الفحص المثبتة في [قبول Phase 00](../reports/PHASE_00_FINAL_ACCEPTANCE.md). تحيل الأعمدة إلى أقرب تطبيق أو اختبار فعلي. تظل قابلية الإسناد العلمي أو اختبار المضيف بحاجة إلى دليل لكل قدرة.

| معرف | القرار على الموجود | المرحلة | المكوّن أو الشاهد | القبول الباقي |
|---|---|---|---|---|
| N1 | EXTEND / PARTIAL | 12 | [موجه الأوضاع](../core/role-router/router.mjs) و[اختبار سياق المنتج](../tests/integration/academic-product.test.mjs) | استقبال النص المفتوح، وأوضاع E وGIS وخط أساس طبيعي ثنائي اللغة |
| N2 | MERGE / PARTIAL | 12 | [TaskContract](../core/scope-contracts/task-contract.schema.json) و[حارس الإذن](../scripts/core.mjs) | عقد واحد للحوارات والجولات وكل تنفيذ ومصدر خارجي |
| N3 | NEW / NOT_RUN | 14 | [محرك المراجعة العلمية](../knowledge/disciplinary-guides/scientific-review.md) مرجع قائم للتوسعة | WP-01–10 وأمثلة سليمة ومضادة، مواضع دقيقة وسند |
| N4 | EXTEND / FIXTURE_PASS للنطاق المختبر | 03–10 | [المراجعة الموحّدة](../scripts/unified_docx_review.py) و[مجموعة الأمثلة](../tests/fixtures/arabic-syntax-context-cases.json) | توثيق كل قاعدة، وضبط الدقة على corpus جغرافي مستقل |
| N5 | EXTEND / PARTIAL | 16 | [فحوص النسب والبيانات](../scripts/core.mjs) و[الاختبارات](../tests/core.test.mjs) | وصل النص والجداول والتقريب والقيم المفقودة بمواضع مستقرة |
| N6 | EXTEND / PARTIAL | 15 | [محول Crossref](../scripts/crossref.mjs) و[اختبار التراجع](../tests/crossref.test.mjs) | تحقق متعدد المسارات، مع فصل الهوية وحالة النشر والدعم |
| N7 | EXTEND / PARTIAL | 15 | [تدقيق الأدلة](../scripts/academic_evidence.mjs) و[مسار التوليف](REFERENCE_WORKFLOWS.md) | حكم سياقي مع موضع دقيق، وفصل الدعم الجزئي والمتعارض |
| N8 | EXTEND / PARTIAL | 15،19 | [انسياب المراجعة](../scripts/systematic_review_flow.mjs) و[سجل المعايير](../knowledge/standards/registry.json) | اختيار المعيار المناسب، حقوق النص والإسناد بندًا بندًا |
| N9 | EXTEND / PARTIAL | 18–20 | [بطاقة الاستشارة](../core/role-router/advisory-session.mjs) و[التصميم](../knowledge/disciplinary-guides/research-design.md) | مسارات عنوان وسؤال وهدف متصلة بإقرار وملاءمة بيانات |
| N10 | EXTEND / PARTIAL | 18 | [معرفات المخطط](../core/role-router/academic-product.mjs) واختبارات الفصل المحدد | قوالب المستخلص والكلمات المفتاحية، والمطابقة من الفكرة للمستند |
| N11 | EXTEND / PARTIAL | 18–20 | بوابة الأدلة و[تجميع DOCX](../scripts/rigor_to_docx.py) | ربط التوليد بالأدلة من البداية، وتحقق الادعاء قبل التسليم |
| N12 | EXTEND / PARTIAL | 21 | [اكتشاف البيانات](../scripts/geodata_discovery.mjs) و[مواءمة طلب المصدر](RESEARCH_PRODUCTION_ROUTES.md) | محول تنزيل مأذون قابل للإعادة، حق المنتج وملف نسب البيانات |
| N13 | EXTEND / PARTIAL | 22 | [إنتاج الخريطة](../scripts/map_native.py) و[بوابتها](../core/role-router/visual-delivery-gate.mjs) | تصدير ودليل تحقق بصري لمشروعات وأشكال حقيقية على كل محرك |
| N14 | EXTEND / PARTIAL | 08 | [جدول المصطلحات](../knowledge/terminology/geographic-ar-en.csv) | استرجاع المصطلح بتخصصه وسياقه وحدوده وسنده واختبار التعارض |
| N15 | EXTEND / PARTIAL | 23 | سجل جلسة الاستشارة و[بروتوكول الجولات](INTERACTIVE_ADVISORY.md) | توثيق المقارنة بين النسخ وإغلاق البنود بدليل |
| N16 | EXTEND / PARTIAL | 24 | [التحكيم](../skills/peer-review/SKILL.md) و[الدفاع](../skills/research-defense/SKILL.md) | تقرير تحكيم ودفاع من مراجعة فعلية، ودمج الملاحظات المتكررة |
| N17 | EXTEND / PARTIAL | 25 | [فهرسة مجموعة PDF](../scripts/pdf_corpus.py) ومعرفات المخطط | خريطة الحجة والاتساق عبر الفصول والتغطية المعلنة |
| N18 | EXTEND / PARTIAL | 18،26 | [أخلاقيات النشر](../skills/publication-ethics/SKILL.md) وتعليمات الإسناد في `AGENTS.md` | اختبار عدم إضافة الإفصاح الاختياري بغير إذن، وسياسات الجهة |
| N19 | EXTEND / PARTIAL | 22 | مدقق الأدلة، بوابة المرئيات، وربط ناتج التحليل بمعرف التشغيل وموضعه | توقف الادعاء عند فقد البيانات أو الدليل خلال التنفيذ الكامل |
| N20 | EXTEND / NOT_RUN | 24 | توجيه `research-defense` ومكون الدفاع الموجودان | تنفيذ دور E المستقل والمدمج مع R وS وP وA، واختباره السلوكي |
| N21 | EXTEND / PARTIAL | 01–10 | [موارد النواة](../knowledge/disciplinary-guides) ومحرك قواعد العربية | استرجاع محلي مشترك وفق السياق والسند والحماية |
| N22 | EXTEND / PARTIAL | 09 | [الملف الأسلوبي](../scripts/quality_extensions.mjs) وإذن الحفظ في الجلسة | تفضيلات الخرائط، والعزل والتصدير والتراجع والحذف |
| N23 | EXTEND / PARTIAL | 07 | [قوالب الوثائق](../templates/academic-documents) وأمثلة الخرائط والكتابة | نماذج فقرات ووثائق ومرئيات مسترجعة بشروط ومضادات |

يظل [تتبع الخطة السابقة](REQUIREMENTS_TRACEABILITY.md) و[تراكم بوابات القبول](CONSOLIDATED_ACCEPTANCE_BACKLOG.md) نافذين. يحصر [فهرس V4.1](../reports/v41-plan-index.json) مواضع الإحالات. تحتاج مواءمة كل معيار فرعي من A وV3 وV4 وV4.1، وربط المصادر والاختبارات والفجوات وقرارات الترحيل، إلى استكمال قبل قبول G0 بالكامل.

## متطلبات V4.1 الجديدة

مرجع المعرفات V4.1 §29.2. حالات القبول تخص الأدلة المرصودة في المكوّنات المذكورة.

| المعرف | المرحلة / التبعية | المواءمة | الحالة / الباقي |
|---|---|---|---|
| V41-B01 | 00 | RETEST، فحص الشجرة والمزامنة وخط الأساس | PARTIAL، مصفوفة المكونات الدقيقة، والسلوك الطبيعي |
| V41-B02 | 00–11 / EASI-01–05 | MERGE، سجل التكامل وسجل Atlas المنفصل | PARTIAL، فحص الأصول والحقوق والاختبار لكل مرشح يُستعمل |
| V41-G01 | 12،20–27 / GRI-01،12–14 | EXTEND، موجه الأوضاع وميثاق الجلسة | NOT_RUN للانتقال من طلب طبيعي إلى تنفيذ خريطة فقط أو تحليل أو بحث كامل |
| V41-G02 | 21 / GRI-02–03 | EXTEND، `inventory_extended.py` و`checkReadiness` | PARTIAL، قواعد البيانات وحالات الحقول والربط واتساع الجرد |
| V41-G03 | 21،22.1،31 / GRI-04 | EXTEND، `inspect_engines.py`، وفحص ArcMap وQGIS وPro | PARTIAL، محول ArcMap مستقل، اختبارات واجهات وتراخيص وملفات المشاريع |
| V41-G04 | 01–10 / GRI-05،07–09،15–16 | EXTEND، دليل الخرائط وسجل الطرق والأدلة | PARTIAL، استرجاع قائم على المصادر للمناهج والخرائط والرسوم وعينات تحقق |
| V41-G05 | 22.1 / GRI-06 | EXTEND، [التنفيذ المحلي](NATIVE_RESEARCH_WORKFLOW.md) | PARTIAL، تنفيذ كل العمليات المطلوبة عبر DAG ومقارنة وQA وملفات قابلة لإعادة التشغيل |
| V41-G06 | 22.2 / GRI-07–09 | EXTEND، `map_native.py` و`map_series.py` | PARTIAL، عرض وقراءة مستقلة، القابلية للتحرير وتوافق المشاريع الأصلية |
| V41-G07 | 22.3 / GRI-10 | EXTEND، `delivery-manifest.schema.json` | PARTIAL، ترتيب مشروع كامل وسجل أصول قابل للتحقق وإعادة التشغيل |
| V41-G08 | 22.3،26 / GRI-11 | EXTEND، دليل التنفيذ الأصلي ومكوّنات التجميع | NOT_RUN لتوليد دليل مستقل وملحق من المعاملات والسجلات الفعلية |
| V41-G09 | 12،24–27 / GRI-12–13 | EXTEND، الهيئة الحالية ومسار الدفاع | PARTIAL، تقييم الأدلة بواسطة أدوار E وGIS دون توسيع النطاق |
| V41-G10 | 27–34 / GRI-17–18 | RETEST، اختبارات ومسارات القبول القائمة | NOT_RUN لسيناريو خريطة وبحث كاملين يجتازان جميع بوابات GEO-G0–G7 والمضيفين |

## مصفوفة المطابقة الشاملة للمهام والعقود (A§1–23 · V3 E1–E14 · T5–T9 · GRI-00–18 · EASI-01–05)

كل صف يتبع عقد §0.3: `requirement_id`, `origin_locator`, `disposition`, `acceptance_state`, `target_phase`, `existing_paths_or_owner`, `evidence_and_tests`, `remaining_reason`.

| معرف المتطلب | المصدر في V4.1 | القرار | حالة القبول الحالية | المرحلة | المكون القائم / المالك | الاختبار / الدليل | ما بقي للاعتماد |
|---|---|---|---|---|---|---|---|
| T5.0.1 | §5 L266 | RETEST | PARTIAL | 00 | `scripts/v41_plan_inventory.mjs` | `reports/v41-plan-index.json`, `reports/PHASE_00_FINAL_ACCEPTANCE.md` | حسم تغطية الأدوار لكل ملف |
| T5.0.2 | §5 L267 | MERGE | PARTIAL | 00 | `docs/PLAN_V3_RECONCILIATION.md` | `docs/REQUIREMENTS_TRACEABILITY.md` | تثبيت كل تبعية قبل بواباتها |
| T5.0.3 | §5 L268, §4.1 | RETEST | PARTIAL | 00, 11 | `reports/SKILL_AUDIT.csv`, `reports/SKILL_AUDIT_SUMMARY.md` | فحص 60 مهارة و29 وضعًا | إعادة كتابة الأوصاف المتداخلة والدمج في Phase 11 |
| T5.0.4 | §5 L269 | FIX | PARTIAL | 00 | `scripts/run_native_tests.py`, `scripts/anti_stub_scan.py` | 127/144 في بيئة Python 3.14 (17 متخطاة بأسباب مصرحة) + 0 stubs | تثبيت بيئة تبعيات كاملة موثقة أو CI |
| T5.0.5 | §5 L270 | EXTEND | PARTIAL | 00, 12, 30 | `tests/fixtures/routing-baseline-120.json`, `tests/benchmarks/phase00_baseline_routing.test.mjs` | 12/12 منظم، 0/120 استعلام طبيعي قبل NL router | بناء ومقارنة الموجه الطبيعي في Phase 12 و30 |
| T5.0.6 | §5 L271 | KEEP/EXTEND | PARTIAL | 00, 33 | `README.md` (138 سطرًا), `README.ar.md` | مطابقة عدد الأسطر وفحص الروابط | إضافة فهرس الوصفات عند Phase 33 |
| EASI-01 | §0.4 L55 | MERGE | STRUCTURAL_PASS | 00–01 | `integrations/external-skills/easi-v41-staging.json`, `integrations/repository-discovery/resolve.mjs` | 206 سجل Atlas في 10 موضوعات | فحص الروابط والأصول العليا |
| EASI-02–05 | §0.4 L56–59 | EXTEND | PARTIAL | 01–34 | `scripts/v41_easi_scan.py`, `reports/EXTERNAL_ACADEMIC_SKILLS_EVALUATION.md` | فحص Parquet 179,054 سجل و5 مقارنات أولية | إكمال الفحص الأمني والترخيص للمرشحين المختارين |
| E1–E4 | §17.2 L1936–1939 | EXTEND | REFERENCE_ONLY | 01–19 | `integrations/registry.json`, `scripts/systematic_review_flow.mjs` | موثق في سجل التكاملات | مراجعة النصوص المرخصة لقوائم الإبلاغ |
| E5–E7 | §17.2 L1940–1942 | ADAPT_IDEAS_ONLY | PARTIAL | 15 | `scripts/crossref.mjs`, `scripts/literature_discovery.mjs` | Crossref + DataCite + OpenAlex | سلسلة تحقق موحدة + `NOT_INDEXED` والامتناع |
| E8–E10 | §17.2 L1943–1945 | ADAPT_IDEAS_ONLY | NOT_STARTED | 16 | `scripts/core.mjs` (جزئي) | — | فحص إحصائي حتمي `scipy` وGRIM ومقارنة 60 حالة |
| E11 | §17.2 L1946 | ADAPT_IDEAS_ONLY | PARTIAL | 00, 22, 30 | `core/role-router/visual-delivery-gate.mjs`, `tests/benchmarks/` | مبدأ `analysis-claim-gate` ومعيار التوجيه | بوابة تحليلية كاملة وقياس held-out |
| E12–E14 | §17.2 L1947–1949 | REFERENCE_ONLY | PARTIAL | 21–22 | `scripts/native_workflow.py`, `scripts/geodata_discovery.mjs` | manifest النسَب + STAC | دمج `lineage_manifest` وSTAC في GRI-10 |
| A§1–14 | §6–12 | EXTEND | PARTIAL | 01–10 | `knowledge/terminology/arabic-rhetoric-syntax-rules.json`, `knowledge/disciplinary-guides/` | المرحلتان 01–06 جزئية | توسيع القواعد، الصيغ (65+)، النماذج (M01–28/DOC01–12)، المصطلحات (250+) |
| A§15–19 | §13–15, 20 | EXTEND | PARTIAL | 09–10, 17 | `scripts/quality_extensions.mjs`, `core/role-router/advisory-session.mjs` | عزل مبدئي للملف الأسلوبي | تفضيلات الخرائط، مقياس تكرار n-gram، وبوابة 300 جملة |
| A§17 / N20 | §23–24 | EXTEND | PARTIAL | 24, 27 | `skills/research-defense/SKILL.md` | توجيه جزئي بدون محرك E | تنفيذ محرك `academic-examiner` 12 عدسة و6 أوضاع و60 سؤالًا و40+ سيناريو |
| T5.1.1–T5.1.6 | §18.2 | EXTEND | PARTIAL | 12 | `core/role-router/router.mjs`, `advisory-session.mjs` | Quick/Guided/Expert جزئي | `intake-router.md`، 8+ وصفات، `session_charter`، وضع `Delegated`، 20+ سيناريو |
| T5.2.1–T5.2.8 | §19 | EXTEND | PARTIAL | 13–16 | `scripts/unified_docx_review.py`, `academic_evidence.mjs`, `crossref.mjs` | مراجعة 6 أوضاع DOCX، تحقق جزئي | WP-01–10، اتساق رقمي `N5`، تحقق 60 مرجعًا، دعم استشهاد بموضع |
| T5.3.1–T5.3.9 | §9.1 | EXTEND | PARTIAL | 03–10 | `arabic-rhetoric-syntax-rules.json`, `unified_docx_review.py` | 53 حالة اصطناعية | خلاف نحوي، حماية كاملة، جسر مصطلحات، ذهبية >= 300 جملة |
| T5.4.1–T5.4.4 | §17.1 | EXTEND | PARTIAL | 01–32 | `integrations/registry.json`, `anti_stub_scan.py` | سجل التكاملات قائم | تحديث قرارات E1–E14 وتدقيق أمان السكربتات |
| T6.1–T6.4 | §21 | EXTEND | PARTIAL | 18–22 | `rigor_to_docx.py`, `geodata_discovery.mjs`, `native_workflow.py` | تجميع DOCX ومواءمة جزئية | كتابة مقيدة بـ `claim_id`، منفذ بيانات، خرائط ومشروع E2E نظيف |
| T7.1–T7.3 | §22 | NEW | NOT_STARTED | 23 | — | — | دفتر مشروع إشرافي، تحقق `diff` لحالات `action_items` |
| T8.1–T8.3 | §25 | EXTEND | PARTIAL | 25 | `scripts/pdf_corpus.py` | قارئ PDF جزئي | محرك الوثائق الطويلة المجزأ (200 صفحة، 25 عيبًا) + `document-profiles/` |
| T9.1–T9.5 | §27 | EXTEND | PARTIAL | 27–34 | `tests/benchmarks/`, `plugins/` | حزم 10 منصات سابقة | لوحة قياس شاملة، تحديث التوجيه ≥90%، حزم، توثيق، تسليم |
| GRI-00–18 / GEO-G0–G7 | §GRI | EXTEND | PARTIAL | 01–34 | `scripts/inspect_engines.py`, `native_workflow.py`, `map_native.py` | Buffer ArcMap 10.9.1 وQGIS 4.2.3، 24 محولًا | نوايا GRI-01، محركات مستقلة `adapters/geospatial/`، دليل تنفيذ، تسليم GRI-10 |
