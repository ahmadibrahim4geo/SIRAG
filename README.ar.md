<p align="center">
  <img src="SIRAG_Brand_Kit/03_Banners/sirag-banner-approved.png" alt="سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي | SIRAG" width="100%">
</p>

# سِرَاج | SIRAG (`0.9.0-rc`)

**سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي.**  
*SIRAG — Scientific Intelligence for Research and Analysis in Geography.*

منظومة بحثية مفتوحة المصدر (رخصة **MIT**) تجمع بين **61 مهارة تخصصية**، و**101 بطاقة منهجية**، و**51 وصفة تشغيل** (`14` أساسية + `20` ترجمة علمية + `17` تشكيل عربي)، و**27 أداة خادم MCP محلي (`sirag_mcp.mjs`)**، ومحركات للترجمة العلمية والتشكيل العربي والتحقق المكاني والإحصائي عبر الأدوار الستة: **المراجع (R)**، **المخطط/المنتِج (P)**، **المشرف (S)**، **المنفذ المكاني/البياني (D)**، **المستشار (A)**، و**المناقش العلمي (E)**.

[English README](README.md) · [فهرس المعرفة (Knowledge Index)](docs/KNOWLEDGE_INDEX.md) · [دليل التثبيت](plugins/INSTALL_AR.md) · [مصفوفة التوافق](docs/PLATFORM_COMPATIBILITY.md) · [القيود الصريحة](docs/LIMITATIONS.md) · [واجهة الويب](index.html) · [مصفوفة القبول](reports/TRANSLATION_DIACRITIZATION_ACCEPTANCE_MATRIX.md)

## التثبيت والتشغيل المباشر في مجلد المهارات (دون اشتراط بلجن أو اشتراك)

```sh
python scripts/install_local_skill.py --target workspace --force
python scripts/install_local_skill.py --target workspace --check
node scripts/run_node_tests.mjs
python -m unittest discover -s tests -p "test_*.py" -v
python -m scripts.diacritization.cli --op ADD --mode D1 --text "يعد البعد المكاني مؤشرا رئيسيا."
python -m scripts.translation.cli --source "Rainfall was 12.5 km²." --target "بلغ الهطول 12.5 km²." --direction en-ar
python scripts/sirag_bench.py inventory --manifest benchmarks/manifests/b0_manifest.json
python scripts/anti_stub_scan.py
```

الاستدعاء في الشات: `/sirag` (Antigravity، Claude Code، Cursor، Copilot)، `$sirag` (Codex CLI)، `@sirag` (OpenCode).

## محرك التشكيل والضبط العربي (`DIA / سِرَاج ضَبْط`)

وحدة مستقلة (`skills/arabic-diacritization/SKILL.md` / `Mode DIA` / `sirag_diacritize_arabic`) تعمل منفردة وتتكامل مع الترجمة والكتابة والتدقيق وتسميات الخرائط ([التفاصيل](docs/ARABIC_DIACRITIZATION.md) · [الحدود](docs/DIACRITIZATION_LIMITS.md)):
- **مستويات العرض (`D0–D5`):** `D0` (دون إضافة)، **`D1` (انتقائي ذكي — الافتراضي عند طلب الضبط)**: يضع أقل علامات تزيل اللبس (مثال: `يعد البعد المكاني` ← `يُعَدّ البُعْد المكاني`)، `D2` (جزئي موسّع + مصطلحات وأعلام موثقة)، `D3` (صرفي بنيوي)، `D4` (كامل مع إعلان الاكتمال الجزئي عند الشك)، و`D5` (أواخر الكلمات).
- **تسع عمليات مستقلة:** `ADD`، `COMPLETE` (حفظ 100% من الموجود)، `REVIEW` (11 نوع ملاحظة)، `CORRECT`، `REMOVE` (`all`/`keep_shadda`/`keep_tanwin`/`custom`)، `COMPARE`، `EXPLAIN`، `PRONUNCIATION_GUIDE` (دليل وقف ووصل دون تعديل المتن)، و`CUSTOM_SCOPE`.
- **صون النص والمحميات والامتناع:** لا يمس الحروف الأصلية ولا الهمزات ولا `EPSG` ولا `DOI` ولا الروابط ولا المعادلات ولا الآيات `﴿...﴾` ولا الاقتباسات `«...»`، ويمتنع عن تخمين أسماء الأماكن غير الموثقة (`NAME_UNVERIFIED`)، مع `19` بذرة التباس و`561` مدخل مصطلحات أولي.

## محرك الترجمة العلمية المنقّح (`TR`)

