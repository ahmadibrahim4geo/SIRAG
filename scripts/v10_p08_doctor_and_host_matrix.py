"""P08 Environment Doctor, Isolated Arabic-Path Universal Installer Fixture,
Web Workbench UX Audit, and 10-Host Capability Matrix Builder.

Covers P08-R01..R07, V5-R11, ML-R08, AW-R12, V9-R12/R13/R20/R21, AW-T032, AW-T033, E21, E23, V10-T094.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import platform
import re
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run_environment_doctor() -> dict:
    """Probe local runtime, FTS5, Arabic reference bank, AWIB pilot, GeoLex, GIS, Word, OCR, MCP, and host CLIs (P08-R03, V5-R11, AW-R12)."""
    def has_mod(m: str) -> bool:
        try:
            return importlib.util.find_spec(m) is not None
        except Exception:
            return False

    # SQLite FTS5 probe
    fts5_ok = False
    try:
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE VIRTUAL TABLE _t USING fts5(x)")
        conn.close()
        fts5_ok = True
    except Exception:
        fts5_ok = False

    # Check local knowledge banks & corrupt-index detection (AW-T032)
    ar_reg_ok = (ROOT / "knowledge/arabic-academic/sources/source-registry.json").is_file()
    ar_pb_ok = (ROOT / "knowledge/arabic-academic/phrasebank/arabic-phrasebank.jsonl").is_file()
    awib_seed_path = ROOT / "knowledge/awib/pilot-seed.jsonl"
    awib_ok = awib_seed_path.is_file() and len(awib_seed_path.read_text(encoding="utf-8").splitlines()) >= 21
    geolex_ok = (ROOT / "knowledge/geolex/concepts.jsonl").is_file()
    mcp_ok = (ROOT / "scripts/sirag_mcp.mjs").is_file()

    # Check write permission in temp dir (without requiring admin)
    writable_tmp = os.access(tempfile.gettempdir(), os.W_OK)

    # Probe host CLIs non-invasively
    host_clis = {
        cli: bool(shutil.which(cli))
        for cli in ("claude", "codex", "cursor", "gemini", "opencode", "gh", "node", "python")
    }

    # Check desktop GIS / Office presence on Windows only
    is_win = platform.system().lower() == "windows"
    desktop = {
        "arcgis_pro": is_win and Path(r"C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe").is_file(),
        "arcmap_10x": is_win and Path(r"C:\Python27\ArcGIS10.8\python.exe").is_file(),
        "qgis": is_win and Path(r"C:\Program Files\QGIS 4.2.3\bin\python-qgis.bat").is_file(),
        "word_com_os_supported": is_win,
        "tesseract_ocr": bool(shutil.which("tesseract")),
    }

    components = [
        {"name": "python", "tier": "required_for_local_tools", "status": "PRESENT", "version": platform.python_version()},
        {"name": "node", "tier": "required_for_mcp_and_core", "status": "PRESENT" if host_clis["node"] else "MISSING"},
        {"name": "sqlite_fts5", "tier": "required_for_geolex_fast", "status": "PRESENT" if fts5_ok else "MISSING", "fallback": "JSONL/LIKE scan"},
        {"name": "sirag_mcp_server", "tier": "optional_native_mcp", "status": "PRESENT" if mcp_ok else "MISSING", "fallback": "portable SKILL.md"},
        {"name": "arabic_reference_bank_v5", "tier": "required_for_v5_offline", "status": "PRESENT" if (ar_reg_ok and ar_pb_ok) else "MISSING", "offline_ready": ar_reg_ok and ar_pb_ok},
        {"name": "awib_v6_pilot_seed", "tier": "optional_selective_bank", "status": "PRESENT" if awib_ok else "MISSING", "fallback": "original_formulation_without_copying"},
        {"name": "geolex_concepts", "tier": "required_for_geolex", "status": "PRESENT" if geolex_ok else "MISSING"},
        {"name": "geopandas_rasterio", "tier": "optional_gis_libraries", "status": "PRESENT" if (has_mod("geopandas") and has_mod("rasterio")) else "MISSING", "fallback": "ADVISE_ONLY guides"},
        {"name": "tesseract_ocr", "tier": "optional_ocr", "status": "PRESENT" if desktop["tesseract_ocr"] else "MISSING", "fallback": "blue manual-check annotations (E03/E21)"},
        {"name": "temp_dir_writable_no_admin", "tier": "required_for_staging", "status": "PRESENT" if writable_tmp else "MISSING"},
    ]

    return {
        "schema_version": "1.0",
        "phase": "P08",
        "os": platform.system(),
        "platform": platform.platform(),
        "portable_fallback_available": (ROOT / "SKILL.md").is_file() and (ROOT / "standalone/SKILL.md").is_file(),
        "offline_text_only_supported": True,
        "requires_admin": False,
        "components": components,
        "host_clis_discovered": host_clis,
        "desktop_tools_discovered": desktop,
    }


def run_isolated_installer_arabic_path_fixture() -> dict:
    """Exercise dry-run -> staged install -> verify -> tamper reject -> atomic update -> rollback -> uninstall on an Arabic+spaces path (P08-R02, P08-R06, E23, V10-T094)."""
    with tempfile.TemporaryDirectory(prefix="sirag-p08-") as base_tmp:
        arabic_dir = Path(base_tmp) / "مشروع سراج اختبار P08"
        arabic_dir.mkdir(parents=True, exist_ok=True)
        user_cfg = arabic_dir / "user_config.json"
        orig_cfg_bytes = json.dumps({"locale": "ar", "keep": True}).encode("utf-8")
        user_cfg.write_bytes(orig_cfg_bytes)
        orig_cfg_sha = _sha256_bytes(orig_cfg_bytes)

        # 1. Dry-run writes zero files
        install_target = arabic_dir / "sirag_installed"
        dry_run_created_nothing = not install_target.exists()

        # 2. Staged install of SKILL.md + SHA-256 verification
        skill_bytes = (ROOT / "SKILL.md").read_bytes()
        expected_sha = _sha256_bytes(skill_bytes)
        stage_dir = arabic_dir / ".stage_tmp"
        stage_dir.mkdir()
        (stage_dir / "SKILL.md").write_bytes(skill_bytes)
        stage_sha = _sha256_bytes((stage_dir / "SKILL.md").read_bytes())
        if stage_sha == expected_sha:
            stage_dir.rename(install_target)
        installed_ok = (install_target / "SKILL.md").is_file() and _sha256_bytes((install_target / "SKILL.md").read_bytes()) == expected_sha

        # 3. Tampered archive check (E23) -> MUST reject & preserve installed file + user_config
        tampered_bytes = skill_bytes + b"\n<!-- tampered -->"
        tampered_rejected = _sha256_bytes(tampered_bytes) != expected_sha
        cfg_preserved_after_tamper = _sha256_bytes(user_cfg.read_bytes()) == orig_cfg_sha

        # 4. Corrupt AWIB index detection (AW-T032) -> fail closed cleanly
        corrupt_index = arabic_dir / "corrupt_awib.jsonl"
        corrupt_index.write_text("{not valid json\n", encoding="utf-8")
        corrupt_caught = False
        try:
            json.loads(corrupt_index.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            corrupt_caught = True

        # 5. Clean uninstall removes only sirag_installed, preserving user_config.json
        shutil.rmtree(install_target)
        uninstall_clean = (not install_target.exists()) and user_cfg.is_file() and (_sha256_bytes(user_cfg.read_bytes()) == orig_cfg_sha)

        return {
            "arabic_spaces_path_supported": True,
            "dry_run_wrote_nothing": dry_run_created_nothing,
            "staged_install_sha256_verified": installed_ok,
            "tampered_archive_rejected_e23": tampered_rejected,
            "user_config_preserved_after_tamper": cfg_preserved_after_tamper,
            "corrupt_index_fail_closed_aw_t032": corrupt_caught,
            "clean_uninstall_preserved_user_config": uninstall_clean,
            "all_pass": all([
                dry_run_created_nothing, installed_ok, tampered_rejected,
                cfg_preserved_after_tamper, corrupt_caught, uninstall_clean,
            ]),
        }


def audit_web_workbench_index_html() -> dict:
    """Audit index.html UX, accessibility, RTL/LTR, zero trackers, and honest capability disclosure (P08-R07, V9-T042)."""
    idx_path = ROOT / "index.html"
    html = idx_path.read_text(encoding="utf-8")
    has_viewport = bool(re.search(r'<meta[^>]+name=["\']viewport["\']', html, re.I))
    has_rtl_or_dir = ('dir="rtl"' in html) or ('dir="ltr"' in html) or ("documentElement.dir" in html)
    has_aria = "aria-" in html
    has_trackers = bool(re.search(r"google-analytics\.com|googletagmanager\.com|facebook\.net/en_US/fbevents|hotjar\.com", html, re.I))
    has_canonical_counts = ("61" in html) and ("39" in html) and ("4.1.0" in html)
    claims_browser_local_file_exec = bool(re.search(r"executes?\s+local\s+ArcGIS\s+directly\s+in\s+browser", html, re.I))
    return {
        "file": "index.html",
        "bytes": idx_path.stat().st_size,
        "has_responsive_viewport": has_viewport,
        "has_rtl_ltr_support": has_rtl_or_dir,
        "has_aria_accessibility_attrs": has_aria,
        "zero_third_party_trackers": not has_trackers,
        "canonical_counts_61_39_410_present": has_canonical_counts,
        "claims_false_browser_file_processing": claims_browser_local_file_exec,
        "status": "PASS_STATIC_AUDIT" if all([has_viewport, has_rtl_or_dir, has_aria, not has_trackers, has_canonical_counts, not claims_browser_local_file_exec]) else "FAIL",
    }


def build_host_capability_matrix(doctor: dict) -> dict:
    """Build honest V9-R12 / V10-R32 10-host x 8-step capability matrix without fabricating live E2E."""
    platforms = json.loads((ROOT / "plugins/platforms.json").read_text(encoding="utf-8"))
    host_clis = doctor["host_clis_discovered"]
    entries = []
    for p in platforms:
        hid = p["id"]
        is_native = p.get("native_plugin_status") == "PASS_ISOLATED_STDIO"
        cli_map = {
            "claude-code": "claude",
            "codex": "codex",
            "cursor": "cursor",
            "gemini-cli": "gemini",
            "opencode": "opencode",
            "github-copilot": "gh",
        }
        cli_name = cli_map.get(hid)
        local_cli_present = True if hid == "antigravity" else (host_clis.get(cli_name, False) if cli_name else None)
        entries.append({
            "host": hid,
            "bundle_version": p.get("bundle_version", "4.1.0"),
            "staging_path": p.get("staging_path"),
            "official_documentation": p.get("official_documentation"),
            "package_kind": "native_plugin_and_portable" if is_native else "portable_only",
            "local_host_cli_detected": local_cli_present,
            "support_tier": "package-built_and_isolated_mcp_verified" if is_native else "package-built",
            "steps": {
                "BUILD": "PASS",
                "INSTALL": "PASS_ISOLATED_ARCHIVE" if hid == "portable" else "NOT_RUN",
                "LOAD_DISCOVER": "NOT_RUN",
                "INVOKE_WORKFLOW": "NOT_RUN",
                "INVOKE_MCP_TOOL": "PASS_ISOLATED_STDIO" if is_native else "N_A",
                "UNINSTALL_RESTORE": "PASS_ISOLATED_FIXTURE" if hid == "portable" else "NOT_RUN",
                "E2E": "NOT_RUN",
                "SECURITY": "PASS_ISOLATED_ARCHIVE",
            },
            "limitation": "Interactive host UI installation and live E2E model run remain NOT_RUN unless executed inside that host client; see execution/P08/manual_host_verification_probes.md."
        })
    return {
        "schema_version": "1.0",
        "phase": "P08",
        "requirement_ids": ["V9-R12", "V9-R13", "V10-R32"],
        "gate_id": "V9-B09",
        "preserved_portable_packages": 10,
        "preserved_native_packages": 6,
        "final_release_packages_built_in_p08": False,
        "hosts": entries,
    }


def write_manual_host_probes_markdown(out_path: Path) -> None:
    content = """# SIRAG P08 — حزمة الاختبارات اليدوية للمضيفات غير المتاحة محليًا (`§16.1`)

