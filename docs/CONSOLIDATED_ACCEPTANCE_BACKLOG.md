<!-- SIRAG-LIFECYCLE: SUPERSEDED_BY -->
> **Lifecycle Notice (`SUPERSEDED_BY`):** Replaced for active execution by `execution/P14/gap_register.json & execution/P14/CONSOLIDATED_BLOCKERS_MASTER.json`. Earlier backlog superseded by P14 unified status_v14 gap register (0 active BLOCKED_HUMAN).

# Original master plan and four addenda — consolidated acceptance backlog
Baseline 2026-11-30: bae5f3e158d2fc41950ddd9fd8c13f9b4350b51b, GitHub run 46483876017 (188 Node, 101 native Python, offline packages verified). Seven of eight actual LibreOffice footer probes matched; Abjad expected أ vs extracted ا, unresolved. This is a continuation record, not a release or a claim of complete acceptance.
Run `node scripts/acceptance_snapshot.mjs` for current tracked inventory. All 777 requirement rows and 60 scenarios must be individually reviewed; the baseline records are PARTIAL. All 101 scientific methods retain independent acceptance gates. A related fixture does not certify an entire method.
## Prioritized gates
| Plan | Implemented continuation | Still needed |
|---|---|---|
| Master §§4–5 | Existing reference discovery; new record/report/study selection ledger | Live metadata, retractions, full texts, reviewer disagreement, risk of bias, actual synthesis and CSL rendering |
| Master §§6–8 | Arabic rules, local dictionary, exact span and reviewed contextual edits, evidence ledger | Larger Arabic thesis corpus with rights, morphology/GEC evaluation, complex Word edits, verified research prose and peer review |
| Master §§9–10 | Bounded STAC/CMR/HDX clients; local OGC/REST inspection | Actual provider connectivity, sample/licensing/coverage validation, supported formats and national portals |
| Master §§11–13 | New nested GWR and drainage graph morphometry, prior 101 method inventory | MGWR and complete regional model validation, all 53 partial method compositions, remaining advanced analysis and field research |
| Master §§14–17 | Existing native maps, numeric/native workflows | Actual GIS Style Collection, complex maps, ArcPy/PyQGIS/other engines, editable layouts and reproducible tools |
| Master §§18–21 | Registry and documented reference candidates | Per-integration code, license/security review, actual execution where authorized; ethical and scientific acceptance |
| Master §§22–30 | Actual code/CI and seven tracked portable ZIPs | Each requirement/scenario evidence, visual brand assets, owner license, full security/dependency audit, real platform installs and release |
| Academic numbering/indexing addendum | Equation/appendix text block sequences, actual PDF anchor destination/title verification | OMML/math layout, appendix page sections, native refresh and complete automatic extraction/mutation tests, final field and visual acceptance |
| Existing document repair addendum | Existing scoped repair and enhanced PDF check | Missing section/footer infrastructure, complex runs, native protected fields, fully rendered repair cases |
| Interactive advisory addendum | Session and selective edit bridge | Actual multi-turn host research, discovery execution and full structural/scientific edit acceptance |
| Dialogue/style/pagination addendum | Existing style guidance, question and choice ledger, eight footer probes | Abjad rendering mismatch, broader thesis style review, native Word, real dialogue acceptance |
## Evidence reconciliation
Updated 30 previously pending method fixture pointers against actual successful native fixture log from run 46483876017. Related component status retained; no scientific or host acceptance promoted. This only proves named fixtures in that run, not current scientific validation. New continuation tests require their own CI. Do not silently accept a spelling/format difference in rendered labels; researcher or institution may choose another explicit numbering policy, but requested Abjad must remain unverified until actual output is reviewed.

## الإجراءات المؤجّلة لاختبارات التشغيل المحلي

حُفظ الجرد في 5 ديسمبر 2026، استنادًا إلى دفعة 4 ديسمبر 2026. نجحت 475 حالة ولم تفشل أي حالة. تعذّر تنفيذ 17 حالة بسبب متطلبات بيئة الاختبار، وأُجّلت 3 حالات خاصة ببرامج GIS المكتبية. [ملخص الدفعة](../dist/validation/20261204T192223Z-dh0871g3/summary.json) · [سجل Python](../dist/validation/20261204T192223Z-dh0871g3/python.log)

### حالات توقّفت على متطلبات محلية — 17 حالة

| المتطلب الناقص | العدد | الحالات المؤجّلة | الإجراء عند الاستئناف |
|---|---:|---|---|
| `jsonschema` | 7 | `test_method_index_draft_structure`، `test_schema_and_examples`، `test_pipeline_rejects_unknown_and_failed_steps`، `test_terrain_and_landcover`، `test_vector_and_map`، `test_viewshed_geotiff_preserves_scope_and_visibility_classes`، `test_school_project` | إتاحته في بيئة Python المخصّصة للاختبار والتحقق من إمكانية استيراده. |
| `xarray` | 2 | `test_real_mixed_inventory`، `test_netcdf` | إتاحته في بيئة الاختبار وإعادة فحص جرد الملفات وقراءة NetCDF. |
| `scikit-learn` | 1 | `test_rf_classification_and_regression` | التحقق من إمكانية استيراد `sklearn` وتشغيل اختبار الغابة العشوائية. |
| `scikit-learn` و`xgboost` | 4 | `test_geoai_cv`، `test_interpolation_cv`، `test_leakage_and_extrapolation`، `test_xgboost` | التحقق من إمكانية استيراد الحزمتين وتشغيل اختبارات التحقق المكاني وXGBoost. |
| مسار خط عربي صالح على ويندوز | 2 | `test_common_support_and_breaks`، `test_real_gpkg_and_cartography` | ضبط `SIRAG_TEST_ARABIC_FONT` على مسار خط عربي محلي وفحص إخراج الخرائط. |
| مسار الخط العربي ودعم `RAQM` في Pillow | 1 | `test_arabic_choropleth_png` | ضبط مسار الخط والتحقق من `PIL.features.check("raqm")` ثم فحص إخراج PNG العربي. |

