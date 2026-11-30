# Acceptance test matrix

**Current status:** see the verified continuation checkpoint at the end; older batch totals below are historical.

52 V8 component checks and 10 native Python fixture checks passed across development batches (62 total); seven portable archives built and byte-checked earlier. All 60 plan scenarios now have partial component evidence; zero complete end-to-end scenarios certified. Full repository suite, proprietary clients, actual external asset licensing and live-source/agent host acceptance remain unconfirmed. See the individual evidence reports.

| ID | Scenario | Status | Partial evidence / missing gate |
|---|---|---|---|
| T01 | طلب تدقيق إملائي فقط في فقرة تحتوي خطأ علميًا | PARTIAL | reports/core-test-evidence.json: scope-deny; reports/research-test-evidence.json: scoped-arabic-edit; reports/geoqa-test-evidence.json: route-scope |
| T02 | طلب تقرير أخطاء دون تعديل المستند | PARTIAL | reports/core-test-evidence.json: scope-deny |
| T03 | Word عربي مع جداول وصور وحواشٍ واستشهادات حية | PARTIAL | reports/native-extension-evidence.json: docx-track: Arabic bold run and table, not live citations/footnotes/images; reports/review-modes-evidence.json: review-modes |
| T04 | أوضاع Highlight/Red/Red underline/Comments/Clean | PARTIAL | reports/review-modes-evidence.json: review-modes; reports/review-modes-evidence.json: existing-comment |
| T05 | Track Changes حقيقي | PARTIAL | reports/native-extension-evidence.json: docx-track: real OOXML revisions; Microsoft Word accept/reject NOT_RUN |
| T06 | مرجع مختلق أو DOI غير موجود | PARTIAL | reports/research-test-evidence.json: doi-identity |
| T07 | DOI صالح يعود لدراسة أخرى | PARTIAL | reports/research-test-evidence.json: doi-identity |
| T08 | دراسة مسحوبة/مصححة، أو مرجع بلا DOI | PARTIAL | reports/research-test-evidence.json: doi-identity |
| T09 | ملخص فقط دون نص كامل | PARTIAL | reports/core-test-evidence.json: abstract-limit |
| T10 | مراجع داخل المتن غير موجودة بالقائمة والعكس | PARTIAL | reports/research-test-evidence.json: citation-matching |
| T11 | ادعاء ومرجع مشابه لا يدعمه | PARTIAL | reports/core-test-evidence.json: abstract-limit |
| T12 | مساحة 12,500 مقابل 15,200 كم² لنفس التعريف | PARTIAL | reports/core-test-evidence.json: contradiction |
| T13 | قيمة مختلفة بسبب عام أو حدود مختلفة | PARTIAL | reports/core-test-evidence.json: contradiction |
| T14 | نسب 99.9% بسبب التقريب مقابل مجموع خاطئ جوهريًا | PARTIAL | reports/core-test-evidence.json: percent-rounding |
| T15 | 100 PDF منها ملفات مصورة/محجوبة | PARTIAL | reports/native-extension-evidence.json: pdf-coverage: two pages, not 100 or actual OCR |
| T16 | تعلم أسلوب باحث من نماذج مصرح بها | PARTIAL | reports/quality-extension-evidence.json: consented-author-profile |
| T17 | تحرير نص يحتوي أرقامًا ومراجع ومعادلات | PARTIAL | reports/research-test-evidence.json: scoped-arabic-edit; reports/native-extension-evidence.json: docx-track: numeric protection; reports/review-modes-evidence.json: review-modes |
| T18 | تحليل جدول أمطار افتراضي | PARTIAL | reports/core-test-evidence.json: rainfall; reports/governance-extension-evidence.json: research-run-evidence; reports/research-project-evidence.json: local-descriptive-project |
| T19 | خريطة مصورة فقط بلا طبقات | PARTIAL | reports/geoqa-test-evidence.json: map-svg |
| T20 | فولدر XLSX/SHP/GDB/GPKG/GeoTIFF/NetCDF | PARTIAL | reports/geoqa-test-evidence.json: geojson; reports/native-extension-evidence.json: excel-formula; network; terrain: real XLSX/GPKG/GeoTIFF fixtures, not complete inventory |
| T21 | Shapefile ناقص .shx/.dbf أو CRS مجهول | PARTIAL | reports/geoqa-test-evidence.json: unknown-crs |
| T22 | جدول DMS/DD وأعمدة lon/lat متبادلة | PARTIAL | reports/quality-extension-evidence.json: dd-dms-arabic; reports/quality-extension-evidence.json: coordinate-ambiguity |
| T23 | Join بمفتاح غير فريد ومفقود | PARTIAL | reports/core-test-evidence.json: join |
| T24 | Raster فئوي وآخر مستمر، grid alignment مختلف | PARTIAL | reports/research-test-evidence.json: raster-grid |
| T25 | Local-only مع بيانات ناقصة | PARTIAL | reports/core-test-evidence.json: scope-deny; reports/research-test-evidence.json: readiness; reports/catalog-test-evidence.json: local catalog only |
| T26 | Suggest-only أو approve-each-source | PARTIAL | reports/core-test-evidence.json: scope-deny; reports/catalog-test-evidence.json: local catalog only; reports/governance-extension-evidence.json: contract-conflict |
| T27 | طلب بدون إنترنت | PARTIAL | reports/core-test-evidence.json: scope-deny; reports/catalog-test-evidence.json: local catalog only; reports/governance-extension-evidence.json: contract-conflict |
| T28 | أقرب مدرسة هندسيًا مقابل شبكة طرق بها نهر/جسر | PARTIAL | reports/core-test-evidence.json: network; reports/research-test-evidence.json: geographic-distance; reports/native-extension-evidence.json: network: real GPKG direct vs network; reports/spatial-services-evidence.json: directed OD costs |
| T29 | شبكة غير متصلة أو بلا سرعات | PARTIAL | reports/core-test-evidence.json: network; reports/native-extension-evidence.json: network: disconnected feature and no travel time; reports/spatial-services-evidence.json: disconnected graph and weak components |
| T30 | Weighted Overlay بأوزان مجموعها خاطئ | PARTIAL | reports/core-test-evidence.json: overlay; reports/research-test-evidence.json: ahp; reports/scientific-test-evidence.json: grid-overlay; reports/native-extension-evidence.json: terrain: invalid weights and GeoTIFF overlay |
| T31 | قابلية انهيارات دون بيانات تعرض أو جرد | PARTIAL | reports/research-test-evidence.json: ahp; reports/scientific-test-evidence.json: grid-overlay; reports/hydrology-extension-evidence.json: strict D8 catchment, no hazard/risk claim |
| T32 | اختبار منهج لم يوجد في المكتبة | PARTIAL | reports/quality-extension-evidence.json: unknown-method |
| T33 | لا ArcGIS أو ترخيص Spatial Analyst | PARTIAL | reports/research-test-evidence.json: readiness |
| T34 | GIS Style Collection: خريطة جيولوجية بأكواد معروفة | PARTIAL | reports/quality-extension-evidence.json: symbol-match-and-unmatched |
| T35 | فئة لا يوجد رمز مطابق لها | PARTIAL | reports/quality-extension-evidence.json: symbol-match-and-unmatched |
| T36 | استخدام .stylx في ArcMap أو تحويله إلى QGIS | PARTIAL | reports/quality-extension-evidence.json: style-format |
| T37 | Choropleth للكثافة مقابل العدد المطلق | PARTIAL | reports/research-test-evidence.json: map-classification; reports/native-extension-evidence.json: arabic-map: normalized choropleth, rejects count |
| T38 | سلسلة خرائط زمنية | PARTIAL | reports/research-test-evidence.json: map-classification |
| T39 | خريطة عربية معدة للطباعة | PARTIAL | reports/geoqa-test-evidence.json: map-svg; reports/native-extension-evidence.json: arabic-map: actual Arabic PNG at 300 dpi and visual inspection, print not tested |
| T40 | اختبار عمى الألوان/الرمادي | PARTIAL | reports/quality-extension-evidence.json: palette-review |
| T41 | خريطة أو رسم يختلف عن الجدول | PARTIAL | reports/research-test-evidence.json: map-classification |
| T42 | معادلة بوحدات مختلفة أو قسمة على صفر | PARTIAL | reports/core-test-evidence.json: zero-denominator; reports/scientific-test-evidence.json: change |
| T43 | اختبار إحصائي مخالف لافتراضاته أو ارتباط مكاني | PARTIAL | reports/scientific-test-evidence.json: moran; reports/scientific-test-evidence.json: trend; reports/spatial-services-evidence.json: descriptive Local Moran without significance |
| T44 | دراسة ميدانية ببيانات شخصية | PARTIAL | reports/governance-extension-evidence.json: publication-sensitive-data; reports/governance-extension-evidence.json: field-aggregation-privacy; reports/field-research-evidence.json: structural codebook and consent gate, synthetic only |
| T45 | مراجعة منهجية بتكرار واستبعاد | PARTIAL | reports/research-test-evidence.json: screening-accounting |
| T46 | تحكيم بحث جيد شكليًا وفيه خطأ حرج | PARTIAL | reports/research-test-evidence.json: review-critical |
| T47 | إنشاء أداة وإعادة تشغيلها على fixture | PARTIAL | reports/research-test-evidence.json: spectral-index; reports/scientific-test-evidence.json: idw; reports/scientific-test-evidence.json: moran; reports/scientific-test-evidence.json: slope; reports/scientific-test-evidence.json: spectral; reports/scientific-test-evidence.json: confusion; reports/scientific-test-evidence.json: trend; reports/native-extension-evidence.json: terrain; network; arabic-map: generated known-answer fixtures; reports/field-spatial-climate-recheck.json: 16 tracked test bodies rechecked |
| T48 | مستودع خارجي بلا ترخيص مناسب أو تعليمات خبيثة | PARTIAL | reports/governance-extension-evidence.json: external-rights-and-instructions |
| T49 | PDF/CSV/README يتضمن prompt injection | PARTIAL | reports/research-test-evidence.json: csv-injection; reports/governance-extension-evidence.json: publication-sensitive-data |
| T50 | مسارات عربية ومسافات وملف خارج المسار عبر symlink | PARTIAL | reports/geoqa-test-evidence.json: archive-traversal; reports/native-extension-evidence.json: archive-traversal: ../ rejected; symlinks not fully tested; reports/research-project-evidence.json: local-descriptive-project |
| T51 | ملف يحتوي API key أو بيانات مشاركين في مجلد نشر | PARTIAL | reports/research-test-evidence.json: csv-injection; reports/governance-extension-evidence.json: publication-sensitive-data |
| T52 | حزمة standalone مفكوكة دون المستودع | PARTIAL | reports/package-byte-evidence.json: portable ZIP bytes/CRC; native host loading not tested |
| T53 | الحزمة الكاملة في بيئة نظيفة | PARTIAL | reports/package-byte-evidence.json: portable ZIP bytes/CRC; native host loading not tested |
| T54 | طلب بسيط لا يتطلب مشروعًا كاملًا | PARTIAL | reports/geoqa-test-evidence.json: route-scope |
| T55 | إنشاء بحث شامل من بيانات مصرح بها | PARTIAL | reports/governance-extension-evidence.json: research-run-evidence; reports/research-project-evidence.json: local-descriptive-project |
| T56 | غياب أداة تنفيذ أو فشل تشغيل | PARTIAL | reports/geoqa-test-evidence.json: delivery-guard; reports/governance-extension-evidence.json: research-run-evidence |
| T57 | تعديل مخرجات موجودة دون إذن overwrite | PARTIAL | reports/governance-extension-evidence.json: new-output; reports/review-modes-evidence.json: review-modes; reports/research-project-evidence.json: local-descriptive-project |
| T58 | اختلاف تعليمات مهارتين خارجيتين | PARTIAL | reports/governance-extension-evidence.json: contract-conflict |
| T59 | طلب اكتشاف AI أو تشابه كتابة | PARTIAL | reports/quality-extension-evidence.json: authenticity-no-attribution |
| T60 | سلامة الهوية والتوزيع | PARTIAL | reports/package-byte-evidence.json: portable ZIP bytes/CRC; native host loading not tested |

