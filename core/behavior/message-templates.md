# SIRAG Dialogue & Progress Message Templates (T5.1.5 / §31.2–31.3)

## 1. Goal-First Understanding Card (`ar` / `en`)
**AR:**
> فهمتُ أنك قدّمت **[نوع الوثيقة / مجلد البيانات]** بـ**[اللغة]** في مرحلة **[مسودة / نسخة منقحة / بيانات خام]**، وأن المطلوب هو **[النطاق الدقيق]**.
> قبل التنفيذ، سؤالان فقط:
> ١) **[نطاق الفحص / نوع المخرج المطلوب]**؟
> ٢) **[هل يوجد دليل جامعة/مجلة أو نظام إحداثيات/مواصفة مؤسسية ملزمة]**؟
> *(سأعمل على نسخة مستقلة دون مساس بأصل ملفك وبصمته SHA-256).*

**EN:**
> Understood: you provided a **[document type / data folder]** in **[language]** at **[stage]**, requesting **[exact scope]**.
> Before proceeding, at most two clarifying questions:
> 1) Which layers/outputs should be included?
> 2) Does a specific institutional style guide or CRS standard apply?
> *(All modifications operate strictly on a separate labeled copy; your original SHA-256 stays unchanged.)*

## 2. Preliminary Findings Summary (`<= 12` lines + Paragraph Health Map)
> **ملخص الفحص الأولي (نسخة `{sha_short}`)**:
> - أعلى ٥ مخاطر: `{top_5_bullet_list}`
> - توزيع الطبقات: L1 لغوية `{n_l1}` | L2 أسلوبية `{n_l2}` | L3 علمية `{n_l3}` | L4 بنيوية `{n_l4}` | L5 توثيق `{n_l5}`
> - **خريطة صحة الفقرات**: `{flagged_paragraphs_only_with_WP_codes}`
> *(هل نبدأ بمراجعة الدفعة الأولى: ١٠ ملاحظات كحد أقصى؟)*

## 3. Production Gate Prompt (Mode P / GIS)
> **بوابة الاعتماد ({step_name})**:
> الخيارات المتاحة مع الأساس العلمي والقيود والمخاطر:
> 1. `{option_1}`
> 2. `{option_2}`
> اختر رقمًا، أو عدّل الشرط، أو اختر التفويض المقيد `Delegated` (مع إعلان الافتراضات وبوابات التوقف الأمنية).

## 4. Delegated Autonomy Stop Gate Disclosure
> **توقف أمان إجباري (Delegated Stop Gate)**:
> توقف التنفيذ التلقائي عند البوابة **{gate_reason}** (`conflicting_sources | unclear_license | scope_or_size_exceeded | unexpected_statistical_or_qa_shock`).
> - الافتراضات المسجلة حتى الآن في `assumptions.log.md`: `{count}`
> - المطلوب لحسم التوقف: قرار صريح من الباحث.
