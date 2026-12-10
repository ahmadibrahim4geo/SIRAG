<p align="center">
  <img src="SIRAG_Brand_Kit/03_Banners/sirag-banner-approved.webp" alt="سِرَاج | SIRAG" width="100%">
</p>

# سِرَاج | SIRAG

**سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي.**

**SIRAG — Scientific Intelligence for Research and Analysis in Geography.**

*إنارة المعرفة الجغرافية — Illuminating Geographic Knowledge.*

سِراج مهارة بحثية وأدوات محلية بالعربية والإنجليزية لاكتشاف المصادر، ومراجعة الأبحاث، وتشكيل العربية، وتدقيق الترجمة، وهيدرولوجيا الأسطح والسيول والمياه الجوفية والهيدروليكا، والذكاء المكاني والاستشعار السحابي وإنترنت الأشياء للقراءة فقط. تضم **نسخة التطوير 4.1.0** ‏**61 مهارة متخصصة** و**128 منهجية متتبَّعة** (`101` أساسية + `27` v2.0) و**39 أداة MCP محلية** و**30 فرعاً جغرافياً** و**20,263 مفهوماً في GeoLex**.

[English](README.md) · [واجهة الويب](https://ahmadibrahim4geo.github.io/SIRAG/) · [المهارة المستقلة](standalone/SKILL.md) · [دليل المستخدم](docs/USER_GUIDE_V4.ar.md) · [فهرس المعرفة](docs/KNOWLEDGE_INDEX.md)

## بداية الاستخدام

- **واجهة الويب.** جهّز طلبًا بحثيًا وتصفّح مصادر البيانات المرشحة والمناهج بالعربية أو الإنجليزية. تولّد الصفحة الطلب وتنسخه. تعمل معالجة الملفات داخل المضيف أو بالأدوات المحلية.
- **المهارة المستقلة.** حمّل [SKILL.md](standalone/SKILL.md) في مضيف متوافق. يستخدم سير العمل الأدوات المتاحة في ذلك المضيف.
- **التشغيل المحلي.** من نسخة المستودع، استخدم Python 3.13 وNode.js 22 أو أحدث. تعمل الأوامر التالية على أمثلة وقواعد معرفة مرفقة.

```sh
python -m scripts.diacritization.cli --op ADD --mode D1 --text "يعد البعد المكاني مؤشرا."
python -m scripts.geolex.lookup --query "Miocene" --track G-04
python -m scripts.geolex.entity_resolver "إسنا" --context-type place --country EG
node scripts/sirag.mjs equation examples/standardized-mortality-ratio.json
```

للتحقق المحلي الكامل، ثبّت تبعيات [requirements-ci.txt](requirements-ci.txt) في بيئة Python 3.13 معزولة، ثم شغّل `python scripts/run_validation.py`. يحفظ الأمر ملخص النتائج وسجلات الاختبارات في مجلد جديد تحت `dist/validation/`. أضف `--desktop-gis` لاختبارات محركات GIS المكتبية عند الحاجة. يوضح [دليل الاعتماديات](docs/DEPENDENCIES.md) متطلبات MCP والأدوات المتخصصة.

## مسارات العمل

| المهمة | دعم سِراج |
| --- | --- |
| المصادر والأدلة | اكتشاف البيانات، ومطابقة المراجع، وربط الادعاءات بمواضع الأدلة، وإدارة المراجعة المنهجية. [مسارات البحث](docs/GENERAL_RESEARCH_WORKFLOW.md) |
| مراجعة الأبحاث وWord | مراجعة ضمن النطاق، وتطبيق التعديلات المعتمدة، وإخراج المستندات. راجع الصفحات الناتجة وأرقام الفهارس المطبوعة في المستند الفعلي. [مسارات المستندات](docs/RESEARCH_PRODUCTION_ROUTES.md) |
| الترجمة والتشكيل | تدقيق زوج نصوص مُقدّم وتشكيل عربي بقواعد محددة. تعكس مرحلة `S7` نتيجة الفحوص المنفَّذة. راجع مستوى الضمان ومراحل المراجعة المتبقية. [حدود الترجمة](docs/TRANSLATION_LIMITS.md) · [حدود التشكيل](docs/DIACRITIZATION_LIMITS.md) |
| GIS ومعجم GeoLex | تحليل مكاني بالمكتبات المحلية، وفحص الخرائط، والبحث في المصطلحات والأماكن حسب السياق. [دليل GIS](docs/GEOSPATIAL_RESEARCH_INTELLIGENCE.md) |

## حدود التحقق وحقوق البيانات

يضم GeoLex ‏**20,263 مفهوماً** (`134` اختصاراً و`2,296` مدخلاً في المسرد) مع حزم الفروع الجغرافية الـ`30`، ومجال بحوث المياه الجوفية المستقل (`10` فروع و`9` فهارس دون إلزام GIS/MODFLOW)، ومسارات السيول والهيدروليكا و`9` أكواد إقليمية (لا تفترض حدوداً قياسية صامتة)، و`42,000` اختبار جودة قصوى V2 + `2,000` حالة `SIRAG-Bench` (`Q08`) مفصولة عن السجلات التاريخية (`218,079`)؛ وتظل شريحة `Gold` (`20,000`) واعتماد الخبراء `E5` بحالة **`BLOCKED_HUMAN`**. تسجل أدلة التحقق التاريخية تشغيل `QGIS 4.2.3` و`ArcMap 10.8` و`EPA SWMM 5.2.4` و`Word 16.0 COM`، مع بقاء الأدوات الغائبة محلياً (`mf6`، `flopy`، `phreeqc`، `soffice`، `RAQM`، `sklearn`) مُعلنة بصراحة دون تثبيت تلقائي. [حدود التحقق](docs/LIMITATIONS.md) · [منهج القياس](docs/BENCHMARKS_AND_QUALITY.md)

الكود المصدري تحت [رخصة MIT](LICENSE). تحتفظ البيانات والمصطلحات الموزعة بتراخيص مصادرها ونسبها. [تراخيص البيانات](DATA_LICENSES.md) · [إشعارات الأطراف الثالثة](THIRD_PARTY_NOTICES.md)

> **عن طريقة التحقق في سِرَاج (ملحق P13 §9):** لم تخضع هذه المهارة لاعتماد بشري مستقل من محكّمين متخصصين. جرى التحقق منها عبر: (1) اختبارات آلية حتمية، (2) قياس مقابل مراجع منشورة صنعها بشر — منها نص المصحف المدقق (Tanzil) وتحليله الصرفي والنحوي (Quranic Arabic Corpus) مرجعًا للنحو والتشكيل، ومسارد مصطلحات دولية (ISO/TC 211)، وقاعدة السحب (Crossref/Retraction Watch)، وأمثلة علمية محلولة منشورة، (3) مراجعة نقدية آلية موثقة بأدلة (`SILVER`). كل اقتراح تقدمه المهارة يبقى اقتراحًا يقبله الباحث أو يرفضه، والمسؤولية العلمية النهائية للباحث. نرحب بملاحظات الباحثين عبر [قناة ملاحظات الباحثين](.github/ISSUE_TEMPLATE/researcher-feedback.yml).

## حزم المنصات

- **المهارة المحمولة.** اختر ملف ZIP للإصدار 4.1.0 من [تنزيلات المنصات](https://github.com/ahmadibrahim4geo/SIRAG/tree/main/plugins/packages) وثبّته حسب مضيفك. يحتوي كل ملف على سير العمل المعتمد وإشعار الحقوق. طابق بصمة الملف مع [قائمة SHA-256](https://ahmadibrahim4geo.github.io/SIRAG/plugins/packages/SHA256SUMS).
- **إضافة مع MCP محلي.** تتوفر حزم لـCodex وClaude Code وCopilot CLI وCursor وAntigravity وGemini CLI مع **39 أداة MCP محلية** (تشمل `sirag_extract_task_contract` و`sirag_export_provenance`). شغّل محلياً عبر `python scripts/build_skill_bundle.py --native` أو نزّل الحزم من Artifacts بعد مرور اختبارات CI على `main`. [دليل التثبيت](plugins/INSTALL_AR.md#native-plugins) · [جدول التوافق](docs/PLATFORM_COMPATIBILITY.md)
