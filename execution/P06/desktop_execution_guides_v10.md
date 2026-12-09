# SIRAG P06 — أدلة التنفيذ خطوة بخطوة لبرامج GIS المكتبية (`P06-R05`)

> **تنبيه الحوكمة (`ADVISE_ONLY / explain-only`):** هذا الدليل يشرح خطوات التنفيذ فقط ولا يُعدّ دليلًا على تنفيذ فعلي ما لم يُرفق معه `run_id` وبصمات المدخلات والمخرجات وإيصال القراءة الخلفية (`readback`).

## 1. ArcGIS Pro (`arcgispro-py3` — Python 3 فقط)
- **المسار المعياري للأداة (Metric Buffer):** `Analysis -> Tools -> Pairwise Buffer` أو `Buffer (Analysis)`
- **المدخلات والمعاملات:** طبقة مسقطة بوحدات مترية (مثل `EPSG:32636`؛ يُمنع التحليل المتري المباشر على `EPSG:4326`)، مسافة `1000 Meters`، نوع الدمج حسب هدف الدراسة.
- **التحقق بعد التنفيذ:** فحص `SpatialReference` للمخرج، ومطابقة المساحة المتوقعة ($\pi r^2$) عبر `Calculate Geometry Attributes` أو `arcpy.da.SearchCursor`، وحفظ ملفات الجوار (`.prj/.dbf/.shx` أو `.gdb`).
- **التحذير:** لا تخلط ملفات `.aprx` أو `.lyrx`/`.stylx` مع `ArcMap 10.x`.

## 2. ArcGIS Desktop / ArcMap 10.x (Python 2.7 معزول)
- **المسار المعياري:** `Geoprocessing -> Buffer` (`arcpy.Buffer_analysis`)
- **العزل الإلزامي:** يُشغّل عبر مترجم `Python 2.7` المعزول دون ترقية إجبارية ودون خلط مع `ArcGIS Pro`.
- **التحقق:** قراءة المخرج بـ `arcpy.da.SearchCursor` والتحقق من `EPSG` والمساحة وعدم ادعاء دعم `Personal GDB (.mdb)` خارج بيئة 32-bit مختبرة.

## 3. QGIS 4.x / 3.x (عابر للمنصات — `PyQGIS` / `Processing`)
- **المسار المعياري:** `Vector -> Geoprocessing Tools -> Buffer` (`native:buffer`) مع تمرير `--profiles-path` مؤقت لتجنب تعديل ملف تعريف المستخدم.
- **الإخراج الخرائطي:** `Project -> New Print Layout` + `QgsLayoutExporter` بصيغ `PNG/PDF/SVG` بدقة `>= 300 DPI` عند النشر الأكاديمي مع مقياس رسم ومفتاح وإسناد ومصدر و`NoData`.

## 4. وضع الإرشاد فقط (`ADVISE_ONLY`) عند غياب المحرك
- يُعلن صراحة: `execution_claimed: false`، وتُقدّم الخطوات الكاملة مع قائمة فحوص القبول (`CRS`, `Units`, `NoData`, `Readback`) دون اختلاق أي مخرج أو جدول أو خريطة.
