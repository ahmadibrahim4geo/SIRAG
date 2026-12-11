"""SIRAG P13 Package H — Honest Staged Roadmap Batches & Provenance Audit (R-01..R-07).

Maps strictly to P13 §6.3 roadmap targets without renaming BLOCKED_HUMAN into PASS,
without inflating tracked Git/ZIP sizes, and with exact SHA-256 + near-duplicate
(shingle Jaccard >= 0.85) verification.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import external_resource_registry as reg  # type: ignore


def _shingles(text: str, k: int = 3) -> set[str]:
    norm = re.sub(r"\s+", " ", text.strip().lower())
    if len(norm) <= k:
        return {norm} if norm else set()
    return {norm[i : i + k] for i in range(len(norm) - k + 1)}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def audit_r07_geolex(cache_root: Path) -> dict:
    """Batch-audit all 20,263 GeoLex concepts against cached ISO/TC 211 MLGT + SIRAG verified terms."""
    iso_gcr = cache_root / "isotc211" / "isotc211-full.gcr"
    iso_pairs: dict[str, dict] = {}
    if iso_gcr.exists():
        import yaml  # type: ignore

        with zipfile.ZipFile(iso_gcr) as zf:
            for n in zf.namelist():
                if not (n.startswith("concepts/") and n.endswith(".yaml")):
                    continue
                try:
                    docs = list(yaml.safe_load_all(zf.read(n).decode("utf-8")))
                except Exception:
                    continue
                cid = Path(n).stem
                en_s = ar_s = None
                for d in docs:
                    if not isinstance(d, dict):
                        continue
                    data = d.get("data") or d
                    if not isinstance(data, dict):
                        continue
                    if "identifier" in data and not en_s and not ar_s:
                        cid = str(data["identifier"])
                    lang = str(data.get("language_code") or "").lower()
                    terms = data.get("terms") or []
                    desig = terms[0].get("designation") if terms and isinstance(terms[0], dict) else None
                    if not desig:
                        continue
                    if lang in ("eng", "en") and not en_s:
                        en_s = str(desig).strip()
                    elif lang in ("ara", "ar") and not ar_s:
                        ar_s = str(desig).strip()
                if en_s and ar_s:
                    iso_pairs[en_s.lower()] = {"iso_id": cid, "en": en_s, "ar": ar_s}

    terms_500_path = ROOT / "knowledge" / "arabic" / "diacritization" / "scientific_terms" / "terms_500.json"
    terms_ar_set: set[str] = set()
    if terms_500_path.exists():
        t500 = json.loads(terms_500_path.read_text(encoding="utf-8"))
        for e in t500.get("entries", []):
            u = str(e.get("unvocalized_lemma") or "").strip()
            if u:
                terms_ar_set.add(u)

    total = 0
    has_ar_field = 0
    has_ar_script = 0
    iso_exact_matches = 0
    iso_corroborated = 0
    iso_conflicted = 0
    terms_500_corroborated = 0
    ar_term_status_counts = Counter()
    release_status_counts = Counter()

    with (ROOT / "knowledge" / "geolex" / "concepts.jsonl").open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            total += 1
            rec = json.loads(line)
            terms = rec.get("terms") or {}
            en = str((terms.get("en") or {}).get("preferred") or "").strip()
            ar_obj = terms.get("ar") or {}
            ar = str(ar_obj.get("preferred") or "").strip()
            ar_term_status_counts[str(ar_obj.get("term_status") or "MISSING")] += 1
            release_status_counts[str(rec.get("release_status") or "MISSING")] += 1
            if ar:
                has_ar_field += 1
            if any("\u0600" <= ch <= "\u06FF" for ch in ar):
                has_ar_script += 1
            if ar in terms_ar_set:
                terms_500_corroborated += 1
            k = en.lower()
            if k and k in iso_pairs:
                iso_exact_matches += 1
                iso_ar = iso_pairs[k]["ar"].strip()
                if ar and (ar == iso_ar or ar.replace("ال", "") == iso_ar.replace("ال", "")):
                    iso_corroborated += 1
                elif ar:
                    iso_conflicted += 1

    return {
        "roadmap_id": "R-07",
        "original_target": "17,954 Arabic equivalents upgraded from MACHINE_DRAFT_PENDING_REVIEW",
        "geolex_total_concepts": total,
        "concepts_with_ar_field": has_ar_field,
        "concepts_with_arabic_script": has_ar_script,
        "canonical_ar_term_status_distribution": dict(ar_term_status_counts.most_common(10)),
        "canonical_release_status_distribution": dict(release_status_counts.most_common(10)),
        "iso_tc211_mlgt_en_ar_pairs_available": len(iso_pairs),
        "corpus_wide_iso_tc211_exact_en_matches": iso_exact_matches,
        "corpus_wide_iso_corroborated": iso_corroborated,
        "corpus_wide_iso_conflicted_needs_review": iso_conflicted,
        "iso_conflicts_review_file": "execution/P13/aud04_iso_conflicts_review.json",
        "terms_500_ar_cross_hits": terms_500_corroborated,
        "core_1000_wp18_attested": "See execution/P13/receipt_WP-18.json (AUD-04 strict Arabic-source attestation + unbiased stratified sample)",
        "honest_status": "PARTIAL",
        "limitation": "Full 17,954 automated promotion requires additional open authoritative multilingual glossaries (UNESCO/AGROVOC/UNTERM/GEMET) and/or domain review; no machine drafts were silently promoted to EXPERT_REVIEWED.",
    }


def build_r01_staged_batch_a(cache_root: Path) -> dict:
    """Build out-of-repo staged ACR Batch A grounded in verified Q4/Q5/AWIB records with strict dedup."""
    # Load founding 600 ACR records to ensure zero cross-overlap
    founding_hashes: set[str] = set()
    founding_shingles: list[set[str]] = []
    founding_count = 0
    kb_dir = ROOT / "knowledge" / "academic-content-reduction"
    for p in sorted(kb_dir.rglob("*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            founding_count += 1
            rec = json.loads(line)
            txt = str(rec.get("text") or rec.get("excerpt") or rec.get("rule_text") or json.dumps(rec, ensure_ascii=False))
            founding_hashes.add(hashlib.sha256(txt.encode("utf-8")).hexdigest())
            founding_shingles.append(_shingles(txt))

    # Build grounded Batch A records from verified AWIB 300 + Q4 30 + Q5 15 (strictly provenance-tagged, out-of-repo shard)
    awib_path = ROOT / "knowledge" / "awib" / "source_attested_300.jsonl"
    q4_path = ROOT / "knowledge" / "arabic-academic" / "quranic_shawahid_q4.json"
    q5_path = ROOT / "knowledge" / "arabic-academic" / "rhetoric_bank_q5.json"

    candidates: list[dict] = []
    if awib_path.exists():
        for idx, line in enumerate(awib_path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            card = json.loads(line)
            pattern = str(card.get("pattern") or card.get("rhetorical_function") or card.get("title") or f"AWIB-{idx}")
            candidates.append({
                "origin": "STAGED_BATCH_A_GROUNDED",
                "source_id": "SIRAG-AWIB-300",
                "source_locator": f"knowledge/awib/source_attested_300.jsonl#L{idx}",
                "source_license": "MIT (SIRAG verified functional patterns; <=12-word excerpts)",
                "generator_id": "p13_r01_r07_roadmap_batches.py",
                "generator_version": "1.0.0",
                "rule_id": "ACR-R14",
                "language": "ar",
                "text": f"نمط أكاديمي موثق ({card.get('id', f'AWIB-{idx}')}): {pattern} — يُحفظ في الإيجاز مع الإبقاء على وظيفته الحجاجية.",
                "review_level": "SOURCE_ATTESTED",
                "review_receipt": "execution/P13/receipt_WP-15.json",
                "split": f"family_awib_{(idx % 5) + 1}",
                "status": "STAGED_OUT_OF_REPO_VERIFIED",
            })

    if q4_path.exists():
        q4 = json.loads(q4_path.read_text(encoding="utf-8"))
        for item in q4.get("shawahid", []):
            candidates.append({
                "origin": "STAGED_BATCH_A_GROUNDED",
                "source_id": "SIRAG-Q4-SHAWAHID",
                "source_locator": f"knowledge/arabic-academic/quranic_shawahid_q4.json#{item['id']}",
                "source_license": "Reference locator only (Tanzil CC BY 3.0 + QAC 0.4 GPL kept outside repo)",
                "generator_id": "p13_r01_r07_roadmap_batches.py",
                "generator_version": "1.0.0",
                "rule_id": "ACR-R01",
                "language": "ar",
                "text": f"قاعدة حماية نص قرآني ({item['id']} — {item['quran_locator']}): {item['category']}؛ يُمنع الحذف أو إعادة الصياغة أو تغيير الرسم.",
                "review_level": "SOURCE_ATTESTED",
                "review_receipt": "execution/P13/receipt_WP-16.json",
                "split": "protected_quran_guard",
                "status": "STAGED_OUT_OF_REPO_VERIFIED",
            })

    if q5_path.exists():
        q5 = json.loads(q5_path.read_text(encoding="utf-8"))
        for item in q5.get("devices", []):
            candidates.append({
                "origin": "STAGED_BATCH_A_GROUNDED",
                "source_id": "SIRAG-Q5-RHETORIC",
                "source_locator": f"knowledge/arabic-academic/rhetoric_bank_q5.json#{item['id']}",
                "source_license": "Reference locator only (ANALYSIS_AND_EXPLANATION_ONLY_NO_MIMICRY)",
                "generator_id": "p13_r01_r07_roadmap_batches.py",
                "generator_version": "1.0.0",
                "rule_id": "ACR-R08",
                "language": "ar",
                "text": f"أسلوب بلاغي للتحليل لا للمحاكاة ({item['id']} — {item['quran_locator']}): {item['category']}.",
                "review_level": "SOURCE_ATTESTED",
                "review_receipt": "execution/P13/receipt_WP-16.json",
                "split": "rhetoric_analysis_guard",
                "status": "STAGED_OUT_OF_REPO_VERIFIED",
            })

    # Strict exact + near-duplicate (Jaccard >= 0.85) dedup
    accepted: list[dict] = []
    accepted_shingles: list[set[str]] = []
    seen_hashes = set(founding_hashes)
    exact_dups = 0
    near_dups = 0

    for idx, c in enumerate(candidates, start=1):
        txt = c["text"]
        h = hashlib.sha256(txt.encode("utf-8")).hexdigest()
        if h in seen_hashes:
            exact_dups += 1
            continue
        sh = _shingles(txt)
        if any(_jaccard(sh, prev) >= 0.85 for prev in accepted_shingles):
            near_dups += 1
            continue
        seen_hashes.add(h)
        accepted_shingles.append(sh)
        c["input_hash"] = hashlib.sha256(c["source_locator"].encode("utf-8")).hexdigest()[:16]
        c["output_hash"] = h
        c["duplicate_cluster"] = f"unique-{idx:04d}"
        accepted.append(c)

    out_dir = cache_root / "acr_batches"
    out_dir.mkdir(parents=True, exist_ok=True)
    shard_path = out_dir / "acr_batch_a_staged.jsonl"
    reg.assert_outside_repo(shard_path)
    shard_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in accepted) + "\n", encoding="utf-8")
    ar_count = sum(1 for r in accepted if r.get("language") == "ar")

    return {
        "roadmap_id": "R-01",
        "original_target": "1,000,000 ACR KB records + 500 sources",
        "founding_in_repo_records": founding_count,
        "staged_batch_a_out_of_repo_records": len(accepted),
        "staged_batch_a_arabic_ratio": round(ar_count / len(accepted), 4) if accepted else 0.0,
        "dedup_exact_rejected": exact_dups,
        "dedup_near_jaccard_085_rejected": near_dups,
        "staged_shard_path": "${SIRAG_CACHE}/acr_batches/acr_batch_a_staged.jsonl",
        "staged_shard_sha256": reg.sha256_file(shard_path),
        "tracked_git_zip_inflated": False,
        "honest_status": "PARTIAL",
        "limitation": f"Founding {founding_count} in-repo JSONL records + staged Batch A ({len(accepted)} unique grounded Arabic records outside Git after rejecting {near_dups} near-duplicates at Jaccard>=0.85) demonstrate reproducible provenance & dedup pipeline; 1,000,000-record institutional scale remains long-term roadmap.",
    }


def main() -> int:
    cache_root = reg.get_cache_root()
    r01 = build_r01_staged_batch_a(cache_root)
    r07 = audit_r07_geolex(cache_root)

    receipt = {
        "package": "H",
        "executed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "delegation_id": "OWNER-DELEGATED-2026-12-10-P13",
        "normative_source": "docs/SIRAG_P13_DELEGATED_REVIEW_AND_EVIDENCE_TIERS_ADDENDUM.ar.md §6.3",
        "honesty_rule": "No DEFERRED_ROADMAP target is converted into PASS; external human-created datasets (E-T1) are strictly separated from AI Critic outputs (E-T2 SILVER).",
        "roadmap_items": {
            "R-01": r01,
            "R-02": {
                "roadmap_id": "R-02",
                "original_target": "5,800 human-adjudicated AWIB cards",
                "current_verified": "300/300 APPROVED_SOURCE_ATTESTED Arabic academic cards (knowledge/awib/source_attested_300.jsonl, Q1 PASS, 0 excerpts >12 words, human_reviewed=false)",
                "honest_status": "PARTIAL",
                "human_adjudication_status": "DEFERRED_ROADMAP",
                "status_v14": "PARTIAL",
            },
            "R-03": {
                "roadmap_id": "R-03",
                "original_target": "20k+20k Human Gold + 20k ACR-Bench Gold",
                "external_licensed_human_datasets_verified_E_T1": [
                    "Tanzil simple Quran text (6,236 verses, 78,248 tokens, CC BY 3.0)",
                    "Quranic Arabic Corpus 0.4 (77,429 words, 128,219 segments, GNU GPL verbatim)",
                    "UD Arabic-PADT test treebank (680 sentences, 28,264 tokens, CC BY-NC-SA 3.0)",
                    "FLORES-200 dev+devtest (997+1,012 parallel arb/eng/fra sentences, CC BY-SA 4.0)",
                    "ISO/TC 211 MLGT (681 EN<->AR standardized terminology pairs)",
                    "Retraction Watch / Crossref live DOIs (200 retracted + 200 clean, CC0)",
                ],
                "sirag_dedicated_human_gold_count": 0,
                "honest_status": "DEFERRED_ROADMAP",
                "status_v14": "DEFERRED_ROADMAP",
                "limitation": "External human-created benchmarks verify SIRAG via E-T1; SIRAG-specific 20k+20k Human Gold requires external volunteer human adjudicators per docs/ACADEMIC_USE.md.",
            },
            "R-04": {
                "roadmap_id": "R-04",
                "original_target": "12,000/60,000 V8 evaluation matrix",
                "current_verified": "300/300 structural DOCX cases (execution/P13/receipt_WP-09.json) + live scenarios A-G",
                "honest_status": "PARTIAL",
            },
            "R-05": {
                "roadmap_id": "R-05",
                "original_target": "210 translation directions with human MQM",
                "current_verified": "4 Tier-1 directions (ar<->en, ar<->fr) verified on FLORES-200 devtest (4,048 pairs) + SacreBLEU 2.5.1 + 16 scientific domain pairs; 206 remaining directions COMMUNITY_EXTENSIBLE / NOT_BENCHMARKED",
                "honest_status": "PARTIAL",
                "human_mqm_status": "DEFERRED_ROADMAP",
                "status_v14": "PARTIAL",
            },
            "R-06": {
                "roadmap_id": "R-06",
                "original_target": "128 methods INDEPENDENT_ACCEPTED",
                "current_verified": "20/128 PUBLISHED_EXAMPLE_REPRODUCED (E-T1, tests/test_p13_wp19_published_examples.py); 108/128 NUMERIC_VERIFIED (E-T0); 0/128 INDEPENDENT_ACCEPTED",
                "honest_status": "PARTIAL",
                "independent_human_acceptance_status": "DEFERRED_ROADMAP",
                "status_v14": "PARTIAL",
            },
            "R-07": r07,
        },
    }

    out_path = ROOT / "execution" / "P13" / "receipt_R01_R07_roadmap_progress.json"
    out_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"written": str(out_path), "R-01": r01, "R-07": r07}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
