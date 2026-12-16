"""Build P15B-19 Geographic Academic Research Style Profiles, Functional Sentence Banks, and Semantic Risk Matrix."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from scripts.alkp import ALKP_DIR, ROOT


def build_profiles() -> dict[str, Any]:
    prof_dir = ALKP_DIR / "profiles"
    prof_dir.mkdir(parents=True, exist_ok=True)

    # 1. All 14 research paper sections (§8.1)
    section_profiles = {
        "schema_version": "1.0",
        "sections": [
            {"section_id": "title", "title_ar": "العنوان", "rigor_standard": "يبين الظاهرة والمجال المكاني والزمني والمنهج عند الحاجة دون وعد يتجاوز العمل", "rhetorical_mode": "توصيف محدد مقتضب", "default_writing_style": "concise", "forbidden": ["العبارات الإنشائية", "وعود تعميم غير محققة"]},
            {"section_id": "abstract", "title_ar": "الملخص", "rigor_standard": "الغرض والطريقة والنتائج المعتمدة والحدود وفق متطلبات المجلة؛ لا يذكر نتيجة ليست في المتن", "rhetorical_mode": "تلخيص علمي مكثف", "default_writing_style": "concise", "forbidden": ["إدخال نتائج أو مراجع جديدة غير موجودة بالمتن"]},
            {"section_id": "introduction", "title_ar": "المقدمة", "rigor_standard": "الانتقال من الإطار إلى المشكلة والفجوة، وإسناد الادعاءات المرجعية", "rhetorical_mode": "سياقي استدلالي", "default_writing_style": "explanatory", "forbidden": ["سرد إنشائي مطول عن تاريخ التخصص بلا صلة"]},
            {"section_id": "problem_questions", "title_ar": "مشكلة البحث والأسئلة", "rigor_standard": "صياغة قابلة للبحث ومتسقة مع البيانات والتصميم", "rhetorical_mode": "استفهامي تحليلي", "default_writing_style": "analytical", "forbidden": ["أسئلة مغلقة لا تقبل القياس أو تقرر النتيجة مسبقًا"]},
            {"section_id": "objectives_hypotheses", "title_ar": "الأهداف والفروض", "rigor_standard": "تمييز الهدف من التوقع والنتيجة؛ لا تحويل الهدف إلى حكم مثبت", "rhetorical_mode": "وظيفي إجرائي", "default_writing_style": "procedural_technical", "forbidden": ["صياغة الفرضية كحقيقة ثابتة قبل الاختبار"]},
            {"section_id": "literature_review", "title_ar": "الدراسات السابقة", "rigor_standard": "تركيب الأدلة لا سردها؛ فصل قول كل مرجع من استنتاج المؤلف", "rhetorical_mode": "مقارن نقدي تركيبي", "default_writing_style": "comparative", "forbidden": ["عرض قائمة دراسات متتالية دون مقارنة أو محور"]},
            {"section_id": "study_area", "title_ar": "منطقة الدراسة", "rigor_standard": "تحديد النطاق والحدود والوصف المكاني والزمني والمراجع؛ منع تبديل أسماء المواضع", "rhetorical_mode": "وصفي جغرافي", "default_writing_style": "descriptive_geographic", "forbidden": ["تبديل أسماء الأعلام الرسمية", "إسقاط الإحداثيات والمرجع"]},
            {"section_id": "data_methods", "title_ar": "البيانات والمنهج", "rigor_standard": "الإجراء والمدخلات والمعلمات والإصدارات والتحقق والقيود، وصياغة قابلة لإعادة الإنتاج", "rhetorical_mode": "تقني إجرائي", "default_writing_style": "procedural_technical", "forbidden": ["حذف CRS أو DEM أو NoData أو خطوات المعالجة"]},
            {"section_id": "results", "title_ar": "النتائج", "rigor_standard": "عرض المؤشرات والأنماط والقيم من دون تفسير غير مسنود", "rhetorical_mode": "وصفي تحليلي مضبوط", "default_writing_style": "analytical", "forbidden": ["إقحام السببية أو التأويل الشخصي داخل عرض الأرقام"]},
            {"section_id": "discussion", "title_ar": "المناقشة", "rigor_standard": "تفسير في حدود الأدلة ومقارنة بالدراسات وبدائل التفسير", "rhetorical_mode": "تفسيري نقدي", "default_writing_style": "critical", "forbidden": ["تعميم يتجاوز العينة أو إخفاء النتائج المخالفة"]},
            {"section_id": "conclusion", "title_ar": "الخاتمة", "rigor_standard": "استخلاص مدعوم بما سبق، دون تقديم نتيجة جديدة", "rhetorical_mode": "تركيبي موجز", "default_writing_style": "concise", "forbidden": ["بيانات أو أرقام جديدة لم تُعرض في النتائج"]},
            {"section_id": "recommendations", "title_ar": "التوصيات", "rigor_standard": "توصيات مشروطة بنتائج مثبتة ونطاق قابل للتنفيذ", "rhetorical_mode": "تطبيقي احترازي", "default_writing_style": "explanatory", "forbidden": ["توصيات قطعية مطلقة بلا دليل"]},
            {"section_id": "maps_tables_figures", "title_ar": "الخرائط والجداول والأشكال", "rigor_standard": "مصطلح موحد وعنوان واضح ووحدة ومقياس ونطاق عند الحاجة، مع إحالة مطابقة للمتن", "rhetorical_mode": "كارتوغرافي وتوثيقي", "default_writing_style": "descriptive_geographic", "forbidden": ["خريطة بلا وحدة أو مصدر", "تعارض الأرقام مع المتن"]},
            {"section_id": "footnotes_appendices_refs", "title_ar": "الحواشي والملاحق والمراجع", "rigor_standard": "حفظ النصوص المحمية والتطابق والإسناد وترقيم الجداول والملاحق", "rhetorical_mode": "توثيقي", "default_writing_style": "formal_academic", "forbidden": ["تعديل الاقتباسات الحرفية أو تغيير DOI/URL"]},
        ],
    }
    (prof_dir / "section_profiles.json").write_text(json.dumps(section_profiles, ensure_ascii=False, indent=2), encoding="utf-8")

    # 2. Domain profiles covering all 30 SIRAG geographic branches BR-01..BR-30
    human = json.loads((ROOT / "knowledge/branches/human_geography_branches.json").read_text(encoding="utf-8"))["branches"]
    phys = json.loads((ROOT / "knowledge/branches/physical_geoscience_branches.json").read_text(encoding="utf-8"))["branches"]
    domain_profiles = []
    for b in human + phys:
        domain_profiles.append({
            "branch_id": b["branch_id"],
            "title_ar": b["title_ar"],
            "title_en": b["title_en"],
            "preferred_style": "descriptive_geographic" if b["branch_id"] in {"BR-12", "BR-20", "BR-28"} else "analytical",
            "mandatory_terminology_guards": b.get("geolex_concepts", []),
            "privacy_and_ethics_guards": b.get("privacy_and_ethics_guards", []),
            "review_focus": b.get("research_routes", {}).get("review_focus", ""),
        })
    domain_profiles.append({
        "branch_id": "BR-24",
        "title_ar": "جغرافية المياه والهيدرولوجيا والمياه الجوفية",
        "title_en": "Water Geography, Surface Hydrology & Hydrogeology",
        "preferred_style": "procedural_technical",
        "mandatory_terminology_guards": ["water-table-elevation", "depth-to-water", "hydraulic-conductivity", "groundwater-recharge", "runoff-discharge"],
        "privacy_and_ethics_guards": ["private_well_coordinates_restricted", "vertical_datum_mandatory", "mass_balance_verification"],
        "review_focus": "Separate depth-to-water from hydraulic head/elevation; enforce units and vertical datum.",
    })
    (prof_dir / "domain_profiles.json").write_text(json.dumps({"schema_version": "1.0", "branches": domain_profiles}, ensure_ascii=False, indent=2), encoding="utf-8")

    # 3. Functional sentence & paragraph bank (§8.1.1 — all 16 functions)
    func_rows = [
        ("FSB-01", "definition", "تعريف", "data_methods", "الكتابة العلمية", "«يقصدُ بالمنسوبِ في هذا البحثِ الارتفاعُ بالنسبةِ إلى المرجعِ الرأسيِّ المحددِ (MSL).»", "عند تعريف متغير فيزيائي أو إجرائي له بديل قريب", "تبديل المنسوب بالعمق أو إغفال المرجع الرأسي", "«يُعرَّف المنسوب الهيدروليكي هنا بوصفه ارتفاع سطح الماء فوق متوسط سطح البحر.»", "في هذه الدراسة يُقاس المنسوب بالمتر فوق متوسط سطح البحر في جميع الآبار. وبذلك ينفصل عن عمق الماء المقيس نزولًا من فوهة البئر."),
        ("FSB-02", "framing", "تمهيد", "introduction", "الأسلوب السياقي", "«يتطلبُ تقييمُ التغيرِ المكانيِّ للغطاءِ النباتيِّ الجمعَ بينَ المؤشراتِ الطيفيةِ والمعطياتِ الميدانيةِ.»", "الانتقال من الإطار العام إلى مسوّغ المنهج", "الاستهلال بعبارات إنشائية جوفاء مثل «في عالمنا المتسارع»", "«تستدعي دراسة تباين الغطاء النباتي مواءمةً بين الرصد الفضائي والمعايرة الحقلية.»", "يشهد النطاق شبه الجاف تقلبات فصلية حادة في الكتلة الحيوية. لذا يتطلب تقييم التغير المكاني للغطاء النباتي الجمع بين المؤشرات الطيفية والمعطيات الميدانية."),
        ("FSB-03", "scope_limiting", "تحديد نطاق", "results", "الوصف المضبوط", "«تقتصرُ هذهِ النتيجةُ على المحطاتِ الداخلةِ في العينةِ خلالَ فترةِ الرصدِ.»", "ضبط حدود التعميم في النتائج والمناقشة", "تعميم النتيجة على الإقليم كله دون بيانات", "«تسري هذه المؤشرات في حدود العينة المرصودة والفترة المعلنة فقط.»", "أظهرت القراءات انخفاضًا ملحوظًا في المحطات الساحلية الأربع. وتقتصر هذه النتيجة على المحطات الداخلة في العينة خلال فترة الرصد، ولا تشمل النطاق الجبلي."),
        ("FSB-04", "causation_or_rationale", "تعليل", "data_methods", "الإجرائي", "«أُعيدَ إسقاطُ الطبقاتِ إلى نظامِ EPSG:32636 لحفظِ دقةِ حسابِ المساحاتِ بالمترِ المربعِ.»", "بيان السبب الإجرائي لاختيار معامل أو إسقاط", "حساب المساحة على إحداثيات جغرافية بالدرجات", "«اختير الإسقاط المتري تفاديًا لتشوه المساحات في الإحداثيات الجغرافية.»", "وردت البيانات الأولية بإحداثيات جغرافية غير مترية. ولذلك أُعيد إسقاط الطبقات إلى نظام EPSG:32636 لحفظ دقة حساب المساحات بالمتر المربع."),
        ("FSB-05", "contrast", "مقابلة", "discussion", "المقارن", "«في المقابلِ، أظهرَ القطاعُ الجنوبيُّ استقرارًا نسبيًا مقارنةً بالتراجعِ المسجَّلِ في الشمالِ.»", "المقابلة بين قطاعين أو فترتين بمعيار واحد", "المقارنة بين أعداد خام دون توحيد المقام", "«وعلى النقيض من القطاع الشمالي، حافظت المحطات الجنوبية على ثباتها النسبي.»", "سجّل الحوض الشمالي تراجعًا قدره 1.4 م في المنسوب خلال خمس سنوات. في المقابل، أظهر القطاع الجنوبي استقرارًا نسبيًا مقارنةً بالتراجع المسجَّل في الشمال."),
        ("FSB-06", "concession_caveat", "استدراك", "discussion", "التفسيري النقدي", "«غيرَ أنَّ محدوديةَ التغطيةِ الزمنيةِ تُقيِّدُ إمكانَ تعميمِ الاتجاهِ على المدى الطويلِ.»", "تقييد التفسير بعد عرض نتيجة إيجابية أو ارتباط", "الاستدراك بعبارة إنشائية بلا قيد فعلي", "«بيد أن غياب القياس الشتوي يحد من تعميم هذا النمط سنويًا.»", "كشفت المرئيات عن ارتفاع حرارة السطح في النطاق الصناعي. غير أن محدودية التغطية الزمنية تقيد إمكان تعميم الاتجاه على المدى الطويل."),
        ("FSB-07", "transition", "انتقال", "literature_review", "التركيبي", "«وبالانتقالِ من تقييمِ الإتاحةِ النظريةِ إلى قياسِ الزمنِ الفعليِّ على الشبكةِ، تبرزُ فجوةٌ منهجيةٌ.»", "الربط المنطقي بين محورين في المراجعة أو الفصل", "تكديس فقرات مستقلة بلا رابط وظيفي", "«وإذا ما نُظر في تكلفة الوصول الزمني بدل المسافة الخطية، يتبدى تباين إضافي.»", "ركزت الدراسات المبكرة على المسافة المستقيمة حول المراكز الصحية. وبالانتقال من تقييم الإتاحة النظرية إلى قياس الزمن الفعلي على الشبكة، تبرز فجوة منهجية واضحة."),
        ("FSB-08", "spatial_description", "وصف مكاني", "study_area", "الوصفي الجغرافي", "«يتركزُ التوزيعُ في الجزءِ الشماليِّ من منطقةِ الدراسةِ وفقَ الخريطةِ (2).»", "وصف نمط توزيع مكاني مسنود بخريطة وإحصاء", "الادعاء باتجاه أو تركز لا تثبته الخريطة", "«تتجمع القيم المرتفعة في الشطر الشمالي الغربي كما توضح الخريطة (2).»", "يمتد نطاق الدراسة من خط عرض 30.1° إلى 30.8° شمالًا. ويتركز التوزيع في الجزء الشمالي من منطقة الدراسة وفق الخريطة (2)، بينما تتباعد النقاط جنوبًا."),
        ("FSB-09", "temporal_description", "وصف زمني", "results", "التحليلي", "«تباينتْ قيمُ المؤشرِ بينَ الفترتينِ ضمنَ حدودِ البياناتِ المستخدمةِ.»", "وصف فرق بين فترتي قياس دون ادعاء مسار متصل", "ادعاء اتجاه زمني خطي من نقطتين زمنيتين فقط", "«اختلفت القيم المرصودة بين عامي 2015 و2025 وفق السجلات المتاحة.»", "قورنت مرئيتا صيف 2015 وصيف 2025 بعد المعايرة الإشعاعية. وتباينت قيم المؤشر بين الفترتين ضمن حدود البيانات المستخدمة، دون افتراض ثبات التغير سنويًا."),
        ("FSB-10", "hypothesis", "صياغة فرضية", "objectives_hypotheses", "الإجرائي", "«تفترضُ الدراسةُ وجودَ علاقةٍ عكسيةٍ بينَ المسافةِ عن الساحلِ ودرجةِ الملوحةِ الجوفيةِ.»", "طرح فرضية قابلة للاختبار قبل عرض النتائج", "صياغة الفرضية بصيغة الإثبات القطعي", "«تختبر الورقة فرضية تناقص الملوحة كلما زاد البعد عن خط الساحل.»", "بناءً على آليات تداخل مياه البحر في الخزانات الساحلية، تفترض الدراسة وجود علاقة عكسية بين المسافة عن الساحل ودرجة الملوحة الجوفية، وسيُختبر ذلك بمعامل الارتباط المكاني."),
        ("FSB-11", "interpretation", "تفسير", "discussion", "التفسيري الحذر", "«قد يُعزى هذا التباينُ إلى اختلافِ نفاذيةِ الرواسبِ الطمييةِ مقارنةً بالحجرِ الجيريِّ.»", "تقديم تفسير فيزيائي محتمل مع إبقاء البدائل مفتوحة", "الجزم بسبب وحيد لم يُعزل تجريبيًا", "«يرجح أن يسهم التغاير الصخري في تفسير جزء من هذا التباين.»", "سُجل تباطؤ في التغذية في الشريط الشرقي رغم تقارب الهطول. وقد يُعزى هذا التباين إلى اختلاف نفاذية الرواسب الطميية مقارنةً بالحجر الجيري، مع بقاء أثر الانحدار محتملًا."),
        ("FSB-12", "attribution", "إسناد", "literature_review", "المقارن النقدي", "«تتفقُ هذهِ النتيجةُ مع ما أوردهُ المصدرُ في [موضع مثبت] من حيثُ اتجاهُ التغيرِ.»", "مقارنة نتيجة بمصدر مقروء فعليًا", "تعميم توافق غير مفحوص أو اختلاق موضع صفحة", "«تتسق هذه الملاحظة مع ما وثقه الباحث [المصدر] في القسم الثالث.»", "قارنت الدراسة الحالية نتائجها بما نُشر في السجل المرجعي الموثق. وتتفق هذه النتيجة مع ما أورده المصدر في موضعه المحدد من حيث اتجاه التغير، مع اختلاف الحجم المطلق."),
        ("FSB-13", "hedging", "تحفظ", "discussion", "المتحفظ", "«تشيرُ المعطياتُ الأوليةُ إلى احتمالِ ارتباطِ الظاهرتينِ دونَ إثباتِ علاقةٍ سببيةٍ.»", "التعبير عن الارتباط في الدراسات المقطعية والوصفية", "استخدام «يثبت أن» أو «يسبب حتمًا» بلا تصميم سببي", "«ترجح البيانات ارتباط الظاهرتين ضمن نطاق الرصد.»", "كشف التحليل عن تلازم مكاني بين الكثافة المرورية وتركز الجسيمات. ومع ذلك، تشير المعطيات الأولية إلى احتمال ارتباط الظاهرتين دون إثبات علاقة سببية."),
        ("FSB-14", "limitation", "بيان حد", "data_methods", "النقدي", "«تُقيدُ دقةُ نموذجِ الارتفاعاتِ البالغةُ 30 م رصدَ الأوديةِ الفرعيةِ الضيقةِ.»", "الإفصاح عن قيود البيانات والأداة وأثرها في الدقة", "إخفاء القيد أو حذفه أثناء تقليص النص", "«يحدّ حجم الخلية (30 م) من تمييز المجاري الدقيقة.»", "اعتمد اشتقاق شبكة التصريف على بيانات SRTM بدقة 30 م. وتُقيد دقة نموذج الارتفاعات البالغة 30 م رصد الأودية الفرعية الضيقة، لذا أُشير إلى ذلك عند تفسير الرتب الدنيا."),
        ("FSB-15", "synthesis", "استخلاص", "conclusion", "التركيبي الموجز", "«تخلصُ القراءةُ المتكاملةُ للأدلةِ إلى أنَّ تركزَ الضغطِ المائيِّ محصورٌ في النطاقِ الشماليِّ.»", "تجميع النتائج المتعددة في خلاصة منضبطة في الخاتمة", "إدراج نتيجة جديدة في الخاتمة لم تظهر في المتن", "«تؤكد جملة المؤشرات المرصودة تركز الضغط المائي شمالًا.»", "تكاملت نتائج الملوحة ومراقبة الآبار وصور الأقمار في الفصل الرابع. وتخلص القراءة المتكاملة للأدلة إلى أن تركز الضغط المائي محصور في النطاق الشمالي."),
        ("FSB-16", "recommendation", "توصية", "recommendations", "التطبيقي الاحترازي", "«يمكنُ النظرُ في توسيعِ شبكةِ الرصدِ إذا أثبتَ تقييمُ التغطيةِ وجودَ فجواتٍ مكانيةٍ.»", "توصية مشروطة بمسوغ مثبت في النتائج", "إطلاق توصية قطعية بلا دليل أو خارج نطاق الدراسة", "«يوصى بدراسة جدوى إضافة محطات رصد في القطاعات غير المغطاة.»", "بيّن تحليل التغطية انخفاض كثافة المحطات في الشريط الصحراوي الشرقي. وبناءً عليه، يمكن النظر في توسيع شبكة الرصد إذا أثبت تقييم التغطية وجود فجوات مكانية."),
    ]
    with (prof_dir / "functional_sentence_bank.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for row in func_rows:
            fid, fn_en, fn_ar, sec, reg, pat, ok_ctx, avoid, alt, para = row
            f.write(json.dumps({
                "entry_id": fid,
                "function_en": fn_en,
                "function_ar": fn_ar,
                "section_role": sec,
                "register": reg,
                "conditional_pattern": pat,
                "suitable_context": ok_ctx,
                "avoid_when": avoid,
                "structural_alternative": alt,
                "full_paragraph_example": para,
                "is_template_data_only": True,
            }, ensure_ascii=False) + "\n")

    # 4. Geographic Semantic Risk Matrix (§8.1.2)
    risk_matrix = {
        "schema_version": "1.0",
        "policy": "Protected semantic distinctions in Arabic geographic/geoscience writing. Never resolve by synonym replacement or silent rewording.",
        "pairs": [
            {"id": "GSR-01", "terms": ["مناخ", "طقس"], "rule": "الطقس حالة جوية قصيرة الأمد، والمناخ متوسط إحصائي طويل الأمد؛ يمنع تبديلهما."},
            {"id": "GSR-02", "terms": ["حرارة الهواء", "حرارة سطح الأرض (LST)"], "rule": "متغيران فيزيائيان مختلفان؛ لا يُبدّل أحدهما بالآخر."},
            {"id": "GSR-03", "terms": ["الهطول", "التساقط"], "rule": "يميز المتغير المرصود (مطر/برد/ثلج) ولا يُعمم دون تعريف."},
            {"id": "GSR-04", "terms": ["الجفاف المناخي", "الجفاف الهيدرولوجي"], "rule": "ينفصل نقص الهطول عن عجز التصريف والمناسيب الجوفية."},
            {"id": "GSR-05", "terms": ["الفاصل الزمني", "الفترة المرجعية"], "rule": "الفاصل مدة القياس أو التحديث، والفترة المرجعية أساس المقارنة (Baseline)."},
            {"id": "GSR-06", "terms": ["عمق المياه", "المنسوب", "الارتفاع"], "rule": "العمق نزولًا من السطح والمنسوب صعودًا من مرجع رأسي؛ انخفاض العمق ليس انخفاض المنسوب."},
            {"id": "GSR-07", "terms": ["التدفق", "التصريف"], "rule": "يميز المفهوم الوصفي للحركة عن الحجم في وحدة الزمن (m³/s)."},
            {"id": "GSR-08", "terms": ["التغذية", "التخزين"], "rule": "التغذية تدفق داخل للخزان، والتخزين رصيد كلي أو قابل للاستخراج."},
            {"id": "GSR-09", "terms": ["الخطر (Hazard/Risk)", "القابلية (Susceptibility)", "التعرض (Exposure)", "الهشاشة (Vulnerability)"], "rule": "القابلية وحدها لا تسمى خريطة مخاطر دون التعرض والهشاشة (G-A18)."},
            {"id": "GSR-10", "terms": ["الملوحة (Salinity/TDS)", "التركيز", "الموصلية الكهربائية (EC)"], "rule": "متغيرات ووحدات قياس متمايزة (mg/L vs µS/cm)؛ لا يُدمج المصطلحان."},
            {"id": "GSR-11", "terms": ["المساحة", "الكثافة", "العدد", "المعدل"], "rule": "تُضبط المقامات ويمثّل المعدل بالكوروبليث والعدد بالرموز النسبية."},
            {"id": "GSR-12", "terms": ["المتوسط", "الوسيط"], "rule": "المتوسط الحسابي يتأثر بالقيم الشاذة بخلاف الوسيط؛ لا تبدّل بينهما."},
            {"id": "GSR-13", "terms": ["الارتباط", "السببية"], "rule": "التلازم الإحصائي لا يثبت السببية."},
            {"id": "GSR-14", "terms": ["الدلالة الإحصائية", "الأهمية التطبيقية"], "rule": "قيمة p لا تقيس حجم الأثر أو الأهمية الجغرافية."},
            {"id": "GSR-15", "terms": ["القيمة المرصودة", "القيمة المقدرة/المنمذجة"], "rule": "يُفصل القياس الحقلي المباشر عن مخرجات النمذجة والاستيفاء."},
            {"id": "GSR-16", "terms": ["الدقة المكانية", "دقة التصنيف", "الدقة الموضعية"], "rule": "حجم الخلية ≠ نسبة صحة التصنيف (OA/Kappa) ≠ خطأ الموقع الجغرافي (RMSE)."},
            {"id": "GSR-17", "terms": ["نظام الإحداثيات (CRS)", "الإسقاط (Projection)", "المرجع الجيوديسي (Datum)"], "rule": "مكونات هندسية متمايزة في الجيوديسيا."},
            {"id": "GSR-18", "terms": ["درجة (°)", "متر (m)"], "rule": "وحدتا قياس مختلفتان؛ تحسب المساحات بالإسقاط المتري لا بالدرجات."},
            {"id": "GSR-19", "terms": ["مسافة خطية إقليدية", "مسافة/زمن الشبكة"], "rule": "لا تساوي مسافة الخط المستقيم مسافة الطريق الفعلي."},
            {"id": "GSR-20", "terms": ["المقياس (Scale)", "الدقة (Resolution)"], "rule": "نسبة الخريطة ≠ تفصيل البكسل."},
            {"id": "GSR-21", "terms": ["البكسل/الخلية", "الوحدة المكانية/الإدارية"], "rule": "تجنب الخلط ومراعاة مشكلة MAUP."},
            {"id": "GSR-22", "terms": ["الإحداثيات والاتجاهات وإشاراتها"], "rule": "حماية خط الطول/العرض والإشارات السالبة والموجبة."},
            {"id": "GSR-23", "terms": ["عدم وجود بيانات (NoData)", "القيمة صفر (0)"], "rule": "الصفر قيمة مقيسة صالحة؛ لا تدمجه مع NoData."},
            {"id": "GSR-24", "terms": ["انخفاض عدد الحالات", "انخفاض المعدل"], "rule": "قد ينخفض العدد لارتفاع/نقص المقام السكاني دون تغير المعدل أو العكس."},
            {"id": "GSR-25", "terms": ["اتجاه زمني (Trend)", "فرق بين فترتين"], "rule": "نقطتان زمنيتان تظهران فرقًا فقط، لا اتجاهًا زمنيًا متصلًا."},
            {"id": "GSR-26", "terms": ["الاسم الرسمي للمكان", "الاسم التاريخي", "الاسم المحلي"], "rule": "تُحفظ التسميات الثلاث منفصلة دون طمس أو تبديل."},
        ],
    }
    (prof_dir / "geographic_semantic_risks.json").write_text(json.dumps(risk_matrix, ensure_ascii=False, indent=2), encoding="utf-8")

    # 5. Institutional Profiles (§8.3 / AL49 — honest separation without inventing unverified university rules)
    inst_profiles = {
        "schema_version": "1.0",
        "policy": "Institutional guidelines apply ONLY when selected by the researcher; they never override factual truth or core Arabic grammar.",
        "profiles": [
            {
                "profile_id": "sirag-geo-academic-default",
                "title_ar": "الملف القياسي للبحث الجغرافي العربي الرصين (SIRAG Default)",
                "writing_style": "auto_by_section",
                "register": "specialized_academic_msa",
                "numeral_style": "arabic_digits_consistent",
                "citation_style": "APA 7",
                "verification_status": "TEXT_INSPECTED",
                "notes": "Default geographic academic profile: clear rigorous MSA, section-adaptive style, GeoLex terms, conservative edits.",
            },
            {
                "profile_id": "arab-journal-geographic-abstract-250",
                "title_ar": "نموذج دورية جغرافية محكمة (ملخص <= 250 كلمة، غائب مبني للمجهول/المعلوم)",
                "writing_style": "formal_academic",
                "register": "high_rigor_msa",
                "abstract_max_words": 250,
                "citation_style": "APA 7",
                "verification_status": "REFERENCE_CHECKED",
                "notes": "Template placeholder for journal guides; exact university/journal guide PDF/URL must be supplied and verified per project (`G15B-33`).",
            },
        ],
    }
    (prof_dir / "institution_profiles.json").write_text(json.dumps(inst_profiles, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "section_profiles": len(section_profiles["sections"]),
        "domain_profiles": len(domain_profiles),
        "functional_sentences": len(func_rows),
        "semantic_risk_pairs": len(risk_matrix["pairs"]),
        "institution_profiles": len(inst_profiles["profiles"]),
    }


if __name__ == "__main__":
    print(json.dumps(build_profiles(), ensure_ascii=False, indent=2))
