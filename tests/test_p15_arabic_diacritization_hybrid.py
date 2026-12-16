"""Deterministic P15 checks. The registered reference in these tests is synthetic."""
import hashlib
import importlib.util
import json
import os
import sqlite3
import sys
import tempfile
import unittest
import zipfile
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from scripts.academic_source_index import ingest, search, serialized, text_sha
from scripts.diacritization.arabic_morphology_patterns import attested_internal_form, morphology_candidates
from scripts.diacritization.operations import run_dia_operation
from scripts.diacritization.quran_verifier import QuranVerifier, find_quotations, verify_quotations
from scripts.diacritization.unicode_contract import strip_word_marks
from scripts.quran_reference.quran_reference import register
from scripts.shamela_bridge import search_shamela

SYNTHETIC = "نَصٌّ اخْتِبَارِيٌّ"


class Phase15AppendixProbeTests(unittest.TestCase):
    def test_page_policy_observations_never_assert_item_reuse(self):
        from email.message import Message
        from io import BytesIO
        from types import SimpleNamespace
        from scripts.probe_p15_appendix_sources import observe_page, probe_endpoint

        html = (b'<html lang="fr"><title>Public Catalogue</title>'
                b'<meta name="dc.rights" content="All rights reserved">'
                b'<a rel="license" href="https://creativecommons.org/licenses/by/4.0/">Terms</a>')
        headers = Message()
        headers["Content-Type"] = "text/html; charset=UTF-8"
        response = BytesIO(html)
        response.headers = headers
        response.status = 200
        response.geturl = lambda: "https://example.org/catalogue"
        opener = SimpleNamespace(open=lambda *args, **kwargs: response)
        checked = probe_endpoint("https://example.org/catalogue", opener)
        self.assertEqual(checked["page_license_links"], ["https://creativecommons.org/licenses/by/4.0/"])
        self.assertEqual(checked["declared_interface_language"], "fr")
        self.assertFalse(checked["item_reuse_verified"])
        self.assertEqual(checked["license_scope"], "ENDPOINT_ONLY")
        wall = observe_page(b"<title>Just a moment...</title>" + html, "utf-8", "https://example.org")
        self.assertEqual(wall["result"], "ACCESS_WALL")
        self.assertNotIn("page_license_links", wall)


