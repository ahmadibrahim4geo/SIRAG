"""Offline tests for DOCX Researcher-Owned Visual Placeholders, 4-tier Visual Disclosure, and Licensed Media Discovery."""
from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import scripts.create_academic_docx as cad
import scripts.licensed_media_discovery as lmd


class TestDocxVisualPlaceholdersAndTiers(unittest.TestCase):
    def test_creates_docx_with_researcher_placeholder_and_ai_tier_disclosure(self):
        import json
        from PIL import Image

        profile = json.loads((ROOT / "templates/academic-documents/profiles.json").read_text(encoding="utf-8"))["sirag-ar-standard"]
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            img_path = root / "concept.png"
            Image.new("RGB", (300, 180), "white").save(img_path)
            img_sha = hashlib.sha256(img_path.read_bytes()).hexdigest()
            out_docx = root / "research_with_placeholder.docx"

            cfg = {
                "creation_approved": True,
                "content_approved": True,
                "profile": profile,
                "document_type": "research-paper",
                "title": "دراسة تجريبية للبصريات التعاونية",
                "locale": "ar-EG",
                "direction": "rtl",
                "lists": ["contents", "maps", "figures"],
                "expected_outline": [
                    {"id": "sec-1", "title": "منطقة الدراسة والبصريات", "level": 1},
                ],
                "source_ids": ["S1"],
                "approved_assets": [{"id": "IMG-1", "path": str(img_path), "sha256": img_sha}],
                "sections": [
                    {
                        "id": "sec-1",
                        "status": "COMPLETE",
                        "content_reviewed": True,
                        "source_ids": ["S1"],
                        "blocks": [
                            {"kind": "paragraph", "direction": "rtl", "text": "توضح الخريطة التالية حدود منطقة الدراسة كما أعدّها الباحث."},
                            {"kind": "cross_reference", "target": "MAP-01", "mode": "number", "direction": "rtl", "prefix": "انظر خريطة (", "suffix": ")."},
                            {
                                "kind": "visual_placeholder",
                                "id": "MAP-01",
                                "visual_kind": "map",
                                "caption": "خريطة حدود منطقة الدراسة والمحاور الرئيسية",
                                "suggested_specs": "إسقاط UTM Zone 36N، مقياس 1:250,000، طبقات الحدود والطرق",
                                "source": "إعداد الباحث بالاعتماد على حدود CAPMAS 2025",
                            },
                            {
                                "kind": "figure",
                                "id": "FIG-01",
                                "asset_id": "IMG-1",
                                "width_cm": 10,
                                "visual_tier": "AI_CONCEPTUAL_ILLUSTRATION",
                                "caption": "مخطط مفاهيمي لدورة التبخر والتغذية الجوفية",
                                "source": "توليد توضيحي مفاهيمي بإشراف الباحث",
                            },
                        ],
                    }
                ],
            }
            res = cad.create_document(out_docx, cfg)
            self.assertEqual(res["status"], "PARTIAL")
            self.assertTrue(out_docx.is_file())

            with zipfile.ZipFile(out_docx) as z:
                doc_xml = z.read("word/document.xml").decode("utf-8")
            self.assertIn("موضع محجوز", doc_xml)
            self.assertIn("خريطة حدود منطقة الدراسة والمحاور الرئيسية", doc_xml)
            self.assertIn("UTM Zone 36N", doc_xml)
            self.assertIn("SEQ Map", doc_xml)
            self.assertIn("رسم توضيحي مفاهيمي مول", doc_xml)


class TestLicensedMediaDiscoveryOffline(unittest.TestCase):
    def test_denies_network_by_default(self):
        res = lmd.search_licensed_media("Nile Delta satellite", approve_network=False)
        self.assertEqual(res["status"], "BLOCKED_NETWORK_DENY")
        self.assertEqual(res["results"], [])

    def test_filters_open_licenses_and_blocks_all_rights_reserved(self):
        self.assertTrue(lmd.is_open_license("CC BY-SA 4.0"))
        self.assertTrue(lmd.is_open_license("Public domain"))
        self.assertTrue(lmd.is_open_license("CC0"))
        self.assertFalse(lmd.is_open_license("All rights reserved"))
        self.assertFalse(lmd.is_open_license("CC BY-NC-ND 4.0"))
        self.assertFalse(lmd.is_open_license(""))

    def test_parses_wikimedia_and_nasa_payloads_cleanly(self):
        wm_payload = {
            "query": {
                "pages": {
                    "1": {
                        "title": "File:Nile_Delta_ISS.jpg",
                        "imageinfo": [{
                            "mime": "image/jpeg",
                            "url": "https://upload.wikimedia.org/wikipedia/commons/a/a1/Nile_Delta_ISS.jpg",
                            "descriptionurl": "https://commons.wikimedia.org/wiki/File:Nile_Delta_ISS.jpg",
                            "width": 1200,
                            "height": 800,
                            "extmetadata": {
                                "LicenseShortName": {"value": "Public domain"},
                                "Artist": {"value": "<a>NASA Crew</a>"},
                            },
                        }],
                    },
                    "2": {
                        "title": "File:Restricted.jpg",
                        "imageinfo": [{
                            "mime": "image/jpeg",
                            "url": "https://upload.wikimedia.org/wikipedia/commons/b/b2/Restricted.jpg",
                            "extmetadata": {"LicenseShortName": {"value": "All rights reserved"}},
                        }],
                    },
                }
            }
        }
        wm_items = lmd.parse_wikimedia_response(wm_payload)
        self.assertEqual(len(wm_items), 1)
        self.assertEqual(wm_items[0]["visual_tier"], "LICENSED_PHOTO")
        self.assertIn("Wikimedia Commons", wm_items[0]["attribution"])

        nasa_payload = {
            "collection": {
                "items": [{
                    "data": [{"media_type": "image", "nasa_id": "PIA01234", "title": "Sinai Peninsula", "center": "JPL"}],
                    "links": [{"rel": "preview", "href": "https://images-assets.nasa.gov/image/PIA01234/PIA01234~thumb.jpg"}],
                }]
            }
        }
        nasa_items = lmd.parse_nasa_response(nasa_payload)
        self.assertEqual(len(nasa_items), 1)
        self.assertEqual(nasa_items[0]["license"], "Public Domain (NASA)")


if __name__ == "__main__":
    unittest.main()