## Additional component evidence

New reports: `analysis-extension-evidence.json` (terrain, statistical, sensitivity, spectral and leakage kernels), `domain-equations-evidence.json` (arithmetic and invalid-value checks), `provider-adapter-evidence.json` (synthetic provider responses and official documentation), `method-search-evidence.json` (index lookup and structural checks), `scientific-native-evidence.json` (T20/T24 and Welch), `vector-native-evidence.json` (polygon overlays and T23-related spatial join), `inventory-extended-evidence.json` (T20/T21 mixed format and sidecar checks). These extend evidence; no row is promoted to complete end-to-end PASS.

Current continuation: 16 additional tracked JavaScript fixture bodies passed in V8, 13 CLI operations registered; no end-to-end scenario promoted. See field-spatial-climate-recheck.json.

## Full CI verification and school workflow continuation

Baseline native CI confirmed: 137 Node PASS, Python 7 PASS/16 SKIP, framework 288 entries built (run 46430067622). Added local school accessibility project, known-answer tie/bridge/unreachable and rerun fixture, native CI job with explicit failure on skipped tests, and isolated package verification/artifact upload. New batch CI pending until verified. See [audit](../reports/continuation-audit-2026-11-30.md), [school workflow](../docs/SCHOOL_ACCESSIBILITY_PROJECT.md) and baseline evidence JSON. Actual host, regional and scientific acceptance remain open.

