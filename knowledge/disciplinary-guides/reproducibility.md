# Operational reference — master plan §17

Normative owner-authored guidance, reproduced from the project's master plan. Implementation evidence is tracked separately; this is not proof of execution.

## 17. توليد الأدوات وإعادة إنتاج النتائج (Reproducible Research)

عندما يطلب الباحث تنفيذ تحليل GIS أو تسليم أداة، يجب أن يتسلم الخطوات العملية والأداة المستخدمة أو سكربتًا قابلًا للإعادة ضمن نطاق الطلب:

| البيئة | نواتج الأداة |
|---|---|
| ArcGIS Pro | Python Toolbox `.pyt` أو Script Tool أو نموذج ModelBuilder وفق الإصدار |
| ArcMap | Toolbox/Script متوافق مع بيئته القديمة عند الحاجة |
| QGIS | Processing Script أو `.model3` متوافق، مع معرف الخوارزمية |
| Python | Script أو Notebook مع ملف requirements/lock وREADME |
| R | R Script أو Quarto مع حزم وإصدارات |
| Earth Engine | JavaScript/Python Script وفق الوصول المصرح |
| PostGIS/DuckDB | SQL Script ومخطط البيانات |
| GDAL/OGR | أوامر موثقة أو script تشغيل |

- اجعل المعاملات قابلة للتعديل، لا hard-code مسارات جهاز المطور؛ دعم المسارات العربية والمسافات في Windows وغيره، والتحقق من نوع المدخلات وCRS والحجم، ومعالجة الفشل دون تغيير الأصل.
- لكل تشغيل `run_id, method_id, input_checksums, dataset_ids, code_version, environment_versions, parameters, random_seed, start/end, log, output_checksums, validation_results, status`؛ سجل الخطوات الوسيطة اللازمة. لا تسجل كلمات مرور أو tokens. سجل ما قد يجعل التشغيل غير حتمي، وحدود التكرار.
- اختبر الأداة على fixture معلومة الإجابة، ثم على عينة حقيقية مصرح بها، ثم أعد تشغيلها إن أمكن وقارن النتائج. لا تدّع أن سكربت كتبته يعمل قبل تنفيذه. قدم أوامر تشغيل وإعادة إنتاج وطريقة حل أخطاء شائعة.
- استخدم Snakemake أو أدوات سير عمل عند التعقيد، DVC/DataLad لإصدارات البيانات عند الحاجة، Pandera/Frictionless للتحقق، RO-Crate لتغليف الأدلة، Jupyter/Quarto لتوثيق التحليل. لا تجعل هذه تبعيات إلزامية لمهمة بسيطة.
