# تقرير خط الأساس المرجعي المحدّث (`SIRAG v4.0` — `P0 / G0 / H0`)

- **تاريخ التدقيق:** `2026-12-05`
- **الالتزام المرجعي (`Git HEAD`):** `bd429a1` على الفرع `main` (`feat(sirag): refine scientific translation and add Arabic diacritization with benchmark infrastructure`)، مع حفظ التعديلات المحلية غير المثبتة من مراجعة `V4.1` و`ED-01..ED-14`.
- **الرخصة الجذرية:** `MIT` ([`LICENSE`](../LICENSE))، مع فصل إشعارات الطرف الثالث والبيانات في [`NOTICE.md`](../NOTICE.md).
- **الحالة:** تدقيق قياس فعلي لنقطة البداية؛ لا يمثل اعتمادًا بشريًا أو إغلاقًا للمراحل اللاحقة.

---

## 1. الأرصدة المقاسة فعليًا في شجرة المستودع

| المكوّن | المسار الفعلي | الرصيد المقاس | تفاصيل وحالة الفجوة |
|---|---|---:|---|
| **المهارات والمداخل** | `skills/*/SKILL.md` | `61` | تتطابق `standalone/SKILL.md` (`64,850` بايت) مع `SKILL.md` عبر `build_skill_bundle.py`؛ مدخل `plugins/antigravity/SKILL.md` (`3,369` بايت `< 24 KB`)؛ مزامنة `.agents/skills/sirag` `IN_SYNC`. |
| **أدوات MCP المسجلة** | `scripts/sirag_mcp.mjs` | **`33`** | `23` أداة بمخطط مفصل + `10` بصيغة `spec`. **تناقض توثيق مرصود:** `index.html`, `README.md`, `README.ar.md`, `plugins/platforms.json`, `plugins/*/README.md` ما زالت تشير إلى `27` أو `17` أداة قديمة. |
| **العقود JSON 2020-12** | `core/contracts/` + `scope/evidence` | `18 + 3 = 21` | `18` عقدًا في `core/contracts/` + `2` في `core/scope-contracts/` + `1` في `core/evidence-contracts/`؛ تفتقر لعقود `geolex-concept`, `domain-pack`, `geoscience-entity`. |
| **معجم التشكيل (`DIA`)** | `knowledge/arabic/diacritization/scientific_terms/terms_500.json` | `561` | `257` مدخلًا مضبوطًا (`confidence='HIGH'`) و**`304` مدخل غير مشكول (`UNVOCALIZED_LEXICON`)**؛ `307` مصدرها `SIRAG_CONCEPT_IMPORT` و`251` `VERIFIED_LOCAL_SEED` و`3` `SIRAG_CSV_IMPORT`. |
| **الأعلام الجغرافية** | `knowledge/arabic/diacritization/geographical_names/gazetteer.json` | `20` | عواصم وأنهار عربية كبرى فقط؛ تغيب مدن/قرى/أودية مصر والوطن العربي والعالم، وتغيب الحقول الزمنية `valid_from/valid_to` والتكوينات الجيولوجية. |
| **بذور الالتباس السياقي** | `knowledge/arabic/diacritization/ambiguity/seeds_and_pairs.json` | `20` | `19` بذرة أصلية + `عرض` المضافة في `ED-13`؛ لم تُوسع بعد إلى `150 → 500 → 1,000` عائلة. |
| **المسرد العلمي المشترك** | `knowledge/translation/shared_glossary.json` | `302` | `295` مدخلًا `en→ar` (`294` من `concepts+csv` + `1` من UNESCO)، و`7` مدخلات إضافية (`ar→en`, `fr↔ar`, `es↔ar`, `ru↔ar`)؛ لا توجد بعد روابط كاملة للغات السبع أو `GeoLex`. |
| **المسرد CSV** | `knowledge/terminology/geographic-ar-en.csv` | `294` | تتطابق في مصطلحاتها (`knowledge/terminology/shared_glossary.json`) الإنجليزية مع `shared_glossary` (لا يوجد توحيد بمعرّف `GeoLex` بعد). |
| **بنك المفاهيم الأكاديمية** | `knowledge/arabic-academic/terminology/concepts.jsonl` | `291` | موزعة على `21` تخصصًا؛ متطابقة بالكامل مع الـ `291` الأولى في `shared_glossary` و`csv`. |
| **حزم اللغات (`TR`)** | `knowledge/translation/packs/*/pack.json` | `7` | `en`, `fr`, `es`, `de`, `ru`, `zh`, `t3_experimental` (`44` مزلقًا/حزمة)؛ دون مدونات `Silver` أو عينات `Gold`. |
| **بطاقات المناهج** | `knowledge/methodologies/plan-method-index.json` | `101` | في `20` عائلة؛ لا تغطي بعد الـ `18` مسارًا جيولوجيًا (`GEO-W01..18`) ولا الـ `16` مسارًا جغرافيًا (`HG-W01..16`). |
| **المعادلات الحتمية** | `scripts/equations.mjs` + `knowledge/equations/` | `25 + 3 = 28` | `25` في `domain-equations.json` و`scripts/equations.mjs` + `3` في `basic.json`؛ تنقصها الـ `17` معادلة المخططة في `§24.2`. |
| **مرشحات مصادر البيانات** | `libraries/data-source-registry/discovery-candidates.json` | `47` | موزعة على `18` محورًا؛ **`agriculture=1`, `geology=1`, `marine=1`, `soils=1`, `biodiversity=1`, `economy=1` فقط**؛ وتغيب محاور `medical-health`, `political-boundaries`, `tourism-heritage`, `historical-hgis`, `arid-cryosphere`, `energy`. |
| **الوصفات (`Recipes`)** | `workflows/recipes/` | `51` (`53` ملفًا) | `14` عامة + `17` `DIA` + `20` `TR` (+ `2` `README.md`). |
| **الاختبارات الآلية الحالية** | `scripts/run_validation.py` | `298 Node + 197 Py` | **Node:** `298/298 PASS`؛ **Python:** `177 PASS / 0 FAIL / 20 SKIP` (`17` متطلب بيئة محلية + `3` مؤجلة `--desktop-gis`)؛ `anti_stub_scan`: `316` ملفًا، `0` نتائج. |
| **اختبارات `B0 + B1` و`Gold`** | `reports/benchmarks/` | `218,079` (`0` Gold) | `79 B0 diagnostic` + `18,000 B0 synthetic` + `200,000 B1 synthetic` (`PASS`، منفصلة عن الاختبارات الجديدة)؛ `Gold = 0` (`BLOCKED_HUMAN`). |

