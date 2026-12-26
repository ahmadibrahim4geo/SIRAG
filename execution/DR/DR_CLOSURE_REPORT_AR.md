# تقرير التنفيذ المحلي — منظومة البحث العميق وإدارة الأدلة وحفظ روح الباحث (`DR-P0..DR-P7`)

- **الحالة الموحّدة (`status_v14`):** `PARTIAL` (اكتمل التنفيذ والتحقق المحلي على Windows؛ وبقيت بوابات Linux والمزود المرخص الحي والتحكيم البشري الخارجي `NOT_RUN` / `BLOCKED_EXTERNAL` / `DEFERRED_ROADMAP`).
- **المرجع الأساسي:** الالتزام المحلي `40b8b3cfcb03826cb9419770c32637fed2601136` على الفرع `main`، راجع [DR_P0_BASELINE.json](DR_P0_BASELINE.json) و[DR_ACCEPTANCE_RECEIPT.json](DR_ACCEPTANCE_RECEIPT.json).
- **النشر:** لم يُنفَّذ أي دفع إلى GitHub أو نشر إصدار؛ جميع التعديلات والحزم محلية بانتظار اعتماد المالك.

## 1. ملخص ما أُنجز وثبت بالاختبار

| المرحلة | المخرجات الفعلية | دليل التحقق |
|---|---|---|
| `DR-P0` | جرد خط الأساس وخريطة التداخل/الفجوات بدون تكرار للوحدات القائمة | [DR_P0_BASELINE.json](DR_P0_BASELINE.json) |
| `DR-P1` | تفعيل الاكتشاف الصفحي متعدد المزوّدين (`openalex`, `doaj`, `arxiv`, `hal`, `zenodo`, `eric` بجانب `crossref`, `europe_pmc`) مع فلاتر السنوات في `discovery.mjs` و`sirag-adapter.mjs`، حلقة الوصول المفتوح متعددة المصادر (`openaire`, `europe_pmc`, `unpaywall`, `core`)، متغيرات الاستعلام العربي، وجسر `Hybrid 3-Tier OCR` في `library.py` | `DR-T03`, `DR-T04`, `DR-T08`, `DR-T15`, `DR-T19`, `DR-T20` (`PASS` في `DR_ACCEPTANCE_RECEIPT.json`) |
| `DR-P2` | ترحيل آمن `SQLite FTS5 v2 -> v3` مع نسخة احتياطية `.v2.bak`، و`rebuild-index`، وجدول `evidence_memory` معزول بالمشروع وحارس `V10-R14`، وجدول `run_checkpoints` | `DR-T09`, `DR-T13`, `DR-T16` (`PASS` في `DR_ACCEPTANCE_RECEIPT.json`) |
| `DR-P3` | تجميع الاستقلالية المصدرية (`clusterSourceIndependence`)، مصفوفة المحاور (`buildSubQuestionMatrix`)، تحليل التناقضات وعدم القابلية للمقارنة (`analyzeContradictions`)، مسار البحث المضاد (`planCounterEvidencePass`)، والدمج الشامل (`deepComparativeSynthesis` + `buildThreeWayLiteratureScan`) | `DR-T01`, `DR-T02`, `DR-T06`, `DR-T07`, `DR-T22` (`PASS` في `DR_ACCEPTANCE_RECEIPT.json`) |
| `DR-P4` | تدقيق الادعاءات والمبالغات واقتراحات التحوّط (`auditDeepResearchClaims`) وفصل `Resolve` عن `Apply` بمسار Word ذي المرحلتين | `DR-T05`, `DR-T14`, `DR-T18` (`PASS` في `DR_ACCEPTANCE_RECEIPT.json`) |
| `DR-P5` | درجات العمق الأربع (`focused/comparative/deep/extended`)، حارس منع الإيقاف المبكر في المراجعات المنهجية `PRISMA` (`evaluateStoppingPolicy`)، كاشف حقن التعليمات (`detectPromptInjection`)، وحارس SSRF (`validateRemoteUrl`) | `DR-T10`, `DR-T11`, `DR-T21` (`PASS` في `DR_ACCEPTANCE_RECEIPT.json`) |
| `DR-P6` + روح الباحث | ترسيخ سياسة التفريق الصريح بين **تعديل بحث قائم (الحفاظ على روح الباحث وطريقته في الكتابة بتحسين موضعي رصين)** و**إنشاء بحث جديد (أسلوب أكاديمي بشري طبيعي)** في `skill-control-plane.mjs` و`academic_writing_authenticity.mjs` (مع إصلاح `style_profile`) و`SKILL.md` و`standalone/SKILL.md` و`references/01` و`04`؛ وتوسيع `review-v1.schema.json` للأوضاع الـ 9؛ ومُنسّق تقدم نظيف (`formatResearchProgressForResearcher`) | `tests/deep_research_and_voice.test.mjs` (`4/4 PASS`) + `DR-T12`, `DR-T17`, `DR-T22` |
| `DR-P7` | تشغيل `212/213 PASS` في حزمة LRA (تشمل `22/22 PASS` لـ `DR-T01..DR-T22`)، مطابقة قفل `sirag-mcp-lock.json` (`12/12 PASS`، `44` أداة)، تحديث الحزم الـ 10 في `plugins/packages/`، وبناء وفحص حزمتي LRA (`sha256` في [DR_ACCEPTANCE_RECEIPT.json](DR_ACCEPTANCE_RECEIPT.json)) | `DR_ACCEPTANCE_RECEIPT.json` |

## 2. الحدود والبنود غير المنفذة محليًا (الإفصاح الصادق)

- **اختبار Linux (`DR-P7_LINUX_SECOND_OS`):** `NOT_RUN` لعدم توفر بيئة Linux في محطة Windows الحالية.
- **المزوّد المرخّص الحي (`DR-P7_LIVE_LICENSED_PROVIDER`):** `BLOCKED_EXTERNAL` لعدم توفر اعتماد مزوّد مرخّص حي، مع اجتياز مسار الاستيراد المصرح به ومسار الحظر.
- **حزمة `jsonschema` الاختيارية في Python النظامي:** غير مثبّتة؛ تم التحقق من تطابق المخطط مباشرة في `DR-T12/T17` وبقي التحقق عبر `jsonschema` اختياريًا عند تثبيتها.
- **التحكيم البشري المتخصص الخارجي (`E-T5`):** `DEFERRED_ROADMAP`؛ ولا يُطلب من المالك توفير محكّمين بشريين لإغلاق التحقق البرمجي المحلي.
