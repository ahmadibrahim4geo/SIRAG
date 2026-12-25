# تثبيت سِراج `v4.7.0` — التكافؤ الكامل للـ 44 أداة في كل أوضاع التثبيت

يعمل **سِراج `v4.7.0`** بكفاءة **100% متطابقة (`44` أداة محلية، `61` مهارة، `128` منهجية، `7` أوضاع تشغيل، `ALKP`، `ACR++`، `GeoLex`، وطبقة OCR الهجينة `Waraqa/Tesseract`)** سواء ثُبِّت كـ **Plugin أصلي (MCP)**، أو كـ **Skill عام على مستوى الجهاز (`Global Skill`)**، أو كـ **Skill داخل أي مجلد مشروع بحثي (`Project Skill`)**:
- **المسار 1 — Plugin أصلي أو MCP عام:** يربط الـ `44` أداة مباشرة عبر `scripts/sirag_mcp.mjs`.
- **المسار 2 — Skill عام أو داخل المشروع (بدون Plugin):** يُنشئ المثبّت الموحّد تلقائيًا ملف `sirag_runtime.json` (بجانب `SKILL.md` وجميع المراجع الـ `7`) ليستخدم الوكيل **نفس الـ 44 أداة** عبر الجسر الموحّد `scripts/sirag_cli.mjs` (أو نسخة مكتفية ذاتيًا عبر `--self-contained`).
- **المسار 3 — منصات الويب المغلقة بدون طرفية (`ChatGPT Web` / `Claude.ai Web`):** تعمل الحزم المحمولة المتعقّبة ([`plugins/packages/`](packages/)) بسير العمل والمراجع السبعة مع إفصاح صادق (`NOT_RUN`) للأدوات المحلية.

