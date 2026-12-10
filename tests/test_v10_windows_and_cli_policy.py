"""Local Windows/OS path security, NTFS junction, UNC, ACL, CLI policy, and AW-T002 tests."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.diacritization.operations import run_dia_operation
from scripts.translation.translation_memory import TranslationMemoryStore
from scripts.v10_local_policy import (
    require_output_directory,
    require_private_file,
    require_v10_cli_contract,
)


def _contract(in_paths=(), out_paths=(), *, write=True, run=True):
    allowed = ["read"]
    approvals = []
    perms = {"read_authorized_local": True, "write_local": False, "run": False}
    if run:
        allowed.append("run")
        approvals.append("run")
        perms["run"] = True
    if write:
        allowed.append("write")
        approvals.append("write")
        perms["write_local"] = True
    return {
        "allowed_actions": allowed,
        "forbidden_actions": [] if write else ["write"],
        "action_approvals": approvals,
        "permissions_v10": perms,
        "input_paths": [str(p) for p in in_paths],
        "output_paths_v10": [str(p) for p in out_paths],
        "project_id_v10": "PROJ-WIN-01",
        "translation_memory_consent_v10": True,
    }


class V10WindowsAndCliPolicyTests(unittest.TestCase):
    def test_unc_and_sibling_prefix_and_drive_case(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            allowed_dir = root / "out"
            sibling_dir = root / "out2"
            allowed_dir.mkdir()
            sibling_dir.mkdir()
            snap = root / "tm.json"
            c = _contract(in_paths=[snap], out_paths=[allowed_dir, snap])

            # UNC paths strictly forbidden
            for bad in (r"\\localhost\C$\Windows\win.ini", "//server/share/tm.json"):
                with self.assertRaisesRegex(ValueError, "UNC"):
                    require_private_file(c, bad, "write")
                with self.assertRaisesRegex(ValueError, "UNC"):
                    require_output_directory(c, bad)

            # Sibling prefix 'out2' must never match 'out'
            with self.assertRaisesRegex(ValueError, "outside task contract"):
                require_output_directory(c, sibling_dir)
            require_output_directory(c, allowed_dir)

            # Windows drive-letter case difference should not falsely reject legitimate paths
            if sys.platform == "win32":
                lower_drive = str(snap)[0].lower() + str(snap)[1:]
                res = require_private_file(c, lower_drive, "write")
                self.assertEqual(os.path.normcase(str(res)), os.path.normcase(str(snap)))

    def test_windows_ntfs_junction_or_posix_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            real_dir = root / "real_target"
            real_dir.mkdir()
            link_dir = root / "link_target"
            if sys.platform == "win32":
                import _winapi
                _winapi.CreateJunction(str(real_dir), str(link_dir))
            else:
                os.symlink(real_dir, link_dir)

            try:
                file_via_link = link_dir / "snap.json"
                c = _contract(in_paths=[file_via_link], out_paths=[link_dir, file_via_link])
                with self.assertRaisesRegex(ValueError, "Symlink or junction"):
                    require_private_file(c, file_via_link, "write")
                with self.assertRaisesRegex(ValueError, "Symlink or junction"):
                    require_output_directory(c, link_dir)
                with self.assertRaisesRegex(ValueError, "Symlink or junction"):
                    require_v10_cli_contract(c, actions=("read", "run"), read_paths=(link_dir,))
            finally:
                if link_dir.exists() or link_dir.is_symlink():
                    try:
                        link_dir.rmdir() if sys.platform == "win32" else link_dir.unlink()
                    except OSError:
                        pass

    def test_persistent_tm_exclusive_creation_prevents_overwrite_race(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            dest = root / "snapshot.json"
            c = _contract(in_paths=[dest], out_paths=[dest])
            tm = TranslationMemoryStore(contract=c)
            tm.add_unit("PROJ-WIN-01", "en-ar", "Aquifer", "خزان جوفي")
            saved = tm.save(dest)
            self.assertEqual(saved["status"], "NEW_LOCAL_SNAPSHOT")
            before = dest.read_bytes()
            # Second save to same path MUST fail closed without modifying bytes
            with self.assertRaises(ValueError):
                tm.save(dest)
            self.assertEqual(dest.read_bytes(), before)

    def test_direct_python_document_clis_enforce_opt_in_v10_contract(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            src_dir = root / "allowed_src"
            other_dir = root / "denied_src"
            src_dir.mkdir()
            other_dir.mkdir()
            (src_dir / "note.txt").write_text("Synthetic hydrology note 12.5 mm.\n", encoding="utf-8")
            (other_dir / "secret.txt").write_text("Unapproved folder.\n", encoding="utf-8")

            # 1. research_source_folder.py with --v10-contract
            c_read = root / "c_read.json"
            c_read.write_text(json.dumps(_contract(in_paths=[src_dir], write=False)), encoding="utf-8")
            ok_run = subprocess.run(
                [sys.executable, "-B", str(ROOT / "scripts/research_source_folder.py"), str(src_dir), "--v10-contract", str(c_read)],
                capture_output=True, text=True, encoding="utf-8", check=False,
            )
            self.assertEqual(ok_run.returncode, 0, ok_run.stderr)
            bad_run = subprocess.run(
                [sys.executable, "-B", str(ROOT / "scripts/research_source_folder.py"), str(other_dir), "--v10-contract", str(c_read)],
                capture_output=True, text=True, encoding="utf-8", check=False,
            )
            self.assertNotEqual(bad_run.returncode, 0)

            # 2. advisory_paragraphs.py with write-denied V10 contract vs write-allowed V10 contract
            sel_json = root / "selected.json"
            sel_json.write_text(json.dumps([{
                "id": "ISS-1", "order": 0, "category": "spelling", "direction": "rtl",
                "original": "هذا نص اختبارى 2026.", "replacement": "هذا نص اختباري 2026."
            }], ensure_ascii=False), encoding="utf-8")
            out_html = root / "corrected.html"
            c_no_write = root / "c_nowrite.json"
            c_no_write.write_text(json.dumps(_contract(in_paths=[sel_json], out_paths=[out_html], write=False)), encoding="utf-8")
            deny_para = subprocess.run(
                [sys.executable, "-B", str(ROOT / "scripts/advisory_paragraphs.py"), str(sel_json), str(out_html), "--v10-contract", str(c_no_write)],
                capture_output=True, text=True, encoding="utf-8", check=False,
            )
            self.assertNotEqual(deny_para.returncode, 0)
            self.assertFalse(out_html.exists())

            c_write = root / "c_write.json"
            c_write.write_text(json.dumps(_contract(in_paths=[sel_json], out_paths=[out_html], write=True)), encoding="utf-8")
            allow_para = subprocess.run(
                [sys.executable, "-B", str(ROOT / "scripts/advisory_paragraphs.py"), str(sel_json), str(out_html), "--v10-contract", str(c_write)],
                capture_output=True, text=True, encoding="utf-8", check=False,
            )
            self.assertEqual(allow_para.returncode, 0, allow_para.stderr)
            self.assertTrue(out_html.exists())

            # 3. unified_docx_review.py stdin audit with V10 run-denied contract
            c_no_run = root / "c_norun.json"
            c_no_run.write_text(json.dumps(_contract(run=False, write=False)), encoding="utf-8")
            deny_rev = subprocess.run(
                [sys.executable, "-B", str(ROOT / "scripts/unified_docx_review.py"), "-", "--v10-contract", str(c_no_run)],
                input="هذا نص اختبارى.", capture_output=True, text=True, encoding="utf-8", check=False,
            )
            self.assertNotEqual(deny_rev.returncode, 0)

    def test_aw_t002_diacritization_only_preserves_base_letters_and_repeated_protected_spans(self):
        # AW-T002: missing dot ('مدينه' instead of 'مدينة') must NOT have base letter altered during DIA-only,
        # and repeated protected tokens (EPSG:4326, DOI, numbers) must keep exact occurrence counts.
        text = "في مدينه القاهرة عند EPSG:4326 وEPSG:4326 ومعامل 10.1038/nature12373 بنسبة 45.2%."
        res = run_dia_operation(text, {
            "operation": "ADD",
            "mode": "D1",
            "protected_spans": ["EPSG:4326", "10.1038/nature12373", "45.2%"],
            "external_services_allowed": False,
        })
        out = res.get("output_text", "")
        # Strip Arabic diacritics U+064B..U+065F, U+0670 and compare base letters identically!
        import re
        stripped_in = re.sub(r"[\u064b-\u065f\u0670]", "", text)
        stripped_out = re.sub(r"[\u064b-\u065f\u0670]", "", out)
        self.assertEqual(stripped_out, stripped_in)
        self.assertEqual(out.count("EPSG:4326"), 2)
        self.assertEqual(out.count("10.1038/nature12373"), 1)
        self.assertEqual(out.count("45.2%"), 1)


if __name__ == "__main__":
    unittest.main()
