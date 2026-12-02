# Gold-Standard Example: Aviation Geospatial Data Sources Report
# نموذج مرجعي: إعداد تقرير علمي لمصادر البيانات الجغرافية لقطاع الطيران

يمثل الملف [aviation-source-report-sample.json](../examples/aviation-source-report-sample.json) نموذجًا تطبيقيًا لبنية تقرير المصادر وفق ضوابط سِرَاج الصارمة:

1. **تفكيك المجال قبل البحث:** تقسيم قطاع الطيران إلى 5 طبقات (المطارات والمدرجات، المسارات والخطوط، المجالات الجوية ومساعدات الملاحة، التتبع اللحظي ADS-B، والبيانات المرجعية الرسمية).
2. **التصنيف ثلاثي المستويات:** فصل واضح بين المصادر المجانية المفتوحة (`FREE_OPEN`: OurAirports, OpenFlights, FAA NASR, Natural Earth)، والمجانية المشروطة/الجزئية (`FREEMIUM_CONDITIONAL`: openAIP, OpenSky Network, EUROCONTROL ADRR)، والمدفوعة/المقيدة (`PAID_RESTRICTED`: ICAO API Data Service).
3. **الفحص البرمجي الإلزامي:**
   ```sh
   node scripts/sirag.mjs auditSourceReport examples/aviation-source-report-sample.json
   ```
   يتحقق الأمر من خلو الصياغة من العبارات الحوارية والإنشائية، واكتمال حقول التوثيق، وعدم خلط التراخيص المدفوعة بالمجانية، وتوثيق القيود التقنية (مثل دورية AIRAC، وفجوات التغطية فوق المحيطات، والفصل بين البيانات التطوعية والرسمية).