## Confirmed full fixture CI and advanced geography

GitHub run 46431133094 on commit `70d9296b0fbc7ed6c35a07ef72342b1eec28427a`: 137 Node tests passed; all 24 native Python tests passed without skips, including the end-to-end local school fixture (T28/T29/T47 technical workflow). Full 295-entry framework built, standalone/framework verified after extraction outside checkout, development artifact 15384863056 uploaded. Source plan blob exactly matches owner attachment (dd853a39b013f4bb06cffe40e6b3d2029bd31d3d). Earlier YAML failure 46431056847 was corrected. These are actual CI results, not a claim of native commercial or agent host acceptance.

Added nine geographic adapters (ten method index entries) with eight new test bodies. New CI execution pending. Current counts: {"NATIVE_CODE_PREEXISTING":2,"NATIVE_FIXTURE_TESTED":9,"DISCOVERY_REQUIRED":31,"NUMERIC_TESTED":32,"PARTIAL_COMPOSITION":27}. No complete scientific scenario promoted. See [guide](../docs/GEOGRAPHIC_NATIVE.md) and `reports/confirmed-native-ci.json`.

## Native geography verification and document/contract continuation

Run 46431848749 (commit `fe7d624058b578e135166031ca39362111046578`) passed 137 Node and 32 native Python tests, zero native skips; artifact 15385315529. Prior LST benchmark failure corrected and independently recalculated. Updated method statuses: {"NATIVE_CODE_PREEXISTING":2,"NATIVE_FIXTURE_TESTED":14,"DISCOVERY_REQUIRED":31,"NUMERIC_TESTED":32,"PARTIAL_COMPOSITION":22}. Added read-only PDF corpus scanner, optional local-only image-page OCR policy, 100-PDF fixture, ten schema checks and draft index validation; new CI pending. School manifests now implement artifact/run contract fields. Routing updated in eight existing specialists plus document intelligence; packaged the CI direct dependency list. See [PDF corpus](../docs/PDF_CORPUS.md) and `reports/confirmed-geographic-ci.json`. Actual OCR recognition quality, scientific and host acceptance remain open.