class Phase15DiacritizationTests(unittest.TestCase):
    def test_overlap_scan_flags_bare_text_excerpt_group_and_incomplete_training(self):
        from scripts.evaluate_p15_aud03 import audit_training_overlap

        paragraphs = (
            "دراسة تجريبية لقياس معدلات تسرب المياه عبر الطبقات الرملية",
            "تمت معايرة المجسات الحرارية قبل قياس التدفق في كل موقع",
            "قياسات الجدول تكفي لتقدير متوسط القيمة في المنطقة الشرقية",
        )
        heldout = [{"input":text,"references":[text],"discipline":"hydrology",
                    "work_id":f"paper-{index}","author_id":f"author-{index}","source_family_id":f"family-{index}",
                    "edition_id":f"edition-{index}"} for index, text in enumerate(paragraphs)]
        training = [
            {"text":"دِراسة تجريبية لقياس معدلات تسرب المياه عبر الطبقات الرملية."},
            {"text":f"المقدمة التالية تؤكد أن {paragraphs[1]} وفحصت البيانات بعد ذلك"},
            {"text":"ملاحظات وضعها المؤلف في مكان آخر","edition_id":"edition-2"},
        ]
        with tempfile.TemporaryDirectory() as workspace:
            folder = Path(workspace)
            def shard(name, rows):
                raw = "\n".join(json.dumps(row, ensure_ascii=False) for row in rows).encode()
                (folder / name).write_bytes(raw)
                return {"file":name,"sha256":hashlib.sha256(raw).hexdigest(),"rights_receipt_id":"fixture"}
            benchmark = shard("heldout.jsonl", heldout)
            source = shard("training.jsonl", training)
            path = folder / "manifest.json"
            path.write_text(json.dumps({
                "schema_version":1, "scope":"DIAGNOSTIC_ONLY","model_sha256":"0"*64,
                "heldout":{**benchmark,"local_evaluation_rights":True},
                "training_sources":[{**source,"id":"known-shard","stage":"supervised","local_comparison_rights":True}],
            }), encoding="utf-8")
            result = audit_training_overlap(path)
        self.assertEqual(result["checked_cases"], 3)
        self.assertEqual(result["overlap_cases"], 3)
        self.assertEqual(result["unresolved_cases"], 3)
        self.assertEqual(result["missing_stages"], ["pretraining", "pseudo_labeling"])
        self.assertTrue({"BARE_EXACT", "EXCERPT_CANDIDATE"} <= set(result["matches"][0]["signals"]))
        self.assertIn("EXCERPT_CANDIDATE", result["matches"][1]["signals"])
        self.assertIn("EDITION_ID", result["matches"][2]["signals"])
        self.assertFalse(result["training_inventory_complete"])

    def test_word_citation_group_links_only_document_embedded_source_tags(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        try:
            from manuscript_citations import _field_candidates, _link_word_sources
        finally:
            sys.path.pop(0)

        tagged = _field_candidates("WORD_CITATION", r'CITATION One \m "Two" \m Missing \m Duplicate', True)
        self.assertEqual(tagged["candidate_reference_ids"], ["One","Two","Missing","Duplicate"])
        field = {"manager":"WORD_CITATION", **tagged}
        with tempfile.TemporaryDirectory() as workspace:
            path = Path(workspace) / "fixture.docx"
            namespace = "http://schemas.openxmlformats.org/officeDocument/2006/bibliography"
            with zipfile.ZipFile(path, "w") as archive:
                for index, tags in enumerate((["One","Two","Duplicate"], ["Duplicate"]), 1):
                    sources = "".join(f"<b:Source><b:Tag>{tag}</b:Tag></b:Source>" for tag in tags)
                    archive.writestr(f"customXml/item{index}.xml", f'<b:Sources xmlns:b="{namespace}">{sources}</b:Sources>')
            with zipfile.ZipFile(path) as archive:
                _link_word_sources(archive, [field])
        links = field["embedded_source_links"]
        self.assertEqual([link["link_status"] for link in links],
                         ["CANDIDATE_LINK","CANDIDATE_LINK","NOT_FOUND_IN_DOCUMENT","AMBIGUOUS"])
        self.assertEqual(links[0]["candidate_locators"][0]["part"], "customXml/item1.xml")

    @unittest.skipUnless(importlib.util.find_spec("docx"), "Document dependencies unavailable")
    def test_managed_word_doi_links_resolve_only_in_the_bibliography(self):
        from docx import Document
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn

        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        try:
            from unified_docx_review import audit_docx
        finally:
            sys.path.pop(0)
        payload = {"citationItems":[
            {"id":1,"itemData":{"DOI":"https://doi.org/10.1234/FIRST"}},
            {"id":2,"itemData":{"DOI":"10.1234/duplicate"}},
            {"id":3,"itemData":{"DOI":"10.1234/absent"}},
        ]}
        instructions = (
            "ADDIN ZOTERO_ITEM CSL_CITATION " + json.dumps(payload),
            "ADDIN EN.CITE <EndNote><Cite><RecNum>42</RecNum><record>"
            "<electronic-resource-num>10.1234/first</electronic-resource-num>"
            "</record></Cite></EndNote>",
        )
        with tempfile.TemporaryDirectory() as workspace:
            path = Path(workspace) / "managed.docx"
            document = Document()
            for instruction in instructions:
                field = OxmlElement("w:fldSimple")
                field.set(qn("w:instr"), instruction)
                document.add_paragraph()._p.append(field)
            document.add_paragraph("The body mentions 10.1234/absent.")
            document.add_heading("References", level=1)
            document.add_paragraph("[1] Reference (https://doi.org/10.1234/first).")
            document.add_paragraph("[2] Reference. 10.1234/duplicate")
            document.add_paragraph("[3] Another reference. 10.1234/duplicate")
            document.save(path)
            source = path.read_bytes()
            fields = audit_docx(path, categories=["citation"])["manuscript_citation_graph"]["managed_fields"]
            self.assertEqual([field["manager"] for field in fields], ["ZOTERO", "ENDNOTE"])
            self.assertEqual([row["link_status"] for row in fields[0]["embedded_doi_links"]],
                             ["CANDIDATE_LINK", "AMBIGUOUS", "NOT_FOUND_IN_BIBLIOGRAPHY"])
            candidate, = fields[1]["embedded_doi_links"]
            self.assertEqual(candidate["candidate_locators"][0]["paragraph_index"], 4)
            self.assertEqual(source, path.read_bytes())

    @unittest.skipUnless(importlib.util.find_spec("pymupdf"), "PDF reader unavailable")
    def test_pdf_citation_locator_keeps_geometry_and_printed_page_unknown(self):
        import pymupdf as fitz

        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        try:
            from manuscript_citations import audit_text_document_citations
        finally:
            sys.path.pop(0)

        with tempfile.TemporaryDirectory() as workspace:
            path = Path(workspace) / "review.pdf"
            with fitz.open() as document:
                page = document.new_page()
                page.insert_text((54, 70), "Related work [1].")
                page = document.new_page()
                page.insert_text((72, 70), "References")
                page.insert_text((72, 90), "[1] A sample reference.")
                document.set_page_labels([{"startpage":0,"prefix":"Annex-","style":"D","firstpagenum":3}])
                document.save(path)
            result = audit_text_document_citations(path)
            citation, = result["citation_instances"]
            loc = citation["original_locator"]
            self.assertEqual((loc["pdf_page_index"], loc["pdf_label"], loc["printed_page"]), (0, "Annex-3", None))
            self.assertEqual(loc["bbox_in_pdf_points"][0], 54)
            self.assertEqual(result["source_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())

    @unittest.skipUnless(importlib.util.find_spec("docx"), "Document dependencies unavailable")
    def test_unified_word_review_applies_only_approved_diacritization_spans(self):
        from docx import Document

        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        try:
            from unified_docx_review import run_unified_review
        finally:
            sys.path.pop(0)

        with tempfile.TemporaryDirectory() as workspace:
            original, output = (Path(workspace) / name for name in ("original.docx", "review.docx"))
            document = Document()
            paragraph = document.add_paragraph(f"15 محطة. ٤ أحواض. ﴿{SYNTHETIC}﴾ [الفاتحة، ١]")
            document.save(original)
            original_bytes = original.read_bytes()
            options = {"categories":["diacritization"], "diacritization_mode":"D5_FULL"}
            audit = run_unified_review(original, **options)
            self.assertTrue(audit["findings"])
            self.assertEqual(audit["quran_verification"]["quotation_count"], 1)
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                run_unified_review(original, mode="red-corrected-copy", target=output, approved=True, **options)
            self.assertFalse(output.exists())
            finding_id = audit["findings"][0]["finding_id"]
            run_unified_review(original, mode="red-corrected-copy", target=output, approved=True,
                               expected_sha256=audit["source_sha256"], finding_ids=[finding_id], **options)
            revised = Document(output)
            self.assertEqual(strip_word_marks(revised.paragraphs[0].text), strip_word_marks(paragraph.text))
            self.assertIn(f"﴿{SYNTHETIC}﴾", revised.paragraphs[0].text)
            self.assertEqual(len(list(revised.comments)), 1)
            self.assertEqual(original.read_bytes(), original_bytes)
            self.assertTrue(any(str(run.font.color.rgb) == "C00000" for run in revised.paragraphs[0].runs))

    def test_frozen_aud03_requires_each_discipline_and_a_bound_training_audit(self):
        from scripts.evaluate_p15_aud03 import (
            ACADEMIC_DISCIPLINES, _validate_academic_coverage, _validated_overlap_evidence,
        )

        cases = [None] * 1000
        coverage = dict.fromkeys(ACADEMIC_DISCIPLINES, 1)
        _validate_academic_coverage(cases, coverage)
        with self.assertRaisesRegex(ValueError, "geography"):
            _validate_academic_coverage(cases, {name: 1 for name in coverage if name != "geography"})

        with tempfile.TemporaryDirectory() as workspace:
            directory = Path(workspace)
            evidence = directory / "audit.json"
            document = "a" * 64
            model = "b" * 64
            valid = {"schema_version": 1, "model_sha256": model, "heldout_sha256": document,
                     "training_inventory_complete": True, "checked_cases": 1000, "overlap_cases": 0,
                     "unresolved_cases": 0, "training_sources": [{"id": "training-example", "sha256": "c" * 64}]}

            def check(audit):
                raw = json.dumps(audit).encode()
                evidence.write_bytes(raw)
                return _validated_overlap_evidence(directory, {"sha256": document, "training_overlap_audit": {
                    "file": evidence.name, "sha256": hashlib.sha256(raw).hexdigest()}}, model, len(cases))

            self.assertEqual(json.loads(check(valid)), valid)
            for change in ({"heldout_sha256": "d" * 64}, {"model_sha256": "d" * 64}, {"checked_cases": 999},
                           {"overlap_cases": 1}, {"unresolved_cases": 1}, {"training_inventory_complete": False},
                           {"training_sources": []}):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    check({**valid, **change})

    def test_lexically_attested_templates_and_clitics(self):
        cases = {"وللتصنيف": "وَلِلتَّصْنِيف", "وباستشعار": "وَبِاسْتِشْعَار",
                 "والضوابط": "وَالضَّوَابِط", "أحجام": "أَحْجَام"}
        for bare, expected in cases.items():
            with self.subTest(bare=bare):
                self.assertEqual(attested_internal_form(bare, morphology_candidates(bare)), expected)
        for word in ("بحث", "قانون", "ألف", "يستعمل"):
            self.assertIsNone(attested_internal_form(word, morphology_candidates(word)))
        self.assertTrue(any(row.stem == "تحليل" and row.suffix == "هما" for row in morphology_candidates("تحليلهما")))

    def test_no_context_transfer_through_quote_placeholder(self):
        result = run_dia_operation("في ﴿نص اختبار﴾ المنطقة", {"mode": "D5"})
        self.assertTrue(result["output_text"].endswith("المنطقة"))

    def test_count_and_unit_complements_preserve_numbers_and_alif(self):
        result = run_dia_operation("15 محطة. ٤ أحواض. ١٠٠ متر. 38.5 مليمترا. -15 عينة.", {"mode": "D5"})
        self.assertEqual(result["output_text"], "15 محطةً. ٤ أحواضٍ. ١٠٠ مترٍ. 38.5 مليمترًا. -15 عينة.")
        self.assertTrue(result["base_text_unchanged"])

    def test_quote_ranges_remain_exact_even_when_quote_protection_is_off(self):
        text = "قَالَ تَعَالَى: «نَصٌّ اخْتِبَارِيٌّ» [١:١]. ﴿نَصٌّ ثَانٍ﴾ ﴿نَصٌّ غَيْرُ مُغْلَقٍ"
        quotes = find_quotations(text)
        self.assertEqual(len(quotes), 3)
        self.assertEqual(quotes[0].reference, (1, 1))
        self.assertTrue(quotes[-1].malformed)
        for operation in ("ADD", "CORRECT", "REMOVE"):
            result = run_dia_operation(text, {"operation": operation, "mode": "D4", "protect_quotes": False})
            self.assertTrue(result["protected_spans_preserved"])
            for quote in quotes:
                self.assertIn(text[quote.start:quote.end], result["output_text"])

    def test_registered_reference_reports_exact_mark_letter_and_address_differences(self):
        with tempfile.TemporaryDirectory() as workspace, patch.dict(os.environ, {"SIRAG_CACHE_DIR": workspace}):
            source = Path(workspace) / "synthetic.txt"
            source.write_text(f"1|1|{SYNTHETIC}\n1|2|مِثَالٌ ثَانٍ\n", encoding="utf-8")
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            register("tanzil_simple", source, "https://example.org/synthetic-test-only")
            text = f"﴿{SYNTHETIC}﴾ [1:1]. ﴿نص اختباري﴾ [1:2]. ﴿نص مختلف﴾ [1:1]. ﴿نص﴾ [1:1]"
            receipt = verify_quotations(find_quotations(text))
            exact, changed, letters, excerpt = receipt["findings"]
            self.assertEqual(exact["finding"], "MATCH")
            self.assertTrue(exact["verbatim_match"])
            self.assertEqual(changed["differences"], ["REFERENCE_MISMATCH", "DIACRITICS_DIFFER"])
            self.assertEqual(changed["reference_text"], SYNTHETIC)
            self.assertEqual(letters["finding"], "LETTER_OR_SCOPE_DIFFERENCE")
            self.assertEqual(excerpt["finding"], "EXCERPT_REQUIRES_REVIEW")
            self.assertEqual(receipt["source"]["sha256"], digest)
            (Path(workspace) / "quran/tanzil_simple.txt").write_text("altered", encoding="utf-8")
            self.assertEqual(verify_quotations(find_quotations(text))["reason"], "TANZIL_CACHE_INVALID")

    def test_explicit_quran_citations_keep_excerpts_and_ranges_in_scope(self):
        short, long = "مِثَالٌ", "مِثَالٌ ثَانٍ"
        verifier = QuranVerifier([(1, 1, short), (1, 2, long), (2, 1, "نَصٌّ مِثَالٌ ثَالِثٌ")], {})
        cases = [
            (f"﴿{short}﴾ [البقرة، الآية ١]", "EXCERPT_REQUIRES_REVIEW"),
            (f"﴿{short}﴾ [اسم غير معروف، ١]", "UNRECOGNIZED_SURAH_NAME"),
            (f"سُورَةُ الْفَاتِحَةِ: «{short} {long}» (سُورَة الفاتحة، الآيات ١–٢)", "MATCH"),
            (f"﴿{short}﴾ [١:١–٢]", "RANGE_TEXT_REQUIRES_REVIEW"),
            (f"﴿{short} {long}﴾ [١:٢–١]", "REFERENCE_RANGE_UNAVAILABLE"),
        ]

        for text, expected in cases:
            with self.subTest(text=text):
                quote, = find_quotations(text)
                result = verifier.verify(quote)
                self.assertEqual(result["finding"], expected)
                if quote.last_verse is not None:
                    self.assertFalse(result["auto_replace"])
                if expected != "MATCH":
                    self.assertNotIn("reference_text", result)

    def test_cold_cache_does_not_write_and_never_suggests(self):
        with tempfile.TemporaryDirectory() as workspace, patch.dict(os.environ, {"SIRAG_CACHE_DIR": workspace}):
            result = run_dia_operation("﴿نص اختباري﴾", {"mode": "D4"})
            self.assertEqual(result["quran_verification"]["reason"], "TANZIL_CACHE_UNAVAILABLE")
            self.assertEqual(list(Path(workspace).iterdir()), [])
            self.assertEqual(result["output_text"], "﴿نص اختباري﴾")

    def test_hybrid_fallback_and_guard(self):
        with patch.dict(os.environ, {"SIRAG_DIA_ONNX_MANIFEST": ""}):
            result = run_dia_operation("تحليل", {"mode": "D4", "backend": "hybrid_neural_guarded"})
        self.assertEqual(result["backend_receipt"]["fallback_reason"], "MODEL_NOT_CONFIGURED")
        self.assertEqual(result["backend_receipt"]["effective_backend"], "morph_rule_enhanced")

        class FixtureBackend:
            model_sha256 = "0" * 64

            def predict(self, bare):
                seen.append(bare)
                return {index: "ُ" for index in range(len(bare))}

        seen = []
        text = "تحليل قرم ﴿نَصٌّ﴾ «اقتباس» EPSG:4326 $ح$"
        with patch("scripts.diacritization.selective_engine.OnnxDiacritizer.from_environment", return_value=FixtureBackend()):
            result = run_dia_operation(text, {"mode": "D4", "backend": "hybrid_neural_guarded"})
        self.assertEqual(strip_word_marks(result["output_text"]), strip_word_marks(text))
        self.assertIn("﴿نَصٌّ﴾ «اقتباس» EPSG:4326 $ح$", result["output_text"])
        self.assertGreater(result["backend_receipt"]["guard_overrides"], 0)
        self.assertGreater(result["backend_receipt"]["neural_marked_clusters"], 0)
        self.assertEqual(len(seen[0]), len(strip_word_marks(text)))
        self.assertNotIn("نص", seen[0])
        self.assertNotIn("اقتباس", seen[0])

    def test_catt_character_ids_map_without_moving_original_offsets(self):
        from scripts.diacritization.neural_backend import _catt_tokens

        tokens, offsets = _catt_tokens("ٱـلٰء! خيز آئي ب")
        self.assertEqual(tokens, [10, 25, 6, 3, 35, 36, 37, 3, 38, 39, 36, 3, 18])
        self.assertEqual(offsets, [0, 2, 4, None, 7, 8, 9, None, 11, 12, 13, None, 15])

    def test_guard_completes_shadda_without_overriding_conflicting_rule_vowels(self):
        from scripts.diacritization.selective_engine import _guarded_neural_form

        self.assertEqual(_guarded_neural_form("اللّغة", 0, {2: "ُّ"}), ("اللُّغة", 0, 1))
        self.assertEqual(_guarded_neural_form("اللّغة", 0, {2: "ُ"}), ("اللُّغة", 0, 1))
        self.assertEqual(_guarded_neural_form("عَلِم", 0, {0: "ُ"}), ("عَلِم", 1, 0))

    def test_hybrid_marks_only_shared_positions_in_unresolved_readings(self):
        from scripts.diacritization.selective_engine import apply_mode_diacritization

        class FixtureBackend:
            model_sha256 = "0" * 64

            def predict(self, _text):
                return {0: "ُ", 1: "ُ", 3: "ٌ", 5: "َ", 6: "َ", 7: "َ"}

        result = apply_mode_diacritization(
            "حدود عرض", {"mode": "D4", "backend": "hybrid_neural_guarded"}, neural_backend=FixtureBackend())
        self.assertEqual(result["output_text"], "حُدُودٌ عَرض")
        self.assertEqual([x["reason"] for x in result["abstained_tokens"]], ["AMBIGUOUS_READING"] * 2)
        self.assertEqual(result["backend_receipt"]["neural_marked_clusters"], 4)

        class InvalidEndingBackend(FixtureBackend):
            def predict(self, _text):
                return {2: "ُ", 6: "ٌ"}

        definite = apply_mode_diacritization(
            "الحدود", {"mode": "D4", "backend": "hybrid_neural_guarded"}, neural_backend=InvalidEndingBackend())
        self.assertEqual(definite["output_text"], "الحُدود")

        class WrongCaseBackend(FixtureBackend):
            def predict(self, text):
                return {text.index("ت"): "ِ", text.index("ة"): "ُ"}

        scope = {"mode": "D4", "backend": "hybrid_neural_guarded"}
        governed = apply_mode_diacritization("في التربة", scope, neural_backend=WrongCaseBackend())
        self.assertTrue(governed["output_text"].endswith("التربةِ"))
        self.assertEqual(governed["abstained_tokens"][0]["reason"], "AMBIGUOUS_READING")
        self.assertEqual(governed["backend_receipt"]["guard_overrides"], 1)
        separated = apply_mode_diacritization("في، التربة", scope, neural_backend=WrongCaseBackend())
        self.assertFalse(separated["output_text"].endswith("التربةِ"))

    def test_case_rules_distinguish_root_endings_and_article_assimilation(self):
        from scripts.diacritization.morph_syntax_analyzer import analyze_tokens

        tokens = {token["bare"]: token["forms"]["D4"]
                  for token in analyze_tokens("تتكون دائرة حول نطاق. بحث عن المقياس قبل تعديل النموذج.")}
        self.assertFalse(tokens["تتكون"].endswith("َ"))
        self.assertTrue(tokens["نطاق"].startswith("نِ"))
        self.assertFalse(tokens["نطاق"].endswith("ُ"))
        self.assertFalse(tokens["تعديل"].endswith("ُ"))
        self.assertEqual(tokens["عن"], "عَنِ")
        for surface, expected in (("كانت التجربة", "كَانَتِ"), ("وكانت التجربة", "وكَانَتِ")):
            self.assertEqual(analyze_tokens(surface)[0]["forms"]["D4"], expected)
        self.assertFalse(analyze_tokens("كانت\nالتجربة")[0]["forms"]["D4"].endswith("ِ"))

    def test_mabni_sun_letter_article_and_iftaala_guards(self):
        from scripts.diacritization.morph_syntax_analyzer import analyze_tokens

        tokens = {t["bare"]: t["forms"] for t in analyze_tokens("النقل الرصد التحقق والذين بالله والتقى التزم")}
        self.assertEqual(tokens["النقل"]["D1"], "النَّقْل")
        self.assertEqual(tokens["الرصد"]["D1"], "الرَّصْد")
        self.assertEqual(tokens["التحقق"]["D1"], "التَّحَقُّق")
        self.assertEqual(tokens["والذين"]["D4"], "وَالَّذِينَ")
        self.assertEqual(tokens["بالله"]["D4"], "بِاللَّهِ")
        self.assertEqual(tokens["والتقى"]["D4"], "والتقى")
        self.assertEqual(tokens["التزم"]["D4"], "التزم")

    def test_context_rejects_unsupported_verb_and_clause_start_endings(self):
        from scripts.diacritization.morph_syntax_analyzer import analyze_tokens

        tokens = {token["bare"]: token for token in analyze_tokens(
            "عينة التحقق بعد توسع المياه. افتقار إلى رصد. قد تبدل النمط. الأبعاد: المكان الذي اختير.")}
        for noun in ("التحقق", "رصد"):
            self.assertEqual(tokens[noun]["ambiguity"]["reading"]["pos"], "noun")
            self.assertFalse(tokens[noun]["forms"]["D4"].endswith("َ"))
        for context in ("المياه", "تبدل", "المكان"):
            self.assertFalse(tokens[context]["forms"]["D4"].endswith("ُ"))

    def test_hybrid_accepts_prepositional_liaison_only_with_model_support(self):
        from scripts.diacritization.selective_engine import apply_mode_diacritization

        class FixtureBackend:
            model_sha256 = "0" * 64

            def __init__(self, meem="ِ"):
                self.meem = meem

            def predict(self, text):
                start = text.index("م")
                return {start: self.meem, start + 1: "ْ"}

        scope = {"mode": "D4", "backend": "hybrid_neural_guarded"}
        before_article = apply_mode_diacritization("من الساحل", scope, neural_backend=FixtureBackend())
        across_break = apply_mode_diacritization("من\nالساحل", scope, neural_backend=FixtureBackend())
        self.assertEqual(before_article["output_text"].split()[0], "مِنَ")
        self.assertEqual(across_break["output_text"].split()[0], "مِنْ")
        attached = apply_mode_diacritization("ومن الساحل", scope, neural_backend=FixtureBackend())
        self.assertEqual(attached["output_text"].split()[0], "ومِنَ")
        relative = apply_mode_diacritization("من الفائز", scope, neural_backend=FixtureBackend("َ"))
        self.assertFalse(relative["output_text"].split()[0].endswith("َ"))
        already_marked = apply_mode_diacritization("مِنْ الساحل", scope, neural_backend=FixtureBackend())
        self.assertEqual(already_marked["output_text"].split()[0], "مِنْ")

    def test_aud03_scoring_counts_abstention_and_allows_full_word_alternatives(self):
        from scripts.evaluate_p15_aud03 import _summarize, _wiki_case, score_case

        bare, references = _wiki_case("عَلِمَ/عُلِمَ ضَبْطٌ")
        alternate = _summarize(score_case(bare, "عُلِمَ ضَبْطٌ", references))
        self.assertEqual(alternate["der_no_case"], 0)
        self.assertEqual(alternate["final_precision"], 1)
        abstained = _summarize(score_case(bare, bare, references))
        self.assertEqual(abstained["internal_coverage"], 0)
        self.assertEqual(abstained["final_coverage"], 0)
        self.assertIsNone(abstained["internal_precision"])
        self.assertEqual(abstained["der"], 1)
        with self.assertRaises(ValueError):
            score_case(bare, "عُلِمَ ضِدٌّ", references)

    @unittest.skipUnless(all(importlib.util.find_spec(name) for name in ("docx", "lxml", "defusedxml")), "Document dependencies unavailable")
    def test_docx_quote_across_runs_and_review_scope(self):
        from docx import Document
        from scripts.diacritization.doc_adapter import process_docx_copy

        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        try:
            from unified_docx_review import audit_docx
        finally:
            sys.path.pop(0)
        with tempfile.TemporaryDirectory() as workspace, patch.dict(os.environ, {"SIRAG_CACHE_DIR": workspace}):
            source, output = (Path(workspace) / name for name in ("source.docx", "dia.docx"))
            document = Document()
            paragraph = document.add_paragraph()
            paragraph.add_run("قال تعالى: «إرتفاع ")
            paragraph.add_run("نص اختباري»")
            document.add_paragraph("توزيع وتقدير")
            document.add_paragraph("استُخدمت المراجع [١–٢] مع نص منقول «[99]».")
            document.add_table(rows=1, cols=1).cell(0, 0).text = "المصادر"
            document.add_paragraph("المصادر")
            document.add_paragraph("[١] مرجع افتراضي")
            document.save(source)
            source_bytes = source.read_bytes()
            audit = audit_docx(source, categories=["spelling"])
            self.assertEqual(audit["quran_verification"]["quotation_count"], 1)
            self.assertFalse(any(f["original"] == "إرتفاع" for f in audit["findings"]))
            numbered = audit_docx(source, categories=["citation"])["manuscript_citation_graph"]
            citation, = numbered["citation_instances"]
            self.assertEqual(citation["reference_numbers"], [1, 2])
            self.assertEqual(citation["unmatched_numbers"], [2])
            self.assertEqual(numbered["source_sha256"], hashlib.sha256(source_bytes).hexdigest())
            process_docx_copy(source, output, {"mode": "D4"})
            result = Document(output)
            self.assertEqual(result.paragraphs[0].text, paragraph.text)
            self.assertNotEqual(result.paragraphs[1].text, document.paragraphs[1].text)
            self.assertEqual(source.read_bytes(), source_bytes)
            with zipfile.ZipFile(source) as original, zipfile.ZipFile(output) as copy:
                self.assertEqual(original.namelist(), copy.namelist())
                self.assertTrue(all(original.read(name) == copy.read(name) for name in original.namelist() if name != "word/document.xml"))

    @unittest.skipUnless(all(importlib.util.find_spec(name) for name in ("docx", "lxml", "defusedxml")), "Document dependencies unavailable")
    def test_word_citation_audit_covers_latin_author_date_without_reading_quotes(self):
        from docx import Document
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn

        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        try:
            from unified_docx_review import run_unified_review
        finally:
            sys.path.pop(0)
        with tempfile.TemporaryDirectory() as workspace:
            source, output = (Path(workspace) / name for name in ("source.docx", "comments.docx"))
            document = Document()
            document.add_paragraph('Discussed in [1] (Smith, 2020), (Missing, 2021), and «(Quoted, 2002)».')
            inline = document.add_paragraph("Also examined in ")
            simple = OxmlElement("w:fldSimple")
            simple.set(qn("w:instr"), " CITATION legacy ")
            cached = OxmlElement("w:r")
            cached_text = OxmlElement("w:t")
            cached_text.text = "[99] (Cached, 1920)"
            cached.append(cached_text)
            simple.append(cached)
            inline._p.append(simple)
            inline.add_run(" and in [1] (Smith, 2020).")
            incomplete = document.add_paragraph("Malformed field ")
            unpaired = OxmlElement("w:fldChar")
            unpaired.set(qn("w:fldCharType"), "end")
            incomplete.add_run()._r.append(unpaired)
            incomplete.add_run("[99] (Missing, 2021)")
            document.add_heading("References", level=1)
            document.add_paragraph("[1] Smith, J. (2020). Example article.")
            document.save(source)
            original = source.read_bytes()

            reviewed = run_unified_review(source, mode="comments-only", target=output, categories=["citation"])
            graph = reviewed["manuscript_citation_graph"]
            matches = graph["author_date"]["citation_instances"]
            self.assertEqual([row["link_status"] for row in matches], ["CANDIDATE_LINK", "UNMATCHED", "CANDIDATE_LINK"])
            self.assertEqual([row["reference_numbers"] for row in graph["citation_instances"]], [[1], [1]])
            self.assertEqual(graph["field_paragraphs_not_parsed"][0]["paragraph_index"], 2)
            self.assertEqual(graph["managed_fields"][0]["candidate_reference_ids"], ["legacy"])
            self.assertEqual(reviewed["citation_comment_count"], 1)
            self.assertEqual(Document(output).paragraphs[0].text, document.paragraphs[0].text)
            self.assertEqual(source.read_bytes(), original)


class Phase15SourceIndexTests(unittest.TestCase):
    def test_title_alias_search_retains_language_provenance_and_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            source, database = (Path(directory) / name for name in ("records.jsonl", "index.sqlite"))
            alias = {"title":"المياه الجوفية", "language":"ar", "origin":"SOURCE_RECORD", "source_locator":"title[ar]"}
            record = {"record_type":"work", "work_id":"work-1", "source_id":"s1", "work_kind":"article-journal",
                      "title":"Groundwater", "language":"en", "alternate_titles":["عنوان غير موثق", alias]}
            source.write_text(json.dumps(record), encoding="utf-8")
            ingest(database, source, 5)
            queries = [{"text":"المياه", "language":"ar"}, {"text":"groundwater", "language":"en"}]
            request = {"source_path": database, "queries": queries, "permitted_source_ids":["s1"]}
            match, = search(request)["matches"]
            self.assertEqual((match["title"], match["lang"]), ("Groundwater", "en"))
            self.assertEqual(match["matching_queries"][0]["matched_title_alias"], alias)
            self.assertEqual(len(match["matching_queries"]), 2)
            self.assertEqual(search({**request, "permitted_source_ids":[]})["matches"], [])
            self.assertEqual(search({**request, "queries":[{"text":"غير موثق"}]})["matches"], [])
            with closing(sqlite3.connect(database)) as db:
                with db:
                    db.execute("DELETE FROM searchable WHERE object_kind='title-alias'")
                    db.execute("PRAGMA user_version=0")
            self.assertEqual(ingest(database, source, 5)["lines_processed"], 0)
            self.assertEqual(len(search({**request, "queries":queries[:1]})["matches"]), 1)
            source.write_text(json.dumps({**record, "alternate_titles": []}), encoding="utf-8")
            ingest(database, source, 5)
            self.assertEqual(search({**request, "queries":queries[:1]})["matches"], [])

    def test_stale_rights_record_cannot_restore_removed_passages(self):
        work = {"record_type": "work", "work_id": "study", "source_id": "source", "title": "Fixture study",
                "work_kind": "article-journal"}
        rights = {"local_index": True, "terms_url": "https://example.org/license", "license_evidence_id": "evidence"}
        edition = {"record_type": "edition", "work_id": "study", "edition_id": "edition", "digital_copy_id": "copy",
                   "version": "VOR", "document_sha256": "a" * 64, "rights": rights}
        passage = {"record_type": "passage", "passage_id": "passage", "edition_id": "edition",
                   "document_sha256": edition["document_sha256"], "text_sha256": text_sha("unique passage"),
                   "locator": {"paragraph": 1}, "text": "unique passage"}
        prior = {"edition_id": "edition", "document_sha256": edition["document_sha256"],
                 "rights_sha256": text_sha(serialized(rights))}

        with tempfile.TemporaryDirectory() as workspace:
            index = Path(workspace) / "index.sqlite"
            batch = Path(workspace) / "batch.jsonl"

            def apply(rows, *, prefix=""):
                batch.write_text(prefix + "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
                return ingest(index, batch, 10)

            request = {"source_path": index, "queries": [{"text": "unique passage"}]}
            apply([work, edition, passage])
            self.assertEqual(len(search(request)["matches"]), 1)
            update = {**edition, "previous_rights_sha256": prior["rights_sha256"], "rights": {
                **rights, "review_due": "2001-01-01T00:00:00Z"}}
            apply([update])
            changed = search({"source_path": index, "edition_state": prior})
            self.assertEqual(changed["changes"], ["rights_sha256", "rights_review_due"])
            self.assertTrue(changed["requires_evidence_rereview"])
            with self.assertRaisesRegex(ValueError, "current rights fingerprint"):
                apply([edition, passage], prefix="\n")
            with self.assertRaisesRegex(ValueError, "no current indexing permission"):
                apply([passage])
            self.assertEqual(search(request)["matches"], [])
            coverage = search({"source_path": index, "coverage": True})["subject_coverage"][0]
            self.assertEqual((coverage["located_passages"], coverage["licensed_indexed_passages"]), (1, 0))


class Phase15ShamelaTests(unittest.TestCase):
    def test_local_export_rights_quality_and_provenance(self):
        rights = {"local_text_search": True, "excerpt_max_chars": 120, "terms_url": "https://example.org/fixture", "license": "fixture"}
        sample = {"verified_sample": True, "locator": "fixture:1", "explicit_vocalization": True}
        before = {"book_id": "f1", "title": "مصدر أسماء", "author": "مؤلف افتراضي", "edition": "fixture",
                  "part": "1", "page": "10", "track": "historical_geography_toponyms",
                  "rights": rights, "text": "مَوْضِعٌ اخْتِبَارِيٌّ", "quality_review": sample,
                  "historical_name_vocalized": "مَوْضِعٌ", "wgs84_coordinates": [30, 30]}
        low_quality = {**before, "book_id": "f2", "quality_review": {"digitization": "poor"}}
        uncleared = {**before, "book_id": "f3", "rights": {}, "text": "عبارة خاصة"}
        with tempfile.TemporaryDirectory() as workspace:
            source = Path(workspace) / "fixture.jsonl"
            source.write_text("\n".join(json.dumps(row) for row in (before, low_quality, uncleared)), encoding="utf-8")
            with self.assertRaises(PermissionError):
                search_shamela("موضع", source)
            row, = search_shamela("موضع", source, purpose="vocalization", read_approved=True)["matches"]
            self.assertEqual(row["quality_tier"], "S2")
            self.assertEqual(row["source_locator"]["page"], "10")
            self.assertNotIn("wgs84_coordinates", repr(row))
            self.assertEqual(search_shamela("عبارة خاصة", source, purpose="citation", read_approved=True)["matches"], [])
            rows = search_shamela("أسماء", source, read_approved=True)["matches"]
            self.assertEqual([row["quality_tier"] for row in rows], ["S2", "S0", "S3"])
            self.assertTrue(all("excerpt" not in row for row in rows))

            database = Path(workspace) / "fixture.sqlite"
            with closing(sqlite3.connect(database)) as db, db:
                db.execute("CREATE TABLE shamela_passages(record_json TEXT NOT NULL)")
                db.execute("INSERT INTO shamela_passages VALUES (?)", (json.dumps(before),))
            initial = database.read_bytes()
            self.assertEqual(search_shamela("موضع", database, purpose="citation", read_approved=True)["matches"][0]["excerpt"], before["text"])
            self.assertEqual(database.read_bytes(), initial)


@unittest.skipUnless(importlib.util.find_spec("lxml"), "JATS XML library unavailable")
class Phase15JatsTests(unittest.TestCase):
    def test_plos_redirect_stays_with_the_same_publisher_edition(self):
        from urllib.request import Request
        from scripts.scientific_jats import PlosArchiveRedirect, inspect_plos

        doi = "10.1371/journal.pone.0170929"
        published = f"https://plos-corpus-prod.storage.googleapis.com/{doi}/1/pone.0170929.xml"
        source = Request("https://journals.plos.org/plosone/article/file")
        adapter = PlosArchiveRedirect(doi)
        self.assertEqual(adapter.redirect_request(source, None, 302, "", {}, published).full_url, published)
        self.assertIsNone(adapter.redirect_request(source, None, 302, "", {}, published.replace("0170929", "0170930")))
        self.assertIsNone(adapter.redirect_request(source, None, 302, "", {}, published.replace("https://", "http://")))
        self.assertIsNone(adapter.redirect_request(source, None, 302, "", {}, published + "?unexpected=1"))
        self.assertEqual(inspect_plos(doi)["reason"], "PUBLIC_READ_NOT_APPROVED")

    def test_copernicus_checks_record_doi_rights_and_real_xml_locator(self):
        from lxml import etree
        from scripts.scientific_jats import inspect_copernicus, inspect_jats

        record = "oai:publications.copernicus.org:test123"
        xml = b'''<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">
          <GetRecord><record><header><identifier>oai:publications.copernicus.org:test123</identifier></header>
          <metadata><article xmlns="" xmlns:xlink="http://www.w3.org/1999/xlink">
          <front><article-meta><article-id pub-id-type="doi">10.1234/test</article-id>
          <permissions><license xlink:href="https://creativecommons.org/licenses/by/4.0/"/></permissions>
          </article-meta></front><body><sec><p>Repeated sample values.</p><p>Other values.</p></sec></body>
          </article></metadata></record></GetRecord></OAI-PMH>'''
        result = inspect_jats(xml, expected_oai_id=record, expected_doi="10.1234/test", quote="sample values")
        self.assertEqual(result["access_level"], "FULL_TEXT")
        passage, = result["passages"]
        self.assertEqual(etree.fromstring(xml).xpath(
            passage["locator"], namespaces=result["source"]["locator_namespaces"])[0].text, "Repeated sample values.")
        self.assertEqual(inspect_jats(xml, expected_oai_id=record, expected_doi="10.1234/other")["reason"], "JATS_DOI_MISMATCH")
        self.assertEqual(inspect_jats(xml, expected_oai_id=record + "1")["reason"], "OAI_IDENTIFIER_MISMATCH")
        self.assertEqual(inspect_copernicus(record, "10.1234/test")["reason"], "PUBLIC_READ_NOT_APPROVED")

    def test_item_rights_locator_source_hash_and_rejection(self):
        from scripts.scientific_jats import inspect_europe_pmc, inspect_jats

        xml = b'''<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="ar">
          <front><article-meta><article-id pub-id-type="pmc">123</article-id>
          <permissions><license xlink:href="https://creativecommons.org/licenses/by/4.0/"/></permissions>
          </article-meta></front><body><sec><title>Results</title><p>Observed <italic>sample</italic> values.</p>
          <table-wrap><caption><p>Table notes</p></caption></table-wrap></sec></body></article>'''
        result = inspect_jats(xml, expected_pmcid="PMC123", quote="sample values")
        self.assertEqual(result["access_level"], "FULL_TEXT")
        self.assertEqual(result["paragraph_count"], 1)
        self.assertEqual(result["table_count"], 1)
        self.assertEqual(result["source_sha256"], hashlib.sha256(xml).hexdigest())
        self.assertEqual(result["passages"][0]["section"], "Results")
        self.assertTrue(result["passages"][0]["locator"].startswith("/article/body/sec/p"))
        self.assertEqual(result["claim_support"], "NOT_CHECKED")
        self.assertEqual(inspect_jats(xml, expected_pmcid="PMC999")["reason"], "JATS_PMCID_MISMATCH")
        restricted = xml.replace(b"creativecommons.org", b"example.org")
        self.assertEqual(inspect_jats(restricted)["reason"], "ITEM_RIGHTS_UNVERIFIED")
        self.assertEqual(inspect_jats(b"<html><body>access request</body></html>")["reason"], "NOT_A_JATS_ARTICLE")
        with self.assertRaises(ValueError):
            inspect_jats(b'<!DOCTYPE article [<!ENTITY other SYSTEM "file:///does-not-exist">]>' + xml)
        self.assertEqual(inspect_europe_pmc("PMC123")["reason"], "PUBLIC_READ_NOT_APPROVED")

    def test_qac_split_a_pattern_loader_and_mos_multilingual_terms(self):
        from pathlib import Path
        from scripts.diacritization.arabic_morphology_patterns import load_qac_abstract_patterns
        from scripts.geolex_mos_enrichment import build_mos_multilingual_terms

        # Never allows loading from inside repo
        repo_root = Path(__file__).resolve().parents[1]
        inside = load_qac_abstract_patterns(cache_dir=repo_root / "knowledge")
        self.assertFalse(inside["loaded"])

        terms_summary = build_mos_multilingual_terms()
        self.assertEqual(terms_summary["counts"]["geolex_concepts"], 535)
        self.assertGreaterEqual(terms_summary["counts"]["concepts_with_vocalized_arabic"], 250)
        self.assertTrue(all(r["review_status"] != "HUMAN_GOLD" for r in terms_summary["records"]))

    def test_selective_and_full_academic_evaluator_contract(self):
        from scripts.evaluate_p15_selective_academic import (
            score_full_reference_paragraphs,
            score_selective_academic_paragraphs,
        )

        ref = ["التَّحْلِيلُ الْمَكَانِيُّ فِي الْحَوْضِ مُهِمٌّ"]
        full_metrics = score_full_reference_paragraphs(ref, mode="D5_FULL", backend="morph_rule_enhanced")
        self.assertEqual(full_metrics["base_character_errors"], 0)
        sel_metrics = score_selective_academic_paragraphs(ref, mode="D1")
        self.assertEqual(sel_metrics["existing_mark_exact_preservation_rate"], 1.0)
        self.assertEqual(sel_metrics["base_character_errors"], 0)
