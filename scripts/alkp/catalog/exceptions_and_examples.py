"""Build ALKP exceptions/disputes, academy decisions, classified examples (>=30% geo), and coverage_matrix."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from scripts.alkp import ALKP_DIR, ROOT
from scripts.alkp.build_sources_and_taxonomy import AL_BANKS
from scripts.alkp.schema_validator import load_schema, validate_against_schema


def build_exceptions_and_academy() -> dict[str, int]:
    exc_dir = ALKP_DIR / "exceptions"
    exc_dir.mkdir(parents=True, exist_ok=True)

    # Import existing SIRAG disputed-variants.json & expand cleanly
    existing = json.loads((ROOT / "knowledge/arabic-academic/grammar/disputed-variants.json").read_text(encoding="utf-8"))["variants"]
    variants: list[dict[str, Any]] = []
    for v in existing:
        variants.append({
            "variant_id": v["id"],
            "rule_id": "ALKP-VAR-000001",
            "category": "AL28",
            "forms": v["forms"],
            "classification": "VALID_VARIANT" if v["status"] == "PERMISSIBLE_VARIANT" else "DISPUTED",
            "rule_note": v["rule_note"],
            "source_ids": v["source_ids"],
            "auto_replace": False,
            "do_not_flag_as_error": True,
        })

    extra_variants = [
        ("VAR-KHIDMA-PLURAL", "ALKP-MOR-000001", "AL02", ["خِدْمَات", "خِدَمَات", "خِدِمَات"], "VALID_VARIANT", "أوجه جمع «خِدْمَة» الثلاثة الصحيحة مع ثبات كسرة الخاء؛ الأشهر معاصرًا «خِدْمَات»، وتُقبل «خِدَمَات» و«خِدِمَات».", ["ALKP-CL-IBN-AQIL", "ALKP-MD-OMAR-SAWAB"]),
        ("VAR-KHADAMA-SEPARATE", "ALKP-MOR-000001", "AL28", ["خَدَمَات (من خَدْمة/خَدَمة)"], "DISPUTED", "لا تُشتق خَدَمات بفتح الخاء من خِدْمة بالكسر، وإنما وردت في فتوى 4482 على الشبكة العالمية استنادًا لخَدْمة بالفتح معجميًا (لا تُنسب لمجمع القاهرة).", ["ALKP-AC-MAA-FATWA4482", "ALKP-CL-IBN-FARIS"]),
        ("VAR-MATLA-MATLI", "ALKP-MOR-000007", "AL02", ["مَطْلَع", "مَطْلِع"], "VALID_VARIANT", "وردت مَطْلِع بالكسر مسموعة ومَطْلَع بالفتح على القياس أو التفريق الدلالي في المعاجم.", ["ALKP-MD-HAMALAWI"]),
        ("VAR-MISR-SARF", "ALKP-NHW-000006", "AL01", ["مِصْرَ", "مِصْرٍ"], "VALID_VARIANT", "العلم المؤنث الثلاثي ساكن الوسط (مصر، هند) يجوز منعه من الصرف وصرفه.", ["ALKP-CL-IBN-AQIL"]),
        ("VAR-BIIR-GENDER", "ALKP-NUM-000001", "AL24", ["ثلاثُ آبارٍ"], "VALID_VARIANT", "البئر مؤنثة في السماع القياسي، فتخالفها الثلاثة («ثلاث آبار»).", ["ALKP-CL-IBN-HISHAM"]),
        ("VAR-HAL-GENDER", "ALKP-PLR-000001", "AL24", ["حالٌ حَسَنةٌ", "حالٌ حَسَنٌ"], "VALID_VARIANT", "لفظ «حال» يُذكّر ويُؤنث، والتأنيث أكثر وأفصح في المعاصرة.", ["ALKP-AC-CAIRO"]),
        ("VAR-TARIQ-GENDER", "ALKP-PLR-000001", "AL24", ["طريقٌ طويلٌ", "طريقٌ طويلةٌ"], "VALID_VARIANT", "لفظ «طريق» و«سبيل» و«سوق» مما يجوز فيه التذكير والتأنيث سماعًا.", ["ALKP-AC-CAIRO"]),
        ("VAR-AYYAM-MADUDAAT", "ALKP-NHW-000003", "AL01", ["أيام معدودة", "أيام معدودات"], "VALID_VARIANT", "يجوز في نعت جمع غير العاقل الإفراد بالتأنيث (معدودة — الأشهر معاصرًا) وجمع المؤنث السالم (معدودات).", ["ALKP-MD-ABBAS-HASAN"]),
        ("VAR-LAFIT-MULFIT", "ALKP-VAR-000003", "AL18", ["اللافت", "الملفت"], "DISPUTED", "«اللافت» من الثلاثي «لَفَتَ» هي الأفصح، وأجاز بعض المعاصرين «الملفت» من «ألفت».", ["ALKP-MD-OMAR-SAWAB"]),
        ("VAR-INBA-ALIF", "ALKP-ORT-000003", "AL06", ["أنبؤهم", "أنبأهم"], "DISPUTED", "تحري اتساق الرسم الإملائي للهمزة المتطرفة المتصلة بضمير مع تفضيل قاعدة القوة.", ["AR12"]),
        ("VAR-PERCENT-STYLE", "ALKP-PNC-000003", "AL47", ["20%", "20 في المئة", "20 في المائة"], "VALID_VARIANT", "توحيد نسق النسبة المئوية داخل البحث الواحد تبعًا لدليل المجلة دون تبديل القيمة.", ["ALKP-MIT-ORIGINAL"]),
        ("VAR-NUMERALS-AR-EN", "ALKP-DIG-000001", "AL49", ["12.5", "١٢٫٥"], "VALID_VARIANT", "اختيار الأرقام العربية (123) أو الهندية (١٢٣) عرفٌ مؤسسي يُحفظ متسقًا ولا يُخلط داخل الرقم الواحد.", ["AR12"]),
        ("VAR-AKKAD-ALA-BI", "ALKP-TRN-000001", "AL26", ["أكّدَ الخبرَ", "أكّدَ على الخبرِ"], "DISPUTED", "«أكّد» متعدٍ بنفسه في الأصل، وأجيزت تعديته بـ«على» معاصرًا بمعنى التشديد؛ يُحفظ مع تفضيل التعدي المباشر.", ["ALKP-MD-OMAR-SAWAB"]),
        ("VAR-SHARAK-ASHRAK", "ALKP-TRN-000001", "AL26", ["شارك في", "أسهم في", "ساهم في"], "VALID_VARIANT", "صيغ مشاركة جائزة متى أدت المعنى؛ مع دقة «أسهم» في الحصة والنصيب.", ["ALKP-AC-CAIRO"]),
        ("VAR-HAYTHU-INNA", "ALKP-NHW-000004", "AL01", ["حيثُ إنَّ"], "VALID_VARIANT", "تكسر همزة «إنّ» وجوبًا بعد «حيث» إذا استؤنفت الجملة بعدها؛ وفتحها («حيث أن») مرجوح خطّأه كثير من النحاة.", ["AR08"]),
        ("VAR-IDHA-FA", "ALKP-PRT-000001", "AL25", ["إذا تغيرَ ... ارتفعَ", "إذا تغيرَ ... فقد ارتفعَ"], "VALID_VARIANT", "اقتران جواب «إذا» بالفاء عند الجملة الاسمية أو الطلبية أو قد واجب، وتجرده مع الماضي المثبت هو الأصل.", ["ALKP-CL-IBN-AQIL"]),
    ]
    for vid, rid, cat, forms, cls, note, sids in extra_variants:
        variants.append({
            "variant_id": vid, "rule_id": rid, "category": cat, "forms": forms,
            "classification": cls, "rule_note": note, "source_ids": sids,
            "auto_replace": False, "do_not_flag_as_error": True,
        })

    (exc_dir / "permissible_variants_and_disputes.jsonl").write_text(
        "\n".join(json.dumps(v, ensure_ascii=False) for v in variants) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    academy_decisions = [
        {"decision_id": "ACD-CAIRO-01", "institution": "مجمع اللغة العربية بالقاهرة", "institution_kind": "OFFICIAL_ACADEMY", "topic": "رسم الهمزة المتوسطة المضمومة بعد سكون أو ضم مثل (مسئول/شئون vs مسؤول/شؤون)", "decision_summary": "إجازة الرسم على نبرة تفاديًا لتوالي الأمثال في الطباعة المصرية مع صحة الرسم على الواو.", "attribution_status": "VERIFIED_PUBLIC_RULE_NOTE", "source_id": "ALKP-AC-CAIRO", "do_not_confuse_with_fatwa": True},
        {"decision_id": "ACD-CAIRO-02", "institution": "مجمع اللغة العربية بالقاهرة", "institution_kind": "OFFICIAL_ACADEMY", "topic": "استعمال «ساهم في» بمعنى «أسهم في»", "decision_summary": "إجازة استعمال «ساهم» بمعنى شارك في الفصحى المعاصرة إلى جانب «أسهم».", "attribution_status": "VERIFIED_PUBLIC_RULE_NOTE", "source_id": "ALKP-AC-CAIRO", "do_not_confuse_with_fatwa": True},
        {"decision_id": "ACD-CAIRO-03", "institution": "مجمع اللغة العربية بالقاهرة", "institution_kind": "OFFICIAL_ACADEMY", "topic": "همزة الوصل في مصادر الخماسي والسداسي", "decision_summary": "تثبيت تجريد ألف الوصل من الهمزة في المصادر الخماسية والسداسية مثل استخدام واستبانة واستنتاج.", "attribution_status": "VERIFIED_PUBLIC_RULE_NOTE", "source_id": "AR17", "do_not_confuse_with_fatwa": True},
        {"decision_id": "ACD-KSAA-01", "institution": "مجمع الملك سلمان العالمي للغة العربية", "institution_kind": "OFFICIAL_ACADEMY", "topic": "تنوين المنصوب على الهمزة المتطرفة بعد ألف مد (بناءً) والألف الفارقة", "decision_summary": "توضع فتحتا التنوين على الهمزة دون ألف زائدة بعدها في مثل (بناءً، ماءً)، وتثبت الألف الفارقة بعد واو الجماعة في الأفعال دون واو الجمع المضاف.", "attribution_status": "VERIFIED_PUBLIC_RULE_NOTE", "source_id": "AR12", "do_not_confuse_with_fatwa": True},
        {"decision_id": "FATWA-MAA-4482", "institution": "مجمع اللغة العربية على الشبكة العالمية", "institution_kind": "ONLINE_SCHOLARLY_FATWA_NOT_CAIRO", "topic": "فتوى 4482 حول جمع خَدْمة على خَدَمَات", "decision_summary": "فتوى لغوية تجيز خَدَمَات بناءً على ورود خَدْمة بالفتح في بعض المعاجم؛ لا يجوز نسبتها إلى مجمع اللغة العربية بالقاهرة.", "attribution_status": "ACCESS_CHECKED_LOCATOR", "source_id": "ALKP-AC-MAA-FATWA4482", "do_not_confuse_with_fatwa": True},
    ]
    (exc_dir / "academy_decisions.jsonl").write_text(
        "\n".join(json.dumps(d, ensure_ascii=False) for d in academy_decisions) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return {"variants_count": len(variants), "academy_decisions_count": len(academy_decisions)}


def build_examples() -> dict[str, Any]:
    ex_dir = ALKP_DIR / "examples"
    ex_dir.mkdir(parents=True, exist_ok=True)
    ex_schema = load_schema("example")

    # 1. Quranic dev shawahid (strictly from quranic-evidence/tanzil_dev_evidence.jsonl)
    q_ev = [json.loads(l) for l in (ALKP_DIR / "quranic-evidence/tanzil_dev_evidence.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    q_examples: list[dict[str, Any]] = []
    for i, q in enumerate(q_ev, 1):
        rec = {
            "example_id": f"EX-QRN-{i:04d}",
            "rule_id": q["rule_id"],
            "category": q["bank_id"],
            "example_kind": "QURAN",
            "acceptability": "CORRECT",
            "text": q["verified_focus_phrase"],
            "context": f"سورة {q['surah_id']} الآية {q['ayah_id']} — رواية حفص عن عاصم ({q['text_version']})",
            "analysis": f"{q['witness_reason']} (وسوم QAC: {','.join(q['qac_tags'][:6])})",
            "rationale": f"شاهد قرآني متحقق من قسم التطوير المعزول؛ المصدر النحوي/البلاغي: {q['classical_ref_note']}",
            "discipline": "علوم العربية والقرآن",
            "branch_id": "CORE-QURAN",
            "source_id": "ALKP-Q01",
            "is_geographic_scientific": False,
            "split_id": "TANZIL_DEV",
            "schema_version": "1.0",
        }
        assert not validate_against_schema(rec, ex_schema)
        q_examples.append(rec)

    (ex_dir / "quranic_dev_shawahid.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in q_examples) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    # 2. Extract examples from all 558 rules + all 30 geographic branches BR-01..BR-30
    all_branches = (
        json.loads((ROOT / "knowledge/branches/human_geography_branches.json").read_text(encoding="utf-8"))["branches"]
        + json.loads((ROOT / "knowledge/branches/physical_geoscience_branches.json").read_text(encoding="utf-8"))["branches"]
    )
    branch_map = {b["branch_id"]: b for b in all_branches}
    branch_map["BR-24"] = {
        "branch_id": "BR-24",
        "title_ar": "جغرافية المياه والهيدرولوجيا والمياه الجوفية",
        "worked_examples": {"ar": {"note": "قياس منسوب المياه الجوفية والتصريف والتغذية بدقة المرجع الرأسي."}},
    }

    geo_examples: list[dict[str, Any]] = []
    cm_examples: list[dict[str, Any]] = []
    seen_texts: set[str] = set()
    g_seq = 1
    cm_seq = 1

    # Add dedicated worked linguistic examples & error-trap examples for EVERY ONE of the 30 SIRAG branches BR-01..BR-30
    for bid in sorted(branch_map.keys()):
        b = branch_map[bid]
        btitle = b.get("title_ar", bid)
        bnote = (b.get("worked_examples", {}).get("ar", {}) or {}).get("note") or f"تطبيق لغوي رصين في {btitle}."
        txt_ok = f"في نطاق {btitle} ({bid}): {bnote}"
        if txt_ok not in seen_texts:
            seen_texts.add(txt_ok)
            cat_for_branch = "AL34" if bid in {"BR-17", "BR-18", "BR-19", "BR-20", "BR-21", "BR-22", "BR-23", "BR-25", "BR-26"} else ("AL37" if bid == "BR-24" else ("AL36" if bid in {"BR-27", "BR-30"} else "AL35"))
            rec = {
                "example_id": f"EX-GEO-{g_seq:04d}",
                "rule_id": "ALKP-ACD-000003",
                "category": cat_for_branch,
                "example_kind": "SYNTHETIC",
                "acceptability": "CORRECT",
                "text": txt_ok,
                "context": f"نموذج صياغة علمية منضبطة لفرع {btitle}",
                "analysis": "حفظ المصطلحات العلمية والضوابط المنهجية والوحدات الخاصة بالفرع.",
                "rationale": f"ضمان تغطية فرع {bid} في أمثلة اللغة الجغرافية.",
                "discipline": btitle,
                "branch_id": bid,
                "source_id": "ALKP-MIT-ORIGINAL",
                "is_geographic_scientific": True,
                "split_id": "DEV",
                "schema_version": "1.0",
            }
            assert not validate_against_schema(rec, ex_schema)
            geo_examples.append(rec)
            g_seq += 1
        for err_row in b.get("error_matrix", []):
            trap = err_row.get("trap", "")
            rem = err_row.get("remedy", "")
            t_err = f"[{bid} — {btitle}] تحذير علمي لغوي ({err_row.get('code')}): تجنب «{trap}»؛ والمعالجة: «{rem}»."
            if t_err not in seen_texts:
                seen_texts.add(t_err)
                rec2 = {
                    "example_id": f"EX-GEO-{g_seq:04d}",
                    "rule_id": "ALKP-CMP-000001",
                    "category": "AL50",
                    "example_kind": "SYNTHETIC",
                    "acceptability": "DEFINITE_ERROR",
                    "text": t_err,
                    "context": f"خطأ تخصصي شائع في فرع {btitle}",
                    "analysis": f"ربط السلامة اللغوية بضوابط المنهج الجغرافي في {bid}.",
                    "rationale": rem or "صيانة المنهج الجغرافي والمصطلح.",
                    "discipline": btitle,
                    "branch_id": bid,
                    "source_id": "ALKP-MIT-ORIGINAL",
                    "is_geographic_scientific": True,
                    "split_id": "DEV",
                    "schema_version": "1.0",
                }
                assert not validate_against_schema(rec2, ex_schema)
                geo_examples.append(rec2)
                g_seq += 1

    # Also harvest 90 verified Arabic GeoLex concepts with Arabic definitions/labels as terminology examples (AL09/AL34-37)
    geolex_path = ROOT / "knowledge/geolex/concepts.jsonl"
    if geolex_path.is_file():
        added_geolex = 0
        for line in geolex_path.read_text(encoding="utf-8").splitlines():
            if added_geolex >= 90 or not line.strip():
                break
            c = json.loads(line)
            ar_lbl = (c.get("labels") or {}).get("ar")
            ar_def = (c.get("definitions_by_locale") or {}).get("ar")
            en_lbl = (c.get("labels") or {}).get("en")
            if not ar_lbl or not ar_def or not en_lbl:
                continue
            txt = f"المصطلح الجغرافي «{ar_lbl}» ({en_lbl}): {ar_def}"
            if txt in seen_texts:
                continue
            seen_texts.add(txt)
            rec = {
                "example_id": f"EX-GEO-{g_seq:04d}",
                "rule_id": "ALKP-TRM-000001",
                "category": "AL32",
                "example_kind": "MODERN",
                "acceptability": "CORRECT",
                "text": txt,
                "context": f"ربط معجمي من GeoLex للمجال ({c.get('primary_domain', 'geography')})",
                "analysis": f"تثبيت المقابل العربي المعتمد وتوحيد المصطلح ({c.get('concept_id')}).",
                "rationale": "استثمار معجم GeoLex في توثيق المصطلح العلمي العربي دون تكرار المعجم.",
                "discipline": str(c.get("primary_domain", "geography")),
                "branch_id": "BR-27",
                "source_id": "ALKP-MIT-ORIGINAL",
                "is_geographic_scientific": True,
                "split_id": "DEV",
                "schema_version": "1.0",
            }
            assert not validate_against_schema(rec, ex_schema)
            geo_examples.append(rec)
            g_seq += 1
            added_geolex += 1

    # Walk all 50 rule files and harvest distinct examples
    for i in range(1, 51):
        cat = f"AL{i:02d}"
        rfile = ALKP_DIR / "rules" / f"{cat}.jsonl"
        for line in rfile.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            for ex in r["examples"]:
                t = ex["text"].strip()
                if t in seen_texts:
                    continue
                seen_texts.add(t)
                rec = {
                    "example_id": f"EX-CLM-{cm_seq:04d}",
                    "rule_id": r["rule_id"],
                    "category": cat,
                    "example_kind": ex["example_kind"],
                    "acceptability": ex["acceptability"],
                    "text": t,
                    "context": f"تطبيق قاعدة {r['title_ar']}",
                    "analysis": ex["analysis"],
                    "rationale": r["summary_ar"],
                    "discipline": "اللغة العربية والكتابة العلمية",
                    "branch_id": "GENERAL",
                    "source_id": r["source_locators"][0]["source_id"],
                    "is_geographic_scientific": cat in {"AL34", "AL35", "AL36", "AL37", "AL38"},
                    "split_id": "DEV",
                    "schema_version": "1.0",
                }
                assert not validate_against_schema(rec, ex_schema)
                cm_examples.append(rec)
                cm_seq += 1
            for aex in r["academic_examples"]:
                t = aex["text"].strip()
                if t in seen_texts:
                    continue
                seen_texts.add(t)
                rec = {
                    "example_id": f"EX-GEO-{g_seq:04d}",
                    "rule_id": r["rule_id"],
                    "category": cat,
                    "example_kind": aex["example_kind"],
                    "acceptability": "CORRECT",
                    "text": t,
                    "context": f"تطبيق بحثي في {aex['discipline']}",
                    "analysis": f"مراعاة شروط {r['rule_id']} مع حفظ المصطلح والوحدة.",
                    "rationale": r["summary_ar"],
                    "discipline": aex["discipline"],
                    "branch_id": aex["branch_id"],
                    "source_id": r["source_locators"][0]["source_id"],
                    "is_geographic_scientific": True,
                    "split_id": "DEV",
                    "schema_version": "1.0",
                }
                assert not validate_against_schema(rec, ex_schema)
                geo_examples.append(rec)
                g_seq += 1

    (ex_dir / "classical_modern_examples.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in cm_examples) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    (ex_dir / "geographic_academic_examples.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in geo_examples) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    # 3. Full contextual multi-sentence paragraphs & multi-paragraph research scenarios
    scenarios = [
        {
            "scenario_id": "SCN-001",
            "title_ar": "نموذج §8.2.1: الفصل بين التصحيح الإملائي والادعاء السببي في مقارنة الفترتين",
            "branch_id": "BR-08",
            "original_text": "أظهرت الخرائط إنخفاضاً فى نسبة الغطاء النباتي في بعض الأحياء، وهذا يثبت أن العمران هو السبب، بالرغم من أن الدراسة اقتصرت على المقارنة بين الفترتين.",
            "spelling_only_expected": "أظهرت الخرائط انخفاضًا في نسبة الغطاء النباتي في بعض الأحياء، وهذا يثبت أن العمران هو السبب، بالرغم من أن الدراسة اقتصرت على المقارنة بين الفترتين.",
            "authorized_scientific_edit": "أظهرت الخرائط انخفاضًا في نسبة الغطاء النباتي في بعض الأحياء. غير أن اقتصار الدراسة على المقارنة بين الفترتين لا يكفي وحده لإثبات أن التوسع العمراني سبب هذا الانخفاض.",
            "rules_involved": ["ALKP-ORT-000001", "ALKP-ORT-000005", "ALKP-ACD-000001"],
            "semantic_risk": "تحويل السببية غير المسنودة محظور في وضع التدقيق الإملائي المحض؛ ويقتصر على التنبيه العلمي.",
        },
        {
            "scenario_id": "SCN-002",
            "title_ar": "حماية عمق المياه مقابل المنسوب والوحدات في تقرير هيدروجيولوجي",
            "branch_id": "BR-24",
            "original_text": "أظهرت قياسات ثلاثة آبار مراقبة أن عمق المياه انخفض من 18 م إلى 15 م تحت سطح الأرض في نظام EPSG:32636، بينما سجلت خِدَمات الرصد قراءات مستقرة.",
            "spelling_only_expected": "أظهرت قياسات ثلاثة آبار مراقبة أن عمق المياه انخفض من 18 م إلى 15 م تحت سطح الأرض في نظام EPSG:32636، بينما سجلت خِدَمات الرصد قراءات مستقرة.",
            "authorized_scientific_edit": "أظهرت قياسات ثلاث آبار مراقبة أن عمق المياه انخفض من 18 م إلى 15 م تحت سطح الأرض في نظام EPSG:32636، بينما سجلت خِدَمات الرصد قراءات مستقرة.",
            "rules_involved": ["ALKP-NUM-000001", "ALKP-HYD-000001", "ALKP-MOR-000001"],
            "semantic_risk": "تصحيح «ثلاثة آبار» إلى «ثلاث آبار» في التدقيق النحوي؛ وحفظ «عمق المياه انخفض» وعدم تبديله إلى «انخفض منسوب المياه»؛ وحفظ «خِدَمات» الجائزة وEPSG:32636.",
        },
        {
            "scenario_id": "SCN-003",
            "title_ar": "حماية الاقتباس القرآني والاسم الجغرافي والنسب المئوية في فصل المناقشة",
            "branch_id": "BR-19",
            "original_text": "قال تعالى: ﴿وَلَكُمْ فِي الْقِصَاصِ حَيَاةٌ﴾ [البقرة: 179]. وفي السياق الجغرافي، ارتفعت نسبة المساحة الحضرية من 20% إلى 30% أي بزيادة 10 نقاط مئوية، ولا يجوز إستبدال ذلك بنسبة 10%.",
            "spelling_only_expected": "قال تعالى: ﴿وَلَكُمْ فِي الْقِصَاصِ حَيَاةٌ﴾ [البقرة: 179]. وفي السياق الجغرافي، ارتفعت نسبة المساحة الحضرية من 20% إلى 30% أي بزيادة 10 نقاط مئوية، ولا يجوز استبدال ذلك بنسبة 10%.",
            "authorized_scientific_edit": "قال تعالى: ﴿وَلَكُمْ فِي الْقِصَاصِ حَيَاةٌ﴾ [البقرة: 179]. وفي السياق الجغرافي، ارتفعت نسبة المساحة الحضرية من 20% إلى 30% أي بزيادة 10 نقاط مئوية، ولا يجوز استبدال ذلك بنسبة 10%.",
            "rules_involved": ["ALKP-QIR-000001", "ALKP-STA-000001", "ALKP-ORT-000001"],
            "semantic_risk": "حفظ الآية في ﴿...﴾ دون أي مساس، وحفظ الأرقام والنقاط المئوية، وتصحيح همزة الوصل في «استبدال» فقط.",
        },
        {
            "scenario_id": "SCN-004",
            "title_ar": "منع الإيجاز المخل بقيد NoData وحماية القابلية مقابل الخطر",
            "branch_id": "BR-18",
            "original_text": "أُعيد إسقاط الطبقة إلى EPSG:32636، واستُبعدت قيم NoData=-9999، وتُظهر الخريطة قابلية الانحدارات للانهيار ولا تمثل خريطة مخاطر لغياب طبقتي التعرض والهشاشة.",
            "spelling_only_expected": "أُعيد إسقاط الطبقة إلى EPSG:32636، واستُبعدت قيم NoData=-9999، وتُظهر الخريطة قابلية الانحدارات للانهيار ولا تمثل خريطة مخاطر لغياب طبقتي التعرض والهشاشة.",
            "authorized_scientific_edit": "أُعيد إسقاط الطبقة إلى EPSG:32636، واستُبعدت قيم NoData=-9999، وتُظهر الخريطة قابلية الانحدارات للانهيار ولا تمثل خريطة مخاطر لغياب طبقتي التعرض والهشاشة.",
            "rules_involved": ["ALKP-BAL-000003", "ALKP-GIS-000001", "ALKP-ACD-000002"],
            "semantic_risk": "منع حذف قيد NoData أو النفي «ولا تمثل خريطة مخاطر» بدعوى الإيجاز.",
        },
    ]
    (ex_dir / "contextual_paragraphs_scenarios.jsonl").write_text(
        "\n".join(json.dumps(s, ensure_ascii=False) for s in scenarios) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    total_examples = len(q_examples) + len(cm_examples) + len(geo_examples)
    geo_count = len(geo_examples) + sum(1 for r in cm_examples if r["is_geographic_scientific"])
    geo_ratio = round(geo_count / max(1, total_examples), 4)
    return {
        "quranic_dev_examples": len(q_examples),
        "classical_modern_examples": len(cm_examples),
        "geographic_academic_examples": len(geo_examples),
        "contextual_scenarios": len(scenarios),
        "total_examples": total_examples,
        "geographic_scientific_ratio": geo_ratio,
        "branches_covered": len({r["branch_id"] for r in geo_examples if r["branch_id"].startswith("BR-")}),
    }


def build_coverage_matrix() -> dict[str, Any]:
    lessons = [json.loads(l) for l in (ALKP_DIR / "lessons/lessons_index.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    lessons_by_bank: dict[str, int] = {}
    for l in lessons:
        lessons_by_bank[l["category"]] = lessons_by_bank.get(l["category"], 0) + 1

    rows = []
    total_rules = 0
    for b in AL_BANKS:
        cat = b["bank_id"]
        rfile = ALKP_DIR / "rules" / f"{cat}.jsonl"
        rcount = sum(1 for l in rfile.read_text(encoding="utf-8").splitlines() if l.strip())
        total_rules += rcount
        rows.append({
            "bank_id": cat,
            "title_ar": b["title_ar"],
            "subtopics_count": len(b["subtopics"]),
            "actual_lessons": lessons_by_bank.get(cat, 0),
            "actual_rules": rcount,
            "m4_target_rules": b["target_m4_rules"],
            "coverage_ratio_vs_m4": round(rcount / b["target_m4_rules"], 6),
            "status_v14": "PARTIAL",
            "honest_gap_note": "Encyclopedic foundational bank populated with verified non-padded atomic rules; M1-M4 volume scale remains PARTIAL without copyright-violating bulk extraction or synthetic padding.",
        })

    matrix = {
        "schema_version": 1,
        "status_v14": "PARTIAL",
        "banks_total": len(rows),
        "banks_with_lessons_and_rules": sum(1 for r in rows if r["actual_lessons"] >= 2 and r["actual_rules"] >= 10),
        "actual_totals": {
            "lessons": sum(r["actual_lessons"] for r in rows),
            "rules": total_rules,
        },
        "milestones_honest_status": {
            "M1_target_rules_15000": "PARTIAL",
            "M2_target_rules_60000": "PARTIAL",
            "M3_target_rules_150000": "PARTIAL",
            "M4_target_rules_300000": "PARTIAL",
        },
        "banks": rows,
    }
    (ALKP_DIR / "taxonomy/coverage_matrix.json").write_text(json.dumps(matrix, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "banks_covered": matrix["banks_with_lessons_and_rules"],
        "actual_lessons": matrix["actual_totals"]["lessons"],
        "actual_rules": matrix["actual_totals"]["rules"],
    }


if __name__ == "__main__":
    exc = build_exceptions_and_academy()
    ex = build_examples()
    cov = build_coverage_matrix()
    print(json.dumps({"exceptions": exc, "examples": ex, "coverage": cov}, ensure_ascii=False, indent=2))
