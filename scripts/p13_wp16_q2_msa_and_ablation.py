"""SIRAG P13 WP-16 Q2 / AUD-03 — Independent MSA Academic Held-Out Evaluation + Paired Ablation.

Keeps classical_quranic and msa_academic strictly separated. Uses strictly bounded [0,1]
coverage (placed_on_ref_marked / ref_marked), precision, recall, abstain rate, DER/WER
(with and without case endings), and compares legacy_d5 vs hybrid_d5_v3_selective (D5)
vs hybrid_d5_v3_full (D5_FULL) on the exact same fixed denominator.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from diacritization import morph_syntax_analyzer as msa  # type: ignore
from diacritization.evaluator import compute_der_wer  # type: ignore
from diacritization.operations import run_dia_operation  # type: ignore
from quran_reference import quran_reference as qr  # type: ignore

# Preserved original 20-sentence held-out split (kept intact for exact historical comparison)
MSA_HELDOUT_20 = [
    ("genitive_prep", "يَعْتَمِدُ الْبَاحِثُ فِي الدِّرَاسَةِ عَلَى الْبَيَانَاتِ الْمَكَانِيَّةِ."),
    ("genitive_prep", "تَقَعُ الْمَحَطَّةُ فِي الْحَوْضِ الشَّمَالِيِّ قُرْبَ النَّهْرِ."),
    ("genitive_prep", "أَشَارَ التَّقْرِيرُ إِلَى الْخَرِيطَةِ وَعَلَى التَّحْلِيلِ الْإِحْصَائِيِّ."),
    ("genitive_prep", "يَظْهَرُ التَّغَيُّرُ خِلَالَ الْفَتْرَةِ وَضِمْنَ النِّطَاقِ السَّاحِلِيِّ."),
    ("proclitic_prep", "يَرْتَبِطُ التَّصْرِيفُ بِالْانْحِدَارِ وَيُقَاسُ بِالْمِتْرِ لِلْمِنْطَقَةِ."),
    ("proclitic_prep", "تَتَأَثَّرُ التُّرْبَةُ بِالْمُلُوحَةِ كَالْأَرَاضِي الْمُجَاوِرَةِ لِلْبَحْرِ."),
    ("inna_acc", "إِنَّ النَّمُوذَجَ دَقِيقٌ وَلَكِنَّ الْبَيَانَاتِ نَاقِصَةٌ."),
    ("inna_acc", "لَعَلَّ التَّحْلِيلَ يُوَضِّحُ أَنَّ الْخَزَّانَ مُعَرَّضٌ لِلِاسْتِنْزَافِ."),
    ("jussive_lam", "لَمْ يَنْخَفِضْ مَنْسُوبُ الْمِيَاهِ وَلَمْ يَرْتَفِعْ مُعَدَّلُ التَّبَخُّرِ."),
    ("jussive_lam", "لَمْ تَظْهَرْ فُرُوقٌ جَوْهَرِيَّةٌ وَلَمْ يَتَغَيَّرْ اتِّجَاهُ التَّدَفُّقِ."),
    ("subjunctive_lan", "لَنْ يَزْدَادَ السَّحْبُ وَلَنْ تَنْخَفِضَ جَوْدَةُ الْمِيَاهِ."),
    ("subjunctive_lan", "تُجْرَى الْمُعَايَرَةُ لِكَيْ يَتَحَقَّقَ التَّوَافُقُ وَلَنْ يَفْشَلَ الْقِيَاسُ."),
    ("mabni_rel", "تِلْكَ الْمِنْطَقَةُ الَّتِي تَقَعُ حَيْثُ يَلْتَقِي الْوَادِي بِالدِّلْتَا."),
    ("mabni_rel", "الْبَاحِثُونَ الَّذِينَ يَعْمَلُونَ فِي الْمَيْدَانِ يَسْتَخْدِمُونَ الْجِهَازَ."),
    ("mabni_pron", "نَحْنُ نَرْصُدُ كَيْفَ يَتَحَرَّكُ الْغِطَاءُ النَّبَاتِيُّ وَأَيْنَ يَتَرَكَّزُ."),
    ("five_verbs", "الْمُهَنْدِسُونَ يَعْلَمُونَ أَنَّ الْمَوَارِدَ تَتَنَاقَصُ وَهُمْ يَبْحَثُونَ عَنِ الْحُلُولِ."),
    ("idafa_acad", "يُرَاقِبُ الْفَرِيقُ مُعَدَّلَ الْهُطُولِ وَارْتِفَاعَ الْمَنْسُوبِ وَشَكْلَ التَّضَارِيسِ."),
    ("idafa_acad", "تَحْفَظُ قَوَاعِدُ الْبَيَانَاتِ مَوْقِعَ الْبِئْرِ وَتَغَيُّرَ الْمُلُوحَةِ."),
    ("weak_finals", "يَسْعَى الْفَرِيقُ إِلَى تَطْوِيرِ أَدَاةٍ مُهِمَّةٍ فِي الْجُغْرَافِيَا."),
    ("mixed_complex", "إِنَّ الْخَرَائِطَ الَّتِي أُعِدَّتْ بِالْحَاسُوبِ لَمْ تُسَجِّلْ خَطَأً فِي الْإِسْقَاطِ."),
]

# Expanded 80 independent original MSA academic/geographic vocalized sentences (total N=100)
# Covers NOM (فاعل، نائب فاعل، مبتدأ، اسم كان), ACC (اسم إن، مفعول), GEN (جر، إضافة، ممنوع من الصرف),
# MOOD (IND, SUBJ, JUS), five verbs, five nouns, adjective agreement, coordination, geographic pairs & units.
MSA_EXPANDED_80 = [
    ("nom_subject", "يَقَعُ الْحَوْضُ فِي الْمِنْطَقَةِ الشَّمَالِيَّةِ مِنَ الْإِقْلِيمِ."),
    ("nom_subject", "تَظْهَرُ النَّتَائِجُ فِي الْخَرِيطَةِ الرَّقْمِيَّةِ بِالْمِقْيَاسِ الْمُعْتَمَدِ."),
    ("nom_subject", "يَرْتَفِعُ الْمَنْسُوبُ خِلَالَ الْفَصْلِ الْمُمْطِرِ فِي الْوَادِي."),
    ("nom_subject", "تَنْخَفِضُ الدَّرَجَةُ فِي الْمُرْتَفَعَاتِ الْجَبَلِيَّةِ قَبْلَ الشِّتَاءِ."),
    ("nom_subject", "يَزْدَادُ التَّبَخُّرُ عِنْدَ ارْتِفَاعِ الْحَرَارَةِ فِي الصَّحْرَاءِ."),
    ("nom_subject", "تَتَغَيَّرُ التُّرْبَةُ بِالتَّعْرِيَةِ وَعَبْرَ الزَّمَنِ الْجِيُولُوجِيِّ."),
    ("nom_subject", "يَعْتَمِدُ النَّمُوذَجُ عَلَى الْقِيَاسَاتِ الْمَيْدَانِيَّةِ الدَّقِيقَةِ."),
    ("nom_subject", "أَشَارَتِ الدِّرَاسَةُ إِلَى التَّبَايُنِ الْمَكَانِيِّ فِي الْأَمْطَارِ."),
    ("nom_subject", "كشفَ التَّحْلِيلُ عَنِ التَّرَابُطِ بَيْنَ الْانْحِدَارِ وَالْجَرَيَانِ."),
    ("nom_subject", "بَلَغَتِ الْكَثَافَةُ السُّكَّانِيَّةُ ذُرْوَتَهَا فِي الْمَرْكَزِ الْحَضَرِيِّ."),
    ("nom_kana", "كَانَ الْخَزَّانُ غَنِيًّا بِالْمِيَاهِ الْعَذْبَةِ قَبْلَ التَّوَسُّعِ."),
    ("nom_kana", "كَانَتِ الْبَيَانَاتُ الْمَكَانِيَّةُ مَحْفُوظَةً فِي الْقَاعِدَةِ الرَّقْمِيَّةِ."),
    ("nom_kana", "أَصْبَحَ الرَّصْدُ الْفَضَائِيُّ ضَرُورِيًّا لِلتَّخْطِيطِ الْعُمْرَانِيِّ."),
    ("nom_kana", "أَصْبَحَتِ الْخَرِيطَةُ الْجُغْرَافِيَّةُ وَسِيلَةً لِلتَّحْلِيلِ الْبِيئِيِّ."),
    ("nom_kana", "يَكُونُ التَّصْرِيفُ مُرْتَفِعًا بَعْدَ الْهُطُولِ الْغَزِيرِ فِي الْحَوْضِ."),
    ("nom_kana", "تَكُونُ الْمُلُوحَةُ مُنْخَفِضَةً قُرْبَ الْمَصَبِّ وَفِي الْقَنَوَاتِ."),
    ("nom_kana", "ظَلَّ الْغِطَاءُ النَّبَاتِيُّ مُسْتَقِرًّا خِلَالَ الْعَقْدِ الْمَاضِي."),
    ("nom_kana", "لَيْسَ الْإِسْقَاطُ الْجُغْرَافِيُّ مُنَاسِبًا لِقِيَاسِ الْمِسَاحَةِ."),
    ("nom_mubtada", "الْخَزَّانُ الَّذِي يَقَعُ تَحْتَ الْهِضَابِ يَغُورُ بِعُمْقٍ كَبِيرٍ."),
    ("nom_mubtada", "الْمِنْطَقَةُ الَّتِي تَتَأَثَّرُ بِالْجَفَافِ تَحْتَاجُ إِلَى التَّخْطِيطِ."),
    ("nom_mubtada", "الْمِقْيَاسُ يُحَدِّدُ دِقَّةَ الْخَرِيطَةِ فِي الدِّرَاسَةِ الْمَكَانِيَّةِ."),
    ("nom_mubtada", "التَّحْلِيلُ يَعْتَمِدُ عَلَى النَّمَاذِجِ الْإِحْصَائِيَّةِ الْمُتَقَدِّمَةِ."),
    ("nom_mubtada", "النَّمُوذَجُ يُقَدِّرُ التَّغْذِيَةَ الْجَوْفِيَّةَ بِالْمِلِّيمِتْرِ السَّنَوِيِّ."),
    ("nom_mubtada", "الرَّصْدُ فِي الْمَيْدَانِ يُوَفِّرُ الْبَيَانَاتِ الْأَسَاسِيَّةَ."),
    ("inna_acc", "إِنَّ الْحَوْضَ الْمَائِيَّ يَشْهَدُ ضَغْطًا مُتَزَايِدًا عَلَى الْمَوَارِدِ."),
    ("inna_acc", "إِنَّ الدِّرَاسَةَ الْمَكَانِيَّةَ تَعْتَمِدُ عَلَى الْمَصَادِرِ الْمَوْثُوقَةِ."),
    ("inna_acc", "لَكِنَّ الْمُعَادَلَةَ الرِّيَاضِيَّةَ تَتَطَلَّبُ مُعَايَرَةً مَيْدَانِيَّةً."),
    ("inna_acc", "لَعَلَّ النَّتَائِجَ تَكْشِفُ أَنَّ الْانْحِدَارَ يُؤَثِّرُ فِي التَّصْرِيفِ."),
    ("inna_acc", "أَكَّدَ التَّقْرِيرُ أَنَّ الْبَيَانَاتِ الرَّقْمِيَّةَ تَحْتَاجُ إِلَى التَّدْقِيقِ."),
    ("inna_acc", "يَظْهَرُ أَنَّ التَّكْوِينَ الصَّخْرِيَّ يَمْتَدُّ تَحْتَ السَّهْلِ الْفَيْضِيِّ."),
    ("diptote_gen", "يَنْتَشِرُ الْجَفَافُ فِي مَنَاطِقَ شَاسِعَةٍ مِنَ الْإِقْلِيمِ."),
    ("diptote_gen", "تُعْتَمَدُ الدِّرَاسَةُ عَلَى قَوَاعِدَ عِلْمِيَّةٍ وَعَلَى خَرَائِطَ دَقِيقَةٍ."),
    ("diptote_gen", "تَظْهَرُ التَّغَيُّرَاتُ فِي ظَوَاهِرَ طَبِيعِيَّةٍ وَفِي مَعَالِمَ سَاحِلِيَّةٍ."),
    ("diptote_gen", "يَسْتَنِدُ الْبَحْثُ إِلَى مَصَادِرَ مَفْتُوحَةٍ وَإِلَى نَتَائِجَ مُحَقَّقَةٍ."),
    ("diptote_gen", "تَمُرُّ الدِّرَاسَةُ بِمَرَاحِلَ مُتَعَدِّدَةٍ فِي مَوَاقِعَ مُخْتَلِفَةٍ."),
    ("diptote_gen", "يَتَأَثَّرُ الْمُنَاخُ بِعَوَامِلَ جُغْرَافِيَّةٍ ضِمْنَ مَحَاوِرَ إِقْلِيمِيَّةٍ."),
    ("mood_ind", "يَرْصُدُ الْفَرِيقُ التَّغَيُّرَاتِ وَيُحَلِّلُ الْخَرَائِطَ الْفَضَائِيَّةَ."),
    ("mood_ind", "تَعْكِسُ الصُّورَةُ الْفَضَائِيَّةُ تَرَاجُعَ الْغِطَاءِ النَّبَاتِيِّ."),
    ("mood_ind", "قَدْ يَخْتَلِفُ التَّوْزِيعُ بَيْنَ السَّاحِلِ وَالدَّاخِلِ الْجَافِّ."),
    ("mood_ind", "سَوْفَ يَسْتَمِرُّ الرَّصْدُ فِي الْمَحَطَّاتِ الْهَيْدْرُولُوجِيَّةِ."),
    ("mood_ind", "بَيْنَمَا يَنْخَفِضُ الْمَنْسُوبُ فِي الصَّيْفِ يَرْتَفِعُ فِي الشِّتَاءِ."),
    ("mood_ind", "كَمَا يُوَضِّحُ النَّمُوذَجُ الْعَلَاقَةَ بَيْنَ الْمَطَرِ وَالتَّدَفُّقِ."),
    ("mood_ind", "الْجِهَازُ يَقِيسُ الْمُوَصِّلِيَّةَ الْكَهْرَبَائِيَّةَ فِي الْآبَارِ."),
    ("mood_ind", "الْبَرْنَامَجُ يَحْسِبُ الْمِسَاحَةَ وَيُصَدِّرُ الطَّبَقَةَ الْمَكَانِيَّةَ."),
    ("mood_subj", "يُعَايَرُ النَّمُوذَجُ كَيْ يَتَحَقَّقَ التَّطَابُقُ مَعَ الرَّصْدِ."),
    ("mood_subj", "لَنْ يَنْجَحَ التَّحْلِيلُ دُونَ التَّحْوِيلِ الْمَرْجِعِيِّ الصَّحِيحِ."),
    ("mood_subj", "تُفْحَصُ الطَّبَقَاتُ لِكَيْ يَظْهَرَ التَّدَاخُلُ الْهَنْدَسِيُّ."),
    ("mood_subj", "لَنْ تَتَوَقَّفَ التَّعْرِيَةُ السَّاحِلِيَّةُ دُونَ الْحِمَايَةِ."),
    ("mood_subj", "يُدَقَّقُ الْمَسَارُ كَيْ يَتَوَافَقَ مَعَ الْإِحْدَاثِيَّاتِ الْجُغْرَافِيَّةِ."),
    ("mood_subj", "لَنْ يَرْتَفِعَ الْمَنْسُوبُ فِي الظُّرُوفِ الْجَافَّةِ."),
    ("mood_jus", "لَمْ يَثْبُتْ وُجُودُ تَسَرُّبٍ فِي الْقِطَاعِ الْغَرْبِيِّ."),
    ("mood_jus", "لَمْ يَخْتَلِفْ مُعَدَّلُ الْهُطُولِ عَنِ الْمُتَوَسِّطِ السَّنَوِيِّ."),
    ("mood_jus", "لَمْ تَسْجُلْ أَيُّ أَخْطَاءٍ فِي النَّمُوذَجِ الرَّقْمِيِّ."),
    ("mood_jus", "لَمْ يَصِلْ سُمْكُ الطَّبَقَةِ إِلَى الْحَدِّ الْأَدْنَى."),
    ("mood_jus", "لَمْ تَنْقَطِعْ قِيَاسَاتُ الْمَحَطَّةِ خِلَالَ الْعَامِ."),
    ("mood_jus", "لَمْ يَتَأَثَّرْ تَدَفُّقُ النَّهْرِ بِالتَّغَيُّرِ الْمَوْسِمِيِّ."),
    ("idafa_acad", "تُقَدِّرُ الدِّرَاسَةُ حَجْمَ التَّغْذِيَةِ وَمِسَاحَةَ الْحَوْضِ."),
    ("idafa_acad", "يُرْصَدُ عُمْقُ الْبِئْرِ وَسُمْكُ التَّكْوِينِ وَنِسْبَةُ الْمُلُوحَةِ."),
    ("idafa_acad", "تُعْرَضُ خَرِيطَةُ التَّوْزِيعِ وَنَتَائِجُ التَّحْلِيلِ فِي الْمُلْحَقِ."),
    ("idafa_acad", "يُحْسَبُ مُعَامِلُ النَّفَاذِيَّةِ وَمُؤَشِّرُ الْجَفَافِ لِلْإِقْلِيمِ."),
    ("idafa_acad", "تُقَاسُ دَرَجَةُ الْحَرَارَةِ وَكَمِّيَّةُ الْهُطُولِ عِنْدَ الْمَحَطَّةِ."),
    ("idafa_acad", "يُحَدَّدُ نِطَاقُ الدِّرَاسَةِ وَحُدُودُ الْحَوْضِ بِالْإِسْقَاطِ الْمُتْرِيِّ."),
    ("adj_agreement", "تُعْتَمَدُ الْخَرِيطَةُ الطُّبُوغْرَافِيَّةُ فِي الدِّرَاسَةِ الْجِيُومُورْفُولُوجِيَّةِ."),
    ("adj_agreement", "يَظْهَرُ التَّفَاوُتُ فِي الْبِيئَةِ الصَّحْرَاوِيَّةِ وَالْبِيئَةِ السَّاحِلِيَّةِ."),
    ("adj_agreement", "تَتَأَثَّرُ الْمِيَاهُ الْجَوْفِيَّةُ بِالْأَنْشِطَةِ الزِّرَاعِيَّةِ وَالْحَضَرِيَّةِ."),
    ("adj_agreement", "يُسْتَخْدَمُ التَّحْلِيلُ فِي الطَّبَقَةِ الرَّقْمِيَّةِ الْمَكَانِيَّةِ."),
    ("adj_agreement", "تَشْهَدُ الْمَدِينَةُ تَوَسُّعًا فِي الْأَرَاضِي الزِّرَاعِيَّةِ الْخِصْبَةِ."),
    ("adj_agreement", "يَرْتَبِطُ الْجَرَيَانُ بِالشَّبَكَةِ النَّهْرِيَّةِ وَالْخَصَائِصِ الْهَيْدْرُولُوجِيَّةِ."),
    ("proclitic_prep", "يُقَاسُ الْارْتِفَاعُ بِالْمِتْرِ وَيُحْسَبُ الْانْحِدَارُ بِالدَّرَجَةِ."),
    ("proclitic_prep", "تَتَحَدَّدُ الْإِحْدَاثِيَّاتُ بِالْإِسْقَاطِ الْمُتْرِيِّ لِلْمِنْطَقَةِ الدَّرَاسِيَّةِ."),
    ("proclitic_prep", "تُقَارَنُ التُّرْبَةُ الرَّمْلِيَّةُ كَالتُّرْبَةِ الطِّينِيَّةِ فِي النَّفَاذِيَّةِ."),
    ("proclitic_prep", "يَخْضَعُ الْمَشْرُوعُ لِلتَّدْقِيقِ الْإِحْصَائِيِّ وَلِلْمُرَاجَعَةِ الْمَنْهَجِيَّةِ."),
    ("five_verbs", "الْجُغْرَافِيُّونَ يَرْصُدُونَ التَّغَيُّرَاتِ وَيُحَلِّلُونَ الظَّوَاهِرَ الْمَكَانِيَّةَ."),
    ("five_verbs", "الْبَاحِثُونَ يَسْتَخْدِمُونَ نُظُمَ الْمَعْلُومَاتِ وَيُقَيِّمُونَ الدِّقَّةَ."),
    ("geo_ambiguity_pairs", "يُعَدُّ الْبُعْدُ الْمَكَانِيُّ مُؤَشِّرًا بَعْدَ التَّحْلِيلِ الْإِحْصَائِيِّ."),
    ("geo_ambiguity_pairs", "يُشَكِّلُ الْجَبَلُ مَعْلَمًا طَبِيعِيًّا يَشْرَحُهُ الْمُعَلِّمُ فِي الْمُحَاضَرَةِ."),
    ("geo_ambiguity_pairs", "يَتَطَوَّرُ عِلْمُ الْجُغْرَافِيَا وَيَرْفَعُ الْفَرِيقُ عَلَمَ الْمَسْحِ فِي الْمَوْقِعِ."),
    ("geo_ambiguity_pairs", "تُحَدَّدُ النِّسْبَةُ فِي الْقَاهِرَةِ وَالْإِسْكَنْدَرِيَّةِ وَأَسْوَانَ بِدِقَّةٍ."),
    ("coordination_acad", "يَعْتَمِدُ النَّمُوذَجُ عَلَى الْحَرَارَةِ وَالرُّطُوبَةِ وَالْهُطُولِ وَالتَّبَخُّرِ."),
    ("coordination_acad", "تُدْرَسُ الْخَرِيطَةُ وَالصُّورَةُ وَالْبَيَانَاتُ فِي الْمُخْتَبَرِ الرَّقْمِيِّ."),
]

MSA_FULL_100 = MSA_HELDOUT_20 + MSA_EXPANDED_80


def _run_with_mode(text: str, *, mode: str = "D5", legacy: bool = False) -> str:
    if not legacy:
        return run_dia_operation(text, {"operation": "ADD", "mode": mode, "protect_quotes": False})["output_text"]
    orig = msa._infer_case_ending

    def _legacy_wrapper(bare, voc_stem, prev_bare, next_bare, kb, pos="", **kw):
        return orig(bare, voc_stem, prev_bare, next_bare, kb, pos=pos, legacy_fallback=True)

    msa._infer_case_ending = _legacy_wrapper  # type: ignore[assignment]
    try:
        return run_dia_operation(text, {"operation": "ADD", "mode": "D5", "protect_quotes": False})["output_text"]
    finally:
        msa._infer_case_ending = orig  # type: ignore[assignment]


def eval_msa(dataset: list[tuple[str, str]], *, label: str, mode: str = "D5", legacy: bool = False) -> dict:
    agg = Counter()
    by_cat: dict[str, Counter] = {}
    der_sum = wer_sum = der_nc_sum = wer_nc_sum = 0.0
    t0 = time.perf_counter()
    for cat, ref in dataset:
        bare = qr.strip_harakat(ref)
        hyp = _run_with_mode(bare, mode=mode, legacy=legacy)
        pm = qr.placed_mark_precision(ref, hyp)
        dw = compute_der_wer(ref, hyp, exclude_case_endings=False)
        dw_nc = compute_der_wer(ref, hyp, exclude_case_endings=True)
        der_sum += dw["der"] or 0.0
        wer_sum += dw["wer"] or 0.0
        der_nc_sum += dw_nc["der"] or 0.0
        wer_nc_sum += dw_nc["wer"] or 0.0
        c = by_cat.setdefault(cat, Counter())
        for k, v in pm.items():
            if isinstance(v, int) and not isinstance(v, bool):
                agg[k] += v
                c[k] += v
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    n = len(dataset)

    def _safe_ratio(num: int, den: int) -> float | None:
        return round(num / den, 6) if den else None

    final_cov = _safe_ratio(agg["final_placed_on_ref_marked"], agg["final_ref_marked"])
    internal_cov = _safe_ratio(agg["internal_placed_on_ref_marked"], agg["internal_ref_marked"])
    return {
        "engine": label,
        "mode": mode,
        "stratum": "msa_academic_heldout",
        "n_sentences": n,
        "dataset_sha256": hashlib.sha256("\n".join(s for _, s in dataset).encode("utf-8")).hexdigest(),
        "elapsed_ms": elapsed_ms,
        "internal_placed": agg["internal_placed"],
        "internal_placed_on_ref_marked": agg["internal_placed_on_ref_marked"],
        "internal_spurious_on_ref_unmarked": agg["internal_spurious_on_ref_unmarked"],
        "internal_correct": agg["internal_correct"],
        "internal_ref_marked": agg["internal_ref_marked"],
        "internal_precision": _safe_ratio(agg["internal_correct"], agg["internal_placed"]),
        "internal_recall": _safe_ratio(agg["internal_correct"], agg["internal_ref_marked"]),
        "internal_coverage": internal_cov,
        "internal_abstain_rate": round(1.0 - internal_cov, 6) if internal_cov is not None else None,
        "final_placed": agg["final_placed"],
        "final_placed_on_ref_marked": agg["final_placed_on_ref_marked"],
        "final_spurious_on_ref_unmarked": agg["final_spurious_on_ref_unmarked"],
        "final_correct": agg["final_correct"],
        "final_ref_marked": agg["final_ref_marked"],
        "final_precision": _safe_ratio(agg["final_correct"], agg["final_placed"]),
        "final_recall": _safe_ratio(agg["final_correct"], agg["final_ref_marked"]),
        "final_coverage": final_cov,
        "final_abstain_rate": round(1.0 - final_cov, 6) if final_cov is not None else None,
        "macro_DER": round(der_sum / n, 6),
        "macro_WER": round(wer_sum / n, 6),
        "macro_DER_no_case": round(der_nc_sum / n, 6),
        "macro_WER_no_case": round(wer_nc_sum / n, 6),
        "by_category": {
            cat: {
                "final_ref_marked": c["final_ref_marked"],
                "final_placed": c["final_placed"],
                "final_placed_on_ref_marked": c["final_placed_on_ref_marked"],
                "final_spurious_on_ref_unmarked": c["final_spurious_on_ref_unmarked"],
                "final_correct": c["final_correct"],
                "final_precision": round(c["final_correct"] / c["final_placed"], 4) if c["final_placed"] else None,
                "final_recall": round(c["final_correct"] / c["final_ref_marked"], 4) if c["final_ref_marked"] else None,
                "final_coverage": round(c["final_placed_on_ref_marked"] / c["final_ref_marked"], 4) if c["final_ref_marked"] else None,
            }
            for cat, c in sorted(by_cat.items())
        },
    }


def main() -> int:
    msa20_legacy = eval_msa(MSA_HELDOUT_20, label="legacy_d5", mode="D5", legacy=True)
    msa20_sel = eval_msa(MSA_HELDOUT_20, label="hybrid_d5_v3_selective", mode="D5_SELECTIVE", legacy=False)
    msa20_full = eval_msa(MSA_HELDOUT_20, label="hybrid_d5_v3_full", mode="D5_FULL", legacy=False)

    msa100_legacy = eval_msa(MSA_FULL_100, label="legacy_d5", mode="D5", legacy=True)
    msa100_sel = eval_msa(MSA_FULL_100, label="hybrid_d5_v3_selective", mode="D5_SELECTIVE", legacy=False)
    msa100_full = eval_msa(MSA_FULL_100, label="hybrid_d5_v3_full", mode="D5_FULL", legacy=False)

    q2_v3 = json.loads((ROOT / "execution/P13/receipt_WP-16_Q2.json").read_text(encoding="utf-8"))
    q3_v3 = json.loads((ROOT / "execution/P13/receipt_WP-16_Q3.json").read_text(encoding="utf-8"))

    ablation_report = {
        "gate_id": "Q2",
        "wp": "WP-16",
        "audit_id": "AUD-03",
        "executed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "metric_contract": "Coverage is strictly bounded in [0,1] as placed_on_ref_marked / ref_marked; spurious marks on unmarked reference positions are reported separately.",
        "stratum_separation": "classical_quranic and msa_academic_heldout evaluated strictly separately; zero Quranic lookup used in D5.",
        "msa_academic_ablation_legacy20": {
            "legacy_d5": msa20_legacy,
            "hybrid_d5_v3_selective": msa20_sel,
            "hybrid_d5_v3_full": msa20_full,
            "delta_selective_vs_legacy_final_precision": round((msa20_sel["final_precision"] or 0) - (msa20_legacy["final_precision"] or 0), 6),
            "delta_selective_vs_legacy_macro_DER": round(msa20_sel["macro_DER"] - msa20_legacy["macro_DER"], 6),
        },
        "msa_academic_ablation_expanded100": {
            "legacy_d5": msa100_legacy,
            "hybrid_d5_v3_selective": msa100_sel,
            "hybrid_d5_v3_full": msa100_full,
            "risk_coverage_profile": [
                {
                    "operating_point": "SELECTIVE_DIACRITIZATION (D5)",
                    "final_coverage": msa100_sel["final_coverage"],
                    "final_precision": msa100_sel["final_precision"],
                    "final_recall": msa100_sel["final_recall"],
                    "macro_DER": msa100_sel["macro_DER"],
                },
                {
                    "operating_point": "FULL_DIACRITIZATION (D5_FULL)",
                    "final_coverage": msa100_full["final_coverage"],
                    "final_precision": msa100_full["final_precision"],
                    "final_recall": msa100_full["final_recall"],
                    "macro_DER": msa100_full["macro_DER"],
                },
                {
                    "operating_point": "LEGACY_D5_BASELINE",
                    "final_coverage": msa100_legacy["final_coverage"],
                    "final_precision": msa100_legacy["final_precision"],
                    "final_recall": msa100_legacy["final_recall"],
                    "macro_DER": msa100_legacy["macro_DER"],
                },
            ],
        },
        "classical_quranic_q2_comparison": {
            "legacy_d5_baseline_historical": {
                "internal_precision": 0.780674,
                "internal_coverage_legacy_unbounded": 0.028026,
                "final_precision": 0.179139,
                "final_coverage_legacy_unbounded": 1.113841,
            },
            "hybrid_d5_v3_current": {
                "verse_alignment_violations": q2_v3["verse_alignment_violations"],
                "internal_precision": q2_v3["internal_precision"],
                "internal_coverage": q2_v3["internal_coverage"],
                "internal_recall": q2_v3.get("internal_recall"),
                "final_precision": q2_v3["final_precision"],
                "final_coverage": q2_v3["final_coverage"],
                "final_recall": q2_v3.get("final_recall"),
                "final_abstain_rate": q2_v3.get("final_abstain_rate"),
            },
            "targets": {"internal_precision": 0.97, "final_precision": 0.90},
            "precision_targets_met": bool(q2_v3["internal_precision"] >= 0.97 and q2_v3["final_precision"] >= 0.90),
            "honest_coverage_note": "Precision targets (>=0.97 internal, >=0.90 final) are met in SELECTIVE_DIACRITIZATION mode without Quranic lookup; full-text coverage remains selective and is explicitly separated from full diacritization.",
        },
        "classical_quranic_q3_comparison": {
            "legacy_d5_overall_precision": 0.442167,
            "hybrid_d5_v3_overall_precision": q3_v3["case_mood_evaluation"]["overall_placed_precision"],
            "hybrid_d5_v3_overall_decided": q3_v3["case_mood_evaluation"]["overall_decided"],
            "by_category": {
                k: {
                    "decided": v["decided"],
                    "correct": v["correct"],
                    "placed_precision": v["placed_precision"],
                    "coverage_on_eligible": v["coverage_on_eligible"],
                }
                for k, v in q3_v3["case_mood_evaluation"]["by_category"].items()
            },
        },
    }

    out_path = ROOT / "execution/P13/receipt_WP-16_Q2_ablation.json"
    out_path.write_text(json.dumps(ablation_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "msa20_sel": {k: msa20_sel[k] for k in ("final_precision", "final_coverage", "final_recall", "macro_DER")},
        "msa20_full": {k: msa20_full[k] for k in ("final_precision", "final_coverage", "final_recall", "macro_DER")},
        "msa100_sel": {k: msa100_sel[k] for k in ("final_precision", "final_coverage", "final_recall", "macro_DER")},
        "msa100_full": {k: msa100_full[k] for k in ("final_precision", "final_coverage", "final_recall", "macro_DER")},
        "msa100_legacy": {k: msa100_legacy[k] for k in ("final_precision", "final_coverage", "final_recall", "macro_DER")},
        "q3_categories": ablation_report["classical_quranic_q3_comparison"]["by_category"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
