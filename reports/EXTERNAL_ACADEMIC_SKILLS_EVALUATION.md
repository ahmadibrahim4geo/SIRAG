# V4.1 — التقييم الأولي والمراجَع للمهارات الأكاديمية الخارجية (EASI-02 / EASI-03 / EASI-04)

## نطاق الفحص
- في 4 ديسمبر 2026 بتوقيت القاهرة، قورِن [سجل اكتشاف V4.1](../integrations/external-skills/easi-v41-staging.json) (206 معرّفات ضمن 10 محاور) بفهرس التكامل القائم ومهارات سِراج و`GIS-Development-Skills`.
- فُحصت جميع صفوف `skills.parquet` المثبت عند الالتزام `34a2bb28b3358f2e755c3df4d170a2448a3d0b1f` في [ClaudSkills Open Catalog](https://github.com/claudskills/catalog-public) (`179,054` سجلًا، SHA-256 `5a17130c5e9df51584b191e1d8ebcdc62bdf770e63e0873b9bdc237372bef256`)، مع مطابقة `203/206` عناوين.
- فُحصت نصوص المهارات العليا وتراخيصها فعليًا بصورة ساكنة (`RAW_SKILL_INSPECTED`, دون تنفيذ أي سكربت خارجي) لـ **21 مرشحًا ذا أولوية** من فهرس V4.1 ولـ **7 مستودعات من E1–E14**، وحُفظ السجل الكامل بالمعرفات والقرارات والالتزامات المثبتة في [سجل التقييم EASI](../integrations/external-skills/easi-evaluation-ledger.json) و[مخرجات الفحص الحي](v41-easi-priority-inspection.json).

## ملخص قرارات المرشحين ذوي الأولوية (21 مرشحًا + E1–E14)
- **ADAPT_IDEAS_ONLY (7 مرشحات EASI + 6 من E1–E14):**
  - `Academic Language Sentence Frame Generator` (`Apache-2.0`, التزام `b4dd3ac7...`): تفكيك الصيغ حسب الوظيفة الخطابية والسقالة التعليمية ← أُخذت الفكرة في بنك العبارات العربية الأصيل.
  - `Scientific Style` (`MIT`, التزام `cd0a9e02...`): سلم قوة الادعاء (`Claim Strength Ladder`) ومعايرة التحوط.
  - `Academic Prose Audit` (`MIT`, التزام `da20000b...`): الفصل الثلاثي (آلي، حكمي، إيقاعي/تنوع أطوال الجمل).
  - `Scientific Clarity Checker` (`MIT`, التزام `c30b3319...`): سلسلة الادعاء-الدليل دون تجميع درجات رقمية زائفة.
  - `Critique Manuscript` (`MIT`, التزام `1338365f...`) و`Research Paper Review` (`MIT`, التزام `56e1c5aa...`): معايير فحص السببية والخلط والتعميم والاتساق العددي ← رُبطت بعدسات المناقش الأكاديمي E.
  - `Statistics Verifier` (`MIT`, التزام `7141e289...`): قائمة العلامات الحمراء الإحصائية (دون تقليد تقديرات حجم العينة التقريبية، والاعتماد على `SciPy` الحتمي).
  - `Reproducibility` (`MIT`, التزام `e9edd48a...`): مبدأ إعادة إنتاج الأرقام من بيئة نظيفة.
  - `GeoAI Skills` (`E11`, `MIT`, التزام `b3a642db...`): مبدأ التوقف عند نقص البيانات (`analysis-claim-gate`) ومعيار التوجيه المحجوز (`held-out routing benchmark`).
- **REJECT (3 مرشحات):**
  - `Comparative Synthesis` (`Apache-2.0`): مرتبط بأدوات خدمة خارجية (`PapersFlow`).
  - `Hypothesis Testing` (`Apache-2.0`, `Vibe-Skills`): كشف الفحص النصي أنه يخص مكتبة `Hypothesis` لاختبار البرمجيات لا اختبار الفرضيات الإحصائية.
  - `Academic Advisor` (`MIT`, `lonlydwolf`): يخص إدارة جداول المقررات الجامعية لا الإرشاد البحثي.
- **REFERENCE_ONLY / SOURCE_UNAVAILABLE (بقية الـ 21 مرشحًا):** `Literature Matrix`, `Academic Style` (بدون ترخيص واضح), `Peer Review Protocol` (بدون ترخيص), `Academic Paper Summarizer` (ترخيص مخصص), `Geospatial Viz Guide`, `Gis Remote Sensing Guide`, `Reproducibility Checklist`؛ و`HTTP_404` للروابط المكسورة في `Academic Paper Reviewer` و`Geospatial Project Setup` و`citecheck-refs`/`KalarisLabs`/`microsoft/RefChecker`/`mapsmith`.

## الضوابط
- لا يُنقل أي نص خارجي ولا يُثبّت أي كود غير مفحوص؛ كل تكييف يُبنى بصياغة عربية/إنجليزية أصلية متوافقة مع MIT وقابلة للاختبار محليًا.
