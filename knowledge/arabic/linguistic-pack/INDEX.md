# حزمة المعرفة اللغوية العربية الموسّعة (SIRAG ALKP V2.0)

- **المعرّف**: `sirag-alkp`
- **الإصدار التشغيلي الحالي**: `2.0-M0` (مرحلة الأساس التنفيذية — تغطية كاملة لـ 50 بنكًا `AL01..AL50` و30 فرعًا جغرافيًا مع توثيق صريح للفجوات الكمية نحو أحجام `M1..M4`)
- **النطاق**: حزمة لغوية عربية اختيارية بالكامل (`OFF / AUTO / LITE / STANDARD / EXPERT`) تفصل بين أصول SIRAG الأصلية (`MIT`) والمراجع الخارجية المرخّصة في الذاكرة المؤقتة المحلية فقط.

## البنية والمحتويات المعتمدة
- [manifest.json](manifest.json) — سجل المكوّنات، البصمات، والإحصاءات الحقيقية المولّدة آليًا.
- [taxonomy/al01_al50.json](taxonomy/al01_al50.json) — 50 بنكًا لغويًا (`AL01..AL50`) بسياسة المالك الوحيد لكل قاعدة.
- [taxonomy/dependency_graph.json](taxonomy/dependency_graph.json) — رسم الاعتماديات بين البنوك.
- [taxonomy/coverage_matrix.json](taxonomy/coverage_matrix.json) — مصفوفة تغطية الفروع الجغرافية (`BR-01..BR-30`) وأنواع النصوص.
- [lessons/lessons_index.jsonl](lessons/lessons_index.jsonl) — 111 درسًا مستقلاً بصيغة 10 أقسام موزعة على `AL01..AL50`.
- [rules/](rules/) — 558 بطاقة قاعدة ذرية محققة ضد [schemas/rule.schema.json](schemas/rule.schema.json).
- [exceptions/permissible_variants_and_disputes.jsonl](exceptions/permissible_variants_and_disputes.jsonl) — 26 سجلًا للوجوه الجائزة والخلاف النحوي واللغوي.
- [exceptions/academy_decisions.jsonl](exceptions/academy_decisions.jsonl) — 5 قرارات مجمعية موثقة.
- [examples/](examples/) — 368 مثالًا فريدًا + 4 سيناريوهات سياقية (`36.68%` نسبة الجغرافيا/العلمي).
- [quranic-evidence/tanzil_dev_evidence.jsonl](quranic-evidence/tanzil_dev_evidence.jsonl) — 20 شاهدًا قرآنيًا من `TANZIL_DEV` فقط (تداخل `0` مع `TANZIL_HELD_OUT_CLASSICAL`).
- [profiles/](profiles/) — ملفات الأقسام (`14`)، الفروع (`30`)، البنك الوظيفي (`16`)، مخاطر الدلالة الجغرافية (`26`)، والملفات المؤسسية (`2`).
- [licenses/THIRD_PARTY_DATA_NOTICES.md](licenses/THIRD_PARTY_DATA_NOTICES.md) — إشعارات الأطراف الثالثة وحدود التوزيع.
- [indexes/alkp_fts5.sqlite](indexes/alkp_fts5.sqlite) — فهرس SQLite FTS5 المشتق المحلي (`drift = 0`).

## التشغيل السريع (CLI)
```bash
python -m scripts.alkp.cli index
python -m scripts.alkp.cli retrieve --query "الشرط الجازم" --mode STANDARD --budget 1200
python -m scripts.alkp.cli audit --text "شهدت المنطقه إنخفاضاً فى منسوب المياه" --contract-json "{\"allowed_operations\":[\"spelling_only\"]}"
```
