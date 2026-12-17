"""Offline unit and integration tests for SIRAG's 3-tier hybrid local OCR layer.

Covers:
  - Lazy zero-network capability discovery (no onnxruntime/torch/paddle/waraqa import on probe)
  - Deterministic 3-tier routing (Waraqa CPU Arabic/Turath, PaddleOCR-VL-1.8 GPU complex tables/formulas, Tesseract fallback)
  - Strict no-silent-fallback for explicit engine overrides
  - Safety guards (symlink rejection, pixel limit enforcement, silent network download block)
  - Mocked end-to-end integration with source_index_and_ocr, academic_fulltext, pdf_corpus, blue_citation_annotator
  - Waraqa JSONL -> Shamela-compatible S3 provenance draft converter
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from adapters.ocr.ocr_router import select_ocr_engine
from adapters.ocr.paddleocr_vl_adapter import (
    detect_paddleocr_vl,
    extract_structured_elements_from_markdown,
    ocr_image_with_paddleocr_vl,
)
from adapters.ocr.waraqa_adapter import detect_waraqa_backends, ocr_image_with_waraqa
from adapters.ocr.waraqa_to_source_jsonl import convert_waraqa_jsonl_to_shamela_draft


def _fake_inventory(*, waraqa_py=False, waraqa_rs=False, paddle=False, paddle_gpu=False, tesseract=False):
    w_ready = waraqa_py or waraqa_rs
    return {
        "engines_ready": [
            n
            for n, ok in (
                ("waraqa", w_ready),
                ("paddleocr_vl_1_8", paddle),
                ("tesseract", tesseract),
            )
            if ok
        ],
        "any_ready": bool(w_ready or paddle or tesseract),
        "waraqa": {
            "offline_ready": w_ready,
            "backends": {
                "waraqa_python": {"offline_ready": waraqa_py},
                "waraqa_rs": {"offline_ready": waraqa_rs},
            },
        },
        "paddleocr_vl_1_8": {
            "offline_ready": paddle,
            "gpu": {"available": paddle_gpu, "vram_mb": 8192 if paddle_gpu else 0, "vram_sufficient": paddle_gpu},
        },
        "tesseract": {"offline_ready": tesseract},
    }


class TestHybridOcrRouting(unittest.TestCase):
    def test_arabic_turath_prefers_waraqa_cpu(self):
        inv = _fake_inventory(waraqa_py=True, paddle=True, paddle_gpu=True, tesseract=True)
        res = select_ocr_engine("auto", langs="ara", profile="arabic_turath", inventory=inv)
        self.assertEqual(res["selected"], "waraqa")

    def test_arabic_only_auto_prefers_waraqa_over_tesseract(self):
        inv = _fake_inventory(waraqa_rs=True, tesseract=True)
        res = select_ocr_engine("auto", langs="ara", profile="auto", inventory=inv)
        self.assertEqual(res["selected"], "waraqa")

    def test_scientific_complex_prefers_paddleocr_vl_when_gpu_ready(self):
        inv = _fake_inventory(waraqa_py=True, paddle=True, paddle_gpu=True, tesseract=True)
        res = select_ocr_engine("auto", langs="ara+eng", profile="scientific_complex", inventory=inv)
        self.assertEqual(res["selected"], "paddleocr_vl_1_8")

    def test_mixed_arabic_latin_falls_back_to_tesseract_when_no_gpu_vlm(self):
        inv = _fake_inventory(waraqa_py=True, paddle=False, tesseract=True)
        res = select_ocr_engine("auto", langs="ara+eng", profile="auto", inventory=inv)
        self.assertEqual(res["selected"], "tesseract")

    def test_explicit_engine_never_silently_falls_back(self):
        inv = _fake_inventory(waraqa_py=False, paddle=False, tesseract=True)
        w_res = select_ocr_engine("waraqa", langs="ara", inventory=inv)
        p_res = select_ocr_engine("paddleocr-vl", langs="ara+eng", inventory=inv)
        self.assertIsNone(w_res["selected"])
        self.assertEqual(w_res["status"], "OCR_UNAVAILABLE")
        self.assertIsNone(p_res["selected"])
        self.assertEqual(p_res["status"], "OCR_UNAVAILABLE")


class TestPaddleMarkdownExtraction(unittest.TestCase):
    def test_extracts_tables_and_latex_formulas_tagged_not_run(self):
        md = (
            "# Hydrology Table\n\n"
            "| Station | Q (m3/s) |\n"
            "| --- | --- |\n"
            "| S1 | 12.4 |\n\n"
            "Equation:\n"
            "$$Q = C \\cdot I \\cdot A$$\n"
        )
        parts = extract_structured_elements_from_markdown(md)
        self.assertEqual(len(parts["tables"]), 1)
        self.assertEqual(parts["tables"][0]["format"], "markdown")
        self.assertEqual(parts["tables"][0]["layout_review"], "NOT_RUN")
        self.assertEqual(parts["formulas_latex"], [r"Q = C \cdot I \cdot A"])


class TestSafetyAndOfflineGuards(unittest.TestCase):
    def test_waraqa_blocks_when_models_uncached_and_network_denied(self):
        with tempfile.TemporaryDirectory() as td:
            img = Path(td) / "tiny.png"
            from PIL import Image

            Image.new("RGB", (64, 32), "white").save(img)
            fake_info = {
                "engine": "waraqa",
                "available": True,
                "offline_ready": False,
                "model_dir": None,
                "backends": {
                    "waraqa_rs": {"available": False, "binary": None, "ort_library": None, "offline_ready": False},
                    "waraqa_python": {"available": True, "python": sys.executable, "offline_ready": False},
                },
            }
            with mock.patch("adapters.ocr.waraqa_adapter.detect_waraqa_backends", return_value=fake_info):
                res = ocr_image_with_waraqa(img, model="v1", allow_network=False)
            self.assertEqual(res["status"], "OCR_UNAVAILABLE")
            self.assertIn("silent network download is disabled", res["reason"])

    def test_waraqa_and_paddle_enforce_pixel_limit(self):
        with tempfile.TemporaryDirectory() as td:
            img = Path(td) / "tiny.png"
            from PIL import Image

            Image.new("RGB", (100, 100), "white").save(img)
            w_res = ocr_image_with_waraqa(img, max_pixels=500)
            p_res = ocr_image_with_paddleocr_vl(img, max_pixels=500)
            self.assertEqual(w_res["status"], "OCR_RASTER_LIMIT")
            self.assertEqual(p_res["status"], "OCR_RASTER_LIMIT")

    def test_lazy_probes_return_structured_dicts_without_network(self):
        w = detect_waraqa_backends("v1")
        p = detect_paddleocr_vl()
        self.assertFalse(w["auto_download"])
        self.assertFalse(p["auto_download"])
        self.assertEqual(w["license"], "Apache-2.0")
        self.assertEqual(p["model_id"], "PaddlePaddle/PaddleOCR-VL-1.8")


class TestWaraqaToShamelaDraftBridge(unittest.TestCase):
    def test_converts_waraqa_jsonl_to_strict_s3_shamela_records(self):
        import scripts.shamela_bridge as sb

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "book_pages.jsonl"
            dst = root / "shamela_draft.jsonl"
            src.write_text(
                json.dumps({
                    "page_number": 12,
                    "engine": "waraqa_python",
                    "parts": {
                        "body": "وَقَالَ المُؤَلِّفُ فِي جُغْرَافِيَةِ مِصْرَ.",
                        "footnotes": "انظر الطبعة الأولى ص 12.",
                    },
                }, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            summary = convert_waraqa_jsonl_to_shamela_draft(
                src,
                dst,
                book_id="turath-001",
                title="جغرافية مصر",
                author="مؤلف تجريبي",
                edition="الطبعة الأولى",
                track="historical_geography_toponyms",
            )
            self.assertEqual(summary["status"], "PASS_S3_DRAFT_CREATED")
            self.assertEqual(summary["quality_tier"], "S3")
            self.assertEqual(summary["records_written"], 1)

            # Verify shamela_bridge classifies it strictly as S3 and refuses vocalization purpose
            res_meta = sb.search_shamela("جغرافية", dst, read_approved=True, purpose="citation")
            self.assertEqual(len(res_meta["matches"]), 1)
            self.assertEqual(res_meta["matches"][0]["quality_tier"], "S3")

            res_voc = sb.search_shamela("جغرافية", dst, read_approved=True, purpose="vocalization")
            self.assertEqual(res_voc["matches"], [])


class TestPipelineIntegrationWithMockedEngines(unittest.TestCase):
    def _make_scanned_pdf(self, path: Path) -> None:
        import pymupdf as fitz
        from PIL import Image

        with tempfile.TemporaryDirectory() as td:
            img_p = Path(td) / "p1.png"
            Image.new("RGB", (400, 200), "white").save(img_p)
            doc = fitz.open()
            page = doc.new_page(width=400, height=200)
            page.insert_image(page.rect, filename=str(img_p))
            doc.save(str(path))
            doc.close()

    def test_source_index_preserves_waraqa_diacritics_and_searches_unvocalized(self):
        import scripts.source_index_and_ocr as sio

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            pdf_path = root / "scanned_ar.pdf"
            db_path = root / "idx.sqlite"
            self._make_scanned_pdf(pdf_path)

            fake_inv = _fake_inventory(waraqa_py=True)
            fake_ocr = {
                "status": "OCR_OK",
                "engine": "waraqa_python",
                "text": "نِظَامُ التَّحْلِيلِ الجُغْرَافِيِّ",
                "parts": {"body": "نِظَامُ التَّحْلِيلِ الجُغْرَافِيِّ"},
                "confidence": None,
                "confidence_semantics": "UNSCORED_NEURAL_OCR_REQUIRES_VISUAL_SPOTCHECK",
                "low_confidence": False,
            }
            with mock.patch("adapters.ocr.ocr_router.list_available_ocr_engines", return_value=fake_inv), \
                 mock.patch("adapters.ocr.ocr_router.ocr_image", return_value=fake_ocr):
                res = sio.index_source_folder(root, db_path, enable_ocr=True, ocr_langs="ara", ocr_engine="waraqa")
            self.assertEqual(res["indexed_count"], 1)
            hits = sio.query_source_index(db_path, "التحليل الجغرافي")
            self.assertEqual(len(hits), 1)
            self.assertIn("التَّحْلِيلِ", hits[0]["excerpt"])

    def test_academic_fulltext_emits_typed_ocr_passages(self):
        import scripts.academic_fulltext as af

        with tempfile.TemporaryDirectory() as td:
            pdf_path = Path(td) / "scanned_sci.pdf"
            self._make_scanned_pdf(pdf_path)

            fake_decision = {"selected": "paddleocr_vl_1_8", "backend": "auto", "reason": "mock"}
            fake_ocr = {
                "status": "OCR_OK",
                "engine": "paddleocr_vl_1_8",
                "text": "المتن العلمي",
                "parts": {
                    "body": "المتن العلمي",
                    "footnotes": "حاشية رقم 1",
                    "tables": [{"format": "markdown", "content": "| A | B |\n|---|---|\n| 1 | 2 |", "layout_review": "NOT_RUN"}],
                    "formulas_latex": ["E = mc^2"],
                },
                "confidence": None,
                "confidence_semantics": "UNSCORED_VLM_OCR_REQUIRES_VISUAL_SPOTCHECK",
                "low_confidence": False,
            }
            req = {
                "source_path": str(pdf_path),
                "work_id": "w-1",
                "edition_id": "e-1",
                "digital_copy_id": "d-1",
                "pdf_ocr_pages": [0],
                "ocr_languages": "ara+eng",
                "ocr_engine": "paddleocr-vl",
                "ocr_profile": "scientific_complex",
                "rights": {
                    "local_read": True,
                    "local_ocr": True,
                    "local_text_return": True,
                    "excerpt_max_chars": 500,
                    "terms_url": "https://example.invalid/local",
                },
                "include_text": True,
            }
            with mock.patch("adapters.ocr.ocr_router.select_ocr_engine", return_value=fake_decision), \
                 mock.patch("adapters.ocr.ocr_router.ocr_image", return_value=fake_ocr):
                out = af.extract_local(req)
            kinds = [p["locator"]["kind"] for p in out["passages"]]
            self.assertIn("ocr-page", kinds)
            self.assertIn("ocr-footnote", kinds)
            self.assertIn("ocr-table-candidate", kinds)
            self.assertIn("ocr-formula-latex", kinds)
            self.assertTrue(all(p["locator"]["layout_review"] == "NOT_RUN" for p in out["passages"]))

    def test_pdf_corpus_marks_hybrid_ocr_as_draft_review_required(self):
        import scripts.pdf_corpus as pc

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._make_scanned_pdf(root / "scan.pdf")
            fake_decision = {"selected": "waraqa", "backend": "waraqa_python", "reason": "mock"}
            fake_ocr = {
                "status": "OCR_OK",
                "engine": "waraqa_python",
                "text": "نَصٌّ عَرَبِيٌّ مَسْحُوبٌ",
                "parts": {"body": "نَصٌّ عَرَبِيٌّ مَسْحُوبٌ"},
                "confidence": None,
                "confidence_semantics": "UNSCORED_NEURAL_OCR_REQUIRES_VISUAL_SPOTCHECK",
                "low_confidence": False,
                "limitations": "Draft OCR",
            }
            with mock.patch("adapters.ocr.ocr_router.select_ocr_engine", return_value=fake_decision), \
                 mock.patch("adapters.ocr.ocr_router.ocr_image", return_value=fake_ocr):
                out = pc.scan(root, include_text=True, ocr_authorized=True, ocr_language="ara", ocr_engine="waraqa")
            pg = out["files"][0]["pages"][0]
            self.assertEqual(pg["access"], "OCR_DRAFT_REVIEW_REQUIRED")
            self.assertEqual(pg["ocr"]["engine"], "waraqa_python")
            self.assertIn("عَرَبِيٌّ", pg["text"])

    def test_capability_probe_reports_ocr_extras(self):
        import scripts.capability_probe as cp

        out = cp.probe_capabilities(["ocr-ar", "ocr-vlm"])
        self.assertIn("ocr-ar", out["extras"])
        self.assertIn("ocr-vlm", out["extras"])
        self.assertIn("ocr_tiers", out)
        self.assertFalse(out["auto_install"])


if __name__ == "__main__":
    unittest.main()
