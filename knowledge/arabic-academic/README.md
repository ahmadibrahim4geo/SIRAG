# SIRAG Shared Academic Knowledge Core (`knowledge/arabic-academic/`)

هذا الدليل والمجلد يمثّلان طبقة المعرفة الأكاديمية المشتركة في **سِرَاج (SIRAG)** وفق الخطة المتكاملة V4.1 (§1.1, §7–§15).

## الطبقات المعزولة للمعرفة
1. **المعرفة الأكاديمية العامة (`Global Academic Knowledge`):** قواعد الفصحى والنحو والصرف والإملاء والبلاغة العلمية، ومعايير الإسناد والتحوط، وبنك العبارات والأخطاء والمضادات؛ كل وحدة مرتبطة بمصدر وموضع واختبار.
2. **المعرفة التخصصية (`Disciplinary Knowledge`):** مصطلحات الجغرافيا الطبيعية والبشرية والجيوماتكس والبيئة والمناخ والتخطيط، ونماذج الأقسام والفقرات والوثائق والخرائط (`knowledge/geospatial-research/`).
3. **الملف التكيفي الخاص بالباحث (`Researcher Adaptive Profile`):** مخزن محلي معزول خاص بالباحث بموافقته (`persist_preferences`)، لا يغيّر القواعد العامة أبدًا وقابل للتصدير والحذف.
4. **سياق المشروع البحثي (`Research Project Context`):** نوع الوثيقة، الدليل المؤسسي، المخطط المعتمد، المصادر، القرارات، والجولات — معزول بالنسخة والبصمة (`SHA-256`).

## عقد الاسترجاع (`AcademicKnowledgeQuery`)
يستدعى عبر `node scripts/sirag.mjs knowledgeLookup` أو `knowledgeQuery`، وعبر أداة MCP المسماة `sirag_lookup_knowledge`. يحدد الاستعلام لغة الإرشاد، والوظيفة المطلوبة (`rhetorical_function`)، ومعرّفات المصادر المسموح بها (`permitted_source_ids`). تقيّد بعض البطاقات بقسم (`section`) أو بتصميم دراسة محدد (`research_design`). تعيد نتيجة `reference_guidance` موضع القراءة وحالة الحقوق ومثالًا أصليًا وحالة مضادة مع `auto_apply: false`.

```json
{"query_id":"methods-review","language":"ar-EG","rhetorical_function":"report-methods","section":"methods","research_design":"cross-sectional","permitted_source_ids":["WR11"]}
```

| سياق الطلب | `rhetorical_function` | أمثلة لمعرّفات المصادر |
|---|---|---|
| ضبط كلمة أو علم ملتبس النطق | `disambiguate-pronunciation` | `B07` |
| مراجعة الإسناد والإعراب | `review-syntax` | `B05` |
| مراجعة رسم همزة الوصل | `review-orthography` | `AR17` |
| تركيب الأدبيات في مراجعة أو إطار نظري | `synthesize-literature` | `AR18`, `XWR02` |
| موازنة صياغة الادعاء مع الأدلة | `calibrate-claim` | `WR06` للعربية، `WR02` للإنجليزية |
| وصف منهج الدراسة المقطعية أو المراجعة المنهجية | `report-methods` | `WR11` مع `cross-sectional`، و`WR12` مع `systematic-review` |
| فحص حالة نشر المرجع | `verify-publication-status` | `XWR11` |
| التحقق من ترتيب المحاور أو نوع التحويل | `verify-coordinate-order`, `select-crs-operation` | `GRS-11`, `GRS-14` |
| مراجعة الخلايا المفقودة وأصل بيانات STAC | `review-raster-nodata`, `verify-stac-asset` | `GRS-16`, `XGIS04` |

## هيكل المجلد
- `sources/`: سجل المصادر الموحد (`source-registry.json`), سجل التراخيص (`license-manifest.json`), أدلة القراءة (`reading-guides.md`), وسجل الاستخلاص (`extraction-ledger.jsonl`).
- `grammar/`: قواعد النحو والصرف والإملاء السياقية وسياسة الخلاف النحوي.
- `lexicon/`: التلازمات اللفظية والأوجه الجائزة ومعاجم التخصص (`terminology/`).
- `rhetoric/`: الوظائف البلاغية وقواعد قوة الادعاء والتحوط العلمي.
- `phrasebank/`: بنك العبارات العربية الأصيل (65+ وظيفة، صيغ أصلية متعددة، محاذير، شروط).
- `examples/`: بنك الأخطاء والصواب والحالات المضادة والمحمية (`E01–E80`, `X01–X40`).
- `model-bank/`: نماذج الأقسام والفقرات (`M01–M28`) والوثائق (`DOC01–DOC12`) وأدلة الإخراج.
  - يحتوي [فهرس النماذج الأكاديمية](model-bank/research-model-index.json) على بيانات الأعمال واستعلامات اكتشافها. وتوثّق [بطاقات القراءة](model-bank/research-model-readings.json) المقاطع التي فُحصت، وما يمكن الاستفادة منه، وحدود التعميم ومثالًا أصليًا وحالة مضادة. استخدم `bibliographic_id` للربط بينهما.
- `terminology/`: المصطلحات المفاهيمية والتخصصية (`250+` مدخلًا) وأوجه المؤسسات.
- `profiles/`: مخطط الملف الأسلوبي التكيفي (`academic-style-schema.json`).
- `protocols/`: بروتوكولات الاستشارة، مناقشة الرسائل، التعلم، والاستناد.
- `evaluation/`: المعايير والمجموعات الذهبية والمجمدة المنفصلة (`>=300` جملة جغرافية).
