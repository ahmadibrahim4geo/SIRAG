# Phase 01 V4.1 — المكتبة المرجعية وسجل المصادر والتراخيص

**الحالة: FIXTURE_PASS (تغطية شاملة لمصادر الخطة المعلنة؛ تبقى 10 روابط محجوبة أو منتهية المهلة موسومة بصدق).**

## المخرجات المنجزة
1. **المستكشف المرجعي الحتمي ([`scripts/probe_reference_urls.py`](../scripts/probe_reference_urls.py) و[`scripts/build_source_registries.py`](../scripts/build_source_registries.py)):**
   - فحص `143` رابطًا صريحًا في جداول `AR01–19`, `WR01–15`, `NLP01–16`, `XAR01–17`, `XWR01–18`, `XEX01–06`, `XGIS01–08`, `XNLP01–04`, `GRS-01–44`.
   - النتائج الفعلية المسجلة في [v41-reference-probe.json](v41-reference-probe.json): **`115` صفحة نجحت بـ `HTTP 200`** واستُخرجت عناوينها ورؤوس أقسامها؛ **`15` حالة `non-200`**؛ و**`13` حالة تعذر اتصال/مهلة/SSL**.
2. **سجل المصادر الموحد ([`knowledge/arabic-academic/sources/source-registry.json`](../knowledge/arabic-academic/sources/source-registry.json)):**
   - يضم **`196` مصدرًا** موحدًا بما في ذلك `41` مرجعًا ببليوغرافيًا (`B01–B12`, `XB01–XB14`, `GRB-01–15`) بحالة `BOOK_METADATA_ONLY`، و`8` هيئات معيارية، مع حفظ الـ `aliases` (`AR05`↔`XAR03`, `GRS-12`↔`XGIS08`, `GRS-13`↔`XGIS04`, `GRS-28`↔`XGIS05`).
3. **سجل التراخيص وأدلة القراءة:** [`license-manifest.json`](../knowledge/arabic-academic/sources/license-manifest.json) و[`reading-guides.md`](../knowledge/arabic-academic/sources/reading-guides.md) و[`README.md`](../knowledge/arabic-academic/README.md).
4. **مكتبة المصادر الجغرافية والكارتوجرافية ([`knowledge/geospatial-research/sources/geospatial-sources.json`](../knowledge/geospatial-research/sources/geospatial-sources.json)):**
   - يضم **`75` مصدرًا جغرافيًا** + تثبيت التزامات مشاريع المالك (`GIS-Development-Skills` عند `ff570b72...` ونسخته المحلية `6ecaecf7...`, `gis-data-repositories-professional-2026` عند `a82e7088...`, `GIS-Style-Collection` عند `02e6c6d9...`).
5. **تقييم EASI-02/03 وE1–E14:** راجع [تقييم المهارات الخارجية](EXTERNAL_ACADEMIC_SKILLS_EVALUATION.md) وسجل [easi-evaluation-ledger.json](../integrations/external-skills/easi-evaluation-ledger.json).
