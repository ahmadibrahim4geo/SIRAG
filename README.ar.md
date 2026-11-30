# سِرَاج | SIRAG

**SIRAG — Scientific Intelligence for Research and Analysis in Geography.**

**سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي.**

*Illuminating Geographic Knowledge — إنارة المعرفة الجغرافية.*

منظومة مساعدة للبحث الجغرافي والتحليل العلمي، النسخة التطويرية `0.2.0-dev`. تضم 54 مهارة متخصصة و29 وضع تشغيل، وأدوات الأدلة والمراجع والبيانات والتحليل، ومحولات محلية اختيارية، وسبع حزم ZIP محمولة للمنصات. ليست إصدارًا علميًا معتمدًا نهائيًا.

- [المهارة الرئيسية](SKILL.md) و[المستقلة](standalone/SKILL.md)
- [حزم المنصات](plugins/packages/) و[دليل التوزيع](docs/SKILL_DISTRIBUTION.md)
- [أدوات التشغيل](docs/EXECUTABLE_TOOLS.md)، [GIS](docs/NATIVE_GIS.md)، [مراجعة Word](docs/DOCUMENT_REVIEW.md)
- [الخطة](docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md)، [حالة التنفيذ](docs/IMPLEMENTATION_TRACKER.md)، [التقرير](reports/08_FINAL_ACCEPTANCE_REPORT.md)

تم تشغيل 38 فحصًا جزئيًا للمكونات، مع فحص بنية الحزم. لم يكتمل اختبار القبول الشامل في بيئات GIS وWord والعملاء. لا تُثبّت تبعيات تلقائيًا أو تفرض اشتراكًا. الترخيص والهوية البصرية غير معتمدين بعد.

## تحديث الأدوات المحلية

نجحت سبعة اختبارات محلية إضافية على ملفات اصطناعية فعلية: PDF وDOCX وXLSX وGeoTIFF وGeoPackage، بما في ذلك تعقب التغييرات بنيويًا وإخراج خريطة عربية. [دليل الاستخدام](docs/NATIVE_EXTENSIONS.md) · [أدلة الاختبارات](reports/native-extension-evidence.json).
