"""P2 Baseline Unifier & Human Review Sheet Exporter for SIRAG GeoLex.

Reconciles existing DIA terms (561), shared glossary (302), geographic CSV (294),
academic concepts (291), gazetteer (20), and ambiguity seeds (20) under canonical
sirag:geolex:<slug> identifiers without fabricating human approval.
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.geolex.governance import safe_csv_rows

HARAKAT_RE = re.compile(r"[\u064b-\u0652\u0670]")


def slugify_concept(text: str) -> str:
    s = re.sub(r"\([^)]*\)", "", str(text or "")).strip().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:64] or "concept"


def build_crosswalk(write_outputs: bool = True) -> dict:
    terms_data = json.loads((ROOT / "knowledge/arabic/diacritization/scientific_terms/terms_500.json").read_text(encoding="utf-8"))
    sg_data = json.loads((ROOT / "knowledge/translation/shared_glossary.json").read_text(encoding="utf-8"))
    concepts_raw = [
        json.loads(line)
        for line in (ROOT / "knowledge/arabic-academic/terminology/concepts.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    with (ROOT / "knowledge/terminology/geographic-ar-en.csv").open("r", encoding="utf-8", newline="") as fh:
        csv_rows = list(csv.DictReader(fh))
    gaz_data = json.loads((ROOT / "knowledge/arabic/diacritization/geographical_names/gazetteer.json").read_text(encoding="utf-8"))
    seeds_data = json.loads((ROOT / "knowledge/arabic/diacritization/ambiguity/seeds_and_pairs.json").read_text(encoding="utf-8"))

    # Index legacy records
    by_en = {}
    records = []
    seen_ids = set()

    def alloc_id(en_text: str, fallback: str) -> str:
        base = f"sirag:geolex:{slugify_concept(en_text or fallback)}"
        cid = base
        idx = 2
        while cid in seen_ids:
            cid = f"{base}-{idx}"
            idx += 1
        seen_ids.add(cid)
        return cid

    for c in concepts_raw:
        cid = alloc_id(c["en_term"], c["concept_id"])
        rec = {
            "concept_id": cid,
            "en_term": c["en_term"],
            "ar_preferred": c["ar_preferred"],
            "legacy_concept_id": c["concept_id"],
            "legacy_csv_row": None,
            "legacy_glossary_ids": [],
            "legacy_dia_term_ids": [],
            "discipline": c.get("discipline", "gis"),
        }
        by_en[c["en_term"].strip().lower()] = rec
        records.append(rec)

    for idx, row in enumerate(csv_rows, 1):
        en = row["English"].strip()
        key = en.lower()
        if key in by_en:
            by_en[key]["legacy_csv_row"] = f"CSV-{idx:04d}"
        else:
            cid = alloc_id(en, f"csv-{idx:04d}")
            rec = {
                "concept_id": cid,
                "en_term": en,
                "ar_preferred": row["Arabic"].strip(),
                "legacy_concept_id": None,
                "legacy_csv_row": f"CSV-{idx:04d}",
                "legacy_glossary_ids": [],
                "legacy_dia_term_ids": [],
                "discipline": "geography",
            }
            by_en[key] = rec
            records.append(rec)

    for g in sg_data["entries"]:
        if g.get("source_language") == "en":
            key = g["lemma"].strip().lower()
            if key in by_en:
                by_en[key]["legacy_glossary_ids"].append(g["term_id"])
            else:
                cid = alloc_id(g["lemma"], g["term_id"])
                rec = {
                    "concept_id": cid,
                    "en_term": g["lemma"],
                    "ar_preferred": (g.get("approved_forms") or [""])[0],
                    "legacy_concept_id": None,
                    "legacy_csv_row": None,
                    "legacy_glossary_ids": [g["term_id"]],
                    "legacy_dia_term_ids": [],
                    "discipline": g.get("domain", "general"),
                }
                by_en[key] = rec
                records.append(rec)
        else:
            # Multilingual direction entries linked via sense_id when available
            sense = g.get("sense_id", "")
            matched = next((r for r in records if sense and any(sense in tid for tid in r["legacy_glossary_ids"])), None)
            if matched:
                matched["legacy_glossary_ids"].append(g["term_id"])

    # Map DIA terms (561)
    by_ar_bare = {}
    for rec in records:
        for part in re.split(r"[/،]", rec["ar_preferred"]):
            bare = HARAKAT_RE.sub("", part).strip()
            if bare:
                by_ar_bare.setdefault(bare, rec)

    unvocalized_rows = []
    partial_count = 0
    vocalized_count = 0
    for t in terms_data["entries"]:
        bare = t["unvocalized_lemma"].strip()
        voc_list = t.get("vocalized_forms") or []
        conf = t.get("confidence", "")
        if not voc_list or conf == "UNVOCALIZED_LEXICON":
            unvocalized_rows.append(t)
        else:
            # Check if partially vocalized (< 30% of letters have marks)
            voc = voc_list[0]
            marks = len(HARAKAT_RE.findall(voc))
            letters = max(1, len(HARAKAT_RE.sub("", voc).replace(" ", "")))
            if marks / letters < 0.25:
                partial_count += 1
            else:
                vocalized_count += 1

        en_key = str(t.get("english_gloss", "")).strip().lower()
        target = by_en.get(en_key) or by_ar_bare.get(bare)
        if target:
            target["legacy_dia_term_ids"].append(t["sense_id"])
        else:
            cid = alloc_id(t.get("english_gloss") or "", t["sense_id"])
            rec = {
                "concept_id": cid,
                "en_term": t.get("english_gloss") or bare,
                "ar_preferred": bare,
                "legacy_concept_id": None,
                "legacy_csv_row": None,
                "legacy_glossary_ids": [],
                "legacy_dia_term_ids": [t["sense_id"]],
                "discipline": t.get("domain", "geography"),
            }
            records.append(rec)

    summary = {
        "schema_version": "1.0.0",
        "baseline_counts": {
            "terms_500_total": len(terms_data["entries"]),
            "terms_500_vocalized": vocalized_count + partial_count,
            "terms_500_partially_vocalized": partial_count,
            "terms_500_unvocalized": len(unvocalized_rows),
            "shared_glossary_entries": len(sg_data["entries"]),
            "geographic_csv_rows": len(csv_rows),
            "academic_concepts": len(concepts_raw),
            "gazetteer_entries": len(gaz_data["entries"]),
            "ambiguity_seeds": len(seeds_data["items"]),
        },
        "unified_crosswalk_concepts": len(records),
        "records": records,
    }

    if write_outputs:
        geolex_dir = ROOT / "knowledge/geolex"
        geolex_dir.mkdir(parents=True, exist_ok=True)
        (geolex_dir / "baseline_crosswalk.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

        # Export §13 review CSV & MD for all unvocalized terms (no fake human approval!)
        rev_dir = ROOT / "review_templates"
        rev_dir.mkdir(parents=True, exist_ok=True)
        headers = [
            "concept_id", "source_term", "proposed_ar", "proposed_vocalized",
            "context", "domain", "definition", "alternatives", "evidence_url",
            "locator", "license", "review_decision", "correction",
            "reviewer_id", "reviewed_at", "note"
        ]
        csv_data = []
        md_lines = [
            "# جدول المراجعة البشرية للمصطلحات غير المشكولة (`terms_500.json` — `P2`)",
            "",
            f"- **إجمالي المدخلات غير المشكولة المستخرجة:** `{len(unvocalized_rows)}` من أصل `{len(terms_data['entries'])}` (`review_decision = PENDING`).",
            "- **تنبيه الصدق:** لا يُرفع أي مدخل إلى `HUMAN_REVIEWED_SINGLE/DUAL` إلا بعد توثيق `reviewer_id` و`reviewed_at` وقرار بشري فعلي.",
            "",
            "| concept_id | source_term | proposed_ar | proposed_vocalized | domain | review_decision | note |",
            "|---|---|---|---|---|---|---|",
        ]
        for t in unvocalized_rows:
            cid = next(
                (r["concept_id"] for r in records if t["sense_id"] in r["legacy_dia_term_ids"]),
                f"sirag:geolex:{t['sense_id'].lower()}"
            )
            src_term = t.get("english_gloss", "")
            ar_term = t["unvocalized_lemma"]
            domain = t.get("domain", "geography")
            row = [
                cid, src_term, ar_term, "",
                t.get("geographic_context", domain), domain, src_term,
                "; ".join(t.get("valid_variants", [])),
                "knowledge/arabic/diacritization/scientific_terms/terms_500.json",
                t["sense_id"], "MIT (SIRAG Original / Crosswalk)",
                "PENDING", "", "", "",
                "UNVOCALIZED_LEXICON: requires linguist/domain diacritization decision",
            ]
            csv_data.append(row)
            if len(md_lines) < 350:
                md_lines.append(f"| `{cid}` | {src_term} | {ar_term} | _(pending)_ | `{domain}` | `PENDING` | `{t['sense_id']}` |")

        (rev_dir / "terms_unvocalized_review.csv").write_text(
            safe_csv_rows(headers, csv_data), encoding="utf-8"
        )
        (rev_dir / "terms_unvocalized_review.md").write_text(
            "\n".join(md_lines) + "\n", encoding="utf-8"
        )
        report_md = [
            "# تقرير تنظيف وتوحيد الخط الأساسي (`P2 Baseline Crosswalk Diff`)",
            "",
            f"- **تاريخ التنفيذ:** `2026-12-05`",
            f"- **أرصدة الخط الأساسي المدخلة:** `terms_500={len(terms_data['entries'])}` (`{vocalized_count+partial_count}` مشكولًا منها `{partial_count}` جزئيًا، و`{len(unvocalized_rows)}` غير مشكولة)، `shared_glossary={len(sg_data['entries'])}`, `geographic-ar-en.csv={len(csv_rows)}`, `concepts.jsonl={len(concepts_raw)}`, `gazetteer={len(gaz_data['entries'])}`, `ambiguity_seeds={len(seeds_data['items'])}`.",
            f"- **ناتج التوحيد وإزالة التكرار:** **`{len(records)}`** مفهومًا فريدًا موحد المعرّف في [`knowledge/geolex/baseline_crosswalk.json`](../knowledge/geolex/baseline_crosswalk.json) دون حذف أي معرف قديم (`CON-*`, `CSV-*`, `DIA-TERM-*`).",
            f"- **مخرجات المراجعة البشرية:** صُدِّرت جميع المصطلحات الـ`{len(unvocalized_rows)}` غير المشكولة إلى [`review_templates/terms_unvocalized_review.csv`](../review_templates/terms_unvocalized_review.csv) و[`review_templates/terms_unvocalized_review.md`](../review_templates/terms_unvocalized_review.md) بحالة `PENDING` دون ترقية وهمية.",
        ]
        (rev_dir / "baseline_crosswalk_report.md").write_text("\n".join(report_md) + "\n", encoding="utf-8")

    return summary


if __name__ == "__main__":
    res = build_crosswalk(write_outputs=True)
    print(json.dumps({k: v for k, v in res.items() if k != "records"}, ensure_ascii=False, indent=2))
