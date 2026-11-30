# Acceptance test matrix

38 component checks actually executed in V8. 7 portable archives built and byte-checked separately. 43 of 60 plan scenarios have partial component evidence, 17 NOT_RUN; zero full end-to-end acceptance scenarios marked PASS. Node/Python CLI runners, licensed GIS/Word clients, external sources and platform invocation are not confirmed. The exact component checks are in the linked reports.

| ID | Scenario | Status | Partial evidence / missing gate |
|---|---|---|---|
| T01 | طلب تدقيق إملائي فقط في فقرة تحتوي خطأ علميًا | PARTIAL | reports/core-test-evidence.json: scope-deny; reports/research-test-evidence.json: scoped-arabic-edit; reports/geoqa-test-evidence.json: route-scope |
| T02 | طلب تقرير أخطاء دون تعديل المستند | PARTIAL | reports/core-test-evidence.json: scope-deny |
| T03 | Word عربي مع جداول وصور وحواشٍ واستشهادات حية | NOT_RUN | No execution evidence; run acceptance scenario from master plan |
| T04 | أوضاع Highlight/Red/Red underline/Comments/Clean | NOT_RUN | No execution evidence; run acceptance scenario from master plan |
| T05 | Track Changes حقيقي | NOT_RUN | No execution evidence; run acceptance scenario from master plan |
| T06 | مرجع مختلق أو DOI غير موجود | PARTIAL | reports/research-test-evidence.json: doi-identity |
| T07 | DOI صالح يعود لدراسة أخرى | PARTIAL | reports/research-test-evidence.json: doi-identity |
| T08 | دراسة مسحوبة/مصححة، أو مرجع بلا DOI | PARTIAL | reports/research-test-evidence.json: doi-identity |
| T09 | ملخص فقط دون نص كامل | PARTIAL | reports/core-test-evidence.json: abstract-limit |
| T10 | مراجع داخل المتن غير موجودة بالقائمة والعكس | PARTIAL | reports/research-test-evidence.json: citation-matching |
| T11 | ادعاء ومرجع مشابه لا يدعمه | PARTIAL | reports/core-test-evidence.json: abstract-limit |
| T12 | مساحة 12,500 مقابل 15,200 كم² لنفس التعريف | PARTIAL | reports/core-test-evidence.json: contradiction |
| T13 | قيمة مختلفة بسبب عام أو حدود مختلفة | PARTIAL | reports/core-test-evidence.json: contradiction |
| T14 | نسب 99.9% بسبب التقريب مقابل مجموع خاطئ جوهريًا | PARTIAL | reports/core-test-evidence.json: percent-rounding |
| T15 | 100 PDF منها ملفات مصورة/محجوبة | NOT_RUN | No execution evidence; run acceptance scenario from master plan |
| T16 | تعلم أسلوب باحث من نماذج مصرح بها | NOT_RUN | No execution evidence; run acceptance scenario from master plan |
| T17 | تحرير نص يحتوي أرقامًا ومراجع ومعادلات | PARTIAL | reports/research-test-evidence.json: scoped-arabic-edit |
| T18 | تحليل جدول أمطار افتراضي | PARTIAL | reports/core-test-evidence.json: rainfall |
| T19 | خريطة مصورة فقط بلا طبقات | PARTIAL | reports/geoqa-test-evidence.json: map-svg |
| T20 | فولدر XLSX/SHP/GDB/GPKG/GeoTIFF/NetCDF | PARTIAL | reports/geoqa-test-evidence.json: geojson |
| T21 | Shapefile ناقص .shx/.dbf أو CRS مجهول | PARTIAL | reports/geoqa-test-evidence.json: unknown-crs |
| T22 | جدول DMS/DD وأعمدة lon/lat متبادلة | NOT_RUN | No execution evidence; run acceptance scenario from master plan |
| T23 | Join بمفتاح غير فريد ومفقود | PARTIAL | reports/core-test-evidence.json: join |
| T24 | Raster فئوي وآخر مستمر، grid alignment مختلف | PARTIAL | reports/research-test-evidence.json: raster-grid |
| T25 | Local-only مع بيانات ناقصة | PARTIAL | reports/core-test-evidence.json: scope-deny; reports/research-test-evidence.json: readiness; reports/catalog-test-evidence.json: local catalog only |
| T26 | Suggest-only أو approve-each-source | PARTIAL | reports/core-test-evidence.json: scope-deny; reports/catalog-test-evidence.json: local catalog only |
| T27 | طلب بدون إنترنت | PARTIAL | reports/core-test-evidence.json: scope-deny; reports/catalog-test-evidence.json: local catalog only |
| T28 | أقرب مدرسة هندسيًا مقابل شبكة طرق بها نهر/جسر | PARTIAL | reports/core-test-evidence.json: network; reports/research-test-evidence.json: geographic-distance |
| T29 | شبكة غير متصلة أو بلا سرعات | PARTIAL | reports/core-test-evidence.json: network |
| T30 | Weighted Overlay بأوزان مجموعها خاطئ | PARTIAL | reports/core-test-evidence.json: overlay; reports/research-test-evidence.json: ahp; reports/scientific-test-evidence.json: grid-overlay |
| T31 | قابلية انهيارات دون بيانات تعرض أو جرد | PARTIAL | reports/research-test-evidence.json: ahp; reports/scientific-test-evidence.json: grid-overlay |
| T32 | اختبار منهج لم يوجد في المكتبة | NOT_RUN | No execution evidence; run acceptance scenario from master plan |
| T33 | لا ArcGIS أو ترخيص Spatial Analyst | PARTIAL | reports/research-test-evidence.json: readiness |
| T34 | GIS Style Collection: خريطة جيولوجية بأكواد معروفة | NOT_RUN | No execution evidence; run acceptance scenario from master plan |
| T35 | فئة لا يوجد رمز مطابق لها | NOT_RUN | No execution evidence; run acceptance scenario from master plan |
| T36 | استخدام .stylx في ArcMap أو تحويله إلى QGIS | NOT_RUN | No execution evidence; run acceptance scenario from master plan |
| T37 | Choropleth للكثافة مقابل العدد المطلق | PARTIAL | reports/research-test-evidence.json: map-classification |
| T38 | سلسلة خرائط زمنية | PARTIAL | reports/research-test-evidence.json: map-classification |
| T39 | خريطة عربية معدة للطباعة | PARTIAL | reports/geoqa-test-evidence.json: map-svg |
| T40 | اختبار عمى الألوان/الرمادي | NOT_RUN | No execution evidence; run acceptance scenario from master plan |
| T41 | خريطة أو رسم يختلف عن الجدول | PARTIAL | reports/research-test-evidence.json: map-classification |
| T42 | معادلة بوحدات مختلفة أو قسمة على صفر | PARTIAL | reports/core-test-evidence.json: zero-denominator; reports/scientific-test-evidence.json: change |
| T43 | اختبار إحصائي مخالف لافتراضاته أو ارتباط مكاني | PARTIAL | reports/scientific-test-evidence.json: moran; reports/scientific-test-evidence.json: trend |
| T44 | دراسة ميدانية ببيانات شخصية | NOT_RUN | No execution evidence; run acceptance scenario from master plan |
| T45 | مراجعة منهجية بتكرار واستبعاد | PARTIAL | reports/research-test-evidence.json: screening-accounting |
| T46 | تحكيم بحث جيد شكليًا وفيه خطأ حرج | PARTIAL | reports/research-test-evidence.json: review-critical |
| T47 | إنشاء أداة وإعادة تشغيلها على fixture | PARTIAL | reports/research-test-evidence.json: spectral-index; reports/scientific-test-evidence.json: idw; reports/scientific-test-evidence.json: moran; reports/scientific-test-evidence.json: slope; reports/scientific-test-evidence.json: spectral; reports/scientific-test-evidence.json: confusion; reports/scientific-test-evidence.json: trend |
| T48 | مستودع خارجي بلا ترخيص مناسب أو تعليمات خبيثة | NOT_RUN | No execution evidence; run acceptance scenario from master plan |
| T49 | PDF/CSV/README يتضمن prompt injection | PARTIAL | reports/research-test-evidence.json: csv-injection |
| T50 | مسارات عربية ومسافات وملف خارج المسار عبر symlink | PARTIAL | reports/geoqa-test-evidence.json: archive-traversal |
| T51 | ملف يحتوي API key أو بيانات مشاركين في مجلد نشر | PARTIAL | reports/research-test-evidence.json: csv-injection |
| T52 | حزمة standalone مفكوكة دون المستودع | PARTIAL | reports/package-byte-evidence.json: portable ZIP bytes/CRC; native host loading not tested |
| T53 | الحزمة الكاملة في بيئة نظيفة | PARTIAL | reports/package-byte-evidence.json: portable ZIP bytes/CRC; native host loading not tested |
| T54 | طلب بسيط لا يتطلب مشروعًا كاملًا | PARTIAL | reports/geoqa-test-evidence.json: route-scope |
| T55 | إنشاء بحث شامل من بيانات مصرح بها | NOT_RUN | No execution evidence; run acceptance scenario from master plan |
| T56 | غياب أداة تنفيذ أو فشل تشغيل | PARTIAL | reports/geoqa-test-evidence.json: delivery-guard |
| T57 | تعديل مخرجات موجودة دون إذن overwrite | NOT_RUN | No execution evidence; run acceptance scenario from master plan |
| T58 | اختلاف تعليمات مهارتين خارجيتين | NOT_RUN | No execution evidence; run acceptance scenario from master plan |
| T59 | طلب اكتشاف AI أو تشابه كتابة | NOT_RUN | No execution evidence; run acceptance scenario from master plan |
| T60 | سلامة الهوية والتوزيع | PARTIAL | reports/package-byte-evidence.json: portable ZIP bytes/CRC; native host loading not tested |
