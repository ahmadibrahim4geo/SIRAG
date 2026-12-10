"""Unit tests for scripts/external_resource_registry.py (security, offline, checksums, archives, Git)."""
from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
import urllib.error
import zipfile
from pathlib import Path

from scripts import external_resource_registry as reg


class _FakeResponse:
    def __init__(self, body: bytes, final_url: str):
        self._buf = io.BytesIO(body)
        self._final_url = final_url

    def read(self, n: int = -1) -> bytes:
        return self._buf.read(n)

    def geturl(self) -> str:
        return self._final_url

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class ExternalResourceRegistryTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="sirag_reg_test_")
        self.cache_root = Path(self._tmp.name) / "cache"
        self.cache_root.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_refuses_cache_inside_repo(self) -> None:
        repo_root = reg.find_repo_root()
        self.assertIsNotNone(repo_root)
        with self.assertRaises(PermissionError):
            reg.assert_outside_repo(repo_root / "execution" / "forbidden_cache")

    def test_offline_and_missing_allow_network_blocked(self) -> None:
        dest = self.cache_root / "sample.txt"
        with self.assertRaises(PermissionError):
            reg.fetch_url_safely("https://example.org/data.txt", dest, allow_network=False)
        with self.assertRaises(PermissionError):
            reg.fetch_url_safely("https://example.org/data.txt", dest, allow_network=True, offline=True)

    def test_http_non_https_and_untrusted_redirect_blocked(self) -> None:
        dest = self.cache_root / "sample.txt"
        with self.assertRaises(ValueError):
            reg.fetch_url_safely("http://example.org/data.txt", dest, allow_network=True)

        def _redirect_evil(req, timeout=60):
            return _FakeResponse(b"ok", "https://evil-mirror.invalid/payload.txt")

        with self.assertRaises(PermissionError):
            reg.fetch_url_safely(
                "https://github.com/org/repo/file.txt",
                dest,
                allowed_hosts=["github.com", "raw.githubusercontent.com"],
                allow_network=True,
                opener=_redirect_evil,
            )

    def test_http_401_403_429_failures(self) -> None:
        dest = self.cache_root / "gated.txt"
        for code in (401, 403):
            def _opener(req, timeout=60, c=code):
                raise urllib.error.HTTPError(req.full_url, c, "Denied", hdrs=None, fp=None)

            with self.assertRaises(PermissionError):
                reg.fetch_url_safely("https://huggingface.co/datasets/x", dest, allow_network=True, opener=_opener)

        def _rate_limit(req, timeout=60):
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", hdrs=None, fp=None)

        with self.assertRaises(RuntimeError):
            reg.fetch_url_safely("https://example.org/data.txt", dest, allow_network=True, retries=1, opener=_rate_limit)

    def test_html_error_page_and_git_lfs_pointer_rejected(self) -> None:
        dest = self.cache_root / "corpus.txt"

        def _html(req, timeout=60):
            return _FakeResponse(b"<!DOCTYPE html><html><title>404 Not Found</title></html>", req.full_url)

        with self.assertRaises(ValueError):
            reg.fetch_url_safely("https://raw.githubusercontent.com/a/b/c.txt", dest, allow_network=True, opener=_html)

        def _lfs(req, timeout=60):
            return _FakeResponse(
                b"version https://git-lfs.github.com/spec/v1\noid sha256:0000\nsize 12345\n",
                req.full_url,
            )

        with self.assertRaises(ValueError):
            reg.fetch_url_safely("https://raw.githubusercontent.com/a/b/c.txt", dest, allow_network=True, opener=_lfs)

    def test_missing_license_and_sha_corruption_caught(self) -> None:
        src = Path(self._tmp.name) / "corpus.txt"
        src.write_text("1|1|sample\n", encoding="utf-8")

        with self.assertRaises(ValueError):
            reg.register_resource(
                resource_id="bad_no_license",
                file_path=src,
                canonical_url="https://example.org/corpus",
                license_id="",
                cache_root=self.cache_root,
            )

        entry = reg.register_resource(
            resource_id="good_res",
            file_path=src,
            canonical_url="https://example.org/corpus",
            license_id="CC-BY-4.0",
            purpose="unit test",
            wp="WP-TEST",
            cache_root=self.cache_root,
        )
        self.assertEqual(reg.verify_registry(self.cache_root)["status"], "PASS")
        # Tamper with cached file and confirm corruption is detected
        Path(entry["cache_path"]).write_text("TAMPERED", encoding="utf-8")
        rep = reg.verify_registry(self.cache_root)
        self.assertEqual(rep["status"], "FAIL")
        self.assertIn("SHA-256 mismatch", rep["results"][0]["errors"][0])

    def test_archive_traversal_executable_and_zip_bomb_blocked(self) -> None:
        out_dir = self.cache_root / "extracted"

        # 1. Path traversal
        z_trav = Path(self._tmp.name) / "traversal.zip"
        with zipfile.ZipFile(z_trav, "w") as zf:
            zf.writestr("../escape.txt", "boom")
        with self.assertRaises(ValueError):
            reg.safe_extract_archive(z_trav, out_dir)

        # 2. Untrusted executable in data archive
        z_exe = Path(self._tmp.name) / "exe.zip"
        with zipfile.ZipFile(z_exe, "w") as zf:
            zf.writestr("nested/payload.exe", "MZfake")
        with self.assertRaises(PermissionError):
            reg.safe_extract_archive(z_exe, out_dir)

        # 3. High-ratio zip bomb
        z_bomb = Path(self._tmp.name) / "bomb.zip"
        with zipfile.ZipFile(z_bomb, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("zeros.txt", b"\x00" * (2 * 1024 * 1024))
        with self.assertRaises(ValueError):
            reg.safe_extract_archive(z_bomb, out_dir, max_ratio=50.0)

        # 4. Clean archive succeeds
        z_ok = Path(self._tmp.name) / "clean.zip"
        with zipfile.ZipFile(z_ok, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("data/valid.txt", "hello world")
        extracted = reg.safe_extract_archive(z_ok, out_dir)
        self.assertEqual(extracted, ["data/valid.txt"])

    def test_git_discovery_runs_cleanly(self) -> None:
        info = reg.discover_git()
        self.assertIn(info["status"], {"DISCOVERED", "NOT_FOUND"})
        if info["status"] == "DISCOVERED":
            self.assertTrue(Path(info["selected"]).is_file())
            self.assertIsNotNone(info["head_commit"])


if __name__ == "__main__":
    unittest.main()
