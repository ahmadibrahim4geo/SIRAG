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

حالتها `NOT_RUN` وفق نطاق الدفعة. الحالات هي `test_02_capability_probe_and_isolated_pro_honesty`، و`test_03_live_arcmap_qgis_python_charts_and_gri10_delivery_with_rerun`، و`test_02_full_integrated_research_gis_review_examiner_docx_pipeline`. تُراجع عند استئناف العمل على البرامج المكتبية.
