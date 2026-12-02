<p align="center">
  <img src="SIRAG_Brand_Kit/03_Banners/sirag-banner-approved.png" alt="سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي | SIRAG" width="100%">
</p>

# سِرَاج | SIRAG

**SIRAG — Scientific Intelligence for Research and Analysis in Geography.**

**سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي.**

*Illuminating Geographic Knowledge — إنارة المعرفة الجغرافية.*

منظومة مساعدة للبحث الجغرافي والتحليل العلمي، النسخة التطويرية `0.4.0-dev`. تضم **60 مهارة متخصصة** و**101 بطاقة منهجية**، ومحركًا للمراجعة الأكاديمية، و**10 حزم منصات**، وخادم MCP يوفّر **17 أداة**. [مسارات البحث ومراجعة المستندات](docs/RESEARCH_PRODUCTION_ROUTES.md)

- [دليل التثبيت والاستدعاء في الشات (عربي)](plugins/INSTALL_AR.md) · [English Install Guide](plugins/INSTALL_EN.md) · [مصفوفة التوافق](docs/PLATFORM_COMPATIBILITY.md)
- [الواجهة التفاعلية للأداة (GitHub Pages)](index.html) · [English README](README.md)
- [المهارة الرئيسية](SKILL.md) و[المستقلة](standalone/SKILL.md) · [مثبت المهارة المحلي](scripts/install_local_skill.py)
- [حزم المنصات الـ10](plugins/packages/) و[دليل التوزيع](docs/SKILL_DISTRIBUTION.md) · [الهوية البصرية](SIRAG_Brand_Kit/README.md)
- [أدوات التشغيل](docs/EXECUTABLE_TOOLS.md)، [GIS](docs/NATIVE_GIS.md)، [مراجعة Word الموحدة](scripts/unified_docx_review.py)
- [الخطة](docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md)، [حالة التنفيذ](docs/IMPLEMENTATION_TRACKER.md)، [تقرير القبول النهائي للمرحلة 4](reports/PHASE_04_FINAL_ACCEPTANCE.md)

## البدء السريع وطريقة الاستدعاء في الشات
- **التثبيت السريع:** `python scripts/install_local_skill.py --target workspace --force` (أو `--target opencode` / `claude-code` / `cursor` / `gemini-cli` / `github-copilot`).
- **الاستدعاء الصريح:** `/sirag` في (Antigravity وClaude Code وCursor وCopilot وOpenCode)، و`$sirag` في (OpenAI Codex)، و`@standalone/SKILL.md` أو `#file:standalone/SKILL.md`.
- **أوضاع الحوار:** `[Mode: Guided]` للحوار الموجّه ثنائي الاتجاه (بطاقة فهم الهدف + سؤالان كحد أقصى في الجولة)، و`[Mode: Quick]` للتنفيذ السريع المقيد بالنطاق، و`[Mode: Expert]` للتحكيم والمنهجية العميقة.

### ابدأ من احتياجك الحالي

| مثال الطلب | مسار العمل |
|---|---|
| «استكمل فصل الرسالة من الخطة المعتمدة ومجلد المراجع» | تحديد الفصل ووضع العمل، وقراءة المصادر المأذون بها بمواضعها، والتحقق من مطابقة الوثيقة للخطة. |
| «راجع نحو الفقرتين واعرض اقتراحاتك» | تحديد الموضع والبديل والسبب مع حفظ المعنى. أي مساس بادعاء علمي له مراجعة مستقلة وأدلة وقرار من الباحث. |
| «اجمع مصادر نماذج ارتفاع لمصر» | فحص المنتج والتغطية والتكلفة والترخيص، ثم تسليم جدول مرقم أو تقرير علمي ينتهي بفهرس روابط مصنّف حسب المطلوب. |

يوزّع نموذج الحوار الأدوار بحسب الطلب ويسجّل نتيجة كل دور، من التحقق من المراجع إلى التحرير وتدقيق النسخة النهائية. تُستخدم بيانات الباحث التي يزوّدها في الوثيقة. تعمل واجهة الويب كمُنشئ طلبات، وتُشغّل عمليات المستندات محليًا بأدوات الإطار. [دليل المراجعة العربية](docs/ARABIC_LANGUAGE_REVIEW.md) · [حالة الاختبارات](docs/IMPLEMENTATION_TRACKER.md)

لا تُثبّت تبعيات تلقائيًا أو تفرض اشتراكًا. المشروع مفتوح المصدر ومتاح للتعديل والتطوير بحرية بموجب رخصة **MIT** ([LICENSE](LICENSE)).

## تحديث الأدوات المحلية

نجحت سبعة اختبارات محلية إضافية على ملفات اصطناعية فعلية: PDF وDOCX وXLSX وGeoTIFF وGeoPackage، بما في ذلك تعقب التغييرات بنيويًا وإخراج خريطة عربية. [دليل الاستخدام](docs/NATIVE_EXTENSIONS.md) · [أدلة الاختبارات](reports/native-extension-evidence.json).

## أدوات البحث والحوكمة

