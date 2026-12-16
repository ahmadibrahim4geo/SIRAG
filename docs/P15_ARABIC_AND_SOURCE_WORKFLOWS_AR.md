# التشكيل والتحقق من المصادر في المرحلة 15

## التشكيل والاقتباس القرآني

- يستخدم `D3` و`D4` أوزانًا صرفية مقيدة بشواهد معجمية محلية. يحتفظ `D5` و`D5_FULL` بوظيفتيهما في ضبط أواخر الكلمات. يعيد `D4` مواضع الامتناع حين تغيب القرينة.
- يحمي المحرك الأقواس القرآنية والاقتباسات المكتشفة بعد عبارات العزو المحددة. يعرض المدقق اختلاف الحروف أو الحركات أو الإحالة للمراجعة، ويعيد `TANZIL_CACHE_UNAVAILABLE` إذا غاب المرجع المسجّل. تبقى المقاطع الجزئية والقراءات أو الرسوم غير المطابقة لنسخة Tanzil Simple قيد المراجعة.
- يدعم المدقق الإحالات بأسماء السور وأرقامها ومدى الآيات المتصلة داخل السورة. اسم السورة غير المعروف والمدى غير المطابق والمقتطف المطابق لآية مستقلة تُعرض للمراجعة مع بقاء الاقتباس كما كتب. يعيد `python -m scripts.evaluate_p15_quran --out <new-output-dir> --surah-metadata <tanzil-metadata-xml>` قياس أسماء السور والمدى باستخدام مرجع النص المسجّل. أنشئ مجلد الإخراج محليًا قبل التشغيل. [إيصال التدقيق](../execution/P15/receipt_quran_named_ranges.json)
- سجّل نسخة Tanzil باستخدام `python -m scripts.quran_reference.quran_reference register`. يطابق المدقق بصمة SHA-256 قبل القراءة. احفظ النسخة خارج المشروع مع إشعار الترخيص والإسناد إلى [مشروع Tanzil](https://tanzil.net/docs/Text_License).
- يتيح `sirag_review_manuscript` فحص `diacritization` في DOCX مع `diacritization_mode` و`diacritization_backend`. يضبط `red-corrected-copy` الاقتراحات المختارة في نسخة جديدة ويضيف تعليقات Word على الكلمات المعتمدة. يحتاج التطبيق إلى موافقة الكتابة والتعديل وبصمة المستند الذي جرت مراجعته. تبقى الكلمات الموزعة على أكثر من جزء نصي والحواشي المحمية في نطاق المراجعة اليدوية. [إيصال Word](../execution/P15/receipt_p15_word_diacritization_review.json)

```powershell
python -m scripts.diacritization.cli --mode D4 --text "توزيع أحجام الأحواض"
python -m scripts.diacritization.cli --mode D4 --backend hybrid_neural_guarded --text "توزيع أحجام الأحواض"
```

يتطلب الخيار الثاني ONNX Runtime ومتغير المضيف `SIRAG_DIA_ONNX_MANIFEST` بقيمة مسار محلي مطلق لبيان JSON. تحدد جميع الصيغ `format` و`license` و`min_probability` و`min_margin`. تبقى الأوزان وملفات المفردات في مجلد البيان المحلي. يطابق المحوّل SHA-256 ويختار `CPUExecutionProvider` ويستبعد النصوص المحمية من مدخل النموذج. يسجل `backend_receipt` سبب الرجوع إلى القواعد عند غياب النموذج أو خلل العقد.

| `format` | حقول الملفات الإضافية | حالة التشغيل المحلي |
|---|---|---|
| `catt-encoder-only-stitched-v2` | `model_file` و`sha256` | CATT EO INT8 مجمّع، تشغيل حي |
| `libtashkeel-hints-v1` | `model_file` و`sha256` و`vocab_file` و`vocab_sha256` | libtashkeel، تشغيل حي |
| `rawi-v2-vocab-v1` | `model_file` و`sha256` و`vocab_file` و`vocab_sha256` | Rawi v2 INT8، تشغيل حي |
| `catt-encoder-only-v2` | `encoder_file` و`encoder_sha256` و`decoder_file` و`decoder_sha256` | عقد الرسمين، لم يُشغّل الرسمان الرسميان |
| `sirag-codepoint-diacritizer-v1` | `model_file` و`sha256` و`classes` التي تشمل السلسلة الفارغة | عقد `codepoints` بقيم `int64` وشكل `[1,N]` ومخرج `probabilities` بشكل `[1,N,C]` |

تشغّل أداة القياس المحلية `python -m scripts.evaluate_p15_aud03` بالقيم `--cache` و`--model-manifest` و`--tanzil-split` و`--out`. يتضمن الكاش ملفي SadeedDiac-25 وWikiNews-2024 وبيان `audit_inputs.json` بالبصمات والحقوق كما في قسم `source_inputs` من الإيصال. يقرأ القياس نسخة Tanzil المسجّلة ويكتب المجاميع فقط في ملف جديد. استخدم التشغيل حدود ثقة ثابتة `0.50` وفارقًا `0.03` لكل النماذج. تتطلب معايرة العتبات مجموعة تطوير منفصلة. [النتائج وحدود الاستقلال](../execution/P15/P15_FINAL_REPORT_AR.md)

يتطلب `--frozen-manifest` بيانات محجوزة تشمل `geography` و`hydrology` و`remote-sensing` و`science` و`medicine` و`engineering` و`humanities`. يثبت تدقيق `training_overlap_audit` بصمتي النموذج والقسم في `model_sha256` و`heldout_sha256`، وعدد الحالات المفحوصة في `checked_cases` وحالتي `overlap_cases` و`unresolved_cases`، واكتمال جرد المصادر في `training_inventory_complete` وقائمة `training_sources` التي تسجل معرّفًا فريدًا وبصمةً لكل مصدر. يُراجع مضمون التدقيق ومصادره على نحو مستقل قبل قبول أي بوابة. [إيصال جاهزية المدخلات](../execution/P15/receipt_aud03_input_readiness.json)

يمكن إعادة قياس `B3` بالأمر `python -m scripts.evaluate_p15_padt --conllu <registered-padt-test> --sha256 <registered-sha256> --out <new-json>`. يتحقق الأمر من البصمة وحجم قسم الاختبار، ويكتب مجاميع الأوسمة والحركات وأزواج العلاقات للكلمات المؤهلة. بقيت بيانات PADT خارج الحزمة، ويظل قبول الدقة والتغطية على النص الأكاديمي مرتبطًا بعينته المستقلة. [إيصال PADT](../execution/P15/receipt_p15_padt_b3.json)

## استعلامات المعرفة

استخدم `sirag_lookup_knowledge` بواحد من الاستعلامات التالية للبدء بالملاحق. النتائج تعرض رابط المصدر ورقم سطره في الخطة والطريقة المقترحة للوصول. يشير `PLAN_METADATA` إلى بيانات الخطة، وتظل الإتاحة وحقوق الكتاب أو المقال بحاجة إلى دليل على مستوى المادة.

| تريد الوصول إلى | `query.source_inventory` |
|---|---|
| أهم المكتبات العربية والتراثية في الملحق أ | `{"appendix":"A","section":2,"plan_class":"A"}` |
| أقسام الشاملة أو قسم بعينه | `{"kind":"shamela_section","text":"الجغرافيا"}` |
| الإصدارات الفرنسية في مجموعة الملحق ب المخصصة للفرنسية | `{"appendix":"B","language":"fr"}` |
| مصادر الملحق ب التي لها مدخل في أداة موجودة | `{"appendix":"B","configured_route_only":true}` |
| مرشحو الدوريات في مجال محدد | `{"appendix":"C","kind":"journal_or_platform","text":"المياه"}` |
| المستودعات الجامعية وأدوات اكتشاف الرسائل | `{"appendix":"C","kind":"etd_or_discovery"}` |

يتيح `offset` متابعة الصفحات حسب `next_offset`، ويتيح `kind: "entry"` إظهار الإدراج الفردي بدل تجميعه تحت معرّف المصدر. تبقى الأولوية اللغوية وصفًا من القسم في الخطة. ويتضمن `configured_routes` مدخل MCP ونوع الوصول المقصود، فتظهر أدوات البحث في بيانات الفهرس منفصلة عن استخراج النص بحقوقه. [سجل الملاحق](../knowledge/academic-sources/mos_source_crosswalk.json)
- `sirag_lookup_knowledge` مع `query.shamela` يحتاج ملف JSONL محليًا أو لقطة SQLite بجدول `shamela_passages(record_json TEXT)`، و`read_approved: true`، وعقد V10 يسمح بقراءة مسار الملف الخاص وتشغيل الأداة. يحدد المشرف مسار التصدير خارج Git وفق [عقد الاستعلام](../core/contracts/shamela-query.schema.json).
- يحتاج كل سجل للشاملة إلى `book_id` و`title` و`author` و`edition` و`part` و`page` و`track`. البحث في المتن يحتاج `rights.local_text_search` و`rights.terms_url` و`rights.license`. إرجاع مقتطف يحتاج حدًا صريحًا في `rights.excerpt_max_chars`. يعتمد فرز الضبط على مراجعة العينة في التصدير، ويستبعد `S0` من مسار الضبط. يحتفظ الموضع التاريخي باسم الضبط ومحدّد طبعة الكتاب والجزء والصفحة.
- `sirag_discover_literature` مع `work_type: dissertation` يبحث في فهرس OpenAlex بعد إذن البحث العلني. يحمل الناتج روابط مرشحة إلى المستودعات ويترك الدرجة العلمية وتحقق نسخة الإيداع مفتوحين حتى قراءة السجل المؤسسي.
- `sirag_lookup_knowledge` مع `query.europe_pmc` يقبل `pmcid` و`approve_public_read: true` و`quote` اختياريًا. يسترجع JATS من نقطة Europe PMC الرسمية، ويقارن هوية المقال، ويعيد محدد XML مرتبطًا ببصمة الملف للمقطع الذي يطابق الاقتباس. البحث عن الاقتباس ينفّذ محليًا. يظل `claim_support: NOT_CHECKED` حتى مراجعة الدعم العلمي.

- يدعم `sirag_lookup_knowledge` الاستعلام `query.copernicus_oai` عبر نقطة Copernicus الرسمية. مرّر معرّف `identifier` لسجل مفرد و`doi` و`approve_public_read: true`. يتحقق المسار من معرّف سجل OAI وDOI والترخيص داخل XML، ويربط المقاطع بمحدد XPath ومساحات الأسماء وبصمة الاستجابة. يبقى دعم الادعاء بحاجة إلى مراجعة سياقية. [توثيق الناشر](https://publications.copernicus.org/services/xml_harvesting_and_oai-pmh.html)

## تدقيق المراجع المرقمة في DOCX

حدّد فئة `citation` في `sirag_review_manuscript` مع وضع `audit` ونطاق المستند الكامل. يعرض `manuscript_citation_graph` مرشحات الاستشهاد الرقمي الصريح مثل `[١–٣]` والمؤلف–السنة، ويربطها بمدخلات قائمة المراجع المقروءة. يسجل الرسم الأرقام المفقودة والمكررة، ومواقع المتن والجداول والحواشي والتعليقات، وأنواع حقول Word وزوتيرو وEndNote وMendeley القابلة للتعرف من تعليماتها. تظل محتويات حقول المديرين محفوظة في مواضعها. يطابق تدقيق حقول Word من نوع CITATION الوسم الأول وأي وسوم إضافية من خيار ضم المصادر مع قوائم المصادر المضمنة في DOCX. يعيد الحقل `embedded_source_links` موضع كل مصدر وحالة الرابط. [إيصال التجربة في Word](../execution/P15/receipt_p15_batched_term_search_citation.json)

ينشئ `comments-only` أو `annotated-full-copy` تعليق Word في نسخة جديدة لحالة الربط غير المحسومة التي لها مدى نصي آمن في المتن. يحتفظ التقرير بموضع المصدر وموضع النسخة ورقم التعليق ويذكر مواضع القصص الأخرى التي تحتاج مراجعة. استخدم `finding_ids` مع `expected_sha256` لاختيار ملاحظات محددة. يطابق مسار القراءة فقط DOI من حقول Zotero وEndNote وحقول CSL المدعومة مع DOI الظاهر في قائمة المراجع داخل المستند. يعرض موضع المرشح أو التكرار أو الغياب. تبقى استبدالات المراجع والحقول خاضعة لقرار مستقل. يلزم توسيع القراءة الأصلية إلى المستندات المركبة ومديري المراجع الآخرين.

يقبل وضع `audit` مع فئة `citation` وحدها Markdown أو PDF نصيًا. يخرج موضع المصدر بوصفه إزاحة في Markdown أو رقم فهرس الصفحة ومعرّفات السطور وصندوقها الهندسي في PDF. تبقى الصفحة المطبوعة بحاجة إلى دليل من المستند. تسجّل أجزاء السطور المختلطة الملتبسة ضمن `layout_review_candidates`. يعتمد كشف المراجع في الصيغ النصية على ظهور عنوان قائمة المراجع بصورة واضحة.

## البحث المحلي وتوثيق الأدلة

- يبني `scripts/academic_source_index.py --index <sqlite> --authorized-jsonl <file>` فهرسًا محليًا على دفعات من سجلات `work` و`edition` و`passage`، ويحفظ وضع الاستئناف حسب بصمة ملف الإدخال. يحتاج فهرسة متن المقطع إذن `local_index` وإيصال ترخيص على مستوى الطبعة، وتنتج تغييرات الحقوق علامة إعادة مراجعة للبطاقة. تتطلب عمليات الوصول عبر MCP عقد V10 وإذن مسار، وتبقى بيانات المخطوطات داخل البيئة المحلية.
- يُرسل تعديل حقوق طبعة موجودة مع `previous_rights_sha256` المطابق للبصمة الحالية التي تعيدها مقارنة الطبعة المصرح بها. يقبل `review_due` موعدًا اختياريًا بصيغة ISO 8601 مع توقيت UTC أو إزاحة صريحة. تمنع الفهرسة والاسترجاع بعد الموعد وتُزال النصوص من الفهرس عند تطبيق قرار المنع. تحتاج إعادة الفهرسة إلى إذن حديث وإدخال النص صراحة. [إيصال دورة الحقوق](../execution/P15/receipt_p15_source_rights_lifecycle.json)
- استخدم `query.academic_index` في `sirag_lookup_knowledge` أو `local_index` في `sirag_discover_literature` للبحث في فهرس مصرح به. يفرق الفهرس بين عناوين الأعمال والطبعات والنصوص، ويحسب التغطية من المقامات المحلية الفعلية فقط. تقبل الاستعلامات بدائل متعددة اللغات مرفقة من المستخدم أو من معجم تمت مراجعته. يقبل سجل العمل `alternate_titles` للفهرسة الدائمة. يحتوي كل بديل على عنوان ولغة ومحدد للمصدر ونوع أصل مقبول. يعيد البحث العمل مرة واحدة مع لغة العنوان البديل وأصله. تستفيد الفهارس القائمة من أول تشغيل استيراد بعد التحديث. [إيصال البحث](../execution/P15/receipt_p15_batched_term_search_citation.json)
- استخدم `query.academic_fulltext` لجرد مقاطع من PDF نصي وHTML وEPUB وXML/JATS/TEI على الجهاز. يربط كل موضع بمعرّف العمل والطبعة والنسخة الرقمية وبصمتها. فهرس صفحة PDF يبدأ من الصفر ويظهر منفصلًا عن تسمية PDF وعن رقم الصفحة المطبوع. يعرض المسار نتيجة استخراج ويؤجل اعتماد ترتيب القراءة وOCR والجداول المعقدة.
- يقبل `sirag_translate_audit` حقل `geolex_concept_ids` لإدخال المصطلحات المرخصة والمراجعة في تدقيق الزوج اللغوي. يسجل مصدر كل مصطلح، ويعرض الحالات التي لا يثبت لها زوج مؤهل، مع أولوية القاموس المعتمد للمشروع.
- يضيف `sirag_verify_reference` بطاقة الفهرسة عند تمرير `spec.options.card_contexts`. ويعيد `sirag_verify_claim_support` قراءة الاقتباس محليًا عند تمرير `spec.local_evidence` ويربط الموضع بإيصال مراجعة السياق وإيصال حالة النشر. تظل الهوية والموضع والدعم الدلالي محاور منفصلة.
- يستخدم `sirag_audit_academic_evidence` الحقل `spec.study_evidence` لجرد مواضع تصميم الدراسة والقياس والانحياز والقيود وحالة النشر في النسخة نفسها. يعرض اسم أداة التقييم الملائمة عند وجود مسار محدد، وتظل نتيجة التقييم المنهجي محسوبة من المراجعة الفعلية لاحقًا.
- يقبل `sirag_export_references` طلب `csl_request` مع `style_id` و`locale` ومجموعات الاستشهاد وترتيب الحواشي. يختار المضيف بيانًا خارجيًا محليًا عبر `SIRAG_CSL_PROFILE` يحتوي `engine_version` و`styles` و`locales`. يحتاج كل أصل `file` و`sha256` و`provenance` و`license`، ويحتاج المحرك المحلي إلى `citeproc` وملف `en-US` ضمن الـlocale. بقيت واجهة التصدير السابقة متاحة. يعيد خيار `include_roundtrip_sidecar` بيانات الحقول التي يتعذر تمثيلها في بعض الصيغ مع بصمة لاسترجاعها لاحقًا. [واجهة citeproc-js](https://citeproc-js.readthedocs.io/en/latest/running.html)
- يعيد التحقق الدفعي عبر `sirag_verify_reference` سجل `publication` عند نجاح تحقق هوية DOI عبر Crossref. يسجل وقت الاستعلام والإشارات وحدود تغطيتها. يتيح `options.publisher_notices` إرفاق إشعار عُثر عليه أثناء مراجعة الناشر. لكل سجل `doi` و`source_url` عبر HTTPS و`checked_at` و`source_sha256`. يطابق المسار الإشعار مع DOI المعتمد ويطلب المراجعة. مرّر حالة نتيجة التحقق في `publication_status` عند التصدير العادي حتى تُستبعد الإحالات معلقة المراجعة. [إيصال العينة](../execution/P15/receipt_p15_study_and_publication.json)

## تحضير جولة قبول المرحلة

يقرأ `scripts/probe_p15_appendix_sources.py` نقاط الوصول العامة من سجل الملاحق في دفعة محدودة. يكتب فحصًا منفصلًا لبيانات الصفحة وبصمة الجزء المقروء ورموز الرفض أو التحويل. يتيح `--retry-transient` محاولة إضافية للأعطال المؤقتة. تعرض `endpoint_check` الحالة لكل إدراج عند استعمال `include_review` ضمن صلاحية المصدر الحالية. حقول الترخيص على الصفحة مؤشرات مساعدة، ويُراجَع ترخيص النسخة الموثقة قبل استيعاب مادة بعينها.



يقبل `sirag_lookup_knowledge` الاستعلام `query.plos_jats` مع DOI لمقالة في PLOS ONE أو PLOS Climate أو PLOS Water ومع `approve_public_read: true`. يطابق ملف الناشر مع DOI ويقرأ ترخيص المادة ويعيد موضع المقطع وبصمة النسخة. يبقى دعم الادعاء بحاجة إلى مراجعة سياقية. [توثيق الناشر](https://api.plos.org/text-and-data-mining.html)

لتدقيق التداخل قبل الاستدلال استخدم `python -m scripts.evaluate_p15_aud03 --audit-training-overlap MANIFEST --out NEW_JSON`. يقيّد البيان النسخة ببصمة النموذج وبصمات ملفات التقييم والتدريب وحقوق الاستعمال المحلي. يحتوي سجل التدريب على `text` ومعرّفات العمل والمؤلف والطبعة وعائلة المصدر عند توفرها. يفحص المسار التطابق النصي والتشابه بين المقاطع ومعرّفات المصدر. يُثبت الناتج نطاق الملفات التي فُحصت ويترك اكتمال التدريب بحاجة إلى تدقيق مرتبط بالنموذج. يعرض استعلام مخزون المصادر مع `query.source_inventory.include_review: true` دليل كل إدراج مختار ومحدد موضعه وحالة حقوقه ضمن نطاق المصدر المسموح. يمكن إنشاء مراجعة الملاحق من سجل الخطة بخياري `--review-out` و`--observations` في `scripts/build_p15_source_inventory.py`.

يفحص `python scripts/p15_acceptance.py --audit-traceability` روابط كل حزمة وبوابة ومؤشر وملفات الأدلة وتماسك سجل المصادر. أضف `--master-plan <path>` لمطابقة بصمة الخطة الأصلية إن توفرت. تظهر نتيجة اتساق منفصلة عن نتائج بوابات القبول.

يربط [بيان القبول](../execution/P15/acceptance_plan.json) الحزم والبوابات بمواضعها في الخطة ومسارات التنفيذ ونوع الدليل المطلوب. `python scripts/p15_acceptance.py --list` يعرض المسارات. `--run-local <new-output-dir>` يجمع أوامر التحقق المحلية في جولة واحدة ويحفظ سجلاتها. يستخدم التجميع النهائي `--receipts <json-list> --revision <sha> --stage pre-push|final --out <new-file>` بالإصدار نفسه ومقامات القياس وبصمات أدلة جديدة. تحتاج اختبارات Word والمصادر الحية والبيانات المستقلة إلى أدلتها الخاصة. [مصفوفة التتبّع](../execution/P15/traceability_matrix.json)

يقبل مقيّم ONNX `--frozen-manifest` بدل الكاش التشخيصي. يثبت البيان ملفات التطوير والعينات المحجوزة بصيغة JSONL ويحتاج لكل حالة `input` و`references` و`work_id` و`author_id` و`edition_id` و`source_family_id` و`discipline`. يستخدم `--calibrate` بيانات التطوير فقط، ويطابق القياس اللاحق النموذج والعتبات مع إيصال المعايرة. تتطلب العينات المحجوزة إيصال تدقيق التداخل، وتتطلب العينة الكلاسيكية إيصال محاذاة QAC منفصلًا.
