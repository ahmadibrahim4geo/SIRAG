# ترشيد المحتوى العلمي والإيجاز الآمن والدفاع عن ضرورته (ACR — Phase P12)

## 1. الغرض
يوفر مسار **ترشيد المحتوى العلمي والإيجاز الآمن (`academic-content-reduction`)** تحليلًا وظيفيًا للمخطوطات والرسائل والفصول والخطط والتقارير والخرائط والجداول عند مواجهة ملاحظة «البحث متضخم» أو حد كلمات/صفحات، مستندًا إلى:
- **ترتيب سلطة القرار** (6 طبقات تبدأ بالنزاهة العلمية والأخلاقيات ثم دليل المؤسسة ثم العقد والأهداف ثم الإبلاغ وقابلية إعادة الإنتاج ثم التحرير الأكاديمي ثم تفضيلات الباحث).
- **8 قرارات أساسية** (`KEEP`, `CONDENSE`, `REPHRASE`, `MERGE`, `RELOCATE`, `APPENDIX`, `DELETE`, `DEFER`) و**7 قرارات ثانوية** (`KEEP_AND_JUSTIFY`, `SPLIT`, `ADD_CROSS_REFERENCE`, `REPLACE_WITH_TABLE`, `REPLACE_WITH_FIGURE`, `REPLACE_WITH_TEXT`, `NO_CHANGE`).
- **25 قاعدة تأسيسية (`ACR-R01`–`ACR-R25`)** مرتبطة بسجل مصادر (`SRC-01`–`SRC-35`) وبنك معرفة محلي (`KB01`–`KB12`) مفهرس بـ SQLite FTS5.

## 2. المكونات البرمجية (إعادة استخدام دون تكرار مهارة #62)
- المحرك الحتمي (Node ESM): `core/acr/acr-engine-v12.mjs`
- محرك المستندات الآمن Copy-on-Write (Python): `scripts/acr_document_engine.py`
- باني بنك المعرفة وفهرس FTS5 المحلي: `scripts/v12_acr_knowledge_builder.py`
- وصفة سير العمل: `workflows/recipes/academic-content-reduction.md` و `workflows/recipes/academic-content-reduction.json`
- بنك المعرفة المحمول التأسيسي: `knowledge/academic-content-reduction/` (`manifest.json`, `sources/registry.jsonl`, `rules/rules.jsonl`, `banks/KB01..KB12/seed.jsonl`, `indexes/acr_fts5.sqlite`)

## 3. مراحل التشغيل الـ12
`Intake → Inventory → Reverse Outline → Atomic Claims → Evidence Graph → Candidate Detection → Adjudication → Counterfactual Deletion → Optimization → Approval → Copy-on-Write Apply → Reconcile`.

الوضع الافتراضي لأي طلب طبيعي مثل «إيه اللي أقدر أحذفه من الفصل ده؟» هو **`DIAGNOSE_ONLY`** (`write_authorization: false`) دون تعديل الملف الأصلي.
