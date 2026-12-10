<p align="center">
  <img src="SIRAG_Brand_Kit/03_Banners/sirag-banner-approved.webp" alt="سِرَاج | SIRAG" width="100%">
</p>

# سِرَاج | SIRAG

**سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي.**

**SIRAG — Scientific Intelligence for Research and Analysis in Geography.**

*إنارة المعرفة الجغرافية — Illuminating Geographic Knowledge.*

سِراج مهارة بحثية وأدوات محلية بالعربية والإنجليزية لاكتشاف المصادر، ومراجعة الأبحاث، وترشيد المحتوى الأكاديمي (`ACR`)، وتشكيل العربية، وتدقيق الترجمة العلمية، وهيدرولوجيا الأسطح والسيول والمياه الجوفية والهيدروليكا، والذكاء المكاني والاستشعار عن بُعد وإنترنت الأشياء للقراءة فقط. يضم **مرشح الإصدار `v4.2.0-rc.1`** (ببيانات مكونات **`4.1.0`**) ‏**61 مهارة متخصصة** و**16 دورًا للهيئة البحثية** و**128 منهجية متتبَّعة** (`101` أساسية + `27` v2.0) و**39 أداة MCP محلية** و**30 فرعًا جغرافيًا** و**12 بنك معرفة لترشيد المحتوى الأكاديمي** (`600` سجل تأسيسي + `25` قاعدة) و**20,263 مفهومًا في GeoLex** (`2,484` مقابلًا عربيًا موثّقًا و`134` اختصارًا).

