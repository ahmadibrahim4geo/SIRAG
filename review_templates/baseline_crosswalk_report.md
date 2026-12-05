# تقرير تنظيف وتوحيد الخط الأساسي (`P2 Baseline Crosswalk Diff`)

- **تاريخ التنفيذ:** `2026-12-05`
- **أرصدة الخط الأساسي المدخلة:** `terms_500=561` (`257` مشكولًا منها `6` جزئيًا، و`304` غير مشكولة)، `shared_glossary=302`, `geographic-ar-en.csv=294`, `concepts.jsonl=291`, `gazetteer=20`, `ambiguity_seeds=20`.
- **ناتج التوحيد وإزالة التكرار:** **`535`** مفهومًا فريدًا موحد المعرّف في [`knowledge/geolex/baseline_crosswalk.json`](../knowledge/geolex/baseline_crosswalk.json) دون حذف أي معرف قديم (`CON-*`, `CSV-*`, `DIA-TERM-*`).
- **مخرجات المراجعة البشرية:** صُدِّرت جميع المصطلحات الـ`304` غير المشكولة إلى [`review_templates/terms_unvocalized_review.csv`](../review_templates/terms_unvocalized_review.csv) و[`review_templates/terms_unvocalized_review.md`](../review_templates/terms_unvocalized_review.md) بحالة `PENDING` دون ترقية وهمية.