[فحص الإحداثيات والرموز والأسلوب](docs/QUALITY_EXTENSIONS.md) · [حماية الخصوصية](docs/GOVERNANCE_EXTENSIONS.md) · [أوضاع مراجعة Word](docs/REVIEW_MODES.md) · [إنشاء مشروع بحثي محلي](docs/RESEARCH_PROJECT.md). لكل سيناريو من الستين أدلة جزئية، ولم يُعتمد أي سيناريو قبول شامل بعد. العدد التاريخي: 62 (52 JavaScript و10 Python).

## الحالة الحالية الموثقة

- **الاختبارات المحلية:** نجحت 223 حالة Node. شغّلت بيئة المستندات 71 من 133 اختبار Python وتخطت 62. [نتائج التحقق العلمي ودعم البرامج الأصلية](docs/IMPLEMENTATION_TRACKER.md)
- **مخرجات المرحلة الرابعة:** إضافة محرك الحوار التفاعلي ([interactive-research-dialogue-engine.md](knowledge/disciplinary-guides/interactive-research-dialogue-engine.md)، [advisory-session.mjs](core/role-router/advisory-session.mjs))، ودمج قواعد البلاغة والنحو المشتركة في [arabic-rhetoric-syntax-rules.json](knowledge/terminology/arabic-rhetoric-syntax-rules.json) ومحرك مراجعة DOCX الأحمر والتعليقات الموحّد ([unified_docx_review.py](scripts/unified_docx_review.py))، و8 بروفايلات خطوط مع مستخلص الأدلة والعينات ([extract_style_profile.py](scripts/extract_style_profile.py))، وتوسيع خادم MCP إلى 10 أدوات ([sirag_mcp.mjs](scripts/sirag_mcp.mjs)) وإضافات 10 منصات تشمل OpenCode وGitHub Copilot وGemini CLI مع إثبات مصفوفة القبول في [PHASE_04_FINAL_ACCEPTANCE.md](reports/PHASE_04_FINAL_ACCEPTANCE.md). تبقى مراجعة المنصات الخارجية نفسها في بيئات الطرف الثالث `NOT_RUN`.
- **الجرد التتبعي والإضافات متعددة المنصات:** `777` سطر متطلب (`PARTIAL`)، و`60` سيناريو قبول (`PARTIAL`)، و`101` بطاقة منهجية، و`47` مصدر بيانات مرشح مصنّف حسب الإتاحة + `185` سجل تكامل، و`6` ملاحق تطويرية. يتضمن المشروع موصلات OpenAlex وDOAJ بجانب Crossref ([phase2-live-literature-benchmark.json](reports/phase2-live-literature-benchmark.json))، وبوابة الصرامة الأكاديمية والنحو والصرف والبلاغة والتعلم من المصادر وتخطيط الصفحات ([arabic-rhetoric-syntax-morphology.md](knowledge/disciplinary-guides/arabic-rhetoric-syntax-morphology.md)، [rigor_to_docx.py](scripts/rigor_to_docx.py))، وخادم MCP محلي ([sirag_mcp.mjs](scripts/sirag_mcp.mjs)) ومواءمات لـ Antigravity وAnthropic Claude Code/Desktop وOpenAI Codex/ChatGPT Actions وCursor ([PLATFORM_COMPATIBILITY.md](docs/PLATFORM_COMPATIBILITY.md))، ومولّد هياكل أوامر مرن في [index.html](index.html). لم يُعتمد أي سيناريو علمي كامل أو تشغيل فعلي داخل Word/ArcGIS/QGIS بعد.

[سير العمل العام](docs/GENERAL_RESEARCH_WORKFLOW.md) · [محرك الملفات](docs/NATIVE_RESEARCH_WORKFLOW.md) · [اكتشاف الأدبيات](docs/LITERATURE_DISCOVERY.md) · [مصفوفة المنهجيات](reports/METHOD_ACCEPTANCE_MATRIX.json).

## إنتاج الوثائق العلمية العربية
أضيفت ست مهارات متخصصة للهيكل العلمي والتنسيق العربي والرسائل والتقارير والفهارس وضمان الجودة، مع أداة Word محلية للنسخ المنسقة وحماية المحتوى. [دليل إعداد الوثائق العربية](docs/ARABIC_ACADEMIC_DOCUMENTS.md). لا يدّعي الإخراج المرئي أو ترقيم الفهرس قبل الفحص والتحديث داخل Word.

## التدقيق العربي والكتابة العلمية والبيانات
[التدقيق العربي المتخصص](docs/ARABIC_LANGUAGE_REVIEW.md) · [الكتابة الأكاديمية الموثقة](docs/ACADEMIC_WRITING_EVIDENCE.md) · [اكتشاف البيانات الجغرافية](docs/GEOGRAPHIC_DATA_DISCOVERY.md). تدقيق محلي محدد النطاق ومرجعيات عربية، بوابة أدلة، وفهرس مرشحين واستعلام metadata؛ لا اعتماد علمي أو تحميل تلقائي.

## المنهجيات البحثية المستقلة
يدعم سراج 20 مسارًا منهجيًا للبحث والمراجعة والتحقق واكتشاف الفجوات باستخدام المصادر المفتوحة والإمكانات المتاحة، دون اشتراك بحثي مدفوع إلزامي. [ملحق المنهجية](docs/SIRAG_Independent_Advanced_Research_Methodology_Addendum.md). لا تعد إرشادات البحث دليلًا على تنفيذ بحث فعلي.