---

## 2. فحص فجوات الفروع الجغرافية والجيولوجية وتراخيص المصادر الحية (`2026-12-05`)

- **حالة المحركات والأدوات على المضيف:** `Python 3.14.7` و`Node v26.7.0` و`Microsoft Word 16` متوفرة وتعمل؛ `git.exe` متوفر في مسار GitHub Desktop؛ `LibreOffice` و`Tesseract` غائبان (`NOT_RUN`)؛ `ArcGIS Pro` تعذر سابقًا بمهلة (`BLOCKED`).
- **فحص المصادر المفتوحة والتراخيص (قراءة علنية مقيدة في `P0`):**
  - `Macrostrat API v2` (`https://macrostrat.org/api/v2/`): متاح (`HTTP 200`) ويصرّح صراحة في استجابته بـ `"license": "CC-BY 4.0"` — مرشح `IMPORT` لوحدات الطباقية والصخور والفترات الزمنية (`G2/G3`).
  - `GeoNames` (`https://download.geonames.org/export/dump/readme.txt`): متاح (`HTTP 200`) وبترخيص `CC-BY-4.0` — مرشح `IMPORT` للأعلام مع الإسناد.
  - `Wikidata API` (`https://www.wikidata.org/w/api.php`): متاح (`HTTP 200` عند تمرير `User-Agent` تعريفي) وبترخيص `CC0` للبيانات المنظمة — مرشح `IMPORT` للمقابلات متعددة اللغات والأعلام.
  - `Pleiades Downloads` (`https://pleiades.stoa.org/downloads`): متاح (`HTTP 200`) بترخيص `CC-BY-3.0` — مرشح `IMPORT` للأعلام التاريخية (`DP-08`).
  - `World Bank Open Data API` (`https://api.worldbank.org/v2/`): متاح (`HTTP 200`) وبترخيص `CC-BY-4.0`.
  - `geoBoundaries` (`https://www.geoboundaries.org/api/current/gbOpen/EGY/ADM0/`): متاح (`HTTP 200`) وبترخيص `CC-BY-4.0` (بديل مفتوح لـ `GADM`).
  - `FAO AGROVOC`: رُصد تعارض التراخيص حيًا بين صفحة الوصول (`aims.fao.org/standards/agrovoc/access-agrovoc`: `CC-BY IGO 3.0`) وصفحة الصيانة (`fao.org/agrovoc/maintenance`: `CC-BY-4.0`) مع إشارات تاريخية سابقة لـ `CC-BY-NC-SA-3.0-IGO`؛ لذا يُصنَّف `BLOCKED_LICENSE` / معزولًا عن الدمج المباشر حتى فحص وثيقة الإصدار الفعلية للملف.
  - `GEMET` (`eionet.europa.eu/gemet/`): أعاد `HTTP 503 Service Temporarily Unavailable` وقت الفحص (`2026-12-05`)، ويُعامل كغير متاح مؤقتًا (`NOT_RUN` للجلب الحي).
  - `GADM`, `WDPA`, `IUCN Red List`, `UNWTO`: محجوبة عن الدمج (`DATA_LICENSES.md` / `evidence_locator`) في حزم `MIT` (`prohibited` للتوزيع التجاري؛ `REFERENCE` / `LOCAL_OPTIONAL` فقط).

---

## 3. قائمة الإجراءات التصحيحية المنبثقة من `P0`

1. توحيد التوثيق ليُظهر العدد الفعلي لأدوات `MCP` (`33` القائمة + أي أدوات `v4.0` جديدة) في `index.html`, `README.md`, `README.ar.md`, `plugins/platforms.json`, `plugins/antigravity/*`, و`plugins/INSTALL_*.md`.
2. بناء عقود `core/contracts/` الجديدة وحزم `knowledge/geolex/`, `knowledge/domains/DP-01..DP-10`, `knowledge/geoscience/` مع احترام بنية الـ `61` مهارة وظيفية.
3. تنظيف الـ `304` مدخلًا غير المشكول في `terms_500.json` وتوحيد معرفات `291/294/302/561` عبر `GeoLex` دون كسر واجهات `DIA`/`TR` أو فقدان إضافات `ED-13`.
4. ترقية البذور الضعيفة في `discovery-candidates.json` (`agriculture/geology/marine/soils/biodiversity/economy`) وإضافة محاور الفروع العشر، وتوسيع `router.mjs`, `lookup.mjs`, `equations.mjs` (`+17` معادلة = `45`), وتفعيل `34` مسارًا (`GEO-W01..18` + `HG-W01..16`).
