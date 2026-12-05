# معمارية `GeoLex` والحزم الكسولة `DP-01..DP-10` ومسارات الجيولوجيا الـ`14` (`P3/G2/H2`)

- **الحالة:** معتمد معماريًا ومتوافق مع [`core/contracts/geolex-concept.schema.json`](../core/contracts/geolex-concept.schema.json) و[`domain-pack.schema.json`](../core/contracts/domain-pack.schema.json).
- **المبدأ الحاكم:** **61 مهارة وظيفية ثابتة بدون تفريخ**؛ يُحمَّل العمق المعرفي التخصصي كسولًا عند الطلب فقط عبر:
  1. [`knowledge/geolex/concepts.jsonl`](../knowledge/geolex/concepts.jsonl): المفاهيم الموحدة عبر الـ23 مجالًا رئيسيًا (`primary_domain`) بمعرّفات ثابتة `sirag:geolex:<slug>`.
  2. [`knowledge/geolex/index.sqlite`](../knowledge/geolex/index.sqlite): فهرس محلي (`SQLite FTS5` + مفاتيح عربية/إنجليزية مطبّعة) لاسترجاع تحت `200 ms` دون تحميل المعجم الكامل في ذاكرة الحوار.
  3. [`knowledge/geolex/acronyms.json`](../knowledge/geolex/acronyms.json): معجم الاختصارات والرموز الملتبسة (`GCP`, `SVM`, `PC`, `RS`, `SRS`, `LAS`, `LAT`, `SAR`, `LOD`, `SMR`, `MAUP`, `GSSP`, ...).
  4. [`knowledge/geolex/relations.json`](../knowledge/geolex/relations.json): روابط التمييز والتقابل (`not_equivalent`, `broader`, `narrower`).
  5. [`knowledge/domains/domain-registry.json`](../knowledge/domains/domain-registry.json) + `DP-01.json..DP-10.json`: عشر حزم معرفية كسولة لفروع الجغرافيا الطبيعية التكميلية والبشرية والاقتصادية والتطبيقية.
  6. [`knowledge/geoscience/tracks.json`](../knowledge/geoscience/tracks.json): 14 مسارًا جيولوجيًا (`G-01..G-14`) مرتبطة بتطبيقات `GEO-W01..18`.

## فصل طبقات المعرفة والترخيص
- **الأعلام الجغرافية (`gazetteer.json`)** والكيانات الطباقية/الجيولوجية (`geoscience_entities.jsonl`) منفصلة تمامًا عن مفاهيم `GeoLex` لمنع خلط تكوين صخري بمدينة أو ميزة إدارية.
- **حالات الاعتماد مفصولة صراحة:** `license_status` (`redistributable / reference_only / local_optional / unknown / prohibited`) منفصلة عن `release_status` (`draft / approved_for_suggestion / approved / quarantined`) وعن حالة التشكيل (`vocalized / term_status`).
- **المصادر المحظورة (`gadm`, `wdpa`, `iucn-redlist`, `unwto`, `agrovoc`, `tashkeela`)** محجوبة تلقائيًا عبر [`scripts/geolex/governance.py`](../scripts/geolex/governance.py) و[`scripts/geolex/importers.py`](../scripts/geolex/importers.py).