[English](README.md) · [واجهة الويب](https://ahmadibrahim4geo.github.io/SIRAG/) · [دليل الاستخدام الشامل](https://ahmadibrahim4geo.github.io/SIRAG/guide.html) · [وسم الإصدار `v4.2.0-rc.1`](https://github.com/ahmadibrahim4geo/SIRAG/releases/tag/v4.2.0-rc.1) · [المهارة المستقلة](standalone/SKILL.md) · [دليل المستخدم](docs/USER_GUIDE_V4.ar.md) · [فهرس المعرفة](docs/KNOWLEDGE_INDEX.md)

## بداية الاستخدام

- **واجهة الويب.** جهّز طلبًا بحثيًا وتصفّح مصادر البيانات المرشحة والمناهج بالعربية أو الإنجليزية. تولّد الصفحة الطلب وتنسخه. تعمل معالجة الملفات داخل المضيف أو بالأدوات المحلية.
- **المهارة المستقلة.** حمّل [SKILL.md](standalone/SKILL.md) في مضيف متوافق. يستخدم سير العمل الأدوات المتاحة في ذلك المضيف.
- **التشغيل المحلي.** من نسخة المستودع، استخدم Python 3.13+ وNode.js 22 أو أحدث. تعمل الأوامر التالية على أمثلة وقواعد معرفة مرفقة.

```sh
python -m scripts.diacritization.cli --op ADD --mode D1 --text "يعد البعد المكاني مؤشرا."
python -m scripts.geolex.lookup --query "Miocene" --track G-04
python -m scripts.geolex.entity_resolver "إسنا" --context-type place --country EG
node scripts/sirag.mjs equation examples/standardized-mortality-ratio.json
```

للتحقق المحلي الكامل، ثبّت تبعيات [requirements-ci.txt](requirements-ci.txt) في بيئة Python معزولة، ثم شغّل `python scripts/run_validation.py`، أو شغّل `node scripts/run_node_tests.mjs` (`464` اختبارًا)، و`python scripts/check_derived_indexes.py`، و`python scripts/overclaim_lint.py execution reports --strict-critical`. يوضح [دليل الاعتماديات](docs/DEPENDENCIES.md) متطلبات MCP والأدوات المتخصصة.

## مسارات العمل

| المهمة | دعم سِراج |
| --- | --- |
| المصادر والأدلة | اكتشاف البيانات، ومطابقة المراجع (`Crossref`/Retraction Watch `CC0`)، وربط الادعاءات بمواضع الأدلة، وفحص `PRISMA 2020` البنيوي للبنود الـ`27`. [مسارات البحث](docs/GENERAL_RESEARCH_WORKFLOW.md) |
| مراجعة الأبحاث وWord وACR | مراجعة ضمن النطاق، وتطبيق التعديلات المعتمدة، وترشيد المحتوى الأكاديمي غير الإتلافي (`ACR`: 12 بنكًا، 600 سجل، `Silver-300` بدقة `95.67%` وصفر فقد حقائق وصفر حذف تلقائي)، وإخراج مستندات DOCX ثنائية اللغة متحقق منها حيًا عبر `Word 16.0 COM` + `PyMuPDF` وفحص الفهارس المطبوعة. [مسارات المستندات](docs/RESEARCH_PRODUCTION_ROUTES.md) |
| الترجمة والتشكيل | تدقيق الترجمة (`S0–S8`) باعتماد `FLORES-200` (`CC BY-SA 4.0`) معيارًا مفتوحًا أساسيًا (تقييم أعمى `N=80`: فرق `+2.19 chrF++`؛ وبقاء `FLORES+` اختياريًا)، وتشكيل عربي منضبط (`D0–D5` بوضعين انتقائي وكامل: `Q3 99.01%` مقابل `QAC 0.4` + `Tanzil`، و`MSA-20 98.48%` عند تغطية `50.38%`، و`MSA-100 96.50%` عند `47.19%`). [حدود الترجمة](docs/TRANSLATION_LIMITS.md) · [حدود التشكيل](docs/DIACRITIZATION_LIMITS.md) |
| GIS والهيدرولوجيا وOCR وGeoLex | تحليل مكاني بالمكتبات المحلية، وتشغيل `MODFLOW 6.8.2`/`FloPy 3.12.0` و`USGS PHREEQC 1.6.2` و`EPA SWMM 1.0.1` و`QGIS 4.2.3`/`GDAL 3.13.3`/`Rasterio 1.5.2` والاستشعار المحلي المفتوح (`NDVI`/`NDWI`/`NBR` مع بقاء `GEE` اختياريًا) و`ArcMap 10.9.1` و`Tesseract 5.4.0` في مساحة المستخدم (`ara`/`eng`/`fra`)، ومعجم GeoLex المُثرى بـ`ISO/TC 211 MLGT` ومكنز `اليونسكو` و`GEMET SKOS`. [دليل GIS](docs/GEOSPATIAL_RESEARCH_INTELLIGENCE.md) |

## حدود التحقق وحقوق البيانات

- **الاختبارات الآلية وبوابات CI (`v4.2.0-rc.1`):** ‏`464/464` اختبار Node، و`352` اختبار Python (تشمل حزمة اختبارات Regression `test_ci_cd_regressions.py` وبوابة فحص YAML/Workflow `scripts/check_workflows.py` واختبارات `Word 16.0 COM` و`ArcMap 10.9.1` و`QGIS 4.2.3` الحية ونجاح وظائف CI الخمس `offline` و`windows-offline` و`tracked-package-sync` و`native-fixtures` و`academic-render` على [GitHub Actions](https://github.com/ahmadibrahim4geo/SIRAG/actions/workflows/validate.yml?query=branch%3Amain))، وصفر انحراف في فهارس SQLite FTS5 (`GeoLex` P95=`0.098 ms`، `ACR` P95=`0.027 ms`)، وصفر مخالفات حرجة في فاحص منع التهويل، و`18/18` حزمة متطابقة بايت-ببايت (`10/10` حزم متعقّبة متزامنة).
- **المحركات العلمية والمكتبية الموثَّقة حيًا (`WP-03` و`WP-05`):** ‏`MODFLOW 6.8.2 + FloPy 3.12.0` (`0.0 m` خطأ هيدروليكي و`0.0%` توازن كتلة)، و`USGS PHREEQC 1.6.2` (في بيئة Py3.12 معزولة، `SI_calcite -> 0.0`)، و`EPA SWMM 1.0.1` (`0.0%` خطأ استمرارية)، و`QGIS 4.2.3 / GDAL 3.13.3 / Rasterio 1.5.2`، والاستشعار عن بُعد المحلي المفتوح (`NDVI`/`NDWI`/`NBR` مع قناع `NoData`)، و`ArcMap Desktop 10.9.1`، و`Tesseract 5.4.0` في مساحة المستخدم دون صلاحيات Administrator (`ara`/`eng`/`fra`، `CER = 0.0`)، وتنسيق رسالة ثنائية اللغة من `22` صفحة عبر `Word 16.0 COM` (`5/5` أرقام فهرس مطبوعة مطابقة). وتبقى التكاملات السحابية/المقيدة (`Google Earth Engine` و`FLORES+`) اختيارية وغير حاجبة للنشر.
- **معجم GeoLex والمعايير (`WP-18`):** يضم GeoLex ‏`20,263` مفهومًا (`134` اختصارًا، `2,484` مقابلًا عربيًا موثَّقًا منها `79` مدعومة بعدة مصادر دولية `SOURCE_CORROBORATED` عبر `ISO/TC 211` و`UNESCO` و`GEMET SKOS`، و`2,296` مدخلًا في المسرد متعدد اللغات) مع الفروع الجغرافية الـ`30` ومجال المياه الجوفية المستقل (`10` فروع و`9` فهارس) و`9` أكواد إقليمية و`42,000` اختبار جودة قصوى V2 مفصولة عن السجلات التاريخية (`218,079`). [حدود التحقق](docs/LIMITATIONS.md) · [منهج القياس](docs/BENCHMARKS_AND_QUALITY.md) · [مصفوفة الإغلاق](execution/P13/aud01_12_closure_matrix.json)

الكود المصدري تحت [رخصة MIT](LICENSE). تحتفظ البيانات والمصطلحات الموزعة بتراخيص مصادرها ونسبها. [تراخيص البيانات](DATA_LICENSES.md) · [إشعارات الأطراف الثالثة](THIRD_PARTY_NOTICES.md)

> **عن طريقة التحقق وتأجيل التحكيم البشري (ملحق P13 §9):** أُجِّل التحكيم البشري المتخصص (`HUMAN_GOLD` / `EXPERT_REVIEWED` / `INDEPENDENT_ACCEPTED`) صراحةً إلى مرحلة تقييم الباحثين والمستخدمين بعد الإتاحة، ولا يُدّعى أي سجل ذهب بشري غير متحقق (`0`). يستند التحقق الحالي إلى: (1) اختبارات آلية حتمية وبوابات CI مكتملة، (2) قياس مقابل مراجع منشورة صنعها بشر — منها نص المصحف المدقق (`Tanzil`) وتحليله الصرفي (`QAC 0.4`)، و`ISO/TC 211 MLGT`، ومكنز `اليونسكو`، و`GEMET SKOS`، و`FLORES-200`، و`Crossref`/Retraction Watch (`CC0`)، وأمثلة علمية محلولة، (3) مراجعة نقدية آلية موثقة بأدلة (`SILVER`). كل اقتراح تقدمه المهارة يبقى اقتراحًا يقبله الباحث أو يرفضه، والمسؤولية العلمية النهائية للباحث. نرحب بملاحظات الباحثين عبر [قناة ملاحظات الباحثين](.github/ISSUE_TEMPLATE/researcher-feedback.yml).

## حزم المنصات

- **المهارة المحمولة (`v4.2.0-rc.1` / حزم `4.1.0`).** اختر ملف ZIP من [تنزيلات المنصات](https://github.com/ahmadibrahim4geo/SIRAG/tree/main/plugins/packages) (10 أرشيفات مهيأة لكل مضيف) وطابق بصمته مع [قائمة SHA-256](https://ahmadibrahim4geo.github.io/SIRAG/plugins/packages/SHA256SUMS).
- **إضافة مع MCP محلي.** تتوفر حزم أصلية لـCodex وClaude Code وCopilot CLI وCursor وAntigravity وGemini CLI مع **39 أداة MCP محلية** وكامل نواة التشغيل وبنوك المعرفة (بما فيها `ACR` و`GeoLex`). نزّل `sirag-development-packages` من قسم **Artifacts** في [تشغيل ناجح على `main`](https://github.com/ahmadibrahim4geo/SIRAG/actions/workflows/validate.yml?query=branch%3Amain) أو ابنِ الحزم محليًا عبر `python scripts/build_skill_bundle.py --native --out dist/native`. [دليل التثبيت](plugins/INSTALL_AR.md#native-plugins) · [جدول التوافق](docs/PLATFORM_COMPATIBILITY.md)
