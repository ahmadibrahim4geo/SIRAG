# حالة المراجعة البشرية واعتماد `Gold` (`D15` — `HUMAN_REVIEW_STATUS`)

- **آخر تحديث:** `2026-12-05`
- **الحالة الرسمية لاعتماد `Gold`:** **`BLOCKED_HUMAN`** (يستلزم مراجعين متخصصين مستقلين لـGeoLex والجيولوجيا والتشكيل والترجمة؛ صفر ادعاءات اعتماد بشري مزيفة).
- **أرصدة `Silver` و`Holdout` المفتوحة/المعزولة الجاهزة:**
  - عينة `Silver` المرخصة والطبقية: **`1996`** سجلًا (`benchmarks/v4/silver_sample.jsonl`) مأخوذة من مصادر متحققة الترخيص فقط (`MIT / CC0 / CC-BY-4.0`).
  - عينة `Holdout` المعزولة تمامًا: **`608`** سجلًا (`benchmarks/v4/holdout_stratified.jsonl`)، تداخل معرفاتها مع `Silver = 0`.
  - قوالب المراجعة البشرية المصدّرة: `gold_geolex_sample.csv` (`300`), `gold_geoscience_sample.csv` (`140`), `gold_gazetteer_sample.csv` (`120`), + `terms_unvocalized_review.csv` (`304`).
