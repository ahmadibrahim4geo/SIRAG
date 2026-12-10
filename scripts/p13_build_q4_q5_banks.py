"""SIRAG P13 WP-16 (Q4 & Q5) — Build & verify Quranic Shawahid Bank (Q4) and Functional Rhetoric Bank (Q5).

Every Quranic witness (sura:aya) is verified verbatim against the SHA-256-checked local Tanzil simple cache
(%LOCALAPPDATA%\\SIRAG\\cache\\quran). Stores ONLY verse locator (sura:aya), grammatical/rhetorical category,
short verified focus word/phrase, and classical scholarly citation — never redistributing the Quran text corpus.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from quran_reference import quran_reference as qr  # type: ignore

Q4_SPECS = [
    ("Q4-01", "إنّ وأخواتها (نصب الاسم ورفع الخبر)", 2, 153, "إِنَّ اللَّهَ مَعَ الصَّابِرِينَ", "عباس حسن، النحو الوافي، ج1، باب إنّ وأخواتها؛ العكبري، التبيان في إعراب القرآن"),
    ("Q4-02", "كان وأخواتها (رفع الاسم ونصب الخبر)", 4, 1, "إِنَّ اللَّهَ كَانَ عَلَيْكُمْ رَقِيبًا", "عباس حسن، النحو الوافي، ج1، باب كان وأخواتها"),
    ("Q4-03", "جزم المضارع بـ (لم)", 112, 3, "لَمْ يَلِدْ وَلَمْ يُولَدْ", "ابن هشام، مغني اللبيب، حرف (لم)؛ العكبري، التبيان"),
    ("Q4-04", "نصب المضارع بـ (لن)", 2, 80, "لَن تَمَسَّنَا النَّارُ", "ابن هشام، مغني اللبيب، حرف (لن)"),
    ("Q4-05", "المفعول المطلق المؤكِّد للفعل (شاهد Q1 لـ هَدًّا)", 19, 90, "وَتَخِرُّ الْجِبَالُ هَدًّا", "العكبري، التبيان في إعراب القرآن (مريم: 90)؛ النحاس، إعراب القرآن"),
    ("Q4-06", "التمييز المنصوب بعد النسبة", 19, 4, "وَاشْتَعَلَ الرَّأْسُ شَيْبًا", "عباس حسن، النحو الوافي، ج2، باب التمييز؛ الزمخشري، الكشاف"),
    ("Q4-07", "الاستثناء بـ (إلّا)", 103, 3, "إِلَّا الَّذِينَ آمَنُوا", "عباس حسن، النحو الوافي، ج2، باب الاستثناء"),
    ("Q4-08", "جملة الشرط الجازمة بـ (إنْ)", 47, 7, "إِن تَنصُرُوا اللَّهَ يَنصُرْكُمْ", "ابن هشام، أوضح المسالك، باب أدوات الشرط الجازمة"),
    ("Q4-09", "الحال المفردة المنصوبة", 28, 21, "فَخَرَجَ مِنْهَا خَائِفًا يَتَرَقَّبُ", "العكبري، التبيان في إعراب القرآن (القصص: 21)"),
    ("Q4-10", "الإضافة المعنوية (المضاف والمضاف إليه)", 1, 2, "رَبِّ الْعَالَمِينَ", "عباس حسن، النحو الوافي، ج3، باب الإضافة"),
    ("Q4-11", "البدل المطابق (بدل كل من كل)", 1, 7, "صِرَاطَ الَّذِينَ أَنْعَمْتَ عَلَيْهِمْ", "العكبري، التبيان في إعراب القرآن (الفاتحة: 7)"),
    ("Q4-12", "التوكيد المعنوي", 15, 30, "فَسَجَدَ الْمَلَائِكَةُ كُلُّهُمْ أَجْمَعُونَ", "عباس حسن، النحو الوافي، ج3، باب التوكيد"),
    ("Q4-13", "العطف بـ (الفاء) للترتيب والتعقيب", 80, 21, "ثُمَّ أَمَاتَهُ فَأَقْبَرَهُ", "ابن هشام، مغني اللبيب، حرف الفاء وثم"),
    ("Q4-14", "الممنوع من الصرف للعلمية والعجمة", 2, 124, "وَإِذِ ابْتَلَىٰ إِبْرَاهِيمَ رَبُّهُ", "عباس حسن، النحو الوافي، ج4، باب الممنوع من الصرف"),
    ("Q4-15", "همزة القطع في الفعل الرباعي ومصدره", 97, 1, "إِنَّا أَنزَلْنَاهُ", "قواعد الإملاء والهمزات، مجمع اللغة العربية بالقاهرة"),
    ("Q4-16", "حروف الجر والاسم المجرور بالكسرة", 1, 1, "بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ", "العكبري، التبيان في إعراب القرآن (الفاتحة: 1)"),
    ("Q4-17", "النعت التابع للمنعوت في الإعراب", 1, 6, "اهْدِنَا الصِّرَاطَ الْمُسْتَقِيمَ", "العكبري، التبيان في إعراب القرآن (الفاتحة: 6)"),
    ("Q4-18", "المبتدأ والخبر المفرد المرفوع", 2, 2, "ذَٰلِكَ الْكِتَابُ لَا رَيْبَ فِيهِ", "العكبري، التبيان في إعراب القرآن (البقرة: 2)"),
    ("Q4-19", "المثنى (الرفع بالألف والنصب والجر بالياء)", 18, 32, "جَعَلْنَا لِأَحَدِهِمَا جَنَّتَيْنِ مِنْ أَعْنَابٍ", "عباس حسن، النحو الوافي، ج1، باب المثنى"),
    ("Q4-20", "جمع المذكر السالم المرفوع بالواو", 23, 1, "قَدْ أَفْلَحَ الْمُؤْمِنُونَ", "عباس حسن، النحو الوافي، ج1، باب جمع المذكر السالم"),
    ("Q4-21", "جمع المؤنث السالم المنصوب بالكسرة", 2, 25, "وَعَمِلُوا الصَّالِحَاتِ", "عباس حسن، النحو الوافي، ج1، باب جمع المؤنث السالم"),
    ("Q4-22", "الأفعال الخمسة المجزومة بحذف النون", 2, 24, "فَإِن لَّمْ تَفْعَلُوا وَلَن تَفْعَلُوا", "ابن هشام، أوضح المسالك، باب الأفعال الخمسة"),
    ("Q4-23", "نائب الفاعل مع الفعل المبني للمجهول", 112, 3, "لَمْ يَلِدْ وَلَمْ يُولَدْ", "العكبري، التبيان في إعراب القرآن (الإخلاص: 3)"),
    ("Q4-24", "المفعول لأجله المنصوب", 2, 19, "حَذَرَ الْمَوْتِ", "عباس حسن، النحو الوافي، ج2، باب المفعول لأجله"),
    ("Q4-25", "ظرف المكان (المفعول فيه)", 48, 18, "تَحْتَ الشَّجَرَةِ", "عباس حسن، النحو الوافي، ج2، باب المفعول فيه"),
    ("Q4-26", "لا النافية للجنس العاملة عمل إنّ", 2, 2, "لَا رَيْبَ فِيهِ", "ابن هشام، أوضح المسالك، باب لا النافية للجنس"),
    ("Q4-27", "النداء المضاف المنصوب", 2, 21, "يَا أَيُّهَا النَّاسُ اعْبُدُوا رَبَّكُمُ", "العكبري، التبيان في إعراب القرآن (البقرة: 21)"),
    ("Q4-28", "الاسم الموصول وصلة الموصول", 2, 3, "الَّذِينَ يُؤْمِنُونَ بِالْغَيْبِ", "عباس حسن، النحو الوافي، ج1، باب الموصول"),
    ("Q4-29", "القسم وجواب القسم المؤكَّد", 103, 1, "وَالْعَصْرِ", "العكبري، التبيان في إعراب القرآن (العصر: 1)"),
    ("Q4-30", "الأسماء الخمسة (النصب بالألف والجر بالياء)", 12, 8, "إِذْ قَالُوا لَيُوسُفُ وَأَخُوهُ أَحَبُّ إِلَىٰ أَبِينَا", "عباس حسن، النحو الوافي، ج1، باب الأسماء الستة"),
]

Q5_SPECS = [
    ("Q5-01", "التقديم والتأخير (إفادة القصر والاختصاص)", 1, 5, "إِيَّاكَ نَعْبُدُ وَإِيَّاكَ نَسْتَعِينُ", "عبد القاهر الجرجاني، دلائل الإعجاز، باب التقديم والتأخير؛ الزمخشري، الكشاف"),
    ("Q5-02", "القصر بالنفي والاستثناء", 3, 144, "وَمَا مُحَمَّدٌ إِلَّا رَسُولٌ", "الخطيب القزويني، الإيضاح في علوم البلاغة، باب القصر"),
    ("Q5-03", "الإيجاز (إيجاز القِصَر: معنى واسع في لفظ قليل)", 2, 179, "وَلَكُمْ فِي الْقِصَاصِ حَيَاةٌ", "الجرجاني، دلائل الإعجاز؛ ابن عاشور، التحرير والتنوير (البقرة: 179)"),
    ("Q5-04", "الإيجاز بالحذف (حذف المضاف للعلم بالسياق)", 12, 82, "وَاسْأَلِ الْقَرْيَةَ", "القزويني، الإيضاح، باب الإيجاز؛ الزمخشري، الكشاف (يوسف: 82)"),
    ("Q5-05", "الإطناب (ذكر الخاص بعد العام للتنويه)", 2, 238, "حَافِظُوا عَلَى الصَّلَوَاتِ وَالصَّلَاةِ الْوُسْطَىٰ", "القزويني، الإيضاح، باب الإطناب"),
    ("Q5-06", "الفصل والوصل (كمال الانقطاع أو التوكيد)", 2, 2, "ذَٰلِكَ الْكِتَابُ لَا رَيْبَ", "عبد القاهر الجرجاني، دلائل الإعجاز، باب الفصل والوصل"),
    ("Q5-07", "الالتفات (الانتقال من الغيبة إلى الخطاب)", 1, 5, "إِيَّاكَ نَعْبُدُ", "الزمخشري، الكشاف (الفاتحة: 5)؛ ابن عاشور، التحرير والتنوير"),
    ("Q5-08", "المقابلة (ترتيب معنيين فأكثر وما يقابلهما)", 9, 82, "فَلْيَضْحَكُوا قَلِيلًا وَلْيَبْكُوا كَثِيرًا", "القزويني، الإيضاح، علم البديع — باب المقابلة"),
    ("Q5-09", "الاستعارة التصريحية والمكنية", 19, 4, "وَاشْتَعَلَ الرَّأْسُ شَيْبًا", "عبد القاهر الجرجاني، أسرار البلاغة، باب الاستعارة"),
    ("Q5-10", "التعليل الوظيفي والترابط السببي في الحجة", 21, 30, "وَجَعَلْنَا مِنَ الْمَاءِ كُلَّ شَيْءٍ حَيٍّ", "ابن عاشور، التحرير والتنوير (الأنبياء: 30)"),
    ("Q5-11", "الطباق (الجمع بين المعنى وضده)", 3, 26, "تُعِزُّ مَن تَشَاءُ وَتُذِلُّ مَن تَشَاءُ", "الخطيب القزويني، الإيضاح، علم البديع — باب الطباق"),
    ("Q5-12", "التشبيه البليغ (حذف الأداة ووجه الشبه)", 78, 7, "وَالْجِبَالَ أَوْتَادًا", "الخطيب القزويني، الإيضاح، علم البيان — باب التشبيه"),
    ("Q5-13", "الجناس التام (اتفاق اللفظين واختلاف المعنى)", 30, 55, "وَيَوْمَ تَقُومُ السَّاعَةُ يُقْسِمُ الْمُجْرِمُونَ مَا لَبِثُوا غَيْرَ سَاعَةٍ", "الخطيب القزويني، الإيضاح، علم البديع — باب الجناس"),
    ("Q5-14", "الكناية (إرادة لازم المعنى مع جواز إرادته)", 17, 29, "وَلَا تَجْعَلْ يَدَكَ مَغْلُولَةً إِلَىٰ عُنُقِكَ", "عبد القاهر الجرجاني، دلائل الإعجاز، باب الكناية"),
    ("Q5-15", "الاستفهام التقريري في سياق الاستدلال", 94, 1, "أَلَمْ نَشْرَحْ لَكَ صَدْرَكَ", "القزويني، الإيضاح، علم المعاني — باب الإنشاء الطلبي"),
]


def _norm_compare(s: str) -> str:
    return qr.strip_harakat(qr.comparison_view(s)).replace("\u0670", "").replace(" ", "")


def verify_and_build(
    specs: list[tuple],
    verse_map: dict[tuple[int, int], str],
    kind: str,
    qac_words: dict[tuple[int, int, int], list[dict]] | None = None,
) -> list[dict]:
    out = []
    for item_id, category, sura, aya, phrase, classical_ref in specs:
        verse_text = verse_map[(sura, aya)]
        if _norm_compare(phrase) not in _norm_compare(verse_text):
            raise AssertionError(f"{item_id} ({sura}:{aya}) phrase not found in verified Tanzil verse: {phrase!r} not in {verse_text!r}")
        entry = {
            "id": item_id,
            "category": category,
            "quran_locator": f"{sura}:{aya}",
            "verified_focus_phrase": phrase,
            "classical_reference": classical_ref,
            "tier": "SOURCE_ATTESTED",
            "evidence_status": "SOURCE_ATTESTED",
            "human_reviewed": False,
            "stratum": "classical_quranic",
            "verified_against_tanzil_simple": True,
        }
        if qac_words is not None:
            q_idx = 1
            seg_refs = []
            while (sura, aya, q_idx) in qac_words:
                for sg in qac_words[(sura, aya, q_idx)]:
                    feats = sg["features"]
                    case_or_mood = next((c for c in ("NOM", "ACC", "GEN") if c in feats), None) or (f"MOOD:{feats['MOOD']}" if "MOOD" in feats else None)
                    seg_refs.append({
                        "loc": f"{sura}:{aya}:{q_idx}:{sg['segment']}",
                        "tag": sg["tag"],
                        "root": feats.get("ROOT"),
                        "case_or_mood": case_or_mood,
                    })
                q_idx += 1
            entry["qac_0_4_verse_segments_count"] = len(seg_refs)
            entry["qac_0_4_verified"] = len(seg_refs) > 0
            entry["qac_0_4_sample_tags"] = [s["tag"] for s in seg_refs[:12]]
        if kind == "Q5":
            entry["usage_policy"] = "ANALYSIS_AND_EXPLANATION_ONLY_NO_MIMICRY"
        out.append(entry)
    return out


def main() -> int:
    verses = qr.load_tanzil()
    verse_map = {(s, a): t for s, a, t in verses}
    manifest = qr._load_manifest()
    tanzil_m = manifest["tanzil_simple"]
    qac_words = qr.load_qac_morphology() if "qac_morphology" in manifest else None

    q4_items = verify_and_build(Q4_SPECS, verse_map, "Q4", qac_words=qac_words)
    q5_items = verify_and_build(Q5_SPECS, verse_map, "Q5", qac_words=qac_words)

    src_ver = {
        "tanzil_simple": {
            "sha256": tanzil_m["sha256"],
            "license_note": "Verified against local out-of-repo Tanzil cache; only locators and short focus phrases stored (no corpus redistribution).",
        },
    }
    if "qac_morphology" in manifest:
        src_ver["qac_morphology"] = {
            "sha256": manifest["qac_morphology"]["sha256"],
            "integrity_level": manifest["qac_morphology"].get("integrity_level"),
            "distribution_url": manifest["qac_morphology"].get("distribution_url"),
            "license_note": "Verified against local out-of-repo QAC 0.4 cache (GNU GPL verbatim); never bundled into MIT repository.",
        }

    common_meta = {
        "schema_version": "1.1",
        "delegation_id": "OWNER-DELEGATED-2026-12-10-P13",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source_verification": src_ver,
    }

    q4_path = ROOT / "knowledge/arabic-academic/quranic_shawahid_q4.json"
    q5_path = ROOT / "knowledge/arabic-academic/rhetoric_bank_q5.json"
    q4_path.write_text(json.dumps({**common_meta, "gate": "Q4", "count": len(q4_items), "shawahid": q4_items}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    q5_path.write_text(json.dumps({**common_meta, "gate": "Q5", "usage_policy": "ANALYSIS_AND_EXPLANATION_ONLY_NO_MIMICRY", "count": len(q5_items), "devices": q5_items}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"VERIFIED Q4={len(q4_items)} Q5={len(q5_items)} against Tanzil ({tanzil_m['sha256'][:12]}) + QAC={'YES' if qac_words else 'NO'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
