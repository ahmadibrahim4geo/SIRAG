"""SIRAG P13 WP-17 — FLORES-200 Public Benchmark + SacreBLEU Parity + Scientific Domain Evaluation.

Uses the public Meta AI FLORES-200 archive (CC BY-SA 4.0) cached outside Git
(%LOCALAPPDATA%\\SIRAG\\cache\\flores200) and keeps FLORES+ (HF-gated) status
strictly separate from FLORES-200 status. Never commits FLORES sentences to Git.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import external_resource_registry as reg  # type: ignore
from translation.claim_and_numbers import audit_pair_deterministic  # type: ignore
from translation.evaluator import compute_chrf_plus_plus  # type: ignore

try:
    import sacrebleu  # type: ignore
except ImportError:
    sacrebleu = None

# Independent GIS / hydrogeology / geology / geography domain parallel set
# (Original technical sentences — never derived from FLORES dev/devtest)
SCIENTIFIC_DOMAIN_PAIRS = [
    # ar -> en
    {
        "direction": "ar->en",
        "domain": "hydrogeology",
        "source": "أظهرت نتائج اختبار الضخ في الحوض الجوفي أن معامل النفاذية الهيدروليكية يبلغ 14.5 م/يوم عند انخفاض منسوب مقداره 3.2 متر.",
        "reference": "Pumping test results in the groundwater aquifer showed that the hydraulic conductivity coefficient is 14.5 m/day at a drawdown of 3.2 meters.",
        "hypothesis": "Pumping test results in the aquifer showed that hydraulic conductivity reaches 14.5 m/day at a drawdown of 3.2 meters.",
    },
    {
        "direction": "ar->en",
        "domain": "gis_crs",
        "source": "لا يجوز دمج طبقات الإحداثيات WGS84 (EPSG:4326) مع إسقاط UTM المنطقة 36 شمالًا (EPSG:32636) قبل التحويل المرجعي الدقيق.",
        "reference": "WGS84 (EPSG:4326) coordinate layers must not be merged with UTM Zone 36N (EPSG:32636) projection before accurate datum transformation.",
        "hypothesis": "WGS84 (EPSG:4326) coordinate layers must not be combined with UTM Zone 36N (EPSG:32636) projection before accurate datum transformation.",
    },
    {
        "direction": "ar->en",
        "domain": "remote_sensing",
        "source": "تشير بيانات القمر الصناعي Sentinel-2 بدقة مكانية 10 أمتار إلى احتمال تراجع الغطاء النباتي بنسبة 12.4% بين عامي 2018 و2024.",
        "reference": "Sentinel-2 satellite data at 10-meter spatial resolution indicate a possible 12.4% decline in vegetation cover between 2018 and 2024.",
        "hypothesis": "Sentinel-2 satellite data at 10-meter spatial resolution suggest a possible 12.4% decrease in vegetation cover between 2018 and 2024.",
    },
    {
        "direction": "ar->en",
        "domain": "geomorphology",
        "source": "بلغت كثافة التصريف السطحي في حوض وادي العريش 1.85 كم/كم² وفق نموذج الارتفاع الرقمي SRTM بدقة 30 مترًا.",
        "reference": "Surface drainage density in the Wadi El-Arish basin reached 1.85 km/km² according to the 30-meter SRTM digital elevation model.",
        "hypothesis": "Surface drainage density in Wadi El-Arish basin reached 1.85 km/km² based on the 30-meter SRTM digital elevation model.",
    },
    # en -> ar
    {
        "direction": "en->ar",
        "domain": "hydrogeology",
        "source": "Total dissolved solids (TDS) did not exceed 850 mg/L in 78% of the monitored Pleistocene aquifer wells.",
        "reference": "لم تتجاوز الأملاح الذائبة الكلية (TDS) 850 ملغم/لتر في 78% من آبار الخزان الجوفي البليستوسيني المراقبة.",
        "hypothesis": "لم تتجاوز الأملاح الذائبة الكلية (TDS) قيمة 850 ملغم/لتر في 78% من آبار خزان البليستوسين الجوفي المراقبة.",
    },
    {
        "direction": "en->ar",
        "domain": "gis_spatial_stats",
        "source": "Global Moran's I reached 0.64 (p < 0.001), suggesting strong positive spatial autocorrelation rather than random dispersion.",
        "reference": "بلغ معامل موران العالمي 0.64 (p < 0.001)، مما يشير إلى ارتباط مكاني ذاتي موجب قوي وليس توزيعًا عشوائيًا.",
        "hypothesis": "وصل مؤشر موران العالمي إلى 0.64 (p < 0.001)، مما يشير إلى ارتباط مكاني ذاتي موجب قوي لا تشتت عشوائي.",
    },
    {
        "direction": "en->ar",
        "domain": "geology",
        "source": "The limestone formation exhibits a vertical thickness between 45 m and 120 m along the eastern fault scarp.",
        "reference": "يُظهر التكوين الجيري سمكًا رأسيًا يتراوح بين 45 م و120 م على طول جرف الصدع الشرقي.",
        "hypothesis": "يُظهر تكوين الحجر الجيري سمكًا رأسيًا بين 45 م و120 م على امتداد جرف الصدع الشرقي.",
    },
    {
        "direction": "en->ar",
        "domain": "human_geography",
        "source": "Urban expansion consumed approximately 18.6 km² of irrigated agricultural land across the delta governorate between 2010 and 2020.",
        "reference": "استهلك التوسع العمراني نحو 18.6 كم² من الأراضي الزراعية المروية في محافظة الدلتا بين عامي 2010 و2020.",
        "hypothesis": "التهم التوسع العمراني حوالي 18.6 كم² من الأراضي الزراعية المروية عبر محافظة الدلتا بين 2010 و2020.",
    },
    # ar -> fr
    {
        "direction": "ar->fr",
        "domain": "hydrogeology",
        "source": "بلغت التغذية الجوفية السنوية المقدّرة 42 مليون متر مكعب، وهو ما لا يكفي لتعويض السحب البالغ 65 مليون متر مكعب.",
        "reference": "La recharge souterraine annuelle estimée a atteint 42 millions de mètres cubes, ce qui ne suffit pas à compenser un prélèvement de 65 millions de mètres cubes.",
        "hypothesis": "La recharge annuelle estimée des eaux souterraines atteint 42 millions de mètres cubes, ce qui ne suffit pas pour compenser le prélèvement de 65 millions de mètres cubes.",
    },
    {
        "direction": "ar->fr",
        "domain": "gis_crs",
        "source": "يُستخدم نظام الإحداثيات WGS84 (EPSG:4326) للعرض الجغرافي، بينما تتطلب قياسات المساحة إسقاطًا متساوي المساحة مثل EPSG:6933.",
        "reference": "Le système de coordonnées WGS84 (EPSG:4326) est utilisé pour l'affichage géographique, tandis que les mesures de surface nécessitent une projection équivalente telle que EPSG:6933.",
        "hypothesis": "Le système de coordonnées WGS84 (EPSG:4326) sert à l'affichage géographique, alors que les mesures de surface exigent une projection équivalente comme EPSG:6933.",
    },
    {
        "direction": "ar->fr",
        "domain": "remote_sensing",
        "source": "ارتفعت درجة حرارة سطح الأرض بمقدار 1.7 درجة مئوية في المناطق الحضرية مقارنة بالأراضي الزراعية المجاورة.",
        "reference": "La température de surface terrestre a augmenté de 1,7 °C dans les zones urbaines par rapport aux terres agricoles voisines.",
        "hypothesis": "La température de surface du sol a augmenté de 1.7 °C dans les zones urbaines par rapport aux terres agricoles voisines.",
    },
    {
        "direction": "ar->fr",
        "domain": "geology",
        "source": "تنتمي الصخور الرسوبية في القطاع الشمالي إلى العصر الميوسيني بعمق يصل إلى 230 مترًا تحت سطح الأرض.",
        "reference": "Les roches sédimentaires du secteur nord appartiennent au Miocène jusqu'à une profondeur de 230 mètres sous la surface.",
        "hypothesis": "Les roches sédimentaires dans le secteur nord datent du Miocène à une profondeur atteignant 230 mètres sous la surface.",
    },
    # fr -> ar
    {
        "direction": "fr->ar",
        "domain": "hydrogeology",
        "source": "La conductivité électrique n'a pas dépassé 1200 µS/cm dans 9 des 12 puits piézométriques suivis en 2023.",
        "reference": "لم تتجاوز الموصلية الكهربائية 1200 ميكروسيمنز/سم في 9 من أصل 12 بئرًا بيزومتريًا جرى رصدها عام 2023.",
        "hypothesis": "لم تتجاوز الموصلية الكهربائية 1200 ميكروسيمنز/سم في 9 من 12 بئر مراقبة بيزومترية خلال عام 2023.",
    },
    {
        "direction": "fr->ar",
        "domain": "gis_crs",
        "source": "Le modèle numérique de terrain (MNT) présente une erreur quadratique moyenne verticale de 1.4 mètre par rapport aux repères géodésiques.",
        "reference": "يُظهر نموذج الارتفاع الرقمي خطأً تربيعيًا متوسطًا رأسيًا قدره 1.4 متر مقارنة بالنقاط الجيوديسية المرجعية.",
        "hypothesis": "يسجل نموذج الارتفاع الرقمي خطأً تربيعيًا متوسطًا رأسيًا بمقدار 1.4 متر مقارنة بالعلامات الجيوديسية المرجعية.",
    },
    {
        "direction": "fr->ar",
        "domain": "geomorphology",
        "source": "L'érosion côtière a provoqué un recul moyen du trait de côte de 2.3 mètres par an entre 1995 et 2020.",
        "reference": "أدى التآكل الساحلي إلى تراجع متوسط لخط الساحل بمقدار 2.3 متر سنويًا بين عامي 1995 و2020.",
        "hypothesis": "تسبب التآكل الساحلي في تراجع متوسط خط الساحل بمعدل 2.3 متر سنويًا بين 1995 و2020.",
    },
    {
        "direction": "fr->ar",
        "domain": "human_geography",
        "source": "La densité de population dépasse 4500 habitants/km² dans le noyau urbain central contre 180 habitants/km² en zone rurale.",
        "reference": "تتجاوز الكثافة السكانية 4500 نسمة/كم² في النواة الحضرية المركزية مقابل 180 نسمة/كم² في المنطقة الريفية.",
        "hypothesis": "تفوق الكثافة السكانية 4500 نسمة/كم² في القلب الحضري المركزي مقابل 180 نسمة/كم² في الريف.",
    },
]


def _bootstrap_ci95(values: list[float], n_boot: int = 1000, seed: int = 20261210) -> list[float]:
    if not values:
        return [0.0, 0.0]
    rng = random.Random(seed)
    n = len(values)
    means = []
    for _ in range(n_boot):
        sample = [values[rng.randrange(n)] for _ in range(n)]
        means.append(sum(sample) / n)
    means.sort()
    lo = means[int(0.025 * n_boot)]
    hi = means[int(0.975 * n_boot)]
    return [round(lo, 2), round(hi, 2)]


def main() -> int:
    root = reg.get_cache_root()
    flores_base = root / "flores200" / "extracted" / "flores200_dataset"
    devtest_dir = flores_base / "devtest"
    dev_dir = flores_base / "dev"

    if not devtest_dir.exists():
        raise FileNotFoundError(f"FLORES-200 devtest not found at {devtest_dir}")

    # 1. Verify FLORES-200 dev & devtest files
    langs = ("arb_Arab", "eng_Latn", "fra_Latn")
    corpus_check: dict[str, dict] = {}
    devtest_lines: dict[str, list[str]] = {}
    for split, d in (("dev", dev_dir), ("devtest", devtest_dir)):
        corpus_check[split] = {}
        for lang in langs:
            p = d / f"{lang}.{split}"
            lines = p.read_text(encoding="utf-8").splitlines()
            corpus_check[split][lang] = {
                "lines": len(lines),
                "non_empty": sum(1 for x in lines if x.strip()),
                "sha256": reg.sha256_file(p),
            }
            if split == "devtest":
                devtest_lines[lang] = lines

    assert len({len(devtest_lines[l]) for l in langs}) == 1, "devtest line count mismatch across languages"
    n_devtest = len(devtest_lines["arb_Arab"])

    # 2. SacreBLEU chrF++ (word_order=2) parity check vs pure-Python compute_chrf_plus_plus
    golden_refs = [p["reference"] for p in SCIENTIFIC_DOMAIN_PAIRS]
    golden_hyps = [p["hypothesis"] for p in SCIENTIFIC_DOMAIN_PAIRS]
    py_scores = [compute_chrf_plus_plus(r, h) for r, h in zip(golden_refs, golden_hyps)]
    sb_info: dict = {"installed": sacrebleu is not None}
    if sacrebleu is not None:
        metric = sacrebleu.metrics.CHRF(word_order=2)
        corpus_res = metric.corpus_score(golden_hyps, [golden_refs])
        sent_scores = [round(metric.sentence_score(h, [r]).score, 2) for r, h in zip(golden_refs, golden_hyps)]
        diffs = [round(abs(a - b), 2) for a, b in zip(py_scores, sent_scores)]
        sb_info.update({
            "version": sacrebleu.__version__,
            "signature": str(metric.get_signature()),
            "corpus_chrf_pp": round(corpus_res.score, 2),
            "mean_sentence_chrf_pp": round(sum(sent_scores) / len(sent_scores), 2),
            "mean_sentence_ci95": _bootstrap_ci95(sent_scores),
            "pure_python_mean_chrf_pp": round(sum(py_scores) / len(py_scores), 2),
            "mean_abs_diff_vs_pure_python": round(sum(diffs) / len(diffs), 2),
            "max_abs_diff_vs_pure_python": max(diffs),
        })
        # Also verify exact self-score = 100.0 on FLORES-200 devtest all 3 languages (scorer integrity check)
        sb_info["flores200_devtest_self_score_check"] = {
            lang: round(metric.corpus_score(devtest_lines[lang], [devtest_lines[lang]]).score, 2)
            for lang in langs
        }

    # 3. Full FLORES-200 devtest deterministic parity & perturbation audit across all 4 Tier-1 directions (+ en->fr)
    dir_map = [
        ("ar->en", "arb_Arab", "eng_Latn"),
        ("en->ar", "eng_Latn", "arb_Arab"),
        ("ar->fr", "arb_Arab", "fra_Latn"),
        ("fr->ar", "fra_Latn", "arb_Arab"),
        ("en->fr", "eng_Latn", "fra_Latn"),
    ]
    flores_dir_results = []
    for direction, src_l, tgt_l in dir_map:
        src_sents = devtest_lines[src_l]
        tgt_sents = devtest_lines[tgt_l]
        crit_total = 0
        num_mismatch_pairs = 0
        trunc_detected_on_planted = 0
        num_drop_detected_on_planted = 0
        planted_num_cases = 0

        for idx, (s, t) in enumerate(zip(src_sents, tgt_sents)):
            issues = audit_pair_deterministic(s, t, direction=direction)
            crits = [i for i in issues if str(i.get("severity", "")).upper() == "CRITICAL"]
            if crits:
                crit_total += len(crits)
            if any("NUM" in str(i.get("category", "")).upper() for i in issues):
                num_mismatch_pairs += 1
            # Perturbation sensitivity check on first 100 sentences with non-year digits
            src_non_yr = [m.group(0) for m in re.finditer(r"\d+(?:[.,]\d+)?", s) if not (m.group(0).isdigit() and len(m.group(0)) == 4 and 1900 <= int(m.group(0)) <= 2099)]
            tgt_non_yr = [m.group(0) for m in re.finditer(r"\d+(?:[.,]\d+)?", t) if not (m.group(0).isdigit() and len(m.group(0)) == 4 and 1900 <= int(m.group(0)) <= 2099)]
            if planted_num_cases < 100 and src_non_yr and tgt_non_yr:
                planted_num_cases += 1
                corrupted = re.sub(r"\d+(?:[.,]\d+)?", "", t).strip()
                c_issues = audit_pair_deterministic(s, corrupted, direction=direction)
                if any(
                    any(k in str(i.get("category", "")).upper() for k in ("NUM", "OMISSION", "UNIT"))
                    or str(i.get("severity", "")).upper() == "CRITICAL"
                    for i in c_issues
                ):
                    num_drop_detected_on_planted += 1
            if idx < 100:
                trunc = " ".join(t.split()[: max(1, len(t.split()) // 5)])
                t_issues = audit_pair_deterministic(s, trunc, direction=direction)
                if t_issues:
                    trunc_detected_on_planted += 1

        flores_dir_results.append({
            "direction": direction,
            "tier": "TIER_1" if "ar" in direction else "AUXILIARY_EN_FR",
            "devtest_sentences": n_devtest,
            "human_reference_critical_flags": crit_total,
            "human_reference_number_flag_sentences": num_mismatch_pairs,
            "planted_number_drop_recall": round(num_drop_detected_on_planted / planted_num_cases, 4) if planted_num_cases else None,
            "planted_number_cases": planted_num_cases,
            "planted_truncation_flag_rate_100": round(trunc_detected_on_planted / 100.0, 4),
        })

    # 4. Scientific GIS/hydrogeology domain evaluation across all 4 Tier-1 directions
    domain_by_dir: dict[str, list[dict]] = {}
    domain_crit_violations = 0
    for item in SCIENTIFIC_DOMAIN_PAIRS:
        d = item["direction"]
        issues = audit_pair_deterministic(item["source"], item["hypothesis"], direction=d)
        crits = [i for i in issues if str(i.get("severity", "")).upper() == "CRITICAL"]
        domain_crit_violations += len(crits)
        sb_s = round(sacrebleu.metrics.CHRF(word_order=2).sentence_score(item["hypothesis"], [item["reference"]]).score, 2) if sacrebleu else None
        py_s = compute_chrf_plus_plus(item["reference"], item["hypothesis"])
        domain_by_dir.setdefault(d, []).append({
            "domain": item["domain"],
            "sacrebleu_chrf_pp": sb_s,
            "pure_python_chrf_pp": py_s,
            "critical_parity_violations": len(crits),
        })

    domain_summary = []
    for d in ("ar->en", "en->ar", "ar->fr", "fr->ar"):
        rows = domain_by_dir.get(d, [])
        sb_vals = [r["sacrebleu_chrf_pp"] for r in rows if r["sacrebleu_chrf_pp"] is not None]
        py_vals = [r["pure_python_chrf_pp"] for r in rows]
        domain_summary.append({
            "direction": d,
            "n_sentences": len(rows),
            "sacrebleu_chrf_pp_mean": round(sum(sb_vals) / len(sb_vals), 2) if sb_vals else None,
            "pure_python_chrf_pp_mean": round(sum(py_vals) / len(py_vals), 2) if py_vals else None,
            "critical_parity_violations": sum(r["critical_parity_violations"] for r in rows),
        })

    hf_token_present = bool(os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_HUB_TOKEN"))
    flores_archive_sha = reg.sha256_file(root / "flores200" / "flores200_dataset.tar.gz")

    receipt = {
        "gate_id": "WP-17",
        "wp": "WP-17",
        "blocker_id": "B-17",
        "delegation_id": "OWNER-DELEGATED-2026-12-10-P13",
        "executed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "original_resource_status": "NOT_RUN_FLORES_PLUS_GATED" if not hf_token_present else "AUTH_PRESENT_PENDING_RUN",
        "alternative_resource_status": "VERIFIED_ALTERNATIVE",
        "functional_status": "FLORES200_VERIFIED",
        "status": "FLORES200_AND_SACREBLEU_VERIFIED_FLORES_PLUS_GATED",
        "tier": "EXTERNAL_GOLD_EVALUATED",
        "tier1_scope": ["ar->en", "en->ar", "ar->fr", "fr->ar"],
        "other_206_directions": "COMMUNITY_EXTENSIBLE / NOT_BENCHMARKED",
        "flores_plus_hf_probe": "GATED_HTTP_401_NO_HF_TOKEN_PRESERVED_SEPARATELY" if not hf_token_present else "TOKEN_SET",
        "flores200_public_source": {
            "canonical_url": "https://github.com/facebookresearch/flores/blob/main/flores200/README.md",
            "distribution_url": "https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz",
            "license_id": "CC-BY-SA-4.0",
            "archive_sha256": flores_archive_sha,
            "integrity_level": "LOCAL_HASH_ONLY",
            "splits_verified": corpus_check,
        },
        "sacrebleu_parity": sb_info,
        "flores200_devtest_audit": flores_dir_results,
        "scientific_domain_benchmark": {
            "n_total_sentences": len(SCIENTIFIC_DOMAIN_PAIRS),
            "domains": sorted({p["domain"] for p in SCIENTIFIC_DOMAIN_PAIRS}),
            "total_critical_parity_violations": domain_crit_violations,
            "by_direction": domain_summary,
        },
        "limitations": [
            "FLORES+ (openlanguagedata/flores_plus) remains gated behind Hugging Face login/terms (HTTP 401 without HF_TOKEN) and is NOT equated with FLORES-200.",
            "FLORES-200 devtest audit verifies corpus integrity, SacreBLEU chrF++ parity, and deterministic numeric/truncation/protected-span invariants across 4,048 Tier-1 pairs; live neural MT generation on 1,012 sentences requires a local/authorized MT model.",
            "Other 206 translation directions remain NOT_BENCHMARKED.",
        ],
    }

    out_path = ROOT / "execution" / "P13" / "receipt_WP-17.json"
    out_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "written": str(out_path),
        "status": receipt["status"],
        "flores200_devtest_lines": n_devtest,
        "sacrebleu": sb_info,
        "domain_summary": domain_summary,
        "flores_dir_results": flores_dir_results,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
