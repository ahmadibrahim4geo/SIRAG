# Operational reference — master plan §9

Normative owner-authored guidance, reproduced from the project's master plan. Implementation evidence is tracked separately; this is not proof of execution.

## 9. البيانات الجغرافية: اكتشاف المصدر وتوثيقه

### 9.1 مستودع المصادر الأساسي والتكامل

- المستودع الأساسي: https://github.com/ahmadibrahim4geo/gis-data-repositories-professional-2026 — وفق README الذي تمت مراجعته: أكثر من 2,660 مصدرًا موزعة على أكثر من 40 تصنيفًا، مع `data/master_index.csv` و`data/master_index.json` ومصنف Excel، وسجل تدقيق روابط. افحص الملفات والإصدار فعليًا قبل استخدامهم. نتيجة تدقيق قديمة لا تثبت الوصول اليوم.
- GIS Development Skills: https://github.com/ahmadibrahim4geo/GIS-Development-Skills — اقرأ `skills/geospatial-data-discovery/SKILL.md` و`skills/geospatial-data-catalogs/SKILL.md` و`skills/geospatial-api-integration/SKILL.md`، وراجع `references/geospatial-data-repositories.json`, `references/free-geospatial-apis.md`, `references/free-first-policy.md` وملفات الإحالة الحالية بدل نسخ الكتالوج بالكامل.
- استخدم STAC وCMR وOGC API وEarth Engine Data Catalog وغيرها كفهارس اكتشاف، لا تساوي بينها وبين مزود البيانات الفعلي أو إذن التحميل. تحقق من الأصل والتغطية والترخيص والحصة والمفتاح والتوثيق.

### 9.2 فئات ومصادر مرجعية أولية (ليست حصرًا)

| المجال | المصادر الأصلية المقترحة |
|---|---|
| المناخ والأرصاد | NASA POWER (https://power.larc.nasa.gov/)، NOAA (https://www.ncei.noaa.gov/)، Copernicus CDS (https://cds.climate.copernicus.eu/)، ECMWF (https://www.ecmwf.int/) |
| المرئيات الفضائية | USGS EarthExplorer (https://earthexplorer.usgs.gov/)، NASA Earthdata (https://www.earthdata.nasa.gov/)، Copernicus Data Space (https://dataspace.copernicus.eu/) |
| الارتفاعات والتضاريس | SRTM وNASADEM عبر NASA/USGS، Copernicus DEM عبر Copernicus، ALOS عبر JAXA/ASF (https://search.asf.alaska.edu/) وفق المنتج الفعلي |
| السكان والعمران | WorldPop (https://www.worldpop.org/)، GHSL (https://human-settlement.emergency.copernicus.eu/)، UN Population (https://population.un.org/) |
| الاقتصاد والتنمية | World Bank (https://data.worldbank.org/)، IMF (https://www.imf.org/)، UNData (https://data.un.org/) |
| الزراعة | FAOSTAT (https://www.fao.org/faostat/) |
| التربة والبيئة | SoilGrids (https://soilgrids.org/)، FAO (https://www.fao.org/)، OpenLandMap (https://openlandmap.org/) |
| الجيولوجيا | USGS (https://www.usgs.gov/)، الهيئات الجيولوجية الوطنية وخرائطها الرسمية |
| البحار والأعماق | GEBCO (https://www.gebco.net/)، NOAA، Copernicus Marine (https://marine.copernicus.eu/) |
| الطرق والمعالم والخدمات | OpenStreetMap (https://www.openstreetmap.org/)، Overture Maps (https://overturemaps.org/)، الجهات الحكومية |
| الحدود | الجهات الرسمية أولًا، geoBoundaries (https://www.geoboundaries.org/) مع ذكر الإصدار والمستوى، مصادر أخرى حسب الحقوق |
| مصر | CAPMAS (https://www.capmas.gov.eg/)، الهيئة العامة للأرصاد، الجهات المساحية والوزارات والهيئات المختصة وفق التخصص |
| المخاطر والحرائق والزلازل | NASA FIRMS (https://firms.modaps.eosdis.nasa.gov/)، USGS Earthquake (https://earthquake.usgs.gov/)، البيانات الرسمية المحلية |
| التنوع الحيوي | GBIF (https://www.gbif.org/)، iNaturalist (https://www.inaturalist.org/) مع حماية المواقع الحساسة |
| فهارس بيانات وموارد | STAC Index (https://stacindex.org/)، Earth Engine Data Catalog (https://developers.google.com/earth-engine/datasets)، مستودعات GIS المذكورة |

تحقق من الروابط والمنتجات الفعلية عند الاستخدام. لا تساوِ بين بيانات محطات مرصودة وبيانات مستشعرات وبيانات إعادة تحليل ونماذج وتقديرات، ولا بين تباعد خلايا DEM والدقة الفعلية. مثال: GloFAS تصريف نمذجي لا يعطي خريطة غمر مباشرة؛ GEBCO لا يصلح للملاحة؛ بعض منتجات ALOS ليست DEM أصليًا بدقة القياس المعلن عنها كحجم خلية. راجع المصدر والبيانات الوصفية.

### 9.3 بطاقة توثيق البيانات (Dataset Provenance Card)

`dataset_id, title, producer, official_landing_url, download_or_service_url, citation, DOI, version, release_date, accessed_at, retrieval_method, geographic_extent, AOI, time_range, temporal_resolution, spatial_resolution, effective_accuracy, horizontal_crs, vertical_datum, units, scale_offset, nodata, encoding, format, source_type, processing_level, coverage, uncertainty, license, attribution, access_conditions, sample_test_status, checksum, local_path, limitations`.

سجل مصدر كل طبقة وملف مشتق وسلسلة المعالجة. تحقق من مدى التغطية والدقة المكانية والزمانية الملائمة للسؤال البحثي، ومن حقوق النشر والاستعمال وإعادة التوزيع. افحص عينة مصرح بها قبل تنزيل ضخم إذا كانت القدرة متاحة. لا تخترع نقاط نهاية API أو مفاتيح أو بيانات ناقصة. لا تخزن بيانات حساسة في سجل عام.

### 9.4 سياسة البيانات الخارجية (إلزامية)

- `LOCAL_ONLY`: الاكتفاء بالبيانات التي قدمها الباحث؛ لا تجلب بيانات خارجية ولا تعوضها بصمت. يمكن البحث عن منهجية في المصادر العلمية فقط إذا سمحت سياسة الشبكة؛ إذا قال المستخدم «بدون إنترنت»، لا تبحث خارجيًا إطلاقًا.
- `SUGGEST_MISSING`: حدد الناقص ومصدره ودقته ورابطه وأثر غيابه دون تحميله أو إدخاله في التحليل.
- `ALLOW_VERIFIED_EXTERNAL`: استكمل البيانات الخارجية الموثوقة وفق التراخيص والصلاحيات والحجم المناسب، وسجل الأصل.
- `APPROVE_EACH_SOURCE`: اعرض كل مصدر قبل التحميل والإدخال.

افصل سياسة البحث المرجعي عن سياسة جلب البيانات. إذا لم يحدد المستخدم سياسة، افترض عدم إضافة البيانات الخارجية تلقائيًا؛ اقترح الناقص، ويمكن البحث عن المصادر العامة المصرح بها حسب الطلب. لا تحول غياب المدخل الأساسي إلى افتراض مضلل؛ أعطِ ناتجًا بديلًا صحيحًا أو اذكر تعذر الهدف.
