<p align="center">
  <img src="SIRAG_Brand_Kit/03_Banners/sirag-banner-approved.webp" alt="سِرَاج | SIRAG" width="100%">
</p>

# سِرَاج | SIRAG

**سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي.**

**SIRAG — Scientific Intelligence for Research and Analysis in Geography.**

*إنارة المعرفة الجغرافية — Illuminating Geographic Knowledge.*

سِراج مهارة بحثية وأدوات محلية بالعربية والإنجليزية لاكتشاف المصادر، ومراجعة الأبحاث، وتشكيل العربية، وتدقيق الترجمة، والتحليل المكاني. يضم **إصدار التطوير 4.0.1** ‏61 مهارة متخصصة و101 بطاقة منهجية و37 أداة MCP محلية.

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

يضم GeoLex ‏20,165 سجلًا، منها 17,958 سجلًا لم يُحسم مقابلها العربي، والمراجعة العلمية معلّقة لجميع السجلات. عينة الجرد الطبقية ذات الـ608 سجلًا متاحة داخل المعجم القابل للبحث. الاعتماد البشري للترجمة والتشكيل ما زال معلقًا. [حدود التحقق](docs/LIMITATIONS.md) · [منهج القياس](docs/BENCHMARKS_AND_QUALITY.md)

الكود المصدري تحت [رخصة MIT](LICENSE). تحتفظ البيانات والمصطلحات الموزعة بتراخيص مصادرها ونسبها. [تراخيص البيانات](DATA_LICENSES.md) · [إشعارات الأطراف الثالثة](THIRD_PARTY_NOTICES.md)

## حزم المنصات

- **المهارة المحمولة.** اختر ملف ZIP للإصدار 4.0.1 من [تنزيلات المنصات](https://github.com/ahmadibrahim4geo/SIRAG/tree/main/plugins/packages) وثبّته حسب مضيفك. يحتوي كل ملف على سير العمل المعتمد وإشعار الحقوق. طابق بصمة الملف مع [قائمة SHA-256](https://ahmadibrahim4geo.github.io/SIRAG/plugins/packages/SHA256SUMS).
- **إضافة مع MCP محلي.** تتوفر حزم لـCodex وClaude Code وCopilot CLI وCursor وAntigravity وGemini CLI. سجّل الدخول إلى GitHub ونزّل `sirag-development-packages` من قسم **Artifacts** في [تشغيل ناجح على الفرع main](https://github.com/ahmadibrahim4geo/SIRAG/actions/workflows/validate.yml?query=branch%3Amain). يظل المرفق متاحًا 14 يومًا، ويضم دليل التثبيت أمر البناء المحلي. عرضت الخوادم بعد فك الحزم 37 أداة ونفّذ كل خادم 11 استدعاءً في بيئة معزولة. التحقق من المحادثة الفعلية داخل المضيفين للإصدار 4.0.1 ما زال مفتوحًا. [دليل التثبيت](plugins/INSTALL_AR.md#native-plugins) · [جدول التوافق](docs/PLATFORM_COMPATIBILITY.md)
