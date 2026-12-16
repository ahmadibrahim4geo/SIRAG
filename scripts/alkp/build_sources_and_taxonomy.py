"""Build ALKP P15B-01 Source Manifest, P15B-02 AL01-AL50 Taxonomy, and P15B-03 Quranic Dev Evidence."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.alkp import ALKP_DIR
from scripts.alkp.schema_validator import load_schema, validate_against_schema
from scripts.quran_reference.quran_reference import load_qac_morphology, read_registered_tanzil

AL_BANKS: list[dict[str, Any]] = [
    {"bank_id": "AL01", "title_ar": "النحو", "title_en": "Arabic Syntax", "group": "النحو والإعراب والأدوات والمطابقة", "target_m4_rules": 10000, "subtopics": ["أقسام الكلام", "المعرب والمبني", "العلامات الأصلية والفرعية والتقديرية والمحلية", "الجملة الاسمية والفعلية", "النواسخ", "الفاعل ونائبه", "المفاعيل", "الحال والتمييز", "الاستثناء", "النداء", "العدد", "التوابع", "الإضافة", "الممنوع من الصرف", "الشرط", "النفي", "الاستفهام", "محل الجمل", "عمل المشتقات", "التنازع والاشتغال", "الحذف والتقدير", "الإحالة والمطابقة"]},
    {"bank_id": "AL02", "title_ar": "الصرف", "title_en": "Arabic Morphology", "group": "الصرف والأبنية والتصريف والجموع", "target_m4_rules": 10000, "subtopics": ["الميزان الصرفي", "الأصول والزوائد", "المجرد والمزيد", "الصحيح والمعتل والمهموز والمضعف", "الإعلال والإبدال والإدغام", "التصغير والنسب", "المصادر السماعية والقياسية", "اسما المرة والهيئة", "المشتقات", "التصريف", "التذكير والتأنيث", "التثنية والجمع", "القلب المكاني", "دلالة الأبنية"]},
    {"bank_id": "AL03", "title_ar": "علم المعاني", "title_en": "Ilm al-Ma'ani (Pragmatic Rhetoric)", "group": "البلاغة والمعاني والبيان والبديع", "target_m4_rules": 6000, "subtopics": ["الخبر والإنشاء", "الإسناد", "التقديم والتأخير", "القصر", "الفصل والوصل", "الإيجاز والإطناب والمساواة", "المقام ومقتضى الحال", "درجات التوكيد", "الدلالة التداولية", "الخبر العلمي والتحفظ"]},
    {"bank_id": "AL04", "title_ar": "علم البيان", "title_en": "Ilm al-Bayan (Figurative Rhetoric)", "group": "البلاغة والمعاني والبيان والبديع", "target_m4_rules": 5000, "subtopics": ["التشبيه وأركانه", "الاستعارة", "المجاز اللغوي والعقلي", "الكناية", "القرينة", "الحقيقة والمجاز", "حدود التصوير في النص العلمي"]},
    {"bank_id": "AL05", "title_ar": "علم البديع", "title_en": "Ilm al-Badi' (Rhetorical Ornament)", "group": "البلاغة والمعاني والبيان والبديع", "target_m4_rules": 5000, "subtopics": ["الطباق والمقابلة", "الجناس والسجع والتورية", "المحسنات المعنوية واللفظية", "حدود التحسين مقابل الحشو والتزويق"]},
    {"bank_id": "AL06", "title_ar": "الإملاء", "title_en": "Arabic Orthography", "group": "الإملاء والضبط والترقيم والتحرير الرقمي", "target_m4_rules": 6000, "subtopics": ["همزتا الوصل والقطع", "الهمزة المتوسطة والمتطرفة", "الألف اللينة", "التاء المربوطة والمفتوحة والهاء", "الحذف والزيادة", "الفصل والوصل", "الكتابة العلمية للأعلام والأعداد"]},
    {"bank_id": "AL07", "title_ar": "التشكيل والضبط", "title_en": "Vocalization & Diacritization", "group": "الإملاء والضبط والترقيم والتحرير الرقمي", "target_m4_rules": 7000, "subtopics": ["الضبط المعجمي والداخلي والإعرابي", "الشدة والسكون والتنوين", "الوقف والوصل", "اختلاف الضبط باختلاف المعنى", "أسماء الأعلام والبلدان", "تنسيق Unicode", "درجات D0-D5"]},
    {"bank_id": "AL08", "title_ar": "الدلالة", "title_en": "Arabic Semantics", "group": "الدلالة والمعاجم والتلازم وفقه اللغة", "target_m4_rules": 7000, "subtopics": ["المشترك اللفظي", "الترادف الجزئي", "التضاد", "الفروق الدلالية", "الدلالة السياقية", "نطاق النفي", "دلالة الزمن", "السببية والاحتمال", "تعدد المعاني بتغير الوزن"]},
    {"bank_id": "AL09", "title_ar": "المعاجم", "title_en": "Lexicography & GeoLex Linking", "group": "الدلالة والمعاجم والتلازم وفقه اللغة", "target_m4_rules": 8000, "subtopics": ["الجذر واللمة", "الضبط والجمع والتعدية", "التلازم اللفظي", "السياق التاريخي والحديث", "المعاجم العامة والمتخصصة", "ربط GeoLex", "أسماء الأماكن"]},
    {"bank_id": "AL10", "title_ar": "فقه اللغة", "title_en": "Arabic Philology", "group": "الدلالة والمعاجم والتلازم وفقه اللغة", "target_m4_rules": 6000, "subtopics": ["خصائص العربية", "التطور الدلالي", "التعريب والدخيل", "الاشتقاق والنحت", "اللهجات القديمة والحديثة", "الفصيح والمعاصر", "حدود القياس والتوليد"]},
    {"bank_id": "AL11", "title_ar": "الأصوات", "title_en": "Arabic Phonetics & Phonology", "group": "الأصول والأصوات والقراءات والعروض", "target_m4_rules": 2500, "subtopics": ["مخارج الحروف وصفاتها", "أثر الحركات والشدة", "التقاء الساكنين", "الوقف", "الإمالة والإدغام", "فصل التجويد عن الكتابة المعاصرة"]},
    {"bank_id": "AL12", "title_ar": "أصول النحو", "title_en": "Foundations of Grammatical Theory", "group": "الأصول والأصوات والقراءات والعروض", "target_m4_rules": 2500, "subtopics": ["السماع والقياس والاستصحاب", "الشاهد النحوي", "المدارس النحوية", "التعليل", "درجات الحكم", "خلاف البصريين والكوفيين", "ضبط المنقول والمختار"]},
    {"bank_id": "AL13", "title_ar": "القراءات", "title_en": "Quranic Readings (Linguistic Reference)", "group": "الأصول والأصوات والقراءات والعروض", "target_m4_rules": 2500, "subtopics": ["القراءات والروايات والطرق", "اختلاف الرسم والأداء والإعراب", "ربط الشاهد بالرواية", "حظر تركيب قراءة أو تبديل النص"]},
    {"bank_id": "AL14", "title_ar": "العروض والقافية", "title_en": "Arabic Prosody & Meter", "group": "الأصول والأصوات والقراءات والعروض", "target_m4_rules": 2500, "subtopics": ["الأوزان والبحور", "الزحافات والعلل", "القافية", "تحليل الشواهد الشعرية", "منع تعميم الضرورة الشعرية على النثر العلمي"]},
    {"bank_id": "AL15", "title_ar": "الترقيم", "title_en": "Arabic Punctuation", "group": "الإملاء والضبط والترقيم والتحرير الرقمي", "target_m4_rules": 5000, "subtopics": ["الفاصلة والمنقوطة والنقطة والنقطتان", "الاقتباس والاعتراض والأقواس", "الأعداد والمراجع والحواشي", "الرموز العلمية", "اتجاه RTL"]},
    {"bank_id": "AL16", "title_ar": "الأساليب الفصيحة", "title_en": "Eloquent Academic Prose Styles", "group": "الأساليب والكتابة العلمية وبناء البحث والحجاج", "target_m4_rules": 5000, "subtopics": ["الربط والاستدراك والاستنتاج", "المقارنة والتعليل والتوكيد", "الإحالة", "حروف الجر والتعدية", "البدائل الرصينة", "التلازمات اللفظية"]},
    {"bank_id": "AL17", "title_ar": "الكتابة العلمية", "title_en": "Scientific & Geographic Writing", "group": "الأساليب والكتابة العلمية وبناء البحث والحجاج", "target_m4_rules": 6000, "subtopics": ["جمل وفقرات رصينة", "المقاصد الخطابية", "التحفظ", "قوة الدليل", "الوصف والتفسير والمناقشة والتوصيات", "المنهجية والنتائج", "كتابة الخرائط والجداول"]},
    {"bank_id": "AL18", "title_ar": "الأخطاء والتصويبات", "title_en": "Error Taxonomy & Prescriptive Audit", "group": "التصويبات والخلافات والقرارات", "target_m4_rules": 9000, "subtopics": ["خطأ قطعي", "وجه جائز", "أسلوب مرجوح", "عرف تحريري", "اختلاف مجمعي", "لبس مصطلحي", "التصحيح المفرط", "أخطاء الترجمة الحرفية"]},
    {"bank_id": "AL19", "title_ar": "القرارات المجمعية", "title_en": "Arabic Language Academy Decisions", "group": "التصويبات والخلافات والقرارات", "target_m4_rules": 7000, "subtopics": ["مجمع القاهرة ودمشق والأردن والشارقة والرياض", "رقم القرار وتاريخه ونصه المسموح", "التمييز بين قرار مؤسسي وفتوى عضو ومقالة فردية"]},
    {"bank_id": "AL20", "title_ar": "لسانيات النص", "title_en": "Text Linguistics & Cohesion", "group": "الأساليب والكتابة العلمية وبناء البحث والحجاج", "target_m4_rules": 5000, "subtopics": ["السبك والحبك", "الإحالة الضميرية", "التماسك المعجمي", "الاتساق بين الفقرات", "وحدة الموضوع", "بنية الحجة والحجاج العلمي", "حدود الحذف وإعادة الصياغة"]},
    {"bank_id": "AL21", "title_ar": "الإعراب التفصيلي", "title_en": "Detailed Parsing & Governors", "group": "النحو والإعراب والأدوات والمطابقة", "target_m4_rules": 8000, "subtopics": ["إعراب الكلمات والجمل وشبه الجمل", "العامل والمعمول", "المحل والتقدير", "تعدد الأوجه", "أشجار الإعراب وقرائن الترجيح"]},
    {"bank_id": "AL22", "title_ar": "تصريف الأفعال", "title_en": "Verbal Conjugation", "group": "الصرف والأبنية والتصريف والجموع", "target_m4_rules": 7000, "subtopics": ["الماضي والمضارع والأمر", "الإسناد إلى الضمائر", "المبني للمعلوم والمجهول", "النونان والتوكيد", "الأفعال المعتلة والمضعفة والمهموزة"]},
    {"bank_id": "AL23", "title_ar": "تصريف الأسماء والأبنية", "title_en": "Nominal Patterns & Derivation", "group": "الصرف والأبنية والتصريف والجموع", "target_m4_rules": 7000, "subtopics": ["الأوزان والجموع والمصادر", "النسب والتصغير والمشتقات", "السماعي والقياسي", "المعاني الناتجة عن اختلاف البنية"]},
    {"bank_id": "AL24", "title_ar": "جنس الأسماء والعدد", "title_en": "Nominal Gender & Numerals", "group": "النحو والإعراب والأدوات والمطابقة", "target_m4_rules": 7000, "subtopics": ["التذكير والتأنيث الحقيقي والمجازي", "الأعداد المركبة والكسور والنسب", "المطابقة", "أسماء الوحدات والمقاييس"]},
    {"bank_id": "AL25", "title_ar": "الأدوات والحروف", "title_en": "Particles & Functional Connectors", "group": "النحو والإعراب والأدوات والمطابقة", "target_m4_rules": 7000, "subtopics": ["معاني الحروف", "العطف والشرط والاستثناء", "النفي والتوكيد والجر والاستفهام", "اختلاف العمل باختلاف السياق"]},
    {"bank_id": "AL26", "title_ar": "التعدية والتلازم", "title_en": "Transitivity & Collocations", "group": "الدلالة والمعاجم والتلازم وفقه اللغة", "target_m4_rules": 6000, "subtopics": ["الفعل اللازم والمتعدي", "الحروف الملازمة للأفعال والمصادر", "التضمين", "التراكيب المعجمية الموثقة"]},
    {"bank_id": "AL27", "title_ar": "الجموع والقياس والسماع", "title_en": "Plurals: Analogy & Attestation", "group": "الصرف والأبنية والتصريف والجموع", "target_m4_rules": 6000, "subtopics": ["الجمع السالم والتكسير", "اختلاف الأوزان والدلالات", "جمع القلة والكثرة", "أسماء الجمع والجنس", "الشواذ"]},
    {"bank_id": "AL28", "title_ar": "الأوجه والخلافات", "title_en": "Permissible Variants & Disputes", "group": "التصويبات والخلافات والقرارات", "target_m4_rules": 7000, "subtopics": ["البدائل الإعرابية والصرفية والإملائية والبلاغية", "الخلاف المذهبي والمجمعي", "التفضيل المعاصر غير الإلزامي"]},
    {"bank_id": "AL29", "title_ar": "الشواهد القرآنية وتحليلها", "title_en": "Quranic Linguistic Evidence", "group": "الشواهد وتحليلها والمدونات", "target_m4_rules": 5000, "subtopics": ["ربط موضع الشاهد بالقاعدة والتحليل والرواية", "تمييز النص من الاجتهاد", "ضبط الشاهد والتحقق منه"]},
    {"bank_id": "AL30", "title_ar": "الشواهد التراثية", "title_en": "Classical Literary & Lexicographical Evidence", "group": "الشواهد وتحليلها والمدونات", "target_m4_rules": 5000, "subtopics": ["الشعر والنثر والأمثال والشواهد المعجمية", "المصدر والموضع والسياق", "فصل الضرورة الشعرية"]},
    {"bank_id": "AL31", "title_ar": "العربية المعاصرة والمدونات", "title_en": "Modern Standard Arabic & Corpora", "group": "الشواهد وتحليلها والمدونات", "target_m4_rules": 6000, "subtopics": ["الاستعمال الحديث وتواتر البدائل", "التلازمات بحسب النوع النصي", "الشيوع ليس دليلًا وحيدًا على الصحة"]},
    {"bank_id": "AL32", "title_ar": "التعريب والمصطلحات العلمية", "title_en": "Arabization & Scientific Terminology", "group": "المصطلحات والأعلام والترجمة", "target_m4_rules": 8000, "subtopics": ["النحت والترجمة والتعريب والتوليد", "المقابلات", "التعريف والمفهوم", "اللفظ المفضل والمؤسسي"]},
    {"bank_id": "AL33", "title_ar": "الأعلام والأسماء الجغرافية", "title_en": "Proper Names & Toponyms", "group": "المصطلحات والأعلام والترجمة", "target_m4_rules": 8000, "subtopics": ["أسماء البلدان والأماكن والأودية والجبال والأشخاص", "الضبط والرسم والنسب", "التثنية والجمع والأسماء الرسمية"]},
    {"bank_id": "AL34", "title_ar": "اللغة الجغرافية الطبيعية", "title_en": "Physical Geography Language", "group": "اللغة الجغرافية والتخصصية والإحصائية", "target_m4_rules": 8000, "subtopics": ["التضاريس والمناخ والتربة", "المياه والبيئة والجيولوجيا", "الفروق الدقيقة والتراكيب والضبط"]},
    {"bank_id": "AL35", "title_ar": "اللغة الجغرافية البشرية", "title_en": "Human Geography Language", "group": "اللغة الجغرافية والتخصصية والإحصائية", "target_m4_rules": 8000, "subtopics": ["السكان والعمران والنقل", "الاقتصاد والخدمات والمجتمع", "ضبط الوصف المكاني والاجتماعي"]},
    {"bank_id": "AL36", "title_ar": "لغة GIS والخرائط والاستشعار", "title_en": "GIS, Cartography & Remote Sensing Language", "group": "اللغة الجغرافية والتخصصية والإحصائية", "target_m4_rules": 7000, "subtopics": ["الطبقات والدقة والمقياس والإسقاط", "المساحة والرستر والإحداثيات والمؤشرات", "تعليقات الخرائط والأشكال"]},
    {"bank_id": "AL37", "title_ar": "لغة الهيدرولوجيا والمياه الجوفية", "title_en": "Hydrology & Hydrogeology Language", "group": "اللغة الجغرافية والتخصصية والإحصائية", "target_m4_rules": 7000, "subtopics": ["التصريف والجريان والنفاذية", "التغذية والتخزين والمنسوب والعمق", "المصطلحات والقيود"]},
    {"bank_id": "AL38", "title_ar": "اللغة الإحصائية والمكانية", "title_en": "Statistical & Spatial-Stats Language", "group": "اللغة الجغرافية والتخصصية والإحصائية", "target_m4_rules": 6000, "subtopics": ["المتوسط والوسيط والتباين والدلالة", "الارتباط والسببية وعدم اليقين", "عرض المقامات والوحدات"]},
    {"bank_id": "AL39", "title_ar": "لغة المناهج والإجراءات", "title_en": "Methods & Procedures Language", "group": "الأساليب والكتابة العلمية وبناء البحث والحجاج", "target_m4_rules": 5000, "subtopics": ["التصميم والعينة والمصادر", "الخطوات والمعاملات والتحقق والتكرارية", "القيود المنهجية"]},
    {"bank_id": "AL40", "title_ar": "لغة النتائج والمناقشة", "title_en": "Results & Discussion Language", "group": "الأساليب والكتابة العلمية وبناء البحث والحجاج", "target_m4_rules": 5000, "subtopics": ["الوصف والتفسير والمقارنة والأدلة", "الحدود", "الفصل بين النتيجة والتأويل"]},
    {"bank_id": "AL41", "title_ar": "بناء البحث والرسالة", "title_en": "Paper & Thesis Architecture", "group": "الأساليب والكتابة العلمية وبناء البحث والحجاج", "target_m4_rules": 5000, "subtopics": ["العناوين والملخص والمقدمة", "المشكلة والأهداف والفروض", "الفصول والخاتمة والتوصيات"]},
    {"bank_id": "AL42", "title_ar": "الحجاج والتوثيق العلمي", "title_en": "Scientific Argumentation & Attribution", "group": "الأساليب والكتابة العلمية وبناء البحث والحجاج", "target_m4_rules": 5000, "subtopics": ["الادعاء والدليل والاستنتاج", "تمييز قول الباحث عن المنقول", "الاقتباس والإسناد والتحفظ"]},
    {"bank_id": "AL43", "title_ar": "تحرير الفقرات والتماسك", "title_en": "Paragraph Editing & Coherence", "group": "الأساليب والكتابة العلمية وبناء البحث والحجاج", "target_m4_rules": 4000, "subtopics": ["بنية الفقرة والجملة المحورية", "الانتقالات والإحالة", "الحذف الآمن وترابط الفصل والبحث"]},
    {"bank_id": "AL44", "title_ar": "الأسلوب الأكاديمي المقارن", "title_en": "Comparative Academic Registers", "group": "الأساليب والكتابة العلمية وبناء البحث والحجاج", "target_m4_rules": 4000, "subtopics": ["الوصفي والتحليلي والتفسيري والنقدي", "المقارن والاستعراضي والتقني", "اختيار الأسلوب حسب الغرض"]},
    {"bank_id": "AL45", "title_ar": "الكتابة العلمية الرصينة", "title_en": "Functional Academic Phrasebank", "group": "الأساليب والكتابة العلمية وبناء البحث والحجاج", "target_m4_rules": 4000, "subtopics": ["بنك العبارات والجمل والفقرات بحسب الوظيفة والتخصص", "تنويع الأسلوب بلا قوالب آلية جامدة"]},
    {"bank_id": "AL46", "title_ar": "الترجمة العلمية إلى العربية", "title_en": "Scientific Translation to Arabic", "group": "المصطلحات والأعلام والترجمة", "target_m4_rules": 8000, "subtopics": ["نقل المعنى والمصطلح والدلالة والاحتراز", "الترجمة الحرفية المعيبة", "العربية الطبيعية مع التكافؤ"]},
    {"bank_id": "AL47", "title_ar": "التحرير الوثائقي والرقمي", "title_en": "Document & Digital RTL Editing", "group": "الإملاء والضبط والترقيم والتحرير الرقمي", "target_m4_rules": 5000, "subtopics": ["RTL والنص ثنائي الاتجاه", "الترقيم والاختصارات والوحدات والأرقام", "الجداول والحواشي"]},
    {"bank_id": "AL48", "title_ar": "التقييم اللغوي والتعليل", "title_en": "Linguistic Assessment & Rationale", "group": "التصويبات والخلافات والقرارات", "target_m4_rules": 7000, "subtopics": ["سلم الأخطاء وبطاقات الشرح", "درجات الثقة وحالات الامتناع", "مراجعة القرارات المتعارضة"]},
    {"bank_id": "AL49", "title_ar": "أساليب المؤسسات والمجلات", "title_en": "Institutional & Journal Style Guides", "group": "ملفات الأسلوب المؤسسي والحالات المركبة", "target_m4_rules": 4000, "subtopics": ["أدلة الجامعات والدوريات", "قوالب المستخدم وسياسة المصطلحات والأرقام", "فصل العرف المؤسسي من القاعدة"]},
    {"bank_id": "AL50", "title_ar": "حالات مركبة وتخصصات متداخلة", "title_en": "Compound Interdisciplinary Cases", "group": "ملفات الأسلوب المؤسسي والحالات المركبة", "target_m4_rules": 4000, "subtopics": ["نصوص كاملة متعددة الأخطاء", "روابط النحو والصرف والبلاغة والدلالة", "اختبارات المحافظة على العلم والتوثيق"]},
]


def build_sources() -> dict[str, Any]:
    sources_dir = ALKP_DIR / "sources"
    sources_dir.mkdir(parents=True, exist_ok=True)

    existing_reg = json.loads((ROOT / "knowledge/arabic-academic/sources/source-registry.json").read_text(encoding="utf-8"))
    mos_crosswalk = json.loads((ROOT / "knowledge/academic-sources/mos_source_crosswalk.json").read_text(encoding="utf-8"))

    schema = load_schema("source")
    entries: list[dict[str, Any]] = []
    crosswalk_rows: list[dict[str, Any]] = []

    for s in existing_reg["sources"]:
        sid = s["source_id"]
        http_ok = s.get("http_status") == 200
        access = s.get("access_level", "")
        v_status = "TEXT_INSPECTED" if access in {"SECTION_REVIEWED"} else ("ACCESS_CHECKED" if http_ok else "DISCOVERED")
        entry = {
            "source_id": sid,
            "title": s.get("title", sid),
            "category": s.get("category", "imported"),
            "url": s.get("url") or "",
            "verification_status": v_status,
            "license_status": s.get("license_state", "REFERENCE_METADATA_ONLY"),
            "allowed_storage": s.get("allowed_storage", "bibliographic_metadata_and_original_notes_only"),
            "redistribution_allowed": False,
            "last_checked": s.get("review_date", "2026-12-04"),
            "imported_from": "knowledge/arabic-academic/sources/source-registry.json",
            "schema_version": "1.0",
        }
        errs = validate_against_schema(entry, schema)
        if errs:
            raise ValueError(f"Invalid imported source {sid}: {errs}")
        entries.append(entry)
        crosswalk_rows.append({"alkp_source_id": sid, "sirag_registry": "arabic-academic", "original_id": sid})

    # Additional P15B sources (Q01..Q05, classical, modern, academies, computational)
    p15b_extra = [
        ("ALKP-Q01", "Tanzil Quran Text (Simple, Hafs)", "quran_primary", "https://tanzil.net/docs/download", "VERIFIED_LOCAL_CACHE", "CC-BY-3.0_VERBATIM_ONLY", "local_external_cache_only_no_redistribution", False, "b3638f5cf03e2b05e4000efc0e4b656aafb3cf6ed28f8770b6497c5b43c46089", "Tanzil Simple 1.1; external cache verified"),
        ("ALKP-Q02", "Quranic Arabic Corpus 0.4", "quran_morphology", "https://corpus.quran.com/documentation/", "VERIFIED_LOCAL_CACHE", "GPL-3.0-or-later_VERBATIM_ONLY", "local_external_cache_only_no_redistribution", False, "a1d12923815341face765083805d2148ed2d9f5cc3f7d6665219d887675d8c46", "QAC 0.4; external cache crosschecked"),
        ("ALKP-Q03", "مجمع الملك فهد لطباعة المصحف الشريف", "quran_authority", "https://qurancomplex.gov.sa/", "DISCOVERED", "REFERENCE_ONLY", "metadata_and_locator_only", False, "", "Candidate authoritative reference"),
        ("ALKP-Q04", "MASAQ — Quranic Morphological & Syntactic Dataset", "quran_morphology_candidate", "https://data.mendeley.com/datasets/9yvrzxktmr/5", "DISCOVERED", "UNVERIFIED_EXTERNAL_LICENSE", "metadata_only_until_checked", False, "", "Candidate dataset; pending license/hash verification"),
        ("ALKP-CL-SIBAWAYH", "الكتاب — سيبويه", "classical_syntax", "https://shamela.ws/", "DISCOVERED", "CLASSICAL_EDITION_RIGHTS_REQUIRED", "metadata_and_original_notes_only", False, "", "Canonical classical grammar candidate; requires edition verification"),
        ("ALKP-CL-IBN-AQIL", "شرح ابن عقيل على ألفية ابن مالك (جمع المؤنث السالم والفاعل)", "classical_syntax_morphology", "https://books.rafed.net/view/1870/page/449", "ACCESS_CHECKED", "EDITION_CHECK_PENDING", "reference_locator_and_original_notes_only", False, "", "Checked online locator j2/p449 during P15B plan prep; edition check pending"),
        ("ALKP-CL-IBN-HISHAM", "مغني اللبيب وأوضح المسالك وقطر الندى — ابن هشام", "classical_syntax", "https://shamela.ws/", "DISCOVERED", "EDITION_RIGHTS_DEPENDENT", "metadata_and_original_notes_only", False, "", "Classical syntax reference candidate"),
        ("ALKP-CL-JURJANI", "دلائل الإعجاز وأسرار البلاغة — عبد القاهر الجرجاني", "classical_rhetoric", "https://shamela.ws/", "DISCOVERED", "EDITION_RIGHTS_DEPENDENT", "metadata_and_original_notes_only", False, "", "Classical Ilm al-Ma'ani / Bayan reference candidate"),
        ("ALKP-CL-QAZWINI", "الإيضاح في علوم البلاغة — الخطيب القزويني", "classical_rhetoric", "https://shamela.ws/", "DISCOVERED", "EDITION_RIGHTS_DEPENDENT", "metadata_and_original_notes_only", False, "", "Classical rhetoric taxonomy reference candidate"),
        ("ALKP-CL-IBN-FARIS", "معجم مقاييس اللغة — ابن فارس (مادة خدم وغيرها)", "classical_lexicon", "https://www.islamweb.net/ar/library/content/124/1097/", "ACCESS_CHECKED", "EDITION_CHECK_PENDING", "reference_locator_and_original_notes_only", False, "", "Lexical root reference locator checked"),
        ("ALKP-MD-HAMALAWI", "شذا العرف في فن الصرف — أحمد الحملاوي", "modern_morphology", "https://www.hindawi.org/books/", "DISCOVERED", "EDITION_CHECK_PENDING", "metadata_and_original_notes_only", False, "", "Modern morphology reference candidate"),
        ("ALKP-MD-ABBAS-HASAN", "النحو الوافي — عباس حسن", "modern_syntax", "https://shamela.ws/", "DISCOVERED", "COPYRIGHT_METADATA_AND_ORIGINAL_NOTES_ONLY", "metadata_and_original_notes_only", False, "", "Modern comprehensive Arabic grammar reference (copyrighted)"),
        ("ALKP-MD-OMAR-SAWAB", "معجم الصواب اللغوي — أحمد مختار عمر", "modern_prescriptive_lexicon", "https://usul.ai/ar/t/dictionary-of-linguistic-correctness/382", "DISCOVERED", "COPYRIGHT_METADATA_AND_ORIGINAL_NOTES_ONLY", "metadata_and_original_notes_only", False, "", "Modern prescriptive lexicon reference path via Usul/Archive"),
        ("ALKP-AC-CAIRO", "مجمع اللغة العربية بالقاهرة — القرارات اللغوية والمعاجم", "academy_cairo", "https://www.arabicacademy.gov.eg/ar", "ACCESS_CHECKED", "COPYRIGHT_NORMATIVE_NOTES_ONLY", "metadata_and_decision_notes_only", False, "", "Official academy portal; distinguish institutional decisions vs member essays"),
        ("ALKP-AC-KSAA", "مجمع الملك سلمان العالمي للغة العربية (سوار / فلك / المكتبة الرقمية)", "academy_ksaa", "https://ksaa.gov.sa/ar/platforms", "ACCESS_CHECKED", "PORTAL_TERMS_DEPENDENT", "metadata_and_original_notes_only", False, "", "KSAA linguistic platforms & orthography/lexicon guides"),
        ("ALKP-AC-MAA-FATWA4482", "فتوى 4482 — مجمع اللغة العربية على الشبكة العالمية (إجازة خدمات على وجه)", "online_fatwa_not_cairo_academy", "https://www.m-a-arabia.com/site/46939.html", "ACCESS_CHECKED", "ONLINE_FORUM_FATWA_ATTRIBUTION_ONLY", "locator_and_dispute_note_only", False, "", "Online scholarly fatwa; explicitly NOT attributed to Cairo Academy"),
        ("ALKP-CMP-UD-PADT", "Universal Dependencies Arabic-PADT", "computational_treebank", "https://universaldependencies.org/treebanks/ar_padt/", "VERIFIED_LOCAL_CACHE", "CC-BY-NC-SA_LOCAL_EVAL_ONLY", "local_external_cache_only_no_redistribution", False, "", "Local eval cache verified in P13/P15; NC-restricted"),
        ("ALKP-CMP-TX05", "TX05 Arabic E-Book Corpus (CC-BY-4.0)", "computational_corpus", "https://github.com/OpenITI", "VERIFIED_LOCAL_CACHE", "CC-BY-4.0", "local_external_cache_only", False, "", "Verified local cache in P15 selective diacritization test"),
        ("ALKP-CMP-ISO211", "ISO/TC 211 Multi-Lingual Glossary of Terms (MLGT)", "geospatial_terminology", "https://github.com/ISO-TC211/TMG", "VERIFIED_LOCAL_CACHE", "OPEN_STANDARDS_REFERENCE_LOCATOR_ONLY", "local_external_cache_crosswalk_only", False, "", "681 EN-AR pairs verified locally for GeoLex"),
        ("ALKP-CMP-UNESCO", "UNESCO Thesaurus (SKOS)", "multilingual_thesaurus", "https://vocabularies.unesco.org/", "VERIFIED_LOCAL_CACHE", "CC-BY-SA-3.0-IGO", "local_external_cache_crosswalk_only", False, "", "3,794 EN-AR pairs verified locally in P13"),
        ("ALKP-CMP-GEMET", "GEMET Environmental Thesaurus", "environmental_thesaurus", "https://www.eionet.europa.eu/gemet/", "VERIFIED_LOCAL_CACHE", "CC-BY-4.0", "local_external_cache_crosswalk_only", False, "", "5,570 concepts + 403 EN-AR alignments verified locally"),
        ("ALKP-MIT-ORIGINAL", "SIRAG ALKP Original Authoring (Lessons, Rules, Examples, Profiles)", "sirag_original", "https://github.com/ahmadibrahim4geo/SIRAG", "TEXT_INSPECTED", "MIT_ORIGINAL", "repo_and_package_distributable", True, "", "Original explanatory Arabic linguistics & geographic academic writing pack"),
    ]
    for item in p15b_extra:
        sid, title, cat, url, vst, lic, stor, redist, sha, loc = item
        entry = {
            "source_id": sid,
            "title": title,
            "category": cat,
            "url": url,
            "verification_status": vst,
            "license_status": lic,
            "allowed_storage": stor,
            "redistribution_allowed": redist,
            "last_checked": "2026-12-14",
            "sha256": sha,
            "edition_locator": loc,
            "imported_from": "PHASE_15B_SPEC",
            "schema_version": "1.0",
        }
        errs = validate_against_schema(entry, schema)
        if errs:
            raise ValueError(f"Invalid P15B source {sid}: {errs}")
        entries.append(entry)

    # Also register MOS crosswalk summary link (without duplicating all 181 items)
    for row in mos_crosswalk.get("sources", [])[:20]:
        crosswalk_rows.append({
            "alkp_source_id": f"MOS-{row['source_id']}",
            "sirag_registry": "mos_source_crosswalk",
            "original_id": row["source_id"],
            "title": row.get("names", [row["source_id"]])[0] if row.get("names") else row["source_id"],
        })

    manifest = {
        "schema_version": "1.0",
        "generated_at": "2026-12-14",
        "total_sources": len(entries),
        "imported_arabic_academic_count": len(existing_reg["sources"]),
        "p15b_added_count": len(p15b_extra),
        "mos_crosswalk_linked_total": len(mos_crosswalk.get("sources", [])),
        "status_breakdown": {
            st: sum(1 for e in entries if e["verification_status"] == st)
            for st in sorted({e["verification_status"] for e in entries})
        },
        "sources": entries,
    }
    (sources_dir / "source_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (sources_dir / "crosswalk_from_sirag.json").write_text(
        json.dumps({"schema_version": "1.0", "links": crosswalk_rows}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return manifest


def build_taxonomy() -> dict[str, Any]:
    tax_dir = ALKP_DIR / "taxonomy"
    tax_dir.mkdir(parents=True, exist_ok=True)

    assert len(AL_BANKS) == 50
    total_m4 = sum(b["target_m4_rules"] for b in AL_BANKS)
    assert total_m4 == 300000, f"Expected 300000 M4 total, got {total_m4}"

    taxonomy = {
        "schema_version": "1.0",
        "bank_count": len(AL_BANKS),
        "m4_target_total_rules": total_m4,
        "single_owner_policy": "Each rule belongs to exactly one primary bank AL01..AL50; cross-references use related_rule_ids and secondary tags without double-counting.",
        "banks": AL_BANKS,
    }
    (tax_dir / "al01_al50.json").write_text(json.dumps(taxonomy, ensure_ascii=False, indent=2), encoding="utf-8")

    dependency_graph = {
        "schema_version": "1.0",
        "core_chain": ["AL01/AL21 (النحو والإعراب)", "AL02/AL22/AL23 (الصرف والأبنية)", "AL07 (التشكيل والضبط)", "AL08/AL09 (الدلالة والمعاجم)", "AL03/AL04/AL05 (البلاغة)", "AL20/AL43 (لسانيات النص والتماسك)", "AL17/AL34-45 (الكتابة العلمية والجغرافية)"],
        "edges": [
            {"from": "AL02", "to": "AL07", "relation": "determines_internal_vocalization"},
            {"from": "AL01", "to": "AL07", "relation": "determines_final_case_and_mood_marks"},
            {"from": "AL07", "to": "AL08", "relation": "minimal_diacritic_change_shifts_lexical_sense"},
            {"from": "AL08", "to": "AL09", "relation": "lexical_sense_resolves_dictionary_and_geolex_entry"},
            {"from": "AL03", "to": "AL17", "relation": "qasr_brevity_and_hedging_govern_scientific_claims"},
            {"from": "AL20", "to": "AL43", "relation": "cohesion_and_anaphora_govern_paragraph_editing"},
            {"from": "AL06", "to": "AL47", "relation": "orthography_separated_from_pure_diacritization_and_bidi"},
            {"from": "AL18", "to": "AL19", "relation": "error_classification_consults_academy_decisions"},
            {"from": "AL19", "to": "AL28", "relation": "academy_decisions_distinguished_from_disputed_variants"},
            {"from": "AL29", "to": "AL13", "relation": "quranic_evidence_bound_to_verified_riwaya_and_split"},
            {"from": "AL34", "to": "AL38", "relation": "geographic_subdisciplines_enforce_semantic_risk_matrix"},
        ],
    }
    (tax_dir / "dependency_graph.json").write_text(json.dumps(dependency_graph, ensure_ascii=False, indent=2), encoding="utf-8")

    synonyms = {
        "schema_version": "1.0",
        "entries": [
            {"canonical": "الفاعل", "classical_synonyms": ["المسند إليه الفعلي"], "modern_terms": ["المسند إليه", "subject (syntactic)"], "banks": ["AL01", "AL21"]},
            {"canonical": "نائب الفاعل", "classical_synonyms": ["المفعول الذي لم يُسمَّ فاعله"], "modern_terms": ["مسند إليه مبني للمجهول", "passive subject"], "banks": ["AL01", "AL21"]},
            {"canonical": "التمييز", "classical_synonyms": ["التفسير", "التبيين"], "modern_terms": ["مميّز العدد والمقدار", "specification"], "banks": ["AL01", "AL24"]},
            {"canonical": "الممنوع من الصرف", "classical_synonyms": ["الاسم الذي لا ينصرف", "غير المنصرف"], "modern_terms": ["الممنوع من التنوين", "diptote"], "banks": ["AL01", "AL23"]},
            {"canonical": "الإعلال والإبدال", "classical_synonyms": ["التغيير الصرفي في حروف العلة"], "modern_terms": ["التناوب الصوتي الصرفي", "morphophonemic alternation"], "banks": ["AL02", "AL22"]},
            {"canonical": "همزة الوصل", "classical_synonyms": ["ألف الوصل"], "modern_terms": ["همزة ابتداء غير مقطوعة", "elidable hamza"], "banks": ["AL06"]},
            {"canonical": "الإطناب والحشو", "classical_synonyms": ["التطويل والفضول"], "modern_terms": ["التكرار غير الوظيفي", "redundancy / pleonasm"], "banks": ["AL03", "AL17", "AL20"]},
            {"canonical": "القصر", "classical_synonyms": ["الحصر"], "modern_terms": ["تقييد النطاق الدلالي", "restrictive focus"], "banks": ["AL03", "AL42"]},
            {"canonical": "التحفظ العلمي", "classical_synonyms": ["الاحتراز والتقييد"], "modern_terms": ["التحوط", "hedging / epistemic modality"], "banks": ["AL03", "AL17", "AL42"]},
            {"canonical": "السبك والحبك", "classical_synonyms": ["النظم والائتلاف"], "modern_terms": ["الاتساق والانسجام النصي", "cohesion and coherence"], "banks": ["AL20", "AL43"]},
            {"canonical": "المنسوب والعمق", "classical_synonyms": ["سطح الماء وقعر البئر"], "modern_terms": ["hydraulic head / depth to water", "water table elevation"], "banks": ["AL37", "AL08"]},
            {"canonical": "القابلية والخطر", "classical_synonyms": ["الاستعداد المكاني والضرر الواقع"], "modern_terms": ["susceptibility vs hazard vs risk"], "banks": ["AL34", "AL36", "AL38"]},
        ],
    }
    (tax_dir / "terminology_synonyms.json").write_text(json.dumps(synonyms, ensure_ascii=False, indent=2), encoding="utf-8")
    return taxonomy


def build_quranic_dev_evidence() -> dict[str, Any]:
    q_dir = ALKP_DIR / "quranic-evidence"
    q_dir.mkdir(parents=True, exist_ok=True)

    splits_manifest = json.loads((ROOT / "execution/P15/eval_splits_manifest.json").read_text(encoding="utf-8"))
    dev_refs = {tuple(x) for x in splits_manifest["strata"]["TANZIL_DEV"]["references"]}
    heldout_refs = {tuple(x) for x in splits_manifest["strata"]["TANZIL_HELD_OUT_CLASSICAL"]["references"]}
    assert dev_refs.isdisjoint(heldout_refs)

    # Read local verified Tanzil + QAC 0.4 caches
    verses_list, tanzil_prov = read_registered_tanzil()
    verse_map = {(s, a): text for s, a, text in verses_list}
    qac_words = load_qac_morphology()

    # Curated linguistic witnesses strictly in TANZIL_DEV (4,989 dev verses)
    candidates = [
        ("QEV-001", 1, 5, [1, 2], "إِيَّاكَ نَعْبُدُ", "التقديم والتأخير لإفادة القصر والاختصاص في المفعول المقدم", "AL03", "ALKP-BAL-000001", "عبد القاهر الجرجاني، دلائل الإعجاز"),
        ("QEV-002", 3, 19, [1, 2, 3, 4, 5], "إِنَّ الدِّينَ عِندَ اللَّهِ الْإِسْلَامُ", "نصب اسم إنَّ وظرفية الخبر / رفع خبرها", "AL01", "ALKP-NHW-000004", "عباس حسن، النحو الوافي؛ العكبري، التبيان"),
        ("QEV-003", 33, 40, [11, 12, 13, 14, 15], "وَكَانَ اللَّهُ بِكُلِّ شَيْءٍ عَلِيمًا", "رفع اسم كان ونصب خبرها المؤخر", "AL01", "ALKP-NHW-000004", "النحو الوافي، باب كان وأخواتها"),
        ("QEV-004", 112, 3, [1, 2, 3, 4], "لَمْ يَلِدْ وَلَمْ يُولَدْ", "جزم المضارع بـ(لم) والفرق بين المبني للمعلوم والمجهول", "AL01", "ALKP-NHW-000006", "مغني اللبيب، حرف لم"),
        ("QEV-005", 2, 80, [4, 5, 6], "لَن تَمَسَّنَا النَّارُ", "نصب الفعل المضارع بـ(لن) وإفادة تأكيد النفي المستقبلي", "AL25", "ALKP-PRT-000001", "شرح ابن عقيل، نواصب المضارع"),
        ("QEV-006", 3, 144, [1, 2, 3, 4], "وَمَا مُحَمَّدٌ إِلَّا رَسُولٌ", "القصر بالنفي والاستثناء المفرغ", "AL03", "ALKP-BAL-000001", "الخطيب القزويني، الإيضاح"),
        ("QEV-007", 2, 179, [1, 2, 3, 4], "وَلَكُمْ فِي الْقِصَاصِ حَيَاةٌ", "إيجاز القصر وتقديم الخبر الجار والمجرور على المبتدأ النكرة", "AL03", "ALKP-BAL-000002", "دلائل الإعجاز؛ الإيضاح"),
        ("QEV-008", 12, 82, [1, 2], "وَاسْأَلِ الْقَرْيَةَ", "المجاز المرسل / الحذف الإيجازي بتقدير المضاف (أهل القرية) مع القرينة", "AL04", "ALKP-BYN-000002", "تلخيص المفتاح؛ الإيضاح"),
        ("QEV-009", 93, 9, [1, 2, 3, 4], "فَأَمَّا الْيَتِيمَ فَلَا تَقْهَرْ", "تقديم المفعول به على الفعل المقترن بفاء الجزاء بعد أما الشرطية", "AL01", "ALKP-NHW-000001", "شرح ابن عقيل، باب المفعول به وشرط أما"),
        ("QEV-010", 20, 77, [6, 7], "طَرِيقًا فِي الْبَحْرِ يَبَسًا", "توصيف النعت بالمصدر/الصفة المشبهة وضبط اليَبَس", "AL02", "ALKP-MOR-000003", "شذا العرف؛ لسان العرب (يبس)"),
        ("QEV-011", 18, 94, [10, 11], "بَيْنَنَا وَبَيْنَهُمْ سَدًّا", "الفصل الظرفي في جملة الطلب وتنوين النصب في سَدًّا", "AL25", "ALKP-PRT-000002", "النحو الوافي، باب الظروف"),
        ("QEV-012", 24, 35, [1, 2, 3], "اللَّهُ نُورُ السَّمَاوَاتِ وَالْأَرْضِ", "الإضافة المعنوية وتعريف المضاف بالمعرفة وتشبيه النور", "AL04", "ALKP-BYN-000001", "أسرار البلاغة، الجرجاني"),
        ("QEV-013", 14, 24, [4, 5, 6, 7], "مَثَلًا كَلِمَةً طَيِّبَةً كَشَجَرَةٍ طَيِّبَةٍ", "أركان التشبيه التمثيلي والمطابقة الإفرادية في النعت", "AL04", "ALKP-BYN-000001", "جواهر البلاغة؛ الإيضاح"),
        ("QEV-014", 55, 7, [1, 2], "وَالسَّمَاءَ رَفَعَهَا", "باب الاشتغال (نصب الاسم المشتغل عنه بفعل محذوف يفسره المذكور)", "AL01", "ALKP-NHW-000008", "شرح ابن عقيل، باب الاشتغال"),
        ("QEV-015", 2, 282, [1, 2, 3, 4], "يَا أَيُّهَا الَّذِينَ آمَنُوا", "نداء ما فيه أل بواسطة (أيّ) وها التنبيه ووصفه بالموصول", "AL01", "ALKP-NHW-000009", "شرح ابن عقيل، باب النداء"),
        ("QEV-016", 12, 4, [6, 7, 8, 9], "رَأَيْتُ أَحَدَ عَشَرَ كَوْكَبًا", "بناء العدد المركب (أحد عشر) على فتح الجزأين وتمييزه المفرد المنصوب", "AL24", "ALKP-NUM-000002", "أوضح المسالك، باب العدد"),
        ("QEV-017", 2, 196, [25, 26, 27], "تِلْكَ عَشَرَةٌ كَامِلَةٌ", "تأكيد العدد ومطابقة التذكير والتأنيث في المفرد والوصف", "AL24", "ALKP-NUM-000001", "النحو الوافي، باب العدد"),
        ("QEV-018", 27, 44, [1, 2, 3], "قِيلَ لَهَا ادْخُلِي الصَّرْحَ", "بناء الفعل الأجوف للمجهول (قِيلَ) وهمزة الوصل في فعل الأمر الثلاثي", "AL22", "ALKP-VCONJ-000001", "التطبيق الصرفي؛ شذا العرف"),
        ("QEV-019", 21, 56, [1, 2, 3], "قَالَ بَل رَّبُّكُمْ", "حرف الإضراب (بل) للانتقال أو الإبطال بحسب السياق", "AL25", "ALKP-PRT-000003", "مغني اللبيب، حرف بل"),
        ("QEV-020", 30, 21, [11, 12], "لِّتَسْكُنُوا إِلَيْهَا", "لام التعليل الناصبة للمضارع وتعدية سكن بـ(إلى) لدلالة الطمأنينة", "AL26", "ALKP-TRN-000001", "معاني النحو؛ مفردات الراغب"),
    ]

    records: list[dict[str, Any]] = []
    for ev_id, sura, aya, tok_range, phrase, reason, bank_id, rule_id, ref_note in candidates:
        assert (sura, aya) in dev_refs, f"SPLIT LEAKAGE: {(sura, aya)} not in TANZIL_DEV!"
        assert (sura, aya) not in heldout_refs, f"SPLIT LEAKAGE: {(sura, aya)} in HELD_OUT!"
        verse_text = verse_map.get((sura, aya))
        assert verse_text and phrase in verse_text, f"Phrase mismatch in {sura}:{aya}: {phrase!r} not in {verse_text!r}"

        # Collect QAC 0.4 tags for the ayah words in tok_range
        qac_tags = []
        for w_idx in range(tok_range[0], tok_range[-1] + 1):
            segs = qac_words.get((sura, aya, w_idx), [])
            qac_tags.extend(seg["tag"] for seg in segs)
        assert qac_tags, f"Missing QAC 0.4 segments for {sura}:{aya}:{tok_range}"

        rec = {
            "evidence_id": ev_id,
            "surah_id": sura,
            "ayah_id": aya,
            "token_range": tok_range,
            "verified_focus_phrase": phrase,
            "text_version": "Tanzil-Simple-1.1",
            "script": "imlaei_simple",
            "riwaya": "Hafs_an_Asim",
            "annotation_source": "Quranic Arabic Corpus 0.4",
            "annotation_version": "0.4",
            "analysis_variant": reason,
            "witness_reason": reason,
            "bank_id": bank_id,
            "rule_id": rule_id,
            "classical_ref_note": ref_note,
            "qac_tags": qac_tags,
            "split_id": "TANZIL_DEV",
            "tanzil_sha256": tanzil_prov["sha256"],
            "verified_verbatim": True,
        }
        records.append(rec)

    out_path = q_dir / "tanzil_dev_evidence.jsonl"
    out_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n", encoding="utf-8")

    # Proof of split isolation
    proof = {
        "schema_version": 1,
        "status_v14": "PASS",
        "tanzil_dev_count": len(dev_refs),
        "tanzil_heldout_count": len(heldout_refs),
        "alkp_evidence_count": len(records),
        "heldout_overlap_count": 0,
        "tanzil_sha256": tanzil_prov["sha256"],
        "split_manifest_ref": "execution/P15/eval_splits_manifest.json",
    }
    return proof


if __name__ == "__main__":
    m = build_sources()
    t = build_taxonomy()
    q = build_quranic_dev_evidence()
    print(json.dumps({"sources": m["total_sources"], "banks": t["bank_count"], "quranic_dev_evidence": q}, ensure_ascii=False, indent=2))
