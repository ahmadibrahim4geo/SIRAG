"""Build SIRAG's single-source-of-truth bilingual glossary reusing existing SIRAG terminologies (§3.6)."""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

LOCKED_EXCLUSIONS = {
    "CON-0001": ["الدقة الموضعية"],
    "CON-0002": ["التمييز المكاني", "الاستبانة المكانية"],
    "CON-0008": ["مخاطر الحدوث", "احتمال زمني مؤكد"],
    "CON-0012": ["قابلية الحدوث فقط"],
    "CON-0013": ["علاقة سببية"],
    "CON-0017": ["درجة حرارة الهواء"],
    "CON-0019": ["استخدامات الأرض (على خريطة الغطاء فقط)"],
    "CON-0020": ["صفر"],
    "CON-0021": ["مسافة الطرق"],
}

INFLECTION_HINTS = {
    "spatial resolution": ["التمييز المكاني", "الاستبانة المكانية", "الاستبانات المكانية", "التمييزات المكانية"],
    "positional accuracy": ["الدقة الموضعية", "دقة الموقع"],
    "landslide susceptibility": ["قابلية حدوث الانهيارات", "القابلية للانهيارات"],
    "hazard": ["الخطر", "الأخطار", "الظاهرة الخطرة"],
    "exposure": ["التعرّض", "التعرض"],
    "vulnerability": ["الهشاشة", "قابلية التأثر"],
    "risk": ["المخاطر", "الخطورة"],
}


def build() -> dict:
    entries: list[dict] = []
    seen_ids: set[str] = set()

    concepts_p = ROOT / "knowledge" / "arabic-academic" / "terminology" / "concepts.jsonl"
    if concepts_p.exists():
        for line in concepts_p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            cid = obj["concept_id"]
            if cid in seen_ids:
                continue
            seen_ids.add(cid)
            en_low = obj["en_term"].lower()
            pref_parts = [p.strip() for p in obj["ar_preferred"].split("/") if p.strip()]
            variants = list(obj.get("ar_accepted_variants", []))
            approved = list(dict.fromkeys(pref_parts + variants + INFLECTION_HINTS.get(en_low, [])))
            entries.append({
                "term_id": cid,
                "source_language": "en",
                "target_language": "ar",
                "lemma": obj["en_term"],
                "sense_id": cid,
                "domain": obj.get("discipline", "gis"),
                "approved_forms": approved,
                "forbidden_forms": LOCKED_EXCLUSIONS.get(cid, []),
                "definition": obj.get("definition_en", ""),
                "examples": [obj.get("usage_constraint", "")] if obj.get("usage_constraint") else [],
                "source_ref": f"concepts.jsonl:{cid}",
                "status": "LOCKED",
                "approved_by": "sirag_core_terminology_registry",
                "version": "1.0.0",
            })

    csv_p = ROOT / "knowledge" / "terminology" / "geographic-ar-en.csv"
    existing_lemmas = {e["lemma"].lower() for e in entries}
    if csv_p.exists():
        with csv_p.open("r", encoding="utf-8", newline="") as fh:
            for idx, row in enumerate(csv.DictReader(fh), 1):
                en = row.get("English", "").strip()
                ar = row.get("Arabic", "").strip()
                if not en or not ar or en.lower() in existing_lemmas:
                    continue
                existing_lemmas.add(en.lower())
                tid = f"CSV-{idx:04d}"
                entries.append({
                    "term_id": tid,
                    "source_language": "en",
                    "target_language": "ar",
                    "lemma": en,
                    "sense_id": tid,
                    "domain": "geography",
                    "approved_forms": [p.strip() for p in ar.split("/") if p.strip()],
                    "forbidden_forms": [],
                    "definition": row.get("Usage", ""),
                    "examples": [],
                    "source_ref": f"geographic-ar-en.csv:L{idx + 1}",
                    "status": "PROPOSED",
                    "approved_by": "sirag_csv_registry",
                    "version": "1.0.0",
                })

    out = Path(__file__).resolve().parent / "shared_glossary.json"
    payload = {"version": "1.0.0", "entry_count": len(entries), "entries": entries}
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"entry_count": len(entries), "path": str(out)}


if __name__ == "__main__":
    print(json.dumps(build(), ensure_ascii=False))
