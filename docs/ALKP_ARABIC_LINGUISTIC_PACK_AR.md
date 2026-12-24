# حزمة المعرفة اللغوية العربية الموسّعة (SIRAG ALKP V2.0)

## نظرة عامة وحدود الطبقات
تمثل `SIRAG ALKP V2.0` طبقة معرفية وتحليلية اختيارية متخصصة في اللغة العربية والكتابة العلمية والجغرافية، وتُدار عبر 50 بنكًا لغويًا (`AL01..AL50`) منفصلةً بوضوح عن نواة النظام:

1. **SIRAG Core**: المهارات الـ61، الأدوار الـ16، البطاقات الـ128، وأدوات MCP الـ44 — تعمل مستقلة تمامًا عندما يكون `alkp_mode = OFF`.
2. **SIRAG Arabic Linguistic Pack (`sirag-alkp`)**: الإصدار التنفيذي الحالي `2.0-M0` يضم:
   - `218` مصدرًا مرجعيًا مفهرسًا (`sources/source_manifest.json`)
   - `111` درسًا تعليميًا بصيغة 10 أقسام (`lessons/AL01..AL50/`)
   - `558` بطاقة قاعدة ذرية محقّقة (`rules/AL01..AL50.jsonl`)
   - `26` سجلًا للوجوه الجائزة والخلاف النحوي و`5` قرارات مجمعية (`exceptions/`)
   - `368` مثالًا مصنفًا + `4` سيناريوهات سياقية (`36.68%` نسبة الجغرافيا/العلمي across all `30` branches `BR-01..BR-30`)
   - `20` شاهدًا قرآنيًا في قسم التطوير `TANZIL_DEV` فقط (`0` تداخل مع `TANZIL_HELD_OUT_CLASSICAL`)
   - `14` ملف قسم، `30` ملف فرع، `16` دالة وظيفية، و`26` زوج مخاطر دلالية جغرافية (`profiles/`)
   - فهرس SQLite FTS5 محليًا (`indexes/alkp_fts5.sqlite`) غير مضمن في حزم المهارة القياسية، ويُبنى عبر CLI أو أرشيف ALKP الاختياري.
3. **SIRAG Arabic Reference Library**: المدونات الخارجية (`Tanzil` CC BY 3.0، `QAC` GPL-3.0، `UD-PADT` CC BY-NC-SA 4.0، `SadeedDiac-25` NC، إلخ) تبقى خارج المستودع وحزم MIT في `%LOCALAPPDATA%/SIRAG/cache` فقط.

> [!NOTE]
> الأعداد أعلاه هي مخرجات مرحلة الأساس `2.0-M0` المحقّقة فعليًا (تغطية 100% للبنوك الـ50 والفروع الـ30)، بينما تظل مراحل التوسيع الكمي `M1..M4` (`15k..300k` قاعدة) مؤجّلة وموسومة بصدق `PARTIAL` في سجل البوابات حتى بنائها لاحقًا.

## أوضاع التشغيل وميزانيات السياق (§7)
| الوضع | الميزانية التقريبية | الاستخدام المناسب |
|---|---|---|
| `OFF` | `0` | تشغيل SIRAG Core فقط (`status_v14: NOT_RUN`) |
| `LITE` | `1000` | تحقق إملائي ونحوي سريع ومختصر |
| `AUTO` | `2000` | الافتراضي؛ يوازن القواعد والوجوه الجائزة |
| `STANDARD` | `3500` | تدقيق أكاديمي وجغرافي مفصل مع الشواهد |
| `EXPERT` | `8000` | تعليل معمّق، فحص دلالي ومجمعي كامل |

## الاستخدام السريع (CLI / MCP / الواجهة)
```bash
# بناء الفهرس المشتق والتحقق من عدم الانحراف
python -m scripts.alkp.cli index
python scripts/check_derived_indexes.py

# الاسترجاع المحدود بالميزانية
python -m scripts.alkp.cli retrieve --query "الشرط الجازم" --mode STANDARD --budget 1200

# التدقيق السياقي مع قفل النطاق (§8.2 + §8.3)
python -m scripts.alkp.cli audit --text "شهدت المنطقه إنخفاضاً فى منسوب المياه" --contract-json "{\"allowed_operations\":[\"spelling_only\"]}"

# تشغيل معايير التقييم المعزولة عن التطوير (132 حالة)
python -m scripts.alkp.evaluator

# تغليف الأرشيف الاختياري وتثبيته/تحديثه/إزالته محليًا دون المساس بـ Core
python -m scripts.alkp.packager build --out D:\tmp_alkp_dist
python -m scripts.alkp.packager install --archive D:\tmp_alkp_dist\sirag-alkp-dev.zip --sha256 <SHA256>
python -m scripts.alkp.packager remove
```

- **عبر MCP (`scripts/sirag_mcp.mjs`)**: استدعِ `sirag_lookup_knowledge` مع حقل `query.alkp` (`{"query": "...", "mode": "STANDARD"}`).
- **عبر الواجهة (`index.html`)**: افتح قسم **«إعدادات اللغة العربية والكتابة العلمية (ALKP §8.3)»** داخل موجّه الطلبات لتخصيص الأسلوب، مستوى التدخل، التشكيل، سياسة المصطلح، ووضع ALKP، أو تصدير عقد `WritingContract` JSON دون أي نصوص خاصة.