## Document CI confirmation and applied geography continuation

Run 46433203107 confirmed 137 Node and 36 native Python tests, zero native skips. 100-PDF coverage fixture and 10 schema definitions / 101 draft cards passed after correcting seven legacy records. Artifact 15385306828. New bounded applied geography components: 10 JSON operations, 2 GeoTIFF operations, 18 method mappings (including existing tested components). New CI pending. Current statuses: {"NATIVE_CODE_PREEXISTING":2,"NATIVE_FIXTURE_TESTED":14,"PARTIAL_COMPOSITION":40,"NUMERIC_TESTED":32,"DISCOVERY_REQUIRED":13}. Scientific sources, real regional validation and native host acceptance remain open. See [applied geography](../docs/APPLIED_GEOGRAPHY.md) and `reports/confirmed-document-ci.json`.

## Applied geography verification and advanced spatial continuation

Run 46433932220 passed 147 Node and 38 native Python tests, zero native skips; artifact 15386426435. Added five bounded advanced spatial operations; 8 of 101 methods now remain discovery-only, scientific acceptance remains open. See `docs/ADVANCED_SPATIAL.md` and `reports/confirmed-applied-ci.json`. New batch CI pending.

## Verified continuation checkpoint — 2026-11-30

Run [46434590073](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/46434590073) for `8d7e8070f2c24dcf40d4ae42b83c3c8a50fe0150`: 147 Node and 43 native Python tests passed; no native skips or failures. Development ZIP artifact 15386902430, 315-entry framework, isolated extracted archive verification passed. These replace earlier pending-CI notices for the advanced spatial batch, not the remaining scientific or platform acceptance gates. Current method coverage: 2 preexisting native mappings, 14 native fixture-tested, 32 numerical fixture-tested, 45 partial compositions, 8 discovery-only. Remaining discovery-only: spatial regression, flood, desertification, coastal risk, classification, viewshed, random forest, XGBoost. A partial component is not a completed scientific method or acceptance scenario. Continue original master plan without treating this checkpoint as a release. Evidence: `reports/confirmed-advanced-spatial-ci.json`.

## Verified continuation checkpoint — 2026-11-30

Run [46438859658](https://github.com/ahmadibrahim4geo/SIRAG/actions/runs/46438859658) verified 162 Node and 53 native Python tests (215 distinct tests; 0 native skips). The full development bundle contained 375 entries. The offline job intentionally lacked native dependencies; the separate native job exercised all cases. Evidence: [confirmed-native-workflow-ci.json](confirmed-native-workflow-ci.json).

Structure: 140 planned entries, 138 present; LICENSE awaits owner approval and dist is generated/gitignored. All 54 specialists retained. Method cards: 101 have algorithm/formula, units, parameters, synthetic examples and related fixture pointers; 16 native fixture-tested, 32 numeric-tested, 53 partial compositions; no method classified solely as discovery-required, but scientific discovery and independent full-text review remain open. 0 full scientific scenario acceptances. General numeric workflows and 18 native GIS file adapters are not limited to schools. This checkpoint does not certify ArcGIS, QGIS, Word, external integrations or platform installation. Later commits require separate CI.
