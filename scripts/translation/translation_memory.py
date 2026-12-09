"""Safe TMX/XLIFF/CSV Translation Memory with defusedxml & strict project isolation (§3.6)."""
import csv
import difflib
import io
import json
import os
from pathlib import Path
from ..v10_local_policy import opted_in, require_translation_memory, require_local_actions, require_private_file
import xml.sax.saxutils as saxutils

import defusedxml.ElementTree as DET

from .glossary import _normalize_ar


class TranslationMemoryStore:
    """Project-isolated translation memory supporting TMX 1.4b, XLIFF 1.2, and CSV."""

    def __init__(self, store_path: str | Path | None = None, *, contract: dict | None = None):
        self.store_path = Path(store_path) if store_path else None
        self.contract = contract
        self._strict = opted_in(contract)
        self.records: list[dict] = []
        if self._strict:
            self._check(contract.get("project_id_v10"))
            if self.store_path:
                # Existing snapshots are opened only as explicitly authorized input.
                self.store_path = require_private_file(contract, self.store_path, "read")
                with self.store_path.open("rb") as stream:
                    raw = stream.read(16 * 1024 * 1024 + 1)
                if len(raw) > 16 * 1024 * 1024:
                    raise ValueError("V10 translation memory size limit")
                self.records = json.loads(raw.decode("utf-8"))
                self._validate_records()
        elif self.store_path and self.store_path.exists():
            self.records = json.loads(self.store_path.read_text(encoding="utf-8"))

    def _check(self, project_id, *, action="lookup", cross=False):
        if self._strict:
            if not opted_in(self.contract):
                raise ValueError("V10 translation memory contract removed")
            require_translation_memory(self.contract, {"project_id":project_id,"sub_action":action,"allow_cross_project":cross})

    def _validate_records(self):
        if not self._strict:
            return
        project = self.contract.get("project_id_v10")
        if not isinstance(self.records, list) or len(self.records) > 100000:
            raise ValueError("V10 translation memory record inventory invalid")
        for r in self.records:
            if (not isinstance(r, dict) or r.get("project_id") != project
                    or any(not isinstance(r.get(k), str) for k in ("direction","source","target","domain"))
                    or type(r.get("confidential")) is not bool):
                raise ValueError("V10 invalid or foreign translation memory record")

    def save(self, target_path: str | Path | None = None):
        if self._strict:
            self._check(self.contract.get("project_id_v10"))
            require_local_actions(self.contract, ("write",))
            self._validate_records()
            target = target_path or self.store_path
            if not target:
                raise ValueError("Explicit new V10 snapshot path required")
            target = require_private_file(self.contract, target, "write")
            raw = (json.dumps(self.records, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            if len(raw) > 16 * 1024 * 1024:
                raise ValueError("V10 translation memory size limit")
            # Exclusive creation: never overwrite an existing snapshot or input.
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os,"O_NOFOLLOW",0), 0o600)
            with os.fdopen(fd,"wb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            return {"status":"NEW_LOCAL_SNAPSHOT","record_count":len(self.records),"project_id":self.contract["project_id_v10"]}
        if target_path is not None:
            raise ValueError("New snapshot path requires V10 contract")
        if self.store_path:
            self.store_path.parent.mkdir(parents=True, exist_ok=True)
            self.store_path.write_text(json.dumps(self.records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def add_unit(self, project_id: str, direction: str, source: str, target: str, domain: str = "general", confidential: bool = False):
        self._check(project_id)
        if self._strict and (any(not isinstance(x,str) for x in (direction,source,target,domain)) or type(confidential) is not bool):
            raise ValueError("Invalid translation memory unit")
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
        self._check(project_id, cross=allow_cross_project)
        self._validate_records()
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
        self._check(project_id)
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
        self._check(project_id, action="export_tmx")
        self._validate_records()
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
        self._check(project_id)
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
        self._check(project_id, action="export_csv")
        self._validate_records()
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=["project_id", "direction", "domain", "source", "target"], lineterminator="\n")
        writer.writeheader()
        for r in self.records:
            if r["project_id"] == project_id:
                writer.writerow({k: r[k] for k in ["project_id", "direction", "domain", "source", "target"]})
        return buf.getvalue()