تتوفر جميع حزم المنصات والإضافات كملفات ZIP منفصلة في **[إصدار GitHub الرسمي `v4.7.0`](https://github.com/ahmadibrahim4geo/SIRAG/releases/tag/v4.7.0)** مع `SHA256SUMS.txt`. تبيّن [مصفوفة التوافق](../docs/PLATFORM_COMPATIBILITY.md) نتائج CI على Linux وWindows (`6/6` وظائف).

---

## 1. كيف يستدعي المستخدم مهارة SIRAG داخل المحادثة؟

| المنصة / العميل | مسار التثبيت المحلي أو المخصص | طريقة الاستدعاء الصريحة داخل الدردشة | الاستدعاء التلقائي بالسياق |
|---|---|---|---|
| **Antigravity** | الإضافة الأصلية، أو حزمة المهارة المختصرة مع ملف `WORKFLOW.md` بجوارها | `/sirag` | [دليل التثبيت ونتيجة الاختبار](antigravity/README.md) |
| **Claude Code** | `.claude/skills/sirag/` أو الإضافة الأصلية | `/sirag` لمهارة مساحة العمل. `/sirag:sirag` أو `/sirag:sirag-review` للإضافة | يفعل تلقائيًا حسب `description` في `SKILL.md` |
| **Claude.ai / Claude Desktop** | رفع `sirag-claude-ai-dev.zip` في Settings -> Capabilities -> Skills، وإضافة MCP في `claude_desktop_config.json` | تفعيل المهارة في المحادثة أو ذكر `SIRAG` / `تحليل المخطوطة` | يتعرف تلقائيًا إذا كانت المهارة مفعّلة |
| **OpenAI Codex CLI / App** | `.agents/skills/sirag/` أو `~/.agents/skills/sirag/` + `.agents/plugins/marketplace.json` | `$sirag` (ومستعرض `/skills` أو `/plugins`) | يفعل تلقائيًا عند تطابق الوصف مع الطلب |
| **ChatGPT (Web / Custom GPT)** | رفع `sirag-chatgpt-dev.zip` (مهارة محمولة) أو اختياريًا `plugins/chatgpt/custom-gpt-instructions.md` | ذكر اسم المهارة `SIRAG` أو البدء بوضع الحوار `[Mode: Guided]` | غير مضمون تلقائيًا إلا داخل المحادثة التي أُرفقت فيها المهارة |
| **Cursor** | `.cursor/skills/sirag/` أو الإضافة الأصلية، مع إعداد MCP للمشروع | `/sirag` أو إرفاق `SKILL.md` داخل محادثة تطبيق سطح المكتب | [خطوات التهيئة وما تحقق في CLI](cursor/README.md) |
| **Gemini CLI** | `.gemini/skills/sirag/` أو `gemini extensions install <repo-path>` مع `plugins/gemini-cli/gemini-extension.json` | `@sirag` أو تفعيل الامتداد + استدعاء أدوات MCP | يفعل عبر `activate_skill` تلقائيًا في المجلد |
| **GitHub Copilot (VS Code / CLI)** | `.github/skills/sirag/` + `.github/plugin/marketplace.json` + `plugins/github-copilot/mcp.json` | `/sirag` أو `#file:standalone/SKILL.md` أو `@workspace` | يتعرف تلقائيًا على `.github/skills/sirag/SKILL.md` |
| **OpenCode v2** | `.opencode/skills/sirag/` أو `~/.config/opencode/skills/sirag/` + `plugins/opencode/opencode.json` | `@sirag` أو أداة `skill` بالمعرّف `sirag` | تم التحقق الحي من اتصال `opencode v2.4.5` بخادم SIRAG MCP (`✓ sirag connected`) وتخطيط المشروع المعزول في Windows. [اختبار التوافق](opencode/README.md#windows-verification) |
| **Portable / أي وكيل متوافق مع Agent Skills** | مجلد `sirag/` يحتوي على `SKILL.md` و`NOTICE.md` | ذكر `@sirag/SKILL.md` أو لصق الموجه من `index.html` | حسب دعم العميل لمعيار Agent Skills |

---

## 2. أوامر التثبيت الموحّد بكفاءة 100% (Plugin · Global Skill · Project Skill)

نفّذ من جذر المستودع `SIRAG`:

```powershell
# أ) التثبيت العام على الجهاز (Global Skill + 7 مراجع + sirag_runtime.json + تسجيل MCP العام = كفاءة 100% في كل مشروع):
python scripts/install_local_skill.py --target antigravity-global --register-mcp --force

# ب) التثبيت كـ Plugin أصلي كامل على الجهاز (~/.gemini/config/plugins/sirag):
python scripts/install_local_skill.py --target antigravity-plugin --force

# ج) التثبيت داخل أي مجلد بحث خارجي (مرتبط بمحرك الجهاز بكفاءة 44 أداة كاملة):
python scripts/install_local_skill.py --target antigravity --project-dir "D:\MyResearch\Study1" --force

# د) التثبيت المكتفي ذاتيًا لنقل مجلد المشروع لجهاز آخر بدون تثبيت Plugin (--self-contained):
python scripts/install_local_skill.py --target codex --project-dir "D:\MyResearch\Study1" --self-contained --force

# هـ) فحص جاهزية الـ 44 أداة الموحّدة فورًا عبر CLI:
node scripts/sirag_cli.mjs --doctor
node scripts/sirag_cli.mjs --list

# و) تثبيت مساحة العمل ومنصات أخرى (محليًا أو عالميًا):
python scripts/install_local_skill.py --target workspace --force
python scripts/install_local_skill.py --target workspace --check
python scripts/install_local_skill.py --target claude-global --force
python scripts/install_local_skill.py --target codex-global --force
python scripts/install_local_skill.py --target cursor-global --force
python scripts/install_local_skill.py --target gemini-global --force
python scripts/install_local_skill.py --target copilot-global --force
python scripts/install_local_skill.py --target opencode-global --force
```

<a id="native-plugins"></a>

### الإضافات المستقلة مع خادم MCP المحلي

سجّل الدخول إلى GitHub وافتح [تشغيلًا ناجحًا على الفرع main](https://github.com/ahmadibrahim4geo/SIRAG/actions/workflows/validate.yml?query=branch%3Amain). نزّل مرفق `sirag-development-packages` من قسم **Artifacts** خلال 14 يومًا من التشغيل، أو شغّل أوامر البناء التالية من جذر المستودع.

```powershell
python scripts/build_skill_bundle.py --native --out dist/native
python scripts/check_skill_archives.py dist/native --native --built-only
python scripts/check_skill_archives.py --tracked-only
python -m zipfile -e dist/native/sirag-codex-plugin-dev.zip dist/native
```

اختر حزمة `sirag-<host>-plugin-dev.zip` المناسبة. فكّها ووجّه العميل إلى مجلد `sirag-<host>-plugin` تحت `dist/native` عند استخدام الكتالوج المحلي. شغّل الخادم مع Node.js 22 أو أحدث وPython 3.13. ثبّت `lxml` و`python-docx` و`Pillow` و`defusedxml` في بيئة معزولة لعمليات المستندات والترجمة، أو استخدم [ملف متطلبات التحقق](../requirements-core-ci.txt) لتشغيل جميع فحوص النواة. اضبط `SIRAG_PYTHON` على مسار المفسّر و`SIRAG_WORKSPACE_ROOT` على المسار المطلق للمشروع المصرّح به. [أوامر التثبيت حسب العميل](INSTALL_EN.md#native-plugins-with-local-mcp)

في GitHub Copilot CLI، بعد فك حزمته في `dist/native`، شغّل `copilot plugin marketplace add .` من جذر المستودع، ثم `copilot plugin install sirag@sirag-copilot-plugins`. استخدم `copilot skill list` لاكتشاف المهارة و`copilot mcp get sirag` لفحص إعداد الخادم. [توثيق التثبيت والاختبار](github-copilot/README.md)

في Claude Code، بعد فك حزمته في `dist/native`، شغّل `claude plugin marketplace add ./.claude-plugin/marketplace.json` من جذر المستودع، ثم `claude plugin install sirag@sirag-local-plugins`. يعرض `claude mcp list` حالة الاتصال. [توثيق Claude Code](claude-code/README.md)

---

## 3. تفعيل خادم MCP المحلي (`scripts/sirag_mcp.mjs`)

يعمل خادم MCP عبر `stdio` (`node scripts/sirag_mcp.mjs`) ويقدم **44 أداة**. تستخدم عمليات المستندات والترجمة والتشكيل و`GeoLex` وحسابات علوم الأرض والبيئة المكانية SGME والاختبارات بيئة Python المحلية.

1. `sirag_discover_geodata` — البحث ثنائي اللغة في سجل مصادر البيانات المكانية والبيئية والطيران المصنف (`FREE_OPEN` / `FREEMIUM_CONDITIONAL` / `PAID_RESTRICTED`).
2. `sirag_discover_literature` — البحث الببليوجرافي المفتوح عبر Crossref وOpenAlex وDOAJ (يفشل مغلقًا ما لم يُمرَّر `approve_network: true` و`query_contains_private_data: false`).
3. `sirag_audit_source_report` — تدقيق تقارير المصادر للتفكيك الطبقي والتصنيف الثلاثي والقيود والتنبيهات البلاغية.
4. `sirag_audit_academic_text` — تدقيق المخطوطة الأكاديمية (أقسام النوع العلمي، التوثيق، الحشو، وقواعد النحو والصرف والبلاغة).
5. `sirag_plan_page_budget` — تخطيط ميزانية الكلمات والأقسام للأبحاث والتقارير ذات سقف الصفحات المحدد.
6. `sirag_source_learning_plan` — بناء مصفوفة التعلّم من المصادر وفصل `FULL_TEXT/ABSTRACT` عن `METADATA_ONLY` واستبعاد `UNAVAILABLE`.
7. `sirag_search_methods` — البحث في موسوعة البطاقات المنهجية الـ101 الأساسية (ضمن `128` منهجية متتبَّعة بإضافة `27` منهجية v2.0).
8. `sirag_advisory_session` — إدارة الحوار وقرارات المنتج والخطة وأدلة أدوار الهيئة البحثية. [خطوات التشغيل](../docs/RESEARCH_PRODUCTION_ROUTES.md#researcher-dialogue-and-research-board)
9. `sirag_review_manuscript` — مراجعة النصوص أو ملفات `.docx` عبر محرك التدقيق الموحد (الافتراضي الموصى به لـ Microsoft Word: `track-and-comments` لأزرار القبول والرفض `Accept/Reject` + تعليقات الشرح العربية؛ مع دعم `audit` / `track` / `decision-audit` / `clean-revised-copy` / `corrected-paragraphs` والأوضاع البصرية الصامتة `mark-red` / `red-comments` عند الطلب الصريح).
10. `sirag_build_formatted_docx` — بناء ملف DOCX أكاديمي منسّق وفق بروفايل الخطوط المختار عبر `rigor_to_docx.py` (يتطلب `write_approved: true`).
11. `sirag_audit_academic_evidence` — فحص روابط الادعاءات والفقرات والمصادر والأهداف.
12. `sirag_review_flow` — مطابقة سجلات الدراسات وأعداد المراجعة المنهجية وحساب اتفاق المحكمين (`Cohen's kappa`) وتدقيق `RoB 2`/`ROBINS-I`/`NOS`/`QUADAS-2`.
13. `sirag_export_references` — تصدير مراجع بصيغ RIS وBibTeX وCSL JSON، مع توليد ببليوجرافيا منسقة (`apa` / `chicago` / `ieee` / `arabic_academic`).
14. `sirag_verify_reference` — تحقق DOI عام عبر Crossref وفق إذن الشبكة.
15. `sirag_discover_data_sources` — اكتشاف مرشحين لعدة موضوعات بيانات.
16. `sirag_data_source_product` — تجميع جدول مرقم أو تقرير موسّع بفهرس روابط.
17. `sirag_read_source_folder` — قراءة مجلد المراجع المحلي المأذون به وتحديد مواضع الاستخراج.
18. `sirag_lookup_knowledge` — استرجاع قواعد النحو والأساليب والمفاهيم الجغرافية وخرائط الألوان من بنوك المعرفة المشتركة (`V4.1`).
19. `sirag_term_consistency` — التحقق من توحيد المصطلحات العربية والإنجليزية (`N14`) مع صون النصوص المحمية.
20. `sirag_session_charter` — تثبيت ميثاق الجلسة وتفويض الافتراضات (`Delegated`) وبوابات التوقف (`Phase 12`).
21. `sirag_numeric_consistency` — التحقق الإحصائي الحتمي (`t`, `F`, `chi2`, `p`, `GRIM`) عبر SciPy.
22. `sirag_multi_layer_review` — المراجعة متعددة الطبقات (`L1–L5` والفقرات الضعيفة `WP-01..10`).
23. `sirag_examiner_review` — تشغيل المناقش العلمي المستقل (`Role E`) وتكامل `RECONCILED_R_PLUS_E` ورفض الدفاع المختلق.
24. `sirag_diacritize_arabic` — تشغيل التشكيل العربي (`DIA`: `D0–D5` و9 عمليات مستقلة) مع صون الحروف الأصلية والمحميات والامتناع عن الأعلام غير الموثقة.
25. `sirag_translate_audit` — فحص الترجمة العلمية (`S0–S8`) وتبديل القيم والوحدات وقوة الادعاء والنفي والمسرد و`MQM` وتكامل `DIA`.
26. `sirag_translation_memory` — البحث والتصدير من ذاكرة ترجمة معزولة لكل مشروع (`TMX`/`CSV`).
27. `sirag_benchmark_status` — فحص سلامة `B0–B5` وبوابة `Gold` وبيان الحالات المولدة مقابل المنفذة والـ `BLOCKED`.
28. `sirag_verify_claim_support` — فحص تطابق فقرة مُراجعة مع نص الادعاء المحدد وحالة الوصول المسجلة.
29. `sirag_review_reporting` — حصر عناصر الإبلاغ المنهجي والتحقق من أحكامها المرتبطة بأقسام المخطوطة.
30. `sirag_supervision` — إدارة جولات الإشراف البحثي وتسجيل الجولات والتحقق من التنقيحات المقيدة بالموقع.
31. `sirag_audit_long_pdf` — فحص طبقة النص لملف PDF محلي مرخّص مع تجزئة الفصول وبصمة SHA-256.
32. `sirag_repair_academic_numbering` — تدقيق أو إصلاح الترقيم الأكاديمي والفهارس في ملفات DOCX بنسخة جديدة معتمدة.
33. `sirag_apply_advisory_edits` — تطبيق التحسينات الاستشارية المقبولة فقط داخل نسخة DOCX جديدة ومقيدة بالمواضع.
34. `sirag_geolex_lookup` — البحث في معجم `GeoLex` الموحد (`20,263` مفهومًا، `2,484` مقابلًا عربيًا، `134` اختصارًا) عبر فهرس SQLite FTS5 وتحميل حزم `DP-01..10` والفروع الـ`30` عند الطلب.
35. `sirag_resolve_entity` — فك الالتباس بين الأعلام المكانية (`gazetteer.json` — `15,873` معلمًا مع نطاق زمني وحجب التراث) والتكوينات الجيولوجية (`geoscience_entities.jsonl` — `4,741` وحدة) طبقًا لبوابة `G-A04`.
36. `sirag_compute_equation` — حساب المعادلات الجغرافية والهيدرولوجية والديموغرافية المحددة (`42` معادلة نطاقية + `3` أساسية) مع حراس الجودة النطاقيين.
37. `sirag_domain_qa` — تشغيل فحوصات الجودة النطاقية الحتمية (`G-A01..30` و`H-A01..24`: المتوسط الدائري للاتجاهات، حدود الكشف `<LOD`، وفخاخ المنهجية الجغرافية).
38. `sirag_extract_task_contract` — تصنيف الطلبات الطبيعية إلى عقد `TaskContract` منضبط (`role_primary`, `mode`, مستوى الحوسبة `T0/T1/T2`، الوحدات الانتقائية، والمحركات المستبعدة).
39. `sirag_export_provenance` — تصدير بيانات المنشأ والسلالة القابلة للتحقق بصيغ W3C PROV وRO-Crate وCroissant وسجل الاعتماديات الحتمي.
40. `sirag_reduce_content` — ترشيد المحتوى الأكاديمي (`ACR`) بنسخ غير إتلافي مع الحفاظ التام على الحقائق والاستشهادات والأرقام والنصوص المحمية.
41. `sirag_similarity_audit` — فحص إشارات التشابه والتكرار محليًا دون تخمين أو سحب خارجي غير مأذون.
42. `sirag_geo_capabilities` — استعراض سجل القدرات المكانية الموحد (`15` محركًا و`8` مزودين و`133` قدرة) وحالة الجاهزية الفعلية دون تثبيت صامت.
43. `sirag_geo_plan` — ترجمة خطط البحث والتحليل المكاني المقيَّدة نوعيًا (`SpatialTypeContract`) مع قفل المرجع المتري والرأسي والوحدات ونطاق النية.
44. `sirag_geo_execute` — تنفيذ المسارات المكانية المأذون بها محليًا عبر المحولات مع حفظ السلالة في `SQLite` وتدقيق الدقة الجيوديسية وحزمة الاستنساخ.

> ملاحظة: لاستخلاص بروفايل خطوط من ملف DOCX عينة أو دليل جامعة مكتوب، نفّذ الأداة المحلية `python scripts/extract_style_profile.py <file>` مباشرة.

---

## 4. أمثلة محادثات حقيقية متوقعة

### مثال (أ): باحث لا يعرف موضوعًا محددًا (وضع الحوار الموجّه `[Mode: Guided]`)
- **المستخدم:** `/sirag أنا باحث جغرافي أحتاج موضوعًا لرسالة ماجستير ولم أستقر على عنوان بعد.`
- **SIRAG:** يعرض «بطاقة فهم الهدف» (Goal-First Understanding Card)، يقترح 3 مسارات بحثية قابلة للتنفيذ مع بيان الفجوات ومصادر البيانات المجانية، ثم يطرح سؤالًا واحدًا محوريًا في المرة الواحدة: التخصص الدقيق والنطاق المكاني المفضّل.

### مثال (ب): تدقيق مخطوطة DOCX وتمييز الأخطاء باللون الأحمر دون تغيير النص الأصلي
- **المستخدم:** `/sirag أفحص الملف manuscript.docx وميّز الأخطاء الإملائية والنحوية باللون الأحمر، واضبط الأسلوب مع الحفاظ على التوثيق.`
- **SIRAG:** يشرح الفارق بين `CONFIRMED_ERROR` و`STYLE_SUGGESTION`، يرشّح الوضع التفاعلي الافتراضي لـ Microsoft Word (`track-and-comments` بأزرار قبول/رفض التعديلات وتعليقات الشرح، مع خيارات `mark-red` أو `red-comments` أو `clean-revised-copy` أو `corrected-paragraphs` عند الطلب الصريح)، ويحفظ النسخة الأصلية ببصمة SHA-256 قبل إنشاء النسخة المراجعة.

### مثال (ج): تجميع مصادر الطيران المجانية والجزئية والمدفوعة في تقرير أكاديمي
- **المستخدم:** `$sirag جهّز تقريرًا علميًا بمصادر تحميل بيانات المطارات والخطوط الجوية والمجالات الجوية مصنفة حسب المجانية والقيود.`
- **SIRAG:** يطبّق `catalogCandidates` ويصنّف المصادر إلى `FREE_OPEN` و`FREEMIUM_CONDITIONAL` و`PAID_RESTRICTED` مع وسم التراخيص والتحديث غير المفحوص `UNVERIFIED` وعدم اختراع روابط، ويخرج التقرير بهيكل أكاديمي منضبط.
