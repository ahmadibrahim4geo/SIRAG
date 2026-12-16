# تقرير إغلاق المرحلة 15B — حزمة المعرفة اللغوية العربية الموسّعة (`SIRAG ALKP V2.0-M0`)

## 1. نطاق التنفيذ وحالة المستودع
- **نقطة البداية الموثقة**: `HEAD` المحلي [`cc70d9042f3de5c98549ac55a53398c9b6407084`](baseline_inventory.json) مع الحفاظ على تعديلات `P15/LRA` المحلية دون تراجع.
- **حالة النشر**: العمل محلي في بيئة العمل؛ **لم يُنفَّذ أي دفع إلى GitHub أو إنشاء وسم (`tag`) أو نشر إصدار خارجي** بناءً على توجيه المالك.
- **حالة المرحلة**: تأسيس تشغيلي متكامل لمرحلة الأساس (`2.0-M0`) مغطٍ للبنوك الخمسين (`AL01..AL50`) والفروع الجغرافية الثلاثين (`BR-01..BR-30`)؛ تبقى أهداف التوسيع الكمي (`M1..M4`) وبعض المقاييس الإحصائية أو العرضية موسومةً بصدق `PARTIAL` في [مصفوفة البوابات](gate_matrix.json).

## 2. مخرجات البنية والمعرفة المتحققة فعليًا
تُقاس الأعداد التالية بالجرد الفريد الفعلي للملفات المولّدة والمفحوصة آليًا في [سجل الحزمة](../../knowledge/arabic/linguistic-pack/manifest.json):
- **المخططات (`schemas/`)**: `7` مخططات Draft 2020-12 (`rule`, `lesson`, `source`, `example`, `test_case`, `receipt`, `writing_contract`) مع مدقق Python قياسي نقي في [schema_validator.py](../../scripts/alkp/schema_validator.py).
- **المصادر والتراخيص (`sources/`, `licenses/`)**: `218` مصدرًا في [source_manifest.json](../../knowledge/arabic/linguistic-pack/sources/source_manifest.json) (`196` مستوردة من سجل P15 + `22` مصدرًا مضافًا) وتدقيق تراخيص في [license_audit.json](../../knowledge/arabic/linguistic-pack/licenses/license_audit.json) يثبت خلو الحزمة من ملفات `GPL-3.0` أو `CC BY-NC-SA` أو `NC` الخام (`bundled_restricted_corpora_count = 0`).
- **التصنيف والدروس والقواعد (`taxonomy/`, `lessons/`, `rules/`)**: `50` بنكًا (`AL01..AL50`)، و`111` درسًا بصيغة 10 أقسام، و`558` بطاقة قاعدة ذرية محقّقة مع بصمة `content_sha256` فريدة لكل قاعدة (`0` تكرار).
- **الأوجه والخلاف والمجامع والأمثلة (`exceptions/`, `examples/`, `quranic-evidence/`)**:
  - `26` سجلًا للوجوه الجائزة والخلاف النحوي واللغوي + `5` قرارات مجمعية.
  - `368` مثالًا فريدًا (`20` شاهدًا قرآنيًا في `TANZIL_DEV` مع `0` تداخل مع `TANZIL_HELD_OUT_CLASSICAL`، و`234` تراثيًا/معاصرًا، و`114` جغرافيًا/أكاديميًا بنسبة جغرافية/علمية `36.68%` وتغطية `30/30` فرعًا) + `4` سيناريوهات فقرات سياقية.
- **ملفات السياق العلمي والجغرافي (`profiles/`)**: `14` ملف قسم، `30` ملف فرع جغرافي، `16` دالة جمل وظيفية، `26` زوج مخاطر دلالية جغرافية، و`2` ملفان مؤسسيان.
- **الفهرس والمحركات والواجهة**:
  - فهرس SQLite FTS5 محليًا في `knowledge/arabic/linguistic-pack/indexes/alkp_fts5.sqlite` (`rules_fts: 558`, `lessons_fts: 111`, `variants_fts: 26`, `examples_fts: 368`, `drift: 0` عبر [check_derived_indexes.py](../../scripts/check_derived_indexes.py)).
  - محركات [retriever.py](../../scripts/alkp/retriever.py)، [contract.py](../../scripts/alkp/contract.py)، [contextual_auditor.py](../../scripts/alkp/contextual_auditor.py)، [packager.py](../../scripts/alkp/packager.py)، و[evaluator.py](../../scripts/alkp/evaluator.py).
  - تكامل حي مع [lookup.mjs](../../core/knowledge-router/lookup.mjs)، [sirag_mcp.mjs](../../scripts/sirag_mcp.mjs) (مع بقاء عدد الأدوات `41` ثابتًا)، [selective_engine.py](../../scripts/diacritization/selective_engine.py)، و[unified_docx_review.py](../../scripts/unified_docx_review.py).
  - لوحة §8.3 في [index.html](../../index.html) وتحديث [guide.html](../../guide.html) و[ALKP_ARABIC_LINGUISTIC_PACK_AR.md](../../docs/ALKP_ARABIC_LINGUISTIC_PACK_AR.md) و[SKILL.md](../../SKILL.md) و[standalone/SKILL.md](../../standalone/SKILL.md).

