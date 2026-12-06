# -*- coding: utf-8 -*-
"""GeoLex exporters to JSONL, CSV (formula-safe), TBX, and SKOS (Turtle / JSON-LD) (§4.1)."""
import json
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

from scripts.geolex.governance import safe_csv_rows


def export_jsonl(records: list[dict], out_path: Path) -> int:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(r, ensure_ascii=False) for r in records]
    out_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return len(lines)


def export_csv(records: list[dict], out_path: Path) -> int:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    headers = [
        "concept_id", "primary_domain", "subdomain", "en_preferred", "ar_preferred",
        "ar_vocalized", "term_status", "evidence_status", "units", "formula",
        "license_status", "release_status", "source_id", "exact_locator",
    ]
    rows = []
    for r in records:
        terms = r.get("terms") or {}
        en_p = (terms.get("en") or {}).get("preferred", "")
        ar_obj = terms.get("ar") or {}
        srcs = r.get("sources") or [{}]
        rows.append([
            r.get("concept_id", ""),
            r.get("primary_domain", ""),
            r.get("subdomain") or "",
            en_p,
            ar_obj.get("preferred", ""),
            ar_obj.get("vocalized") or "",
            ar_obj.get("term_status", ""),
            r.get("evidence_status") or "",
            r.get("units") or "",
            r.get("formula") or "",
            r.get("license_status", ""),
            r.get("release_status", ""),
            srcs[0].get("source_id", ""),
            r.get("exact_locator") or srcs[0].get("locator") or "",
        ])
    out_path.write_text(safe_csv_rows(headers, rows), encoding="utf-8")
    return len(rows)


def export_tbx(records: list[dict], out_path: Path) -> int:
    """Export selected GeoLex records as valid TBX-Core v3 XML."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<tbx style="dca" type="TBX-Core" xml:lang="en" xmlns="urn:iso:std:iso:30042:ed-2">',
        '  <tbxHeader><fileDesc><sourceDesc><p>SIRAG GeoLex Unified Export</p></sourceDesc></fileDesc></tbxHeader>',
        '  <text><body>',
    ]
    for r in records:
        cid = xml_escape(r.get("concept_id", ""))
        dom = xml_escape(r.get("primary_domain", ""))
        ev = xml_escape(r.get("evidence_status") or "PROVISIONAL")
        parts.append(f'    <conceptEntry id="{cid}">')
        parts.append(f'      <descrip type="subjectField">{dom}</descrip>')
        parts.append(f'      <note>evidence_status={ev}</note>')
        terms = r.get("terms") or {}
        for lang, t_obj in sorted(terms.items()):
            pref = t_obj.get("preferred") if isinstance(t_obj, dict) else str(t_obj)
            if not pref:
                continue
            parts.append(f'      <langSec xml:lang="{xml_escape(lang)}"><termSec><term>{xml_escape(pref)}</term></termSec></langSec>')
        parts.append("    </conceptEntry>")
    parts.extend(["  </body></text>", "</tbx>"])
    out_path.write_text("\n".join(parts) + "\n", encoding="utf-8")
    return len(records)


def export_skos_jsonld(records: list[dict], out_path: Path) -> int:
    """Export selected GeoLex records as SKOS JSON-LD preserving source & license provenance."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    graph = []
    for r in records:
        terms = r.get("terms") or {}
        pref_labels = {}
        for lang, t_obj in sorted(terms.items()):
            pref = t_obj.get("preferred") if isinstance(t_obj, dict) else str(t_obj)
            if pref:
                pref_labels[lang] = pref
        node = {
            "@id": r["concept_id"],
            "@type": "skos:Concept",
            "skos:inScheme": "sirag:geolex",
            "skos:prefLabel": pref_labels,
            "sirag:primaryDomain": r.get("primary_domain"),
            "sirag:evidenceStatus": r.get("evidence_status") or "PROVISIONAL",
            "dct:license": r.get("license_status"),
            "sirag:sources": r.get("sources") or [],
        }
        not_eq = (r.get("relations") or {}).get("not_equivalent") or []
        if not_eq:
            node["sirag:notEquivalentTo"] = not_eq
        graph.append(node)
    doc = {
        "@context": {
            "skos": "http://www.w3.org/2004/02/skos/core#",
            "dct": "http://purl.org/dc/terms/",
            "sirag": "https://github.com/ahmadibrahim4geo/SIRAG/ns#",
        },
        "@graph": graph,
    }
    out_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return len(graph)
