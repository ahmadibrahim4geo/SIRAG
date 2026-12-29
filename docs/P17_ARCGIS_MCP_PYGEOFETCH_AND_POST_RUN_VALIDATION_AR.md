# دليل سِراج للمرحلة P17 — التكامل مع ArcGIS Pro MCP وPyGeoFetch وبوابة التحقق بعد التشغيل

> **النطاق:** توثيق عملي لثلاث ركائز مضافة في المرحلة **P17** مع الالتزام التام بحوكمة التراخيص والأمان والأدلة العلمية في SIRAG (`MIT`):
> 1. جلب وبث البيانات الفضائية الموحّد عبر **PyGeoFetch** (`adapters/geospatial/pygeofetch_adapter.py`).
> 2. التحكم الحي بـ **ArcGIS Pro** (للإصدارات **3.7+** و**3.0–3.8**) والوصول الاختياري لخوادم **Esri Official MCP**.
> 3. بوابة **التحقق بعد التشغيل وروائح البيانات (`sirag_geo_post_run_validate`)** وربطها الإلزامي ببطاقة الاستشهاد العلمي `DC-xxx`.

---

## 1. توصيل ArcGIS Pro الحي عبر MCP (مساران آمنان حسب إصدار ArcGIS Pro)

### المسار أ — ArcGIS Pro 3.7+ عبر خادم محلي خارجي (`Knight60/ArcGIS-Pro-MCP`)
- **حوكمة الترخيص:** `AGPL-3.0` — **خادم خارجي يشغّله المستخدم محليًا فقط (`EXTERNAL_USER_HOSTED_MCP`)** ولا يُدمج أبدًا داخل حزمة سِراج (`bundle_into_mit: false`).
- **العنوان المسموح فقط:** `http://127.0.0.1:6520/mcp` (يُرفض أي عنوان غير محلي تلقائيًا في `core/geospatial/broker.mjs` و`adapters/geospatial/arcgis_pro_live_mcp_client.py`).
- **حواجز الأمان الإلزامية:**
  1. **حظر `execute_arcpy_code` افتراضيًا:** الطبقة الثالثة لتنفيذ Python العشوائي محظورة افتراضيًا (`ARBITRARY_ARCPY_EXECUTION_BLOCKED`).
  2. **تثبيت البصمة (`SchemaPinRegistry`):** يُعزل الخادم فور أي `SCHEMA_DRIFT`.
  3. **بوابة المفتاح المزدوج (`Dual-Key Safety Gate`):** عمليات الكتابة (`geo.arcgis_pro.live.style_and_layout` و`geo.arcgis_pro.live.gp_run`) تتطلب `server_allow_write=true` و`confirm=true` معًا، مع عزل المخرجات داخل `working.gdb` ومنع كوروبليث الكميات الخام (`E12`).

### المسار ب — ArcGIS Pro 3.0–3.8 عبر جسر سِراج الأصيل (`adapters/geospatial/sirag_pro_mcp_bridge.pyt` — رخصة MIT)
مُصمّم بطريقة **Clean-Room** تحت رخصة **MIT** ليغطي **ArcGIS Pro 3.0–3.6** والبيئات المؤسسية التي تمنع إضافات C# غير الموقّعة:
1. استنسخ بيئة `arcgispro-py3` في ArcGIS Pro Package Manager وثبّت الحزم الاختيارية (`mcp`, `uvicorn`, `starlette`) داخل البيئة المستنسخة فقط.
2. أضف صندوق الأدوات `adapters/geospatial/sirag_pro_mcp_bridge.pyt` إلى مشروع ArcGIS Pro.
3. شغّل أداة **`Start SIRAG Local MCP Server`** على العنوان المحلي `http://127.0.0.1:8765/mcp`:
   - خيار **`Allow Write Operations`** يكون **`False` افتراضيًا** (وضع القراءة فقط).
   - كل استدعاء كتابة يتطلب **`confirm: true`** + استهداف قاعدة عمل معزولة (`working.gdb`).
   - تتوفر أدوات حتمية مزدوجة (`InspectActiveMapLayers`، `ImportStationsWellsTable`) تعمل يدويًا من واجهة ArcGIS Pro أو عبر MCP.

