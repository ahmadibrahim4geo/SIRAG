# سِرَاج | SIRAG

**SIRAG — Scientific Intelligence for Research and Analysis in Geography.**

**سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي.**

*Illuminating Geographic Knowledge — إنارة المعرفة الجغرافية.*

منظومة مساعدة للبحث الجغرافي والتحليل العلمي، النسخة التطويرية `0.2.0-dev`. تضم 54 مهارة متخصصة و29 وضع تشغيل، وأدوات الأدلة والمراجع والبيانات والتحليل، ومحولات محلية اختيارية، وسبع حزم ZIP محمولة للمنصات. ليست إصدارًا علميًا معتمدًا نهائيًا.

- [المهارة الرئيسية](SKILL.md) و[المستقلة](standalone/SKILL.md)
- [حزم المنصات](plugins/packages/) و[دليل التوزيع](docs/SKILL_DISTRIBUTION.md)
- [أدوات التشغيل](docs/EXECUTABLE_TOOLS.md)، [GIS](docs/NATIVE_GIS.md)، [مراجعة Word](docs/DOCUMENT_REVIEW.md)
- [الخطة](docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md)، [حالة التنفيذ](docs/IMPLEMENTATION_TRACKER.md)، [التقرير](reports/08_FINAL_ACCEPTANCE_REPORT.md)

كان العدد التاريخي 62 فحصًا للمكونات على دفعات التطوير، مع فحص بنية الحزم. لم يكتمل اختبار القبول الشامل في بيئات GIS وWord والعملاء. لا تُثبّت تبعيات تلقائيًا أو تفرض اشتراكًا. الترخيص والهوية البصرية غير معتمدين بعد.

## تحديث الأدوات المحلية

نجحت سبعة اختبارات محلية إضافية على ملفات اصطناعية فعلية: PDF وDOCX وXLSX وGeoTIFF وGeoPackage، بما في ذلك تعقب التغييرات بنيويًا وإخراج خريطة عربية. [دليل الاستخدام](docs/NATIVE_EXTENSIONS.md) · [أدلة الاختبارات](reports/native-extension-evidence.json).

## أدوات البحث والحوكمة

[فحص الإحداثيات والرموز والأسلوب](docs/QUALITY_EXTENSIONS.md) · [حماية الخصوصية](docs/GOVERNANCE_EXTENSIONS.md) · [أوضاع مراجعة Word](docs/REVIEW_MODES.md) · [إنشاء مشروع بحثي محلي](docs/RESEARCH_PROJECT.md). لكل سيناريو من الستين أدلة جزئية، ولم يُعتمد أي سيناريو قبول شامل بعد. العدد التاريخي: 62 (52 JavaScript و10 Python).

## الحالة الحالية الموثقة

نجح [التشغيل 46438859658](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/46438859658): 162 اختبار Node و53 اختبار Python أصليًا دون تخطٍّ في مهمة التبعيات الأصلية؛ 215 اختبارًا مميزًا. 138 من 140 بندًا هيكليًا موجودة (الترخيص مؤجل لاعتماد المالك وdist يولد محليًا). 101 بطاقة منهجية، منها 16 مختبرة ببيانات اصطناعية أصلية، و32 حسابية و53 تركيبًا جزئيًا. لم يعتمد أي سيناريو علمي كامل بعد. المحرك عام وغير محصور في المدارس.

[سير العمل العام](docs/GENERAL_RESEARCH_WORKFLOW.md) · [محرك الملفات](docs/NATIVE_RESEARCH_WORKFLOW.md) · [اكتشاف الأدبيات](docs/LITERATURE_DISCOVERY.md) · [مصفوفة المنهجيات](reports/METHOD_ACCEPTANCE_MATRIX.json).

## إنتاج الوثائق العلمية العربية
أضيفت ست مهارات متخصصة للهيكل العلمي والتنسيق العربي والرسائل والتقارير والفهارس وضمان الجودة، مع أداة Word محلية للنسخ المنسقة وحماية المحتوى. [دليل إعداد الوثائق العربية](docs/ARABIC_ACADEMIC_DOCUMENTS.md). لا يدّعي الإخراج المرئي أو ترقيم الفهرس قبل الفحص والتحديث داخل Word.

## التدقيق العربي والكتابة العلمية والبيانات
[التدقيق العربي المتخصص](docs/ARABIC_LANGUAGE_REVIEW.md) · [الكتابة الأكاديمية الموثقة](docs/ACADEMIC_WRITING_EVIDENCE.md) · [اكتشاف البيانات الجغرافية](docs/GEOGRAPHIC_DATA_DISCOVERY.md). تدقيق محلي محدد النطاق ومرجعيات عربية، بوابة أدلة، وفهرس مرشحين واستعلام metadata؛ لا اعتماد علمي أو تحميل تلقائي.
