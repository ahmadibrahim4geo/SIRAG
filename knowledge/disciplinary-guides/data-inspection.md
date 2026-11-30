# Operational reference — master plan §10

Normative owner-authored guidance, reproduced from the project's master plan. Implementation evidence is tracked separately; this is not proof of execution.

## 10. محرك فحص البيانات المحلية وتجهيزها

### 10.1 اكتشاف الملفات والبيئات

عندما يحدد المستخدم مجلدًا مثل `D:\Research\Egypt\Data`، افحص المسارات المصرح بها فقط، مع تحديد حدود التعمق والحجم وعدم اتباع symlinks خارج النطاق. لا تعالج ملفات تنفيذية مجهولة. استخدم القراءة فقط للمصادر، ونسخًا مرحلية للتحضير. قواعد البيانات البعيدة تحتاج صلاحيات قراءة واتصال معتمد، ولا تُفحص أسرار الجهاز أو ملفات شخصية خارجة عن النطاق.

| فئة | الأنواع المستهدفة (مشروطة بالدعم) |
|---|---|
| جداول | XLSX/XLS/CSV/TSV/DBF/Parquet، أوراق متعددة وحقول عربية |
| Vector | SHP مع sidecars، GeoJSON، GPKG، KML/KMZ، GML، FlatGeobuf، GeoParquet |
| قواعد بيانات | File GDB، Personal GDB، SQLite/SpatiaLite، PostGIS، DuckDB Spatial، قواعد enterprise مصرح بها |
| Raster | GeoTIFF/COG، IMG، ASC/GRD، JPEG2000، VRT، DEM |
| علمية متعددة الأبعاد | NetCDF، GRIB، HDF4/HDF5، Zarr |
| CAD ومساحة | DXF، DWG، LandXML (قارئ وترخيص مناسب) |
| LiDAR/Point cloud | LAS، LAZ، E57، COPC |
| مشروعات | APRX، MXD، QGZ/QGS، ملفات الطبقات LYRX/LYR/QML/SLD |
| Symbology | STYLE/STYLX/ServerStyle، ألوان وSVG ورموز وخطوط |
| خرائط مصورة | PDF/GeoPDF، PNG، JPEG، TIFF؛ ميّز الخريطة المصورة عن بيانات مرجعة مكانيًا |
| خدمات | WMS/WFS/WCS/WMTS/OGC API/ArcGIS REST/STAC، عند السماح بالاتصال |

لا تدّع دعم أي صيغة على جميع المنصات. سجل محرك القراءة/الكتابة المتاح والإصدار، واختبر الوصول إلى طبقة أو جدول حقيقي، وميز `READ / WRITE / ANALYZE / RENDER / UNSUPPORTED`.

### 10.2 جرد ذكي وفحص الجودة

- لكل ملف/طبقة/جدول: النوع، الاسم، عدد السجلات، الحقول وأنواعها، geometry type، النطاق extent، CRS/EPSG/WKT إن أمكن، الزمن، الوحدات، الدقة، NoData، مصدر البيانات، المشكلات، صلاحية الاستخدام. اكتشف طبقات متعددة داخل GDB/GPKG وقواعد البيانات دون اعتبار المجلد نفسه طبقة واحدة.
- للجداول: اكتشف رؤوس الأعمدة والورقة المناسبة والحقول العربية/الإنجليزية، أنواع البيانات، الإحداثيات DD/DMS/X/Y/Easting/Northing، الفاصلة العشرية، القيم المفقودة، التكرارات، وحدات القياس. اختبر ترتيب lon/lat وإمكانية القلب. لا تفترض CRS مجهولًا من مجرد نطاق رقمي؛ اطلب تحديده أو قدم فرضية غير منفذة.
- اكتشف مفاتيح الربط join وحقول أكواد/أسماء الأماكن، افحص cardinality والازدواج، وسجل unmatched وduplicate keys؛ لا تربط بالأسماء المتشابهة بدون تحقق. ميّز join عن geocoding؛ لا ترسل عناوين أو بيانات حساسة إلى API بلا إذن.
- Vector: هندسة فارغة/تالفة، نقاط خارج AOI، تقاطع ذاتي وتكرار، topology حسب نوع الطبقة؛ طرق متصلة عند الحاجة، اتجاهات الحركة، الحواجز والجسور والأنفاق، المسارات غير القابلة للوصول.
- Raster: CRS وpixel size وextent وorigin/alignment، NoData، عدد bands وتفسيرها، scale/offset، إحصاءات القيم، الوحدات، vertical datum، source resolution، masks. لا تستخدم resampling bilinear/cubic للفئات الاسمية؛ اختر الأنسب واذكر أثره.
- NetCDF/GRIB/HDF: المتغيرات والأبعاد والتقويم والفترات والتوقيت والوحدات والـfill values، CRS ومحاور lon/lat، CF metadata، تحويل درجات الحرارة أو تراكم الأمطار وفق تعريف المتغير؛ لا تعامل المتوسط والتراكم بنفس الطريقة.
- لا تصلح الأصل بصمت. وثق كل تصحيح وإسقاط وإعادة أخذ عينات وإزالة تكرارات ودمج وتقليم، مع عدد السجلات قبل وبعد وأسباب الاستبعاد. اختبر validity بعد المعالجة.

### 10.3 قابلية البيانات للهدف العلمي

أنشئ مصفوفة `required_dataset, role, minimum_criteria, available, source, readiness, issue, effect_on_method, alternative, approval`، وميز `ESSENTIAL / RECOMMENDED / OPTIONAL` و`READY / NEEDS_PREPARATION / MISSING / UNSUITABLE / UNKNOWN`. مثال أقرب مدرسة: المدارس والتجمعات وشبكة الطرق أساسية للمسار الشبكي؛ سرعات الطرق لازمة لزمن وصول حقيقي أو تقديري موثق؛ أعداد الطلاب والسعة لتحليل ضغط الخدمة لا مجرد المسافة. إذا غابت الطرق يمكن تقديم المسافة المباشرة فقط بوصفها بديلًا، لا تسميتها مسافة سفر. إذا غابت السرعات لا تدّع زمنًا فعليًا.

تسليم الجرد حسب الطلب: `DATA_INVENTORY.csv`, `DATA_QUALITY_REPORT.md`, `DATA_REQUIREMENTS_MATRIX.csv`, `DATA_PROVENANCE.json`, ونسخ معالجة داخل مسار منفصل.