### المسار ج — سلم التوجيه الصريح (دون استبدال صامت — `P06-R02` / `V10-T062`)
1. **`LIVE_PRO_MCP`** (فقط عندما يكون ArcGIS Pro مفتوحًا والخادم متصلًا ومثبت البصمة).
2. وإلا **`HEADLESS_SUBPROCESS`** عبر `adapters/geospatial/arcgis_pro_adapter.py` (`Buffer`, `Clip`, `Intersect`, `Describe`, `ZonalStatisticsAsTable`, `ExportLayout`).
3. وإلا **`ADVISE_ONLY`** — ولا يُسمح بالتحويل الصامت إلى `ArcMap 10.x` أو `QGIS` دون `fallback_consent: true`.

### المسار د — خوادم Esri الرسمية (`Esri Official MCP` — اختيارية Opt-In فقط)
- **`esri_location_platform_mcp`:** لا يُفعّل تلقائيًا؛ يتطلب `opt_in_consent=true` و`credits_disclosure_acknowledged=true` و`network_policy=ALLOW` وتفضيل البدائل المجانية أولًا (`Nominatim`، `OpenTopography`، `OSM/NetworkX`).
- **`esri_enterprise_mcp`:** اتصال HTTPS مؤسسي فقط تحت حوكمة RBAC دون تسجيل أو كشف الرموز السرية.

---

## 2. جلب وبث البيانات الفضائية الموحّد عبر PyGeoFetch (`adapters/geospatial/pygeofetch_adapter.py`)

- اعتمادية اختيارية: `pygeofetch>=2.7.4,<3.0` (MIT — موثّقة في `requirements-optional-research-geo.txt`).
- القدرات المسجّلة في `core/geospatial/capability-registry.json`:
  - `geo.eo.federated_search` — البحث الموحّد بترتيب المزودين المفتوحين بدون مفاتيح أولًا (`planetary_computer`, `element84`, `aws_earth`, `noaa_big_data`) وتفريغ النتيجة إلى `scenes.geojson`.
  - `geo.eo.preflight_screen` — فحص `PreflightGate` (السحب، تداخل AOI، النطاقات، الاعتماد، سقف `max_download_mb`).
  - `geo.eo.stream_cog_aoi` — بث النطاقات المطلوبة ضمن الـ BBOX مع بصمة `SHA-256` وتوليد تلقائي لسجل **`DMC/DQR v3.0`** صالح لتمريره إلى `validateSpatialPreflightAndDmcDqr()`.
  - `geo.eo.insar_baseline_prepare` — فحص خطوط الأساس الزمنية والعمودية وشبكة الترابط لبيانات `Sentinel-1 SLC`.
  - `geo.eo.pipeline_export_yaml` — تصدير خط أنابيب YAML قابل لإعادة الإنتاج لملحق البحث.
- **حظر تلقائي:** يُحظر `esa_scihub` (متوقف) و`google_earth_engine` (غير منفّذ في PyGeoFetch)، وتُحظر المزودات التجارية (`airbus_oneatlas`, `maxar_gbdx`, `planet`) ما لم يُمرَّر `commercial_authorized=true` وسقف تكلفة موجب (`cost_ceiling_usd`).

---

## 3. بوابة التحقق بعد التشغيل وروائح البيانات (`sirag_geo_post_run_validate`)

- الأداة الـ **45** في خادم MCP المحلي (`scripts/sirag_mcp.mjs`) والواجهة الطرفية (`scripts/sirag_cli.mjs`)، مع تنفيذ متطابق في `scripts/geospatial_post_run_validator.py` و`core/geospatial/geospatial-governance-v10.mjs`:
  - **قبل التشغيل (`mode: "data_smells"`):** كشف روائح البيانات (CRS غير متوافق مع العمليات المترية، نسب `NULL` في الحقول المفتاحية، الهندسات الفاسدة، ازدواجية المعرفات، غياب الوحدات والـ Domains) مع فرض `dry_run: true` افتراضيًا وإصدار `preflight_receipt`.
  - **بعد التشغيل (`mode: "post_run"`):** فحص المحاور الخمسة الكمية (`count_delta`, `extent_and_crs`, `null_and_id_spikes`, `geometry_sanity`, `schema_and_domain_drift`) وإصدار حكم `PASS | WARN | FAIL` مع `confidence_score` (`0–100`) وأدلة رقمية.
  - **الربط الإلزامي ببطاقة الاستشهاد العلمي (`DC-xxx`):** أي حكم `FAIL` يمنع منح `VERIFIED_REPRODUCIBLE_RUN`، وأي تحذير `WARN` يُدرج تلقائيًا في مصفوفة `limitations`.
