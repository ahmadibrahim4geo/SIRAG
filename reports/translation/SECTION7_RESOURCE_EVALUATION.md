# تقييم الموارد المرشحة والمراجع والتراخيص (§7)

- **تاريخ التحقق:** `2026-12-04`
- **منهجية التحقق:** استعلام قرائي عام مباشر (GitHub API، HuggingFace API، ووثائق الرخص الرسمية) دون إرسال أي بيانات خاصة أو تنزيل أوزان ضخمة، مع فصل رخصة الكود عن رخصة البيانات عن رخصة الأوزان.
- **القاعدة الحاكمة:** نواة `SIRAG` تبقى خالية من التبعيات الإلزامية والأوزان المدفوعة أو المقيدة؛ الموارد أدناه تُصنّف وفق توافقها مع رخصة المستودع (**MIT**) وقرارات `ADOPT / ADAPT / REFERENCE / REJECT`.

## ملخص قرارات §7.1 و§7.3 (التشكيل والترجمة والتقييم)

| المورد | الإصدار / البصمة الموثقة | رخصة الكود | رخصة البيانات / الأوزان | القرار | السبب والحدود |
|---|---|---|---|---|---|
| `Unicode UAX #15/#29/#9` | Unicode 15/16 (`unicodetools 79657e0d7678`) | Unicode-3.0 | stdlib `unicodedata` | **ADOPT** | اعتمدت في `scripts/diacritization/unicode_contract.py`؛ التطبيع لنسخة التحليل فقط لا للمصدر/الناتج. |
| `TMX / XLIFF` | OASIS Open Standards | Royalty-free spec | — | **ADOPT** | محول XML محمي من XXE (`defusedxml` / `lxml no_network=True`) في `translation_memory.py`. |
| `AliOsm/arabic-text-diacritization` | `e083579c03e4` | **MIT** | Tashkeela (GPL-2.0) | **ADAPT** | مفصول تمامًا عن `Shakkala`؛ اقتُبس منه تعريف حساب DER/WER المعياري فقط دون اعتبار Tashkeela مرجعًا ذهبيًا للفصحى العلمية. |
| `MQM Council` | Core Typology | **CC BY 4.0** (spec) | — | **ADAPT** | مع تثبيت ملف الأوزان `SIRAG-MQM-derived` (1/5/10) أو `MQM-0-1-5-25` وعدم خلطهما. |
| `WikiNews-2024` (`2025.emnlp-main.846`) | EMNLP 2025 / `b677f2e35818` | غير محددة في الجذر | WikiNews-2024 (~10k) مفتوحة / مدونة التدريب (4.7M) محظورة التوزيع | **ADAPT_METHODOLOGY** | اقتُبس مبدأ التقييم متعدد الأوجه (`multi_reference_accuracy`) دون إعادة توزيع البيانات. |
| `Uncertainty-driven` (`2025.uncertainlp-main.1`) & `CCPD` (`2024.arabicnlp-1.8`) | EMNLP/ArabicNLP | **CC BY 4.0** (أوراق) | — | **ADAPT_METHODOLOGY** | اعتُمدا لتصميم `D1` التبايني، والامتناع، ومنحنى `Risk-Coverage` بدرجات نوعية لا احتمالات زائفة. |
| `CAMeL Tools` | `28e5100ad592` | **MIT** | قواعد البيانات منفصلة (أغلبها بحثي/LDC) | **ADAPT_OPTIONAL** | محول اختياري عند التثبيت المحلي المنفصل فقط؛ لا تنزيل تلقائي لـ `camel_data`. |
| `sacreBLEU` | `c596d9d2072a` | **Apache-2.0** | تتبع مجموعات الاختبار | **ADAPT_OPTIONAL** | متاح كمحول اختياري + بديل `chrF++` حتمي خالٍ من التبعيات مع توثيق تجزئة الصينية. |
| `Mishkal` & `PyArabic` | `0551369781b2` / `f6c0ebef696b` | **GPL-3.0** | **GPL-3.0** | **ADAPT_EXTERNAL / REJECT_EMBED** | رخصة GPL-3.0 تمنع الدمج داخل كود MIT؛ استبدلت `PyArabic` بـ `unicode_contract.py` (MIT) وبقي `Mishkal` محولًا اختياريًا منفصلًا. |
| `Qalsadi` | `bd4781d78e88` | غير معلنة في الجذر | غير معلنة | **REFERENCE** | غياب رخصة صريحة في المستودع. |
| `CATT` (`abjadai/catt`) | `8d5330499feb` | **Apache-2.0** | فحص الأوزان/البيانات منفصلًا | **REFERENCE_OPTIONAL** | مرشح خارجي اختياري لا يُضمّن افتراضيًا. |
| `Shakkala` (`Barqawiz/Shakkala`) | `a01b2e81a281` | MIT في README (`NOASSERTION`) | Tashkeela + Keras weights | **REFERENCE** | مفصول عن `AliOsm`؛ تبعيات Keras قديمة. |
| `Tashkeel-v4` (`ahmedsamirtarjama`) | HF Model Card | `tashkeel-research-only` | أوزان ~171M غير تجارية ومقيدة بنموذج موافقة | **REFERENCE** | غير تجاري + مقيد + حجم كبير؛ للتقييم المأذون خارجيًا فقط. |
| `Sadeed` / `SadeedDiac-25` | `b00fe29c96fe` | غير محددة في الجذر | `CC-BY-NC-SA-4.0` + أوزان 1.5B | **REFERENCE** | رخصة غير تجارية + نقص رخصة الجذر. |
| `Tarjama-25` / `Mutarjim-evaluation` | `f6730b791edc` / `074f4a33` | غير محددة في الجذر | `card_license: null` (`arXiv:2505.17894`) | **REFERENCE** | غياب رخصة توزيع صريحة يمنع التضمين. |
| `Farasa` | QCRI | بحثي غير تجاري فقط | ثنائيات Java مقيدة | **REJECT_CORE** | قيد البحث غير التجاري يمنع التضمين في نواة MIT. |
| `Tashkeela` / `FLORES-200` / `OPUS` / `Tatoeba` / `UN Corpus` / `MADAR` | متفرقة | — | GPL-2.0 / CC-BY-SA-4.0 / متباينة / UN | **REFERENCE_SILVER** | تُعامل كمرجع Silver خارجي مشروط بفحص ترخيص كل مدونة فرعية وعدم الخلط مع Gold. |