كان `SIRAG_TEST_ARABIC_FONT` غير مضبوط، فبحثت الاختبارات عن خط DejaVu Sans في مسار لينكس الافتراضي. وأعاد فحص Pillow لدعم `RAQM` القيمة `False` على المضيف. حالة الحالات أعلاه `BLOCKED` إلى حين توفر متطلباتها. عند الاستئناف، تُعاد الدفعة الموحّدة ويُحفظ سجل تشغيل جديد للتحقق من كل حالة.

### اختبارات برامج GIS المكتبية المؤجّلة — 3 حالات

حالتها `NOT_RUN` وفق نطاق الدفعة التاريخية المذكورة أعلاه. الحالات هي `test_02_capability_probe_and_isolated_pro_honesty`، و`test_03_live_arcmap_qgis_python_charts_and_gri10_delivery_with_rerun`، و`test_02_full_integrated_research_gis_review_examiner_docx_pipeline`.

## إغلاق المتأخرات وتنفيذ الحالات المؤجّلة — 6 ديسمبر 2026 (`v4.1.0`)

1. **تنفيذ الحالات المؤجّلة على البيئات المثبتة محليًا (14 من 20 حالة `PASS` بلا تخطٍ):**
   - عبر بيئة `arcgispro-py3` مع `SIRAG_TEST_ARABIC_FONT=C:\Windows\Fonts\DejaVuSans.ttf`: اجتازت **`16/16`** اختباراً وشملت جميع حالات `jsonschema` (`7`)، و`xarray`/`netCDF4` (`2`)، وخرائط الخط العربي المتوافق (`2`: `test_common_support_and_breaks` و`test_real_gpkg_and_cartography`) دون أخطاء. *(ملاحظة تشخيصية: فشل خط `Amiri-Regular.ttf` لغياب محرف السهم `↑ U+2191` في جدول `map_native.py`، بينما اجتاز `C:\Windows\Fonts\DejaVuSans.ttf` جميع الاختبارات).*
   - عبر بيئة Python الافتراضية مع `SIRAG_VALIDATION_DEFER_DESKTOP_GIS=0` و`SIRAG_VALIDATION_DEFER_WORD_COM=0` و`DejaVuSans.ttf`: اجتازت **`24/24`** حالة شملت الاختبارات المكتبية الـ`3` (`ArcMap 10.8`, `QGIS 4.2.3`, `ArcGIS Pro 3.13.7` probe)، بالإضافة إلى `Word 16.0 COM`، و`EPA SWMM 5.2.4`، والتصدير التحريري `.qpt` لـ `QGIS`.
2. **الحالات المتبقية المعتمدة على حزم غير مثبتة محليًا (`6` من `20` — `BLOCKED_HOST_DEPENDENCY`):**
   - `scikit-learn` (`1`): `test_rf_classification_and_regression` (تُشغّل في بيئة CI `native-fixtures` عبر `requirements-ci.txt` ولا تُثبت قسريًا على مضيف المستخدم).
   - `scikit-learn` + `xgboost` (`4`): `test_geoai_cv`، `test_interpolation_cv`، `test_leakage_and_extrapolation`، `test_xgboost` (تُشغّل في `native-fixtures` على CI).
   - `Pillow RAQM` (`1`): `test_arabic_choropleth_png` (`PIL.features.check("raqm") == False` على المضيف المحلي).
3. **إغلاق فجوات الكود والمعرفة والمصادر من بنود §4–17:**
   - **GeoLex `§4.3` و`§11.1`:** استكمال جميع المصطلحات المفقودة وتوليد `20,263` مفهومًا و`134` اختصارًا و`2,296` مدخلاً في المسرد و`19` محور فهرسة.
   - **المراجعة المنهجية والبيبليوجرافيا (`systematic_review_flow.mjs`, `references.mjs`):** إضافة حساب اتفاق المحكمين ثنائي المُقيّمين (`computeReviewerAgreement` / `Cohen's kappa`)، وتدقيق مخاطر التحيز النطاقية (`auditRiskOfBias`: `RoB 2`, `ROBINS-I`, `NOS`, `QUADAS-2`)، وتوليد المراجع المنسقة (`renderCslBibliography`: `apa`, `chicago`, `ieee`, `arabic_academic`).
   - **قوالب تخطيط GIS التحريرية (`qgis_adapter.py`):** دعم حفظ قوالب تخطيط الطباعة التحريرية `.qpt` (`saveAsTemplate`) بجانب `.qgz` و`.qml`، وتم التحقق من إنتاجه حيًا على `QGIS 4.2.3`.
   - **قيود ما زالت معلقة خارج النطاق الآلي:** القبول البشري المستقل (`20,000` Gold واعتماد الخبراء `E5` عبر `128` منهجية)، ومطابقة قوائم `STROBE/PRISMA` على دراسات فعلية منشورة بالاعتماد البشري، ومراجعة أمان كل أداة خارجية مرجعية (`185` سجلًا في `integrations/registry.json`).
