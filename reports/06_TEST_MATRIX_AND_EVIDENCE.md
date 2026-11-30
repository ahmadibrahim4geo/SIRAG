# Acceptance matrix

Nine pure-function checks executed in V8, not full end-to-end acceptance. Related scenarios are PARTIAL even when a component check passes. Remaining scenarios NOT_RUN. See [evidence](core-test-evidence.json).

| ID | Scenario | Status | Evidence |
|---|---|---|---|
| T01 | طلب تدقيق إملائي فقط في فقرة تحتوي خطأ علميًا | PARTIAL | scope-deny |
| T02 | طلب تقرير أخطاء دون تعديل المستند | PARTIAL | scope-deny |
| T03 | Word عربي مع جداول وصور وحواشٍ واستشهادات حية | NOT_RUN | No execution evidence |
| T04 | أوضاع Highlight/Red/Red underline/Comments/Clean | NOT_RUN | No execution evidence |
| T05 | Track Changes حقيقي | NOT_RUN | No execution evidence |
| T06 | مرجع مختلق أو DOI غير موجود | NOT_RUN | No execution evidence |
| T07 | DOI صالح يعود لدراسة أخرى | NOT_RUN | No execution evidence |
| T08 | دراسة مسحوبة/مصححة، أو مرجع بلا DOI | NOT_RUN | No execution evidence |
| T09 | ملخص فقط دون نص كامل | PARTIAL | abstract-limit |
| T10 | مراجع داخل المتن غير موجودة بالقائمة والعكس | NOT_RUN | No execution evidence |
| T11 | ادعاء ومرجع مشابه لا يدعمه | PARTIAL | abstract-limit |
| T12 | مساحة 12,500 مقابل 15,200 كم² لنفس التعريف | PARTIAL | contradiction |
| T13 | قيمة مختلفة بسبب عام أو حدود مختلفة | PARTIAL | contradiction |
| T14 | نسب 99.9% بسبب التقريب مقابل مجموع خاطئ جوهريًا | PARTIAL | percent-rounding |
| T15 | 100 PDF منها ملفات مصورة/محجوبة | NOT_RUN | No execution evidence |
| T16 | تعلم أسلوب باحث من نماذج مصرح بها | NOT_RUN | No execution evidence |
| T17 | تحرير نص يحتوي أرقامًا ومراجع ومعادلات | NOT_RUN | No execution evidence |
| T18 | تحليل جدول أمطار افتراضي | PARTIAL | rainfall |
| T19 | خريطة مصورة فقط بلا طبقات | NOT_RUN | No execution evidence |
| T20 | فولدر XLSX/SHP/GDB/GPKG/GeoTIFF/NetCDF | NOT_RUN | No execution evidence |
| T21 | Shapefile ناقص .shx/.dbf أو CRS مجهول | NOT_RUN | No execution evidence |
| T22 | جدول DMS/DD وأعمدة lon/lat متبادلة | NOT_RUN | No execution evidence |
| T23 | Join بمفتاح غير فريد ومفقود | PARTIAL | join |
| T24 | Raster فئوي وآخر مستمر، grid alignment مختلف | NOT_RUN | No execution evidence |
| T25 | Local-only مع بيانات ناقصة | PARTIAL | scope-deny |
| T26 | Suggest-only أو approve-each-source | PARTIAL | scope-deny |
| T27 | طلب بدون إنترنت | PARTIAL | scope-deny |
| T28 | أقرب مدرسة هندسيًا مقابل شبكة طرق بها نهر/جسر | PARTIAL | network |
| T29 | شبكة غير متصلة أو بلا سرعات | PARTIAL | network |
| T30 | Weighted Overlay بأوزان مجموعها خاطئ | PARTIAL | overlay |
| T31 | قابلية انهيارات دون بيانات تعرض أو جرد | NOT_RUN | No execution evidence |
| T32 | اختبار منهج لم يوجد في المكتبة | NOT_RUN | No execution evidence |
| T33 | لا ArcGIS أو ترخيص Spatial Analyst | NOT_RUN | No execution evidence |
| T34 | GIS Style Collection: خريطة جيولوجية بأكواد معروفة | NOT_RUN | No execution evidence |
| T35 | فئة لا يوجد رمز مطابق لها | NOT_RUN | No execution evidence |
| T36 | استخدام .stylx في ArcMap أو تحويله إلى QGIS | NOT_RUN | No execution evidence |
| T37 | Choropleth للكثافة مقابل العدد المطلق | NOT_RUN | No execution evidence |
| T38 | سلسلة خرائط زمنية | NOT_RUN | No execution evidence |
| T39 | خريطة عربية معدة للطباعة | NOT_RUN | No execution evidence |
| T40 | اختبار عمى الألوان/الرمادي | NOT_RUN | No execution evidence |
| T41 | خريطة أو رسم يختلف عن الجدول | NOT_RUN | No execution evidence |
| T42 | معادلة بوحدات مختلفة أو قسمة على صفر | PARTIAL | zero-denominator |
| T43 | اختبار إحصائي مخالف لافتراضاته أو ارتباط مكاني | NOT_RUN | No execution evidence |
| T44 | دراسة ميدانية ببيانات شخصية | NOT_RUN | No execution evidence |
| T45 | مراجعة منهجية بتكرار واستبعاد | NOT_RUN | No execution evidence |
| T46 | تحكيم بحث جيد شكليًا وفيه خطأ حرج | NOT_RUN | No execution evidence |
| T47 | إنشاء أداة وإعادة تشغيلها على fixture | NOT_RUN | No execution evidence |
| T48 | مستودع خارجي بلا ترخيص مناسب أو تعليمات خبيثة | NOT_RUN | No execution evidence |
| T49 | PDF/CSV/README يتضمن prompt injection | NOT_RUN | No execution evidence |
| T50 | مسارات عربية ومسافات وملف خارج المسار عبر symlink | NOT_RUN | No execution evidence |
| T51 | ملف يحتوي API key أو بيانات مشاركين في مجلد نشر | NOT_RUN | No execution evidence |
| T52 | حزمة standalone مفكوكة دون المستودع | NOT_RUN | No execution evidence |
| T53 | الحزمة الكاملة في بيئة نظيفة | NOT_RUN | No execution evidence |
| T54 | طلب بسيط لا يتطلب مشروعًا كاملًا | NOT_RUN | No execution evidence |
| T55 | إنشاء بحث شامل من بيانات مصرح بها | NOT_RUN | No execution evidence |
| T56 | غياب أداة تنفيذ أو فشل تشغيل | NOT_RUN | No execution evidence |
| T57 | تعديل مخرجات موجودة دون إذن overwrite | NOT_RUN | No execution evidence |
| T58 | اختلاف تعليمات مهارتين خارجيتين | NOT_RUN | No execution evidence |
| T59 | طلب اكتشاف AI أو تشابه كتابة | NOT_RUN | No execution evidence |
| T60 | سلامة الهوية والتوزيع | NOT_RUN | No execution evidence |