يدعم خط `S0→S1→S1b(DIA)→S2→S3→S3b→S4(RV)→S5(RW)→S6(PR)→S6b(DIA)→S7(FV)→S8` ([التفاصيل](docs/TRANSLATION_ENGINE.md) · [الحدود](docs/TRANSLATION_LIMITS.md)):
- **الأزواج ومستويات الضمان:** `T1` (`AR↔EN`) و`T2` (`AR↔FR/ES/DE/RU/ZH` دون وسيط إنجليزي خفي) بمستويات `L0–L3` (`L3 = جاهزة للمراجعة البشرية النهائية` وليست اعتمادًا تلقائيًا)، و`T3` تجريبي مسقوف بـ `L0–L1`.
- **الفحوص العلمية وذاكرة الترجمة:** فحص القيم في سياقها واكتشاف تبديل القيم بين الكيانات (القاهرة/الأقصر)، حفظ قوة الادعاء والنفي والدلالة الإحصائية، قبول تصريف المصطلحات المقفلة في `shared_glossary.json`، وذاكرة `TMX/XLIFF/CSV` معزولة لكل مشروع عبر `defusedxml`، وملفات `MQM` منفصلة (`SIRAG-MQM-derived-1-5-10` و`MQM-0-1-5-25` مع عداد محارف CJK للصينية).
- **الوصفات (`TR01–TR20`):** في `workflows/recipes/translation/README.md` (`TR01–TR10` معاد بناؤها بشفافية من الملحق ومهارة الترجمة لغياب ملف الخطة الأصلية؛ و`TR11–TR20` للمقاطع الانتقائية والمقارنة والذاكرة والخرائط والنصوص الطويلة والضبط).

## منظومة الاختبارات الكبرى (`SIRAG Benchmark — B0–B5`)

نفصل بصرامة بين **المستهدف** و**المولّد** و**المنفّذ فعليًا** و**الذهبي المراجَع بشريًا** ([BENCHMARKS_AND_QUALITY.md](docs/BENCHMARKS_AND_QUALITY.md)):

| المرحلة | المستهدف | المولّد والمنفّذ محليًا | النتيجة (نجاح / فشل) | حالة Gold البشري |
|---|---:|---:|---|---|
| **`B0` تشخيصي (`smoke`)** | `79` | **`79`** (`51` تشكيل + `28` ترجمة) | **`79 / 0`** (`PASS`) | غير مراجع (`NOT GOLD`) |
| **`B0` اصطناعي (`DIA` + `TR`)** | `18,000` | **`18,000`** (`9k + 9k` JSONL) | **`18,000 / 0`** (`PASS`) | خصائص حتمية (`NOT GOLD`) |
| **`B1` اصطناعي (`DIA` + `TR`)** | `200,000` | **`200,000`** (`100k + 100k` Parquet) | **`200,000 / 0`** (`PASS`) | خصائص حتمية (`NOT GOLD`) |
| **`B4` المستهدف الكبير** | `2,240,000` | `0` (البنية جاهزة؛ مؤجل للموارد والمراجعين) | `NOT_RUN` (`B4`) | **`BLOCKED`** على `40,000` Gold |
| **`B5` ضغط ممتد (اختياري)** | `10,240,000+` | `0` | `NOT_RUN` (`B5`) | اختياري / **`BLOCKED`** |
| **بوابة `gold_release` و`human_eval`** | `40,000` Gold | `0` سجلات بشرية محققة | `0 / 0` | **`BLOCKED`** (يتطلب مراجعين) |

## مؤشرات الجودة والتحقق الفعلي من الوثائق (`0.9.0-rc`)

- **Word 16 COM والمستندات:** نجح فتح ملف عربي مشكول وتحويله إلى PDF عبر **Microsoft Word 16 COM** (`WINWORD.EXE`) والتحقق منه عبر `pymupdf` (`PASS`)، مع صون الروابط التشعبية والمعادلات وجداول DOCX وصيغ XLSX وCSV وتنبيهات PDF الممسوح (`LibreOffice` و`Tesseract OCR` غير مثبتين: `NOT_RUN`).
- **الأمن وحماية الخصوصية:** انعدام الاتصال الخارجي في التشغيل المحلي (`0` تسريب)، وصد هجمات XXE وZip-Slip وعزل الذاكرة السرية. راجع [مصفوفة القبول](reports/TRANSLATION_DIACRITIZATION_ACCEPTANCE_MATRIX.md) و[مصفوفة التوافق](docs/PLATFORM_COMPATIBILITY.md) و[القيود](docs/LIMITATIONS.md).
