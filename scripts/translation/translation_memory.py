"""Safe TMX/XLIFF/CSV Translation Memory with defusedxml & strict project isolation (§3.6)."""
import csv
import difflib
import io
import json
from pathlib import Path
import xml.sax.saxutils as saxutils

import defusedxml.ElementTree as DET

from .glossary import _normalize_ar


class TranslationMemoryStore:
    """Project-isolated translation memory supporting TMX 1.4b, XLIFF 1.2, and CSV."""

    def __init__(self, store_path: str | Path | None = None):
        self.store_path = Path(store_path) if store_path else None
        self.records: list[dict] = []
        if self.store_path and self.store_path.exists():
            self.records = json.loads(self.store_path.read_text(encoding="utf-8"))

    def save(self):
        if self.store_path:
            self.store_path.parent.mkdir(parents=True, exist_ok=True)
            self.store_path.write_text(json.dumps(self.records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def add_unit(self, project_id: str, direction: str, source: str, target: str, domain: str = "general", confidential: bool = False):
        self.records.append({
            "project_id": project_id,
            "direction": direction,
            "source": source,
            "target": target,
            "domain": domain,
            "confidential": confidential,
        })

    def lookup(
        self,
        source: str,
        project_id: str,
        direction: str,
        domain: str | None = None,
        allow_cross_project: bool = False,
        min_fuzzy: float = 0.72,
    ) -> list[dict]:
        """Enforce strict project isolation unless explicit cross-project consent is given on non-confidential units."""
        matches = []
        s_low = source.strip().lower()
        for rec in self.records:
            if rec.get("direction") != direction:
                continue
            same_proj = rec.get("project_id") == project_id
            if not same_proj:
                if not allow_cross_project or rec.get("confidential"):
                    continue
            ratio = difflib.SequenceMatcher(None, s_low, rec["source"].strip().lower()).ratio()
            if ratio >= min_fuzzy:
                matches.append({
                    **rec,
                    "match_type": "EXACT" if ratio > 0.999 else "FUZZY",
                    "score": round(ratio, 4),
                    "domain_mismatch": bool(domain and rec.get("domain") != domain),
                })
        matches.sort(key=lambda m: m["score"], reverse=True)
        return matches

    def import_tmx(self, xml_bytes: bytes, project_id: str, direction: str, src_lang: str = "en", tgt_lang: str = "ar", domain: str = "general"):
        """Parse TMX safely using defusedxml (blocks XXE and entity expansion)."""
        root = DET.fromstring(xml_bytes)
        src_base, tgt_base = src_lang.split("-")[0].lower(), tgt_lang.split("-")[0].lower()
        count = 0
        for tu in root.findall(".//tu"):
            langs: dict[str, str] = {}
            for tuv in tu.findall("tuv"):
                lang_attr = (tuv.attrib.get("{http://www.w3.org/XML/1998/namespace}lang") or tuv.attrib.get("lang") or "").lower()
                seg = tuv.find("seg")
                if seg is not None and seg.text:
                    langs[lang_attr.split("-")[0]] = seg.text
            if src_base in langs and tgt_base in langs:
                self.add_unit(project_id, direction, langs[src_base], langs[tgt_base], domain=domain)
                count += 1
        return count

    def export_tmx(self, project_id: str, src_lang: str = "en", tgt_lang: str = "ar") -> str:
        lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<tmx version="1.4">',
            '  <header creationtool="SIRAG" creationtoolversion="1.0" datatype="PlainText" segtype="sentence"/>',
            "  <body>",
        ]
        for rec in self.records:
            if rec["project_id"] != project_id:
                continue
            lines.append("    <tu>")
            lines.append(f'      <tuv xml:lang="{saxutils.escape(src_lang)}"><seg>{saxutils.escape(rec["source"])}</seg></tuv>')
            lines.append(f'      <tuv xml:lang="{saxutils.escape(tgt_lang)}"><seg>{saxutils.escape(rec["target"])}</seg></tuv>')
            lines.append("    </tu>")
        lines.extend(["  </body>", "</tmx>"])
        return "\n".join(lines) + "\n"

    def import_xliff(self, xml_bytes: bytes, project_id: str, direction: str, domain: str = "general") -> int:
        """Parse XLIFF 1.2/2.0 safely using defusedxml."""
        root = DET.fromstring(xml_bytes)
        count = 0
        for elem in root.iter():
            tag = elem.tag.split("}")[-1]
            if tag in ("trans-unit", "segment"):
                src_el = next((c for c in elem if c.tag.split("}")[-1] == "source"), None)
                tgt_el = next((c for c in elem if c.tag.split("}")[-1] == "target"), None)
                if src_el is not None and tgt_el is not None and (src_el.text or "").strip() and (tgt_el.text or "").strip():
                    self.add_unit(project_id, direction, src_el.text.strip(), tgt_el.text.strip(), domain=domain)
                    count += 1
        return count

    def export_csv(self, project_id: str) -> str:
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=["project_id", "direction", "domain", "source", "target"], lineterminator="\n")
        writer.writeheader()
        for r in self.records:
            if r["project_id"] == project_id:
                writer.writerow({k: r[k] for k in ["project_id", "direction", "domain", "source", "target"]})
        return buf.getvalue()