## 3. نتائج المعايير والاختبارات بعد التعديل النهائي
- **معايير التقييم المعزولة عن التطوير ([p15b_benchmark_report.json](../../knowledge/arabic/linguistic-pack/reports/p15b_benchmark_report.json))**:
  - `132 / 132` حالة محتجزة منفصلة (`disjoint_from_dev_verified = true`, `dev_overlap_hits = []`).
  - الاسترجاع (`30` استعلامًا، `55` قياس إحماء): `Recall@10 = 1.0000`، `Precision@10 = 0.9833` (`>= 0.95` — إغلاق `G15B-05`)، زمن الاستعلام البارد `11.27 ms`، الدافئ `p50 = 4.852 ms`، و`p95 = 7.125 ms` (ضمن هدف `<= 250 ms`).
  - التصويب والأوجه والحماية: التقاط الأخطاء القطعية `10/10`، التعديل غير الضروري على النصوص السليمة `0/10` (`0.0%`)، الإنذار الكاذب على الأوجه الجائزة والخلاف `0/10` (`0.0%`)، قفل النطاق والحماية `12/12`، الفروع الجغرافية `30/30`، الفقرات السياقية `8/8`، وضوح التعليل وربطه بالمرجع `10/10`، والخصائص التركيبية `12/12`.
- **مقارنة الأداء OFF مقابل ON ([p15b_ablation_off_vs_on.json](../../knowledge/arabic/linguistic-pack/reports/p15b_ablation_off_vs_on.json))**:
  - وضع `OFF`: `status_v14 = NOT_RUN`، `rules_returned = 0`، `tokens_used = 0`، `alkp_source_provenance_count = 0`، زمن التنفيذ `0.229 ms` دون المساس بنواة Core.
  - أوضاع `LITE / AUTO / STANDARD / EXPERT`: استرجاع `3 / 3 / 3 / 3` قواعد خلال `9.54–9.789 ms` مع ربط `3/3` نتائج بمصادر ALKP (`E-T0`).
- **الاختبارات الآلية والتغليف والمتصفح الحي بعد التعديل النهائي**:
  - اختبارات ALKP المتخصصة: Python `13/13 OK` ([test_p15b_alkp.py](../../tests/test_p15b_alkp.py)) بما فيها اختبار متصفح Edge الحي عبر Playwright ([receipt_P15B_20_browser_ui.json](receipt_P15B_20_browser_ui.json): `0` أخطاء، RTL/LTR وBiDi وحفظ/استعادة الإعدادات)، وNode/MCP `5/5 PASS` ([p15b_alkp.test.mjs](../../tests/p15b_alkp.test.mjs)).
  - مجموعات المستودع الكاملة: Node `488/488 PASS` ([run_node_tests.mjs](../../scripts/run_node_tests.mjs))، وPython في مسار التأجيل القياسي `413` اختبارًا بحالة `OK (skipped=20)` مع متغيري التأجيل `SIRAG_VALIDATION_DEFER_DESKTOP_GIS=1` و`SIRAG_VALIDATION_DEFER_WORD_COM=1`؛ وعند التشغيل المباشر بدون تأجيل: `413` اختبارًا (`15` متخطاة لنقص مكتبات اختيارية)، واجتاز اختبار **Word COM** (`test_word_refreshes_repaired_index_after_pagination_changes`) وQGIS، بينما عاد فحص **ArcGIS Pro** المعزول بحالة `BLOCKED` (`test_02_capability_probe_and_isolated_pro_honesty`).
  - التغليف والفحص المعزول: أرشيف `sirag-alkp-dev.zip` الاختياري (`198` ملفًا، `1,265,281` بايت متضمنًا `alkp_fts5.sqlite`) مع تحقق التثبيت والإزالة وحفظ الإعدادات في [receipt_P15B_16_packaging.json](receipt_P15B_16_packaging.json)، وبناء وتحقق الحزم الـ18 في بيئة معزولة، وتحديث ومطابقة الأرشيفات الـ10 المحلية في `plugins/packages/` (`PASS_TRACKED_CANONICAL_BYTES`).
  - تزامن السجل والفهارس: `v10_canonical_registry.mjs --check` بحالة `IN_SYNC` (`4.1.0` / `61` مهارة / `128` منهجية / `41` أداة MCP / `16` دورًا)، وفحص الوثائق (`85` ملفًا) والـWorkflows بحالة `PASS`.

## 4. الفجوات الصريحة والعمل المؤجل (لا ادعاء بالاكتمال الكمي)
1. **حجم التوسيع `M1–M4` (`G15B-13`, `G15B-16`, `P15B-18`, `P15B-22`)**: تحقق الإصدار الحالي تغطية هيكلية ووظيفية على `50/50` بنكًا عند حجم الأساس `M0` (`558` قاعدة، `111` درسًا، `368` مثالًا، `132` حالة تقييم)، ولا يغطي بعد أهداف `15k–300k` قاعدة أو `10k/500k` حالة اختبار.
2. **مسار ArcGIS Pro واختبارات المكتبات الاختيارية (`G15B-12`, `G15B-30`, `G15B-31`, `G15B-33`, `G15B-36`)**: اجتازت لوحة الويب الاختبار الحي بمتصفح Edge Playwright واجتاز Word COM، بينما عاد فحص ArcGIS Pro المعزول بحالة `BLOCKED` وبقي `15` اختبارًا متخطى لعدم تثبيت حزم اختيارية (`netCDF4`/`xgboost`/RAQM)، مع تأجيل التحكيم البشري المستقل (`E-T5`) وأدلة المجلات الخارجية.
3. **بوابات `G15B-01..36` وفق [gate_matrix.json](gate_matrix.json)**: `27 PASS`، `9 PARTIAL`، `0 NOT_RUN` (من أصل `36` بوابة).
