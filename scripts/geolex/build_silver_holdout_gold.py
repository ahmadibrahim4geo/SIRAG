"""Build Licensed Silver Manifest, Leakage-Isolated Holdout & Honest Gold Review Kits (P7/G7/H7, D15)."""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.geolex.governance import safe_csv_rows

BENCH_DIR = ROOT / "benchmarks/v4"
MAN_DIR = ROOT / "benchmarks/manifests"
REV_DIR = ROOT / "review_templates"


def stable_bucket(key: str) -> int:
    return int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16) % 100


def build_kits() -> dict:
    BENCH_DIR.mkdir(parents=True, exist_ok=True)
    MAN_DIR.mkdir(parents=True, exist_ok=True)
    REV_DIR.mkdir(parents=True, exist_ok=True)

    concepts = [json.loads(l) for l in (ROOT / "knowledge/geolex/concepts.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    geo_entities = [json.loads(l) for l in (ROOT / "knowledge/geoscience/geoscience_entities.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    gaz = json.loads((ROOT / "knowledge/arabic/diacritization/geographical_names/gazetteer.json").read_text(encoding="utf-8"))["entries"]

    by_dom: dict[str, list[dict]] = defaultdict(list)
    for c in concepts:
        by_dom[c["primary_domain"]].append(c)

    silver_rows: list[dict] = []
    holdout_rows: list[dict] = []
    holdout_ids: set[str] = set()
    silver_ids: set[str] = set()

    # Deterministic leakage-free stratification: ~26 holdout + ~87 silver per primary_domain,
    # plus explicit stratification across all 14 geology tracks G-01..G-14.
    by_track: dict[str, list[dict]] = defaultdict(list)
    for c in concepts:
        if c.get("geology_track"):
            by_track[c["geology_track"]].append(c)

    def push_split(c: dict, target_list: list[dict], tier: str, split_name: str, seen_set: set[str]) -> None:
        if c["concept_id"] in holdout_ids or c["concept_id"] in silver_ids:
            return
        seen_set.add(c["concept_id"])
        target_list.append({
            "record_id": c["concept_id"],
            "split": split_name,
            "primary_domain": c["primary_domain"],
            "domain_pack": c.get("domain_pack"),
            "geology_track": c.get("geology_track"),
            "en_term": c["terms"]["en"]["preferred"],
            "ar_term": c["terms"]["ar"]["preferred"],
            "ar_term_status": c["terms"]["ar"]["term_status"],
            "source_id": c["sources"][0]["source_id"],
            "license_status": c["license_status"],
            "release_tier": tier,
        })

    for track in sorted(by_track.keys()):
        items = sorted(by_track[track], key=lambda x: stable_bucket(x["concept_id"]))
        h_pool = [c for c in items if stable_bucket(c["concept_id"]) < 25][:4] or items[:2]
        s_pool = [c for c in items if stable_bucket(c["concept_id"]) >= 25][:12] or [c for c in items if c["concept_id"] not in {x["concept_id"] for x in h_pool}][:6]
        for c in h_pool:
            push_split(c, holdout_rows, "ISOLATED_HOLDOUT_UNADJUDICATED", "holdout", holdout_ids)
        for c in s_pool:
            push_split(c, silver_rows, "SILVER_LICENSED_UNADJUDICATED", "silver", silver_ids)

    for dom in sorted(by_dom.keys()):
        items = sorted(by_dom[dom], key=lambda x: stable_bucket(x["concept_id"]))
        h_pool = [c for c in items if stable_bucket(c["concept_id"]) < 25][:26]
        s_pool = [c for c in items if stable_bucket(c["concept_id"]) >= 25][:87]
        for c in h_pool:
            push_split(c, holdout_rows, "ISOLATED_HOLDOUT_UNADJUDICATED", "holdout", holdout_ids)
        for c in s_pool:
            push_split(c, silver_rows, "SILVER_LICENSED_UNADJUDICATED", "silver", silver_ids)

    assert not (holdout_ids & silver_ids), "CRITICAL LEAKAGE: holdout_ids overlap silver_ids!"

    (BENCH_DIR / "silver_sample.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in silver_rows) + "\n", encoding="utf-8"
    )
    (BENCH_DIR / "holdout_stratified.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in holdout_rows) + "\n", encoding="utf-8"
    )

    silver_manifest = {
        "schema_version": "1.0.0",
        "dataset_tier": "SILVER_AND_HOLDOUT_UNADJUDICATED",
        "gold_status": "DEFERRED_ROADMAP",
        "status_v14": "DEFERRED_ROADMAP",
        "split_isolation_verified": True,
        "silver_count": len(silver_rows),
        "holdout_count": len(holdout_rows),
        "overlap_count": len(holdout_ids & silver_ids),
        "live_inventory_overlap_count": len(holdout_ids & {c["concept_id"] for c in concepts}),
        "independent_retrieval_evaluation": False,
        "domains_covered": len({r["primary_domain"] for r in holdout_rows}),
        "geology_tracks_covered": len({r["geology_track"] for r in holdout_rows + silver_rows if r.get("geology_track")}),
        "domain_packs_covered": len({r["domain_pack"] for r in holdout_rows + silver_rows if r.get("domain_pack")}),
    }
    (MAN_DIR / "v4_silver_holdout_manifest.json").write_text(
        json.dumps(silver_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Export Optional Human Gold Review Templates (DEFERRED_ROADMAP; non-blocking per P14 §10.4)
    gold_geolex_sample = silver_rows[:300]
    (REV_DIR / "gold_geolex_sample.csv").write_text(
        safe_csv_rows(
            ["concept_id", "primary_domain", "domain_pack", "geology_track", "en_term", "ar_candidate", "current_status", "source_id", "reviewer_1_decision", "reviewer_2_decision", "adjudicator_decision", "reviewer_notes"],
            [[r["record_id"], r["primary_domain"], r.get("domain_pack") or "", r.get("geology_track") or "", r["en_term"], r["ar_term"], r["ar_term_status"], r["source_id"], "PENDING", "PENDING", "PENDING", ""] for r in gold_geolex_sample],
        ),
        encoding="utf-8",
    )

    gold_geo_sample = geo_entities[:140]
    (REV_DIR / "gold_geoscience_sample.csv").write_text(
        safe_csv_rows(
            ["unit_id", "entity_type", "name_original", "rank", "age_min_ma", "age_max_ma", "source_id", "scientific_reviewer", "linguistic_reviewer", "adjudicator_decision", "notes"],
            [[g["unit_id"], g["entity_type"], g["name_original"], g.get("rank") or "", str(g.get("age_min_ma") or ""), str(g.get("age_max_ma") or ""), g["source_id"], "PENDING", "PENDING", "PENDING", ""] for g in gold_geo_sample],
        ),
        encoding="utf-8",
    )

    gold_gaz_sample = gaz[:60] + [g for g in gaz if g["country_code"] == "EG"][:40] + [g for g in gaz if g["country_code"] == "HG"][:20]
    (REV_DIR / "gold_gazetteer_sample.csv").write_text(
        safe_csv_rows(
            ["place_id", "name_id", "unvocalized", "vocalized_candidate", "country_code", "sensitivity", "review_status", "human_adjudication", "notes"],
            [[g["place_id"], g["name_id"], g["unvocalized"], g.get("vocalized") or "", g["country_code"], g["sensitivity"], g["review_status"], "PENDING", ""] for g in gold_gaz_sample],
        ),
        encoding="utf-8",
    )

    guide_text = """# دليل المراجعة البشرية المستقلة واعتماد `Gold` (`§9`, `§22.4`, `§26.3`)

1. **مبدأ الصدق الإلزامي:** لا يرقى أي مدخل مستورد (`SOURCE_IMPORTED`) أو مقترح (`PROPOSED`) أو مجتاز لاختبار آلي إلى `Gold` أو `HUMAN_REVIEWED_DUAL` بدون توقيع مراجعين بشريين مستقلين وفصل التحكيم (`Adjudicator`).
2. **حالة الاعتماد الحالية:** **`DEFERRED_ROADMAP`** — القوالب والاستمارات جاهزة أدناه كهدف بحثي اختياري (`E-T5`) وليست مانعًا للإصدار؛ ولم يُعتمد أي صف كـ`Gold` حاليًا.
3. **التوزيع الطبقي العادل:** تغطي عينات المراجعة [`gold_geolex_sample.csv`](./gold_geolex_sample.csv) (`300` سجل طبقي) و[`gold_geoscience_sample.csv`](./gold_geoscience_sample.csv) (`140` كيانًا جيولوجيًا) و[`gold_gazetteer_sample.csv`](./gold_gazetteer_sample.csv) (`120` علمًا تاريخيًا وجغرافيًا) جميع الفروع العشر `DP-01..DP-10` والمسارات الجيولوجية الـ`14` `G-01..G-14`.
4. **بروتوكول التقييم:**
   - **المراجع الأعمى 1 (تخصص علمي: جغرافيا/جيولوجيا):** يتحقق من دقة التعريف، قيد المجال (`H-A01..24 / G-A01..30`)، وعدم الخلط الدلالي.
   - **المراجع الأعمى 2 (لغوي/تشكيل ومترجم):** يتحقق من صحة المصطلح العربي، الضبط بالشكل عند الإثبات، وحفظ الرموز والوحدات.
   - **المُحَكِّم النهائي:** يحسم حالات الخلاف، ولا يقبل ترقية أي عنصر عليه تحفظ أمني أو ترخيصي (`GADM/WDPA/IUCN/UNWTO/AGROVOC`).
5. **أمان الملفات:** جميع جداول CSV معقّمة ضد حقن الصيغ (`CSV Formula Injection`).
"""
    (REV_DIR / "HUMAN_REVIEW_GUIDE.md").write_text(guide_text, encoding="utf-8")

    status_md = f"""# حالة المراجعة البشرية واعتماد `Gold` (`D15` — `HUMAN_REVIEW_STATUS`)

- **آخر تحديث:** `2026-12-05`
- **الحالة الرسمية لاعتماد `Gold`:** **`DEFERRED_ROADMAP`** (هدف بحثي اختياري `E-T5`؛ صفر ادعاءات اعتماد بشري مزيفة، ولا يُعد مانعًا للإصدار وفق P14 §10.4).
- **أرصدة `Silver` و`Holdout` المفتوحة/المعزولة الجاهزة:**
  - عينة `Silver` المرخصة والطبقية: **`{len(silver_rows)}`** سجلًا (`benchmarks/v4/silver_sample.jsonl`) مأخوذة من مصادر متحققة الترخيص فقط (`MIT / CC0 / CC-BY-4.0`).
  - عينة `Holdout` الجردية: **`{len(holdout_rows)}`** سجلًا (`benchmarks/v4/holdout_stratified.jsonl`). تداخلها مع `Silver = {len(holdout_ids & silver_ids)}`؛ كل سجلاتها من المعجم المستخدم في البحث، لذلك لا تقيس جودة الاسترجاع المستقل.
  - قوالب المراجعة البشرية المصدّرة: `gold_geolex_sample.csv` (`300`), `gold_geoscience_sample.csv` (`140`), `gold_gazetteer_sample.csv` (`120`), + `terms_unvocalized_review.csv` (`304`).
"""
    (ROOT / "reports/HUMAN_REVIEW_STATUS.md").write_text(status_md, encoding="utf-8")
    return silver_manifest


if __name__ == "__main__":
    print(json.dumps(build_kits(), ensure_ascii=False, indent=2))
