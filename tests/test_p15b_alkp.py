"""Comprehensive offline unit & integration tests for SIRAG ALKP V2.0 (Phase 15B)."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALKP_DIR = ROOT / "knowledge" / "arabic" / "linguistic-pack"
DB_PATH = ALKP_DIR / "indexes" / "alkp_fts5.sqlite"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from scripts.alkp.build_index import build_alkp_index
from scripts.alkp.contextual_auditor import audit_arabic_text_contextual, verify_preservation
from scripts.alkp.contract import build_writing_contract
from scripts.alkp.packager import build_alkp_archive, install_alkp_offline, remove_alkp_offline
from scripts.alkp.retriever import retrieve_rules
from scripts.alkp.schema_validator import canonical_content_sha256, load_schema, validate_against_schema


class TestAlkpSchemasAndDataIntegrity(unittest.TestCase):
    def test_pack_structure_and_counts(self) -> None:
        manifest = json.loads((ALKP_DIR / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["pack_id"], "sirag-alkp")
        self.assertEqual(manifest["counts"]["banks"], 50)
        self.assertEqual(manifest["counts"]["lessons"], 111)
        self.assertEqual(manifest["counts"]["rules"], 558)
        self.assertEqual(manifest["counts"]["examples_total"], 368)
        self.assertEqual(manifest["counts"]["geographic_branches_covered"], 30)
        self.assertGreaterEqual(manifest["counts"]["geographic_scientific_ratio"], 0.30)

    def test_all_rules_lessons_sources_examples_validate_against_schemas(self) -> None:
        rule_schema = load_schema("rule")
        source_schema = load_schema("source")
        lesson_schema = load_schema("lesson")
        example_schema = load_schema("example")

        manifest = json.loads((ALKP_DIR / "sources" / "source_manifest.json").read_text(encoding="utf-8"))
        for src in manifest["sources"]:
            errs = validate_against_schema(src, source_schema)
            self.assertEqual(errs, [], f"Source validation failed for {src.get('source_id')}: {errs}")

        seen_rids: set[str] = set()
        seen_hashes: set[str] = set()
        for rf in sorted((ALKP_DIR / "rules").glob("AL*.jsonl")):
            for line in rf.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                rec = json.loads(line)
                errs = validate_against_schema(rec, rule_schema)
                self.assertEqual(errs, [], f"Rule validation failed for {rec.get('rule_id')}: {errs}")
                self.assertNotIn(rec["rule_id"], seen_rids)
                seen_rids.add(rec["rule_id"])
                expected_sha = canonical_content_sha256(rec)
                self.assertEqual(rec["content_sha256"], expected_sha)
                seen_hashes.add(expected_sha)
        self.assertEqual(len(seen_rids), 558)
        self.assertEqual(len(seen_hashes), 558)

        lesson_rows = [json.loads(l) for l in (ALKP_DIR / "lessons" / "lessons_index.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(lesson_rows), 111)
        for lr in lesson_rows:
            self.assertTrue((ALKP_DIR / lr["file_path"]).is_file(), f"Missing lesson file {lr['file_path']}")
            errs = validate_against_schema(lr, lesson_schema)
            self.assertEqual(errs, [], f"Lesson failed {lr.get('lesson_id')}: {errs}")

        ex_ids: set[str] = set()
        for ef in sorted((ALKP_DIR / "examples").glob("*.jsonl")):
            if ef.name == "contextual_paragraphs_scenarios.jsonl":
                continue
            for line in ef.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                ex = json.loads(line)
                errs = validate_against_schema(ex, example_schema)
                self.assertEqual(errs, [], f"Example failed {ex.get('example_id')}: {errs}")
                ex_ids.add(ex["example_id"])
        self.assertEqual(len(ex_ids), 368)

    def test_tanzil_and_heldout_split_isolation(self) -> None:
        qev = [json.loads(l) for l in (ALKP_DIR / "quranic-evidence" / "tanzil_dev_evidence.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(qev), 20)
        for row in qev:
            self.assertEqual(row["split_id"], "TANZIL_DEV")
            self.assertTrue(row["verified_verbatim"])

        bman = json.loads((ALKP_DIR / "benchmarks" / "benchmark_manifest.json").read_text(encoding="utf-8"))
        self.assertTrue(bman["disjoint_from_dev_verified"])
        self.assertEqual(bman["dev_overlap_hits"], [])
        self.assertGreaterEqual(bman["total_heldout_cases"], 130)

    def test_license_audit_and_sqlite_bundle_exclusion(self) -> None:
        la = json.loads((ALKP_DIR / "licenses" / "license_audit.json").read_text(encoding="utf-8"))
        self.assertEqual(la["bundled_restricted_corpora_count"], 0)
        self.assertTrue(la["checks"]["no_raw_nc_or_gpl_files_in_repo_pack"])
        self.assertTrue(la["checks"]["tanzil_split_isolation_verified"])
        bundle_files = set(json.loads((ROOT / "plugins" / "full-bundle-files.json").read_text(encoding="utf-8")))
        self.assertFalse(any(p.endswith(".sqlite") for p in bundle_files))


class TestAlkpRetrieverAuditorAndContract(unittest.TestCase):
    def test_sqlite_fts5_integrity_and_budget_modes(self) -> None:
        self.assertTrue(DB_PATH.is_file())
        with closing(sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM rules").fetchone()[0], 558)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM lessons").fetchone()[0], 111)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM examples_fts").fetchone()[0], 368)

        off_res = retrieve_rules("همزة الوصل", mode="OFF")
        self.assertEqual(off_res["status_v14"], "NOT_RUN")
        self.assertEqual(off_res["rules"], [])
        self.assertEqual(off_res["receipt"]["tokens_used"], 0)

        lite_res = retrieve_rules("العدد والمعدود", mode="LITE")
        std_res = retrieve_rules("العدد والمعدود", mode="STANDARD")
        self.assertEqual(lite_res["status_v14"], "PASS")
        self.assertLessEqual(lite_res["receipt"]["tokens_used"], 1000)
        self.assertEqual(std_res["status_v14"], "PASS")
        self.assertLessEqual(std_res["receipt"]["tokens_used"], 3500)
        self.assertGreaterEqual(len(std_res["rules"]), 1)

    def test_retriever_fallbacks_and_security(self) -> None:
        missing = retrieve_rules("الفاعل", mode="STANDARD", db_path=ALKP_DIR / "indexes" / "nonexistent.sqlite")
        self.assertEqual(missing["status_v14"], "NOT_RUN")
        self.assertEqual(missing["reason"], "ALKP_INDEX_MISSING_CORE_FALLBACK")

        unc = retrieve_rules("الفاعل", mode="STANDARD", db_path=Path(r"\\untrusted\share\alkp.sqlite"))
        self.assertEqual(unc["status_v14"], "NOT_RUN")
        self.assertEqual(unc["reason"], "UNSAFE_INDEX_PATH_CORE_FALLBACK")

        with tempfile.TemporaryDirectory() as tmp:
            bad_db = Path(tmp) / "corrupt.sqlite"
            bad_db.write_bytes(b"not a sqlite file")
            corrupt = retrieve_rules("الفاعل", mode="STANDARD", db_path=bad_db)
            self.assertEqual(corrupt["status_v14"], "NOT_RUN")
            self.assertIn("FALLBACK", corrupt["reason"])

    def test_writing_contract_scope_lock_precedence(self) -> None:
        contract = build_writing_contract(
            saved_profile={"intervention_level": "editorial_rephrasing", "review_output": "revised_copy", "alkp_mode": "EXPERT"},
            turn_request={"allowed_operations": ["spelling_only"], "review_output": "revised_copy"},
        )
        self.assertEqual(contract["intervention_level"], "correct_only")
        self.assertEqual(contract["review_output"], "revised_copy")
        self.assertEqual(contract["alkp_mode"], "EXPERT")

        rep = build_writing_contract(
            saved_profile={"review_output": "revised_copy"},
            turn_request={"allowed_operations": ["report_only"]},
        )
        self.assertEqual(rep["review_output"], "report_only")
        self.assertEqual(rep["intervention_level"], "correct_only")

    def test_contextual_auditor_real_cases_and_protections(self) -> None:
        # 1. Mixed spelling + semantic risk + valid variant under spelling_only
        txt = "شهدت خِدْمات الإطفاء إنخفاضاً فى التغطية بناءً على مقارنة بين الفترتين يثبت أن الملوحة هي السبب في التدهور ضمن EPSG:32636 و﴿وَأَنزَلْنَا مِنَ السَّمَاءِ مَاءً بِقَدَرٍ﴾ وزيادة 20% إلى 30% بنسبة 10%."
        out = audit_arabic_text_contextual(
            txt,
            saved_profile={"alkp_mode": "STANDARD"},
            turn_request={"review_output": "revised_copy", "allowed_operations": ["spelling_only"]},
        )
        self.assertTrue(out["preservation_check"]["preserved"])
        self.assertIn("انخفاضاً", out["revised_text"])
        self.assertIn("في التغطية", out["revised_text"])
        self.assertIn("EPSG:32636", out["revised_text"])
        self.assertIn("﴿وَأَنزَلْنَا مِنَ السَّمَاءِ مَاءً بِقَدَرٍ﴾", out["revised_text"])
        self.assertIn("يثبت أن الملوحة هي السبب", out["revised_text"])
        classes = {f["classification"] for f in out["findings"]}
        self.assertIn("DEFINITE_ERROR", classes)
        self.assertIn("VALID_VARIANT", classes)
        self.assertIn("SEMANTIC_RISK", classes)

        # 2. Context-First insufficient context gate
        iso = audit_arabic_text_contextual("علم", saved_profile={"alkp_mode": "AUTO"}, surrounding_context="")
        self.assertEqual(iso["context_status"], "INSUFFICIENT_CONTEXT")

        # 3. Hydrology depth vs elevation distinction
        hyd = audit_arabic_text_contextual("ارتفع عمق المياه مقترناً بارتفاع منسوب المياه في الحوض نفسه.")
        self.assertTrue(any(f["classification"] == "SEMANTIC_RISK" and "ALKP-HYD" in f["rule_id"] for f in hyd["findings"]))

        # 4. Programmatic verify_preservation catches numeric/DOI/negation drift
        bad_pres = verify_preservation("لم يثبت العجز بنسبة 10% عند 10.1016/j.x.1", "يثبت العجز بنسبة 20% عند 10.1016/j.x.1")
        self.assertFalse(bad_pres["preserved"])
        self.assertIn("numbers", bad_pres["differences"])
        self.assertIn("negation_markers", bad_pres["differences"])


class TestAlkpIntegrationsPackagingAndUi(unittest.TestCase):
    def test_diacritization_and_docx_review_hooks(self) -> None:
        from scripts.diacritization.selective_engine import apply_mode_diacritization
        from scripts.unified_docx_review import analyze_paragraph_text

        d_off = apply_mode_diacritization("تطور علم الجغرافيا", brief={"mode": "D1", "alkp_mode": "OFF"})
        d_auto = apply_mode_diacritization("تطور علم الجغرافيا", brief={"mode": "D1", "alkp_mode": "AUTO"})
        self.assertNotIn("alkp_rule_refs", d_off)
        # If ambiguous tokens abstained or flagged issues, ALKP attaches rule references; output text remains identical
        self.assertEqual(d_off["output_text"], d_auto["output_text"])
        if d_auto["issues"] or d_auto["abstained_tokens"]:
            self.assertIn("alkp_rule_refs", d_auto)
            self.assertGreaterEqual(len(d_auto["alkp_rule_refs"]), 1)

        chosen_off, _ = analyze_paragraph_text("شهدت القراءات إنخفاضاً فى السهل.", categories=["spelling"], alkp_mode="OFF")
        chosen_std, _ = analyze_paragraph_text("شهدت القراءات إنخفاضاً فى السهل.", categories=["spelling"], alkp_mode="STANDARD")
        self.assertEqual(chosen_off, [])
        self.assertGreaterEqual(len(chosen_std), 2)
        self.assertTrue(any(f["rule_id"] == "ALKP-ORT-000001" for f in chosen_std))

        # Core baseline detector stays intact under OFF mode
        core_off, _ = analyze_paragraph_text("إستخدام هذة البيانات", categories=["spelling"], alkp_mode="OFF")
        self.assertGreaterEqual(len(core_off), 2)

    def test_offline_packager_build_install_upgrade_remove_and_tamper_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            dist = tmp_path / "dist"
            target = tmp_path / "home" / "linguistic-pack"
            user_prefs = target.parent / "user_writing_profile.json"
            user_prefs.parent.mkdir(parents=True, exist_ok=True)
            user_prefs.write_text('{"alkp_mode": "STANDARD"}', encoding="utf-8")

            built = build_alkp_archive(dist, ALKP_DIR)
            self.assertEqual(built["status"], "PASS")
            archive = dist / "sirag-alkp-dev.zip"
            self.assertTrue(archive.is_file())
            self.assertEqual(built["sha256"], hashlib.sha256(archive.read_bytes()).hexdigest())

            # Tampered checksum rejected
            with self.assertRaises(ValueError):
                install_alkp_offline(archive, "0" * 64, target)

            # Clean install preserves user prefs
            ins = install_alkp_offline(archive, built["sha256"], target)
            self.assertEqual(ins["status"], "PASS")
            self.assertTrue(ins["user_prefs_preserved"])
            self.assertTrue((target / "indexes" / "alkp_fts5.sqlite").is_file())
            # Heldout splits should not be bundled into runtime distribution archive
            self.assertFalse((target / "benchmarks" / "heldout_rules_retrieval.jsonl").exists())

            # Upgrade cleanly replaces pack & preserves prefs
            upg = install_alkp_offline(archive, built["sha256"], target)
            self.assertEqual(upg["status"], "PASS")
            self.assertTrue(user_prefs.is_file())

            # Remove uninstalls cleanly & leaves prefs untouched
            rem = remove_alkp_offline(target)
            self.assertEqual(rem["status"], "PASS")
            self.assertTrue(rem["removed"])
            self.assertTrue(user_prefs.is_file())

    def test_index_build_roundtrip_and_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_db = Path(tmp) / "alkp_test.sqlite"
            res = build_alkp_index(ALKP_DIR, out_db)
            self.assertEqual(res["rules_indexed"], 558)
            self.assertEqual(res["lessons_indexed"], 111)
            self.assertEqual(res["examples_indexed"], 368)
            self.assertTrue(out_db.is_file())

        proc = subprocess.run(
            [sys.executable, "-m", "scripts.alkp.cli", "retrieve", "--query", "الشرط الجازم", "--mode", "LITE", "--limit", "3"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["status_v14"], "PASS")
        self.assertLessEqual(payload["receipt"]["tokens_used"], 1000)

    def test_web_ui_writing_panel_and_docs_parity(self) -> None:
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        for control_id in (
            "alkpWritingPanel",
            "wbWritingStyle",
            "wbSectionRole",
            "wbRegister",
            "wbIntervention",
            "wbExplDepth",
            "wbTermPolicy",
            "wbAlkpMode",
            "wbReviewOutput",
            "wbDiaMode",
            "wbConnectivity",
            "wbPreserveVoice",
            "wbColorByCategory",
            "wbDeliveryBundle",
            "wbDiaDiffMode",
            "saveAlkpPrefs",
            "resetAlkpPrefs",
            "exportAlkpContract",
        ):
            self.assertIn(control_id, html, f"Missing UI control/function {control_id} in index.html")
        self.assertTrue((ROOT / "docs" / "ALKP_ARABIC_LINGUISTIC_PACK_AR.md").is_file())
        self.assertIn("ALKP", (ROOT / "guide.html").read_text(encoding="utf-8"))

    def test_live_browser_edge_writing_panel_and_rtl(self) -> None:
        if os.environ.get("SIRAG_VALIDATION_DEFER_BROWSER_UI") == "1":
            self.skipTest("Desktop browser host test deferred for this run")
        if importlib.util.find_spec("playwright") is None:
            self.skipTest("playwright package unavailable")
        edge_exe = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
        if not edge_exe.is_file():
            self.skipTest("Headless Edge binary unavailable for local browser verification")
        from playwright.sync_api import sync_playwright

        html_uri = (ROOT / "index.html").resolve().as_uri()
        errors: list[str] = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=str(edge_exe), headless=True)
            page = browser.new_context(viewport={"width": 1280, "height": 900}).new_page()
            # Keep offline verification hermetic so external font/badge URLs never stall load
            page.route("**/*", lambda route: route.fulfill(status=204, body="") if route.request.url.startswith(("http://", "https://")) else route.continue_())
            page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
            page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)
            page.goto(html_uri, wait_until="domcontentloaded", timeout=45000)

            dir_initial = page.evaluate("document.documentElement.dir")
            page.locator("#alkpWritingPanel summary").click()
            self.assertTrue(page.locator("#alkpWritingPanel").evaluate("el => el.open"))

            page.select_option("#wbAlkpMode", "EXPERT")
            page.select_option("#wbIntervention", "correct_only")
            page.select_option("#wbDiaMode", "EVERY_WORD")
            page.wait_for_function("() => document.getElementById('alkpContractPreview')?.textContent?.includes('EVERY_WORD')")

            contract = json.loads(page.locator("#alkpContractPreview").inner_text())
            self.assertEqual(contract["alkp_mode"], "EXPERT")
            self.assertEqual(contract["intervention_level"], "correct_only")
            self.assertEqual(contract["diacritization_mode"], "EVERY_WORD")
            self.assertEqual(contract["allowed_operations"], ["spelling_only"])
            self.assertIn("--mode EXPERT", page.locator("#wbCliOutput").inner_text())
            self.assertIn("DIA CLI:", page.locator("#wbCliOutput").inner_text())
            self.assertIn("mode=EXPERT", page.locator("#wbPromptOutput").inner_text())

            page.locator("button[onclick='saveAlkpPrefs()']").click()
            stored = json.loads(page.evaluate("localStorage.getItem('sirag_alkp_writing_contract_v1')"))
            self.assertEqual(stored["alkp_mode"], "EXPERT")
            self.assertNotIn("topic", stored)
            page.reload(wait_until="domcontentloaded", timeout=45000)
            self.assertEqual(page.locator("#wbAlkpMode").input_value(), "EXPERT")

            page.evaluate("toggleLang()")
            dir_en = page.evaluate("document.documentElement.dir")
            self.assertEqual(dir_en, "ltr")
            en_title = page.locator("#alkpWritingPanel summary").inner_text()
            self.assertIn("ALKP", en_title)

            page.locator("#alkpWritingPanel summary").click()
            page.locator("button[onclick='resetAlkpPrefs()']").click()
            self.assertEqual(page.locator("#wbAlkpMode").input_value(), "AUTO")

            page.evaluate("toggleLang()")
            dir_ar = page.evaluate("document.documentElement.dir")
            self.assertEqual(dir_ar, "rtl")

            page.fill("#wbTopic", "الغطاء النباتي 20% EPSG:32636 ﴿وَأَنزَلْنَا مِنَ السَّمَاءِ مَاءً﴾ الشدّة")
            page.wait_for_function("() => document.getElementById('wbPromptOutput')?.textContent?.includes('EPSG:32636')")
            prompt_bidi = page.locator("#wbPromptOutput").inner_text()
            self.assertIn("EPSG:32636", prompt_bidi)
            self.assertIn("﴿وَأَنزَلْنَا مِنَ السَّمَاءِ مَاءً﴾", prompt_bidi)
            browser.close()

        self.assertEqual(errors, [])
        self.assertEqual(contract["alkp_mode"], "EXPERT")
        self.assertEqual(contract["color_by_category"], True)
        self.assertEqual(contract["delivery_bundle"], "categorized_pack")
        self.assertEqual(contract["dia_diff_mode"], "atomic_breakdown")

        if os.environ.get("SIRAG_WRITE_UI_RECEIPT") == "1":
            receipt = {
                "schema_version": "1.0.0",
                "status_v14": "PASS",
                "browser": "msedge-headless-playwright",
                "dir_transitions": {"initial": dir_initial, "en": dir_en, "ar": dir_ar},
                "en_panel_title": en_title,
                "persistence_verified": True,
                "reset_verified": True,
                "bidi_rtl_preservation": True,
                "console_or_page_errors": errors,
            }
            (ROOT / "execution" / "P15B" / "receipt_P15B_20_browser_ui.json").write_text(
                json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
            )

    def test_categorized_color_coding_diacritic_diff_and_5_section_report(self) -> None:
        from docx import Document
        import lxml.etree as LET
        import zipfile
        from scripts.diacritization.unicode_contract import explain_diacritic_diff
        from scripts.diacritization.doc_adapter import process_docx_copy
        from scripts.unified_docx_review import run_unified_review
        from scripts import advisory_paragraphs as ap

        # 1. Atomic diacritic diff explains exact Arabic mark changes
        dd = explain_diacritic_diff("علم", "عِلْم")
        self.assertGreaterEqual(dd["changed_count"], 2)
        self.assertIn("كسرة", dd["summary_ar"])
        self.assertIn("سكون", dd["summary_ar"])

        # 2. Retriever rule cache returns cache_hit=True on repeated rule_id lookup
        _ = retrieve_rules("ALKP-ORT-000001", mode="LITE")
        r_cached = retrieve_rules("ALKP-ORT-000001", mode="LITE")
        self.assertTrue(r_cached["receipt"].get("cache_hit"))

        # 3. Color-coded DOCX (spelling #C00000, grammar #1D4ED8, style #B45309, padding #7C3AED + strike, dia #0B4D2C) + 5-section report + fixed annotated-full-copy semantic notice
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            src = tmp_p / "src.docx"
            doc = Document()
            sample_p = "ومن الجدير بالإشارة في هذا الصدد أن المنطقه شهدت إنخفاضاً فى علم المياه والنتائج في ثلاثة آبار."
            doc.add_paragraph(sample_p)
            doc.save(src)
            from scripts.docx_review import digest as docx_digest, NS
            src_sha = docx_digest(src)

            s_sty = sample_p.index("شهدت")
            s_sci = sample_p.index("والنتائج")
            extra = [
                {
                    "finding_id": "EX-STY-1",
                    "location": {"paragraph_index": 0, "start": s_sty, "end": s_sty + len("شهدت")},
                    "original": "شهدت",
                    "suggestion": "سجلت",
                    "category": "style",
                    "classification": "STYLE_SUGGESTION",
                    "confidence": "high",
                    "rationale": "تخفيف الصيغة المجازية إلى فعل رصد علمي أدق.",
                    "rule_id": "STY-OBS-01",
                },
                {
                    "finding_id": "EX-SCI-1",
                    "location": {"paragraph_index": 0, "start": s_sci, "end": s_sci + len("والنتائج")},
                    "original": "والنتائج",
                    "suggestion": None,
                    "category": "grammar",
                    "classification": "SCIENTIFIC_REVIEW",
                    "confidence": "high",
                    "rationale": "توضيح مرجع النتائج قبل الاعتماد.",
                    "rule_id": "SCI-CHK-01",
                },
            ]

            marked_docx = tmp_p / "marked_color.docx"
            rep_md = tmp_p / "categorized_report.md"
            res_mr = run_unified_review(
                src,
                mode="red-comments",
                target=marked_docx,
                categories=["spelling", "grammar", "style", "padding", "redundancy", "diacritization"],
                include_style=True,
                extra_findings=extra,
                expected_sha256=src_sha,
                diacritization_mode="D4",
                color_by_category=True,
                categorized_report=rep_md,
            )
            self.assertTrue(res_mr["color_by_category"])
            self.assertTrue(rep_md.is_file())
            md_txt = rep_md.read_text(encoding="utf-8")
            self.assertIn("1. تغييرات التشكيل والضبط", md_txt)
            self.assertIn("2. الأخطاء الإملائية القطعية", md_txt)
            self.assertIn("4. العبارات الركيكة وتصحيحها الأسلوبي", md_txt)
            self.assertIn("5. الحشو والتكرار القابل للاستغناء عنه", md_txt)

            with zipfile.ZipFile(marked_docx) as z:
                root_xml = LET.fromstring(z.read("word/document.xml"))
                colors = set(root_xml.xpath(".//w:rPr/w:color/@w:val", namespaces=NS))
                strikes = root_xml.xpath(".//w:rPr/w:strike/@w:val", namespaces=NS)
                legend_txt = "".join(root_xml.xpath(".//w:body/w:p[1]//w:t/text()", namespaces=NS))
                self.assertIn("مفتاح ألوان المراجعة", legend_txt)
                self.assertTrue(root_xml.xpath(".//w:body/w:tbl[1]//w:pPr/w:bidi[@w:val='1']", namespaces=NS))
                self.assertTrue(root_xml.xpath(".//w:body/w:tbl[1]//w:pPr/w:bidi[@w:val='0']", namespaces=NS))
                self.assertTrue(root_xml.xpath(".//w:body/w:tbl[1]//w:noProof", namespaces=NS))
                self.assertIn("C00000", colors)
                self.assertIn("7C3AED", colors)
                self.assertIn("DB2777", colors)
                self.assertGreaterEqual(len(strikes), 1)
                self.assertIn("0B4D2C", colors)

            # annotated-full-copy scientific alert label fix
            sci_id = next(f["finding_id"] for f in run_unified_review(src, mode="audit", extra_findings=extra)["findings"] if f["rule_id"] == "SCI-CHK-01")
            ann_docx = tmp_p / "annotated.docx"
            run_unified_review(
                src,
                mode="annotated-full-copy",
                target=ann_docx,
                finding_ids=[sci_id],
                extra_findings=extra,
                expected_sha256=src_sha,
                color_by_category=True,
            )
            ann_text = "\n".join(p.text for p in Document(ann_docx).paragraphs)
            self.assertIn(sci_id, ann_text)
            self.assertNotIn("صياغة مقترحة", ann_text)

            # 4. doc_adapter.process_docx_copy highlight_changes=True
            dia_docx = tmp_p / "dia_hl.docx"
            dia_res = process_docx_copy(src, dia_docx, {"mode": "D4"}, highlight_changes=True)
            self.assertEqual(dia_res["highlighted_color"], "0B4D2C")
            self.assertGreaterEqual(len(dia_res["diacritic_diffs"]), 1)

            # 5. advisory_paragraphs color_by_category HTML & DOCX
            ap_rows = ap.prepare([
                {"id": "AP1", "category": "style", "order": 0, "direction": "rtl", "original": "أدت العوامل دورًا هامًا.", "replacement": "أسهمت العوامل بوضوح."},
                {"id": "AP2", "category": "redundancy", "order": 1, "direction": "rtl", "original": "العدد الإجمالي الكلي للآبار.", "replacement": "إجمالي الآبار."},
            ])
            html_out = ap.as_html(ap_rows, color_by_category=True)
            self.assertIn("#0E7490", html_out)
            self.assertIn("#7C3AED", html_out)
            self.assertIn("line-through", html_out)
            ap_docx = tmp_p / "ap_col.docx"
            ap.as_docx(ap_rows, ap_docx, color_by_category=True)
            self.assertTrue(ap_docx.is_file())

    def test_dia_presets_critical_medium_shadda_and_guarded_every_word(self) -> None:
        from scripts.diacritization.operations import run_dia_operation
        from scripts.diacritization.unicode_contract import canonicalize_cluster_order, strip_word_marks

        sample = "أجريت القياسات بدقة عالية، وذكر الباحث النتائج في ﴿قُلْ هُوَ اللَّهُ أَحَدٌ﴾ ضمن EPSG:32636."
        crit = run_dia_operation(sample, {"operation": "ADD", "mode": "CRITICAL"})
        self.assertEqual(strip_word_marks(crit["output_text"]), strip_word_marks(sample))
        self.assertIn(canonicalize_cluster_order("أُجْرِيَت"), crit["output_text"])
        self.assertIn(canonicalize_cluster_order("دِقَّة"), crit["output_text"])
        # Active verb before explicit actor must not be wrongly passivized
        self.assertIn("وذكر الباحث", crit["output_text"])
        self.assertTrue(crit["protected_spans_preserved"])

        med = run_dia_operation("استخدمت الدراسة المنهج التحليلي بدقة في السهل.", {"operation": "ADD", "mode": "MEDIUM"})
        self.assertIn("اسْتُخْدِمَت", med["output_text"])

        shd = run_dia_operation("التنمية الفعالة والنتائج بدقة.", {"operation": "ADD", "mode": "SHADDA_ONLY"})
        self.assertEqual(strip_word_marks(shd["output_text"]), strip_word_marks("التنمية الفعالة والنتائج بدقة."))
        # SHADDA_ONLY adds only U+0651 marks
        added = {ch for ch in shd["output_text"] if ch not in "التنمية الفعالة والنتائج بدقة."}
        self.assertLessEqual(added, {"\u0651"})
        self.assertIn("\u0651", shd["output_text"])

        # Guarded EVERY_WORD accepts aligned full vocalization while protecting EPSG & Quran spans
        orig_full = "قيس العمق في الحوض ضمن EPSG:32636."
        good_prop = "قِيسَ الْعُمْقُ فِي الْحَوْضِ ضِمْنَ EPSG:32636."
        ev_ok = run_dia_operation(orig_full, {"operation": "ADD", "mode": "EVERY_WORD", "proposed_text": good_prop})
        self.assertEqual(ev_ok["backend_receipt"]["effective_backend"], "agent_guarded_every_word")
        self.assertIn("EPSG:32636", ev_ok["output_text"])
        self.assertIn("الْعُمْقُ", ev_ok["output_text"])

        # Corrupting base text rejects proposed_text safely
        bad_prop = "قِيسَ الْعُمْقُ فِي الْبِئْرِ ضِمْنَ EPSG:99999."
        ev_bad = run_dia_operation(orig_full, {"operation": "ADD", "mode": "EVERY_WORD", "proposed_text": bad_prop})
        self.assertEqual(ev_bad["backend_receipt"].get("rejected_proposed_text"), "BASE_TEXT_MISMATCH_GUARDED")
        self.assertIn("EPSG:32636", ev_bad["output_text"])

    def test_unified_docx_review_selective_safe_presets_and_alkp_wiring(self) -> None:
        if str(ROOT / "scripts") not in sys.path:
            sys.path.insert(0, str(ROOT / "scripts"))
        import unified_docx_review as udr
        from docx import Document

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "alkp_dia_src.docx"
            doc = Document()
            doc.add_paragraph("مما لا شك فيه أن إستخدام المقياس في ضوء حقيقة أن عمق المياه ارتفع مع منسوب المياه.")
            doc.add_paragraph("أجريت الدراسة بدقة عالية.")
            doc.save(src)
            src_sha = hashlib.sha256(src.read_bytes()).hexdigest()

            crit_aud = udr.run_unified_review(
                src,
                mode="audit",
                categories=["diacritization"],
                diacritization_mode="CRITICAL",
                diacritization_backend="selective_safe",
                expected_sha256=src_sha,
            )
            self.assertEqual(crit_aud["diacritization_review"]["mode"], "CRITICAL")
            self.assertTrue(any("أُجْرِيَت" in f["suggestion"] for f in crit_aud["findings"]))

            shd_aud = udr.run_unified_review(
                src,
                mode="audit",
                categories=["diacritization"],
                diacritization_mode="SHADDA_ONLY",
                diacritization_backend="selective_safe",
                expected_sha256=src_sha,
            )
            self.assertEqual(shd_aud["diacritization_review"]["mode"], "SHADDA_ONLY")

            alkp_aud = udr.run_unified_review(
                src,
                mode="audit",
                categories=["spelling", "grammar", "style", "redundancy"],
                include_style=True,
                alkp_mode="STANDARD",
            )
            rules = {f["evidence_refs"][0] for f in alkp_aud["findings"] if f.get("evidence_refs")}
            self.assertIn("ALKP-ORT-000001", rules)
            self.assertIn("ALKP-ERR-000003", rules)
            self.assertIn("ACR-R02-CERTAINTY-PADDING", rules)
            self.assertIn("ALKP-HYD-000001", rules)

    def test_docx_word_level_highlight_comments_legend_and_unvocalized_research(self) -> None:
        from docx import Document
        from docx.oxml.ns import qn
        from scripts.diacritization.doc_adapter import process_docx_copy
        from scripts.diacritization.operations import run_dia_operation
        from scripts.diacritization.unicode_contract import canonicalize_cluster_order

        # Verify improved coverage + contextual genitive idafa on unvocalized academic text
        prose = "تهدف هذه الدراسة إلى تحليل خرائط نظم المعلومات الجغرافية لتحديد المناطق الأكثر عرضة للجفاف."
        med = run_dia_operation(prose, {"operation": "ADD", "mode": "MEDIUM"})
        self.assertIn(canonicalize_cluster_order("الدِّرَاسَة"), med["output_text"])
        self.assertIn(canonicalize_cluster_order("تَحْلِيل"), med["output_text"])
        self.assertIn(canonicalize_cluster_order("خَرَائِط"), med["output_text"])

        full = run_dia_operation(prose, {"operation": "ADD", "mode": "EVERY_WORD"})
        self.assertIn(canonicalize_cluster_order("نُظُمِ"), full["output_text"])
        self.assertIn(canonicalize_cluster_order("لِلْجَفَافِ"), full["output_text"])

        with tempfile.TemporaryDirectory() as tmp:
            tp = Path(tmp)
            src = tp / "multi_run.docx"
            out = tp / "multi_run_dia.docx"
            doc = Document()
            p = doc.add_paragraph()
            p.add_run("أجريت في خرائط ")
            p.add_run("نظم المعلومات بدقة عالية، وذكر الباحث النتائج.")
            doc.save(src)

            res = process_docx_copy(
                src,
                out,
                {"operation": "ADD", "mode": "EVERY_WORD"},
                highlight_changes=True,
                add_comments=True,
                include_legend=True,
            )
            self.assertGreaterEqual(res["words_updated"], 4)
            self.assertGreaterEqual(res["comments_added"], 4)
            self.assertTrue(res["legend_included"])

            out_doc = Document(out)
            self.assertIn("سِرَاج", out_doc.paragraphs[0].text)
            body_p = out_doc.paragraphs[1]
            # Contextual genitive after خرائط AND active verb guard before الباحث across runs
            self.assertIn(canonicalize_cluster_order("نُظُمِ"), body_p.text)
            self.assertIn("وذكر ", body_p.text)
            self.assertNotIn("ذُكِر", body_p.text)
            # Word-level highlighting: changed word runs are #0B4D2C while unchanged "في" stays uncolored
            colored_words = []
            uncolored_text = []
            for r in body_p.runs:
                rpr = r._element.find(qn("w:rPr"))
                col = rpr.find(qn("w:color")) if rpr is not None else None
                if col is not None and col.get(qn("w:val")) == "0B4D2C":
                    colored_words.append(r.text)
                else:
                    uncolored_text.append(r.text)
            self.assertTrue(any("أُجْرِيَت" in w for w in colored_words))
            self.assertIn("فِي", colored_words)
            self.assertIn("وذكر", "".join(uncolored_text))
            import zipfile
            with zipfile.ZipFile(out) as zout:
                self.assertIn("word/comments.xml", zout.namelist())
                c_xml = zout.read("word/comments.xml").decode("utf-8")
                self.assertIn("أُجْرِيَت", c_xml)

            # Paragraph-level guarded EVERY_WORD proposals on DOCX
            out_prop = tp / "multi_run_prop.docx"
            prop_txt = "أُجْرِيَتْ فِي خَرَائِطِ نُظُمِ الْمَعْلُومَاتِ بِدِقَّةٍ عَالِيَةٍ، وَذَكَرَ الْبَاحِثُ النَّتَائِجَ."
            res_prop = process_docx_copy(
                src,
                out_prop,
                {"operation": "ADD", "mode": "EVERY_WORD"},
                highlight_changes=True,
                proposed_paragraphs={0: prop_txt},
            )
            self.assertEqual(Document(out_prop).paragraphs[0].text, canonicalize_cluster_order(prop_txt))
            self.assertGreaterEqual(res_prop["words_updated"], 8)


if __name__ == "__main__":
    unittest.main()