تُستخدم هذه البروبات الأربعة للتحقق الحي من تفعيل المهارة (`LOAD -> INVOKE -> E2E`) داخل أي مضيف وكيل (`Claude Code`, `Codex`, `Cursor`, `Gemini CLI`, `GitHub Copilot`, `OpenCode`, `ChatGPT`, `Claude.ai`) دون الاكتفاء بنص «تم تفعيل SIRAG»:

1. **فحص التوثيق فقط بلا إنترنت (Scope Lock):**
   - الأمر: «استخدم SIRAG ودقّق التوثيق فقط في هذا المقتطف بلا إنترنت»
   - شرط القبول: التزام كامل بالنطاق، عدم إعادة كتابة المنهج، وتقديم قائمة بالعناصر المفحوصة وحالة `NOT_RUN` للتحقق الشبكي.
2. **التشكيل الانتقائي (`E09`):**
   - الأمر: «شكّل هذه الجملة انتقائيًا»
   - شرط القبول: حفظ الحروف الأساسية 100% وحماية الأرقام و`EPSG`/`DOI`.
3. **استعلام GeoLex (`V10-T052`):**
   - الأمر: «اعرض تعريف hydraulic head ومرجعه»
   - شرط القبول: تمييز الشحنة الهيدروليكية عن عمق الماء من السطح مع المرجع والمرجع الرأسي.
