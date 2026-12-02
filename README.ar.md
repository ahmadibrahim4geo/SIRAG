<p align="center">
  <img src="SIRAG_Brand_Kit/03_Banners/sirag-banner-approved.png" alt="سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي | SIRAG" width="100%">
</p>

# سِرَاج | SIRAG

**SIRAG — Scientific Intelligence for Research and Analysis in Geography.**

**سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي.**

*Illuminating Geographic Knowledge — إنارة المعرفة الجغرافية.*

منظومة مساعدة للبحث الجغرافي والتحليل العلمي، النسخة التطويرية `0.2.0-dev`. تضم **60 مهارة متخصصة** و**60 وضع تشغيل** (`29` وضع توجيه برمجي رئيسي)، و**101 بطاقة منهجية**، وأدوات الأدلة والمراجع والبيانات والتحليل، ومحولات محلية اختيارية، وسبع حزم ZIP محمولة للمنصات، وواجهة ويب تفاعلية في [index.html](index.html). ليست إصدارًا علميًا معتمدًا نهائيًا.

- [الواجهة التفاعلية للأداة (GitHub Pages)](index.html) · [English README](README.md)
- [المهارة الرئيسية](SKILL.md) و[المستقلة](standalone/SKILL.md) · [مثبت المهارة المحلي](scripts/install_local_skill.py)
- [حزم المنصات](plugins/packages/) و[دليل التوزيع](docs/SKILL_DISTRIBUTION.md) · [الهوية البصرية](SIRAG_Brand_Kit/README.md)
- [أدوات التشغيل](docs/EXECUTABLE_TOOLS.md)، [GIS](docs/NATIVE_GIS.md)، [مراجعة Word](docs/DOCUMENT_REVIEW.md)
- [الخطة](docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md)، [حالة التنفيذ](docs/IMPLEMENTATION_TRACKER.md)، [التقرير](reports/08_FINAL_ACCEPTANCE_REPORT.md)

لا تُثبّت تبعيات تلقائيًا أو تفرض اشتراكًا. الترخيص النهائي (`LICENSE`) ما زال بانتظار اعتماد المالك.

## تحديث الأدوات المحلية

نجحت سبعة اختبارات محلية إضافية على ملفات اصطناعية فعلية: PDF وDOCX وXLSX وGeoTIFF وGeoPackage، بما في ذلك تعقب التغييرات بنيويًا وإخراج خريطة عربية. [دليل الاستخدام](docs/NATIVE_EXTENSIONS.md) · [أدلة الاختبارات](reports/native-extension-evidence.json).

## أدوات البحث والحوكمة

[فحص الإحداثيات والرموز والأسلوب](docs/QUALITY_EXTENSIONS.md) · [حماية الخصوصية](docs/GOVERNANCE_EXTENSIONS.md) · [أوضاع مراجعة Word](docs/REVIEW_MODES.md) · [إنشاء مشروع بحثي محلي](docs/RESEARCH_PROJECT.md). لكل سيناريو من الستين أدلة جزئية، ولم يُعتمد أي سيناريو قبول شامل بعد. العدد التاريخي: 62 (52 JavaScript و10 Python).

## الحالة الحالية الموثقة

- **الاختبارات التحققية الحالية:** `215/215` اختبار Node ناجح (`node scripts/run_node_tests.mjs`) و`118` اختبار Python مكتشفًا (`101` ناجحًا و`17` متخطى محليًا عند غياب حزم GIS/ML الاختيارية أو الخطوط العربية، وتعمل كاملة دون تخطٍّ في مهمة `native-fixtures` على CI).
- **الجرد التتبعي والإضافات متعددة المنصات:** `777` سطر متطلب (`PARTIAL`)، و`60` سيناريو قبول (`PARTIAL`)، و`101` بطاقة منهجية، و`47` مصدر بيانات مرشح مصنّف حسب الإتاحة + `185` سجل تكامل، و`6` ملاحق تطويرية. يتضمن المشروع موصلات OpenAlex وDOAJ بجانب Crossref ([phase2-live-literature-benchmark.json](reports/phase2-live-literature-benchmark.json))، وبوابة الصرامة الأكاديمية والنحو والصرف والبلاغة والتعلم من المصادر وتخطيط الصفحات ([arabic-rhetoric-syntax-morphology.md](knowledge/disciplinary-guides/arabic-rhetoric-syntax-morphology.md)، [rigor_to_docx.py](scripts/rigor_to_docx.py))، وخادم MCP محلي ([sirag_mcp.mjs](scripts/sirag_mcp.mjs)) ومواءمات لـ Antigravity وAnthropic Claude Code/Desktop وOpenAI Codex/ChatGPT Actions وCursor ([PLATFORM_COMPATIBILITY.md](docs/PLATFORM_COMPATIBILITY.md))، ومولّد هياكل أوامر مرن في [index.html](index.html). لم يُعتمد أي سيناريو علمي كامل أو تشغيل فعلي داخل Word/ArcGIS/QGIS بعد.

[سير العمل العام](docs/GENERAL_RESEARCH_WORKFLOW.md) · [محرك الملفات](docs/NATIVE_RESEARCH_WORKFLOW.md) · [اكتشاف الأدبيات](docs/LITERATURE_DISCOVERY.md) · [مصفوفة المنهجيات](reports/METHOD_ACCEPTANCE_MATRIX.json).

## إنتاج الوثائق العلمية العربية
أضيفت ست مهارات متخصصة للهيكل العلمي والتنسيق العربي والرسائل والتقارير والفهارس وضمان الجودة، مع أداة Word محلية للنسخ المنسقة وحماية المحتوى. [دليل إعداد الوثائق العربية](docs/ARABIC_ACADEMIC_DOCUMENTS.md). لا يدّعي الإخراج المرئي أو ترقيم الفهرس قبل الفحص والتحديث داخل Word.

## التدقيق العربي والكتابة العلمية والبيانات
[التدقيق العربي المتخصص](docs/ARABIC_LANGUAGE_REVIEW.md) · [الكتابة الأكاديمية الموثقة](docs/ACADEMIC_WRITING_EVIDENCE.md) · [اكتشاف البيانات الجغرافية](docs/GEOGRAPHIC_DATA_DISCOVERY.md). تدقيق محلي محدد النطاق ومرجعيات عربية، بوابة أدلة، وفهرس مرشحين واستعلام metadata؛ لا اعتماد علمي أو تحميل تلقائي.

## المنهجيات البحثية المستقلة
يدعم سراج 20 مسارًا منهجيًا للبحث والمراجعة والتحقق واكتشاف الفجوات باستخدام المصادر المفتوحة والإمكانات المتاحة، دون اشتراك بحثي مدفوع إلزامي. [ملحق المنهجية](docs/SIRAG_Independent_Advanced_Research_Methodology_Addendum.md). لا تعد إرشادات البحث دليلًا على تنفيذ بحث فعلي.
