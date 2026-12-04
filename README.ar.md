<p align="center">
  <img src="SIRAG_Brand_Kit/03_Banners/sirag-banner-approved.png" alt="سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي | SIRAG" width="100%">
</p>

# سِرَاج | SIRAG (`0.9.0-rc`)

**سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي.**  
*SIRAG — Scientific Intelligence for Research and Analysis in Geography.*

منظومة بحثية مفتوحة المصدر (رخصة **MIT**) تجمع بين **60 مهارة تخصصية**، و**101 بطاقة منهجية**، و**14 وصفة تشغيل (`workflows/recipes/`)**، و**23 أداة خادم MCP محلي (`sirag_mcp.mjs`)**، ومحركات للتحقق العربي والمكاني والإحصائي عبر ستة أدوار واضحة: **المراجع (R)**، **المخطط/المنتِج (P)**، **المشرف (S)**، **المنفذ المكاني/البياني (D)**، **المستشار (A)**، و**المناقش العلمي (E)**.

[English README](README.md) · [دليل التثبيت](plugins/INSTALL_AR.md) · [مصفوفة التوافق](docs/PLATFORM_COMPATIBILITY.md) · [القيود الصريحة](docs/LIMITATIONS.md) · [واجهة الويب](index.html) · [تقرير المعايير](reports/BENCHMARK_REPORT.md)

## التثبيت والتشغيل المباشر في مجلد المهارات

```sh
python scripts/install_local_skill.py --target workspace --force
python scripts/install_local_skill.py --target workspace --check
node scripts/run_node_tests.mjs
python -m unittest discover -s tests -p 'test_*.py' -v
python scripts/anti_stub_scan.py
```

الاستدعاء في الشات: `/sirag` (Antigravity، Claude Code، Cursor، Copilot)، `$sirag` (Codex CLI)، `@sirag` (OpenCode).

## بنوك المعرفة المشتركة والذكاء الجغرافي (`V4.1`)

- **البنك المعرفي العربي الأكاديمي (`knowledge/arabic-academic/`):** `76` وظيفة تداولية، و`309` عبارة أكاديمية أصلية، و`160` زوج خطأ وتصويب مع أمثلة مضادة صحيحة، و`300` جملة اختبارية محجوزة مستقلة (`sha256: 1117b239...0727b2`)، و`291` مفهومًا جغرافيًا ثنائي اللغة، ونماذج فقرات ورسائل كاملة، مع صون النص المحمي (`﴿...﴾`، المعادلات، الأكواد، الاستشهادات، `EPSG:\d+`).
- **بنك الخرائط والمحاكمة العلمية (`knowledge/geospatial-research/`, `knowledge/academic-examiner/`):** `30` نوع خريطة، و`20` لوحة ألوان آمنة لعمى الألوان، و`60` قاعدة خطأ كارتوجرافي، وإرشادات لـ`101` منهجية مكانية، وعدسات `Examiner E` لمحاكاة المناقشة وكشف الفجوات والردود غير المسندة.
- **الذكاء البحثي الجغرافي (`GRI-01..18`):** فصل صارم بين `analyze_only` و`map_only` و`analysis_and_maps` و`research_execution`، مع موصلات فعلية لـ**ArcMap 10.9.1** (`arcpy` بايثون 2.7) و**QGIS 4.2.3** (`PyQt6`) و**Python Geo Stack**، ومحاسبة مرفقات Shapefile، وحظر الملفات اليتيمة عبر `scripts/geospatial_delivery.py`، وتوليد `EXECUTION_GUIDE.ar.md` من السجلات الفعلية فقط.

## مؤشرات الجودة المقاسة (`0.9.0-rc`)

- **بوابة المعرفة المستقلة (`300` عنصر + `20` سيناريو مكاني):** دقة قواعد `L1`: `1.0` (`0` إنذار كاذب على الجمل السليمة، `0` تعديل في النطاقات المحمية، دقة اختيار الخرائط/اللوحات `20/20 = 1.0`، واسترجاع القواعد المغلقة المحافظ `0.23`).
- **التوجيه الطبيعي والسلوك (`120` طلبًا + `42` سيناريو):** مطابقة الدور `119/120` (`99.17%`)، النمط `117/120` (`97.50%`)، نوايا GRI `39/39` (`100%`)، وسيناريوهات الأدوار المتداخلة `41/42` (`97.62%`).
- **المعايير الإحصائية والمرجعية والطول:** `64/64` فحص إحصائي و`GRIM` عبر SciPy، ومعيار `60` مرجعًا (`N6–N8`)، واكتشاف `25/25` عيبًا في مخطوطة من `202` صفحة، وتكامل `Blind R + E` في مخطوطة `50` صفحة (`l1_precision: 1.0`، `l3_recall: 1.0`، `l3_precision: 1.0`).

## القيود الصريحة

- **ArcGIS Pro:** فشل تهيئة `arcgispro-py3` بانتهاء المهلة على جهاز الاختبار (`BLOCKED`)؛ موثق في [ARCGIS_DESKTOP_COMPATIBILITY.md](docs/ARCGIS_DESKTOP_COMPATIBILITY.md).
- **التصيير المكتبي التلقائي لـ Word/LibreOffice:** غير متوافر على جهاز التحقق (`soffice: None`, `win32com: False`) فيظل تحويل `.docx -> PDF` بالواجهة المكتبية مسجلًا كـ `NOT_RUN` في [LIMITATIONS.md](docs/LIMITATIONS.md).