## §7.2 و§7.4 (المجامع والمعاجم والمصطلحات القياسية)
- المراجع العربية (§7.2: مجمع القاهرة `AR06`، مجمع الملك سلمان `AR04/AR05/AR12`، الترقيم وعلاماته `B07`، معجم الدوحة، الوسيط، المعاصر، النحو الوافي، جامع الدروس، شذا العرف، التطبيق النحوي والصرفي) مربوطة عبر `source_id` في `knowledge/arabic-academic/sources/source-registry.json` وملفات السجلات الجديدة دون نسخ نصوص محمية جماعيًا.
- مصادر المصطلحات والأعلام (§7.4): `GEMET` (`CC-BY-4.0`)، `OGC` (`OGC License`)، `AGROVOC` (`CC-BY-NC-SA-3.0-IGO`)، `EPSG` (`IOGP Terms` تمنع إعادة البيع التجاري للبيانات منفردة)، `UNTERM`/`UNGEGN` (حقوق الأمم المتحدة، مع فصل أنظمة `UNGEGN 2017` و`Beirut` و`BGN/PCGN` و`ISO 233`)، و`Arabterm` (بوابة تعليمية مفتوحة للألكسو).

- الملفات المرجعية الآلية الكاملة:
  - [`knowledge/arabic/diacritization/sources/resource_evaluations.json`](../../knowledge/arabic/diacritization/sources/resource_evaluations.json)
  - [`knowledge/translation/sources/resource_evaluations.json`](../../knowledge/translation/sources/resource_evaluations.json)