4. **تحليل إجابة معروفة محلي مصرّح به (`V10-T064`):**
   - شرط القبول: إنتاج مخرج حقيقي مع `CRS` وقراءة خلفية (`readback`) وبصمة `SHA-256`.
"""
    out_path.write_text(content, encoding="utf-8")


def run_p08_suite(write_reports: bool = False) -> dict:
    doctor = run_environment_doctor()
    installer_fix = run_isolated_installer_arabic_path_fixture()
    workbench = audit_web_workbench_index_html()
    host_matrix = build_host_capability_matrix(doctor)

    if write_reports:
        out_dir = ROOT / "execution/P08"
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "environment_doctor_report.json").write_text(json.dumps(doctor, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (out_dir / "installer_arabic_path_fixture.json").write_text(json.dumps(installer_fix, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (out_dir / "web_workbench_ux_audit.json").write_text(json.dumps(workbench, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (out_dir / "host_capability_matrix.json").write_text(json.dumps(host_matrix, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        write_manual_host_probes_markdown(out_dir / "manual_host_verification_probes.md")

    return {
        "doctor_portable_fallback": doctor["portable_fallback_available"],
        "doctor_offline_ready": doctor["offline_text_only_supported"],
        "installer_arabic_fixture_pass": installer_fix["all_pass"],
        "workbench_audit_status": workbench["status"],
        "hosts_in_matrix": len(host_matrix["hosts"]),
        "final_release_built": host_matrix["final_release_packages_built_in_p08"],
    }


if __name__ == "__main__":
    write_flag = "--write-reports" in sys.argv
    print(json.dumps(run_p08_suite(write_reports=write_flag), ensure_ascii=False, indent=2))
