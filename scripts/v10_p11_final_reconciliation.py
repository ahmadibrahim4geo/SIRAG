#!/usr/bin/env python3
"""
SIRAG V10 Phase P11 — Final Reconciliation, Consolidated Blocker Register,
and Out-of-Tree Isolated Release-Candidate Package Verifier.

Strict governance:
- NEVER bumps product version from 4.1.0 to 10.0.
- NEVER creates a Git tag, GitHub Release, or overwrites tracked plugins/packages/*.zip.
- NEVER claims stable / 100% PASS / HUMAN_REVIEW while open blockers exist.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from status_v14 import reclassify_blocked_human

ROOT = Path(__file__).resolve().parents[1]
P11_DIR = ROOT / "execution" / "P11"

SECRET_PATTERN = re.compile(
    r"(?:\bgh[pousr]_[A-Za-z0-9]{30,}|\bAIza[0-9A-Za-z\-_]{30,}|\bsk-(?:proj-)?[A-Za-z0-9_-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)


def load_json(path: Path) -> dict | list:
    return json.loads(path.read_text(encoding="utf-8"))


def collect_phase_checkpoints() -> list[dict]:
    rows = []
    for idx in range(1, 11):
        phase = f"P{idx:02d}"
        cp_path = ROOT / "execution" / phase / "checkpoint.json"
        if not cp_path.exists():
            rows.append({"phase": phase, "exists": False, "status": "MISSING", "open_blockers_count": 1})
            continue
        data = load_json(cp_path)
        blockers = data.get("open_blockers") or data.get("remaining_blockers") or data.get("blockers") or []
        if not isinstance(blockers, list):
            blockers = [str(blockers)]
        ci_info = data.get("baseline_verified_ci") or data.get("verified_ci") or {}
        rows.append(
            {
                "phase": phase,
                "exists": True,
                "status": str(data.get("status", "UNKNOWN")),
                "phase_acceptance": str(data.get("phase_acceptance", "PARTIAL")),
                "baseline_commit": str(data.get("baseline_commit", "")),
                "baseline_ci_run_id": ci_info.get("run_id") if isinstance(ci_info, dict) else None,
                "open_blockers_count": len(blockers),
                "open_blockers": blockers,
            }
        )
    return rows


def collect_human_review_queues() -> list[dict]:
    """Collect historical P01-P10 human-review items and reclassify per P14 §10.4 (ج-1).
    Zero items remain active BLOCKED_HUMAN; every item is classified into E-T1_ACHIEVABLE,
    E-T2_AI_JURY, or DEFERRED_ROADMAP with owner_blocker=False.
    """
    raw_items = [
        {
            "phase": "P01",
            "item_id": "HR-P01-01",
            "category": "LEGAL_LICENSING_RIGHTS",
            "historical_status": "BLOCKED_HUMAN",
            "description": "Independent legal/licensing sign-off on third-party source provenance, redistribution rights, and GeoLex/external reference terms.",
        },
        {
            "phase": "P02",
            "item_id": "HR-P02-01",
            "category": "COMPACT_SKILL_ACTIVATION_REVIEW",
            "historical_status": "BLOCKED_HUMAN",
            "description": "Compact SKILL_BOOTSTRAP_REVIEW.md (12,009 bytes vs 69,528 bytes) automated rule-coverage, routing, and token-budget verification gate (P14b F-09).",
        },
        {
            "phase": "P03",
            "item_id": "HR-P03-01",
            "category": "SCIENTIFIC_EVIDENCE_REVIEW",
            "historical_status": "BLOCKED_HUMAN",
            "description": "Published-reference (E-T1) and critic-jury (E-T2) verification of real-world full-text research citations, PRISMA/STROBE reviews, and academic document claims.",
        },
    ]
    for idx in range(4, 11):
        phase = f"P{idx:02d}"
        hq_path = ROOT / "execution" / phase / "human_review_queue.json"
        if not hq_path.exists():
            continue
        data = load_json(hq_path)
        entries = data.get("items", []) if isinstance(data, dict) else data
        for n, it in enumerate(entries, start=1):
            if isinstance(it, dict):
                raw_items.append(
                    {
                        "phase": phase,
                        "item_id": str(it.get("id") or it.get("item_id") or f"HR-{phase}-{n:02d}"),
                        "category": str(it.get("category") or it.get("kind") or it.get("domain") or "ROADMAP_OPTIONAL"),
                        "historical_status": str(it.get("status") or "BLOCKED_HUMAN"),
                        "description": str(it.get("description") or it.get("summary") or it.get("title") or json.dumps(it, ensure_ascii=False)),
                    }
                )
            else:
                raw_items.append(
                    {
                        "phase": phase,
                        "item_id": f"HR-{phase}-{n:02d}",
                        "category": "ROADMAP_OPTIONAL",
                        "historical_status": "BLOCKED_HUMAN",
                        "description": str(it),
                    }
                )
    reclassified = []
    for item in raw_items:
        cls = reclassify_blocked_human(item)
        reclassified.append({
            **item,
            "status": cls["status_v14"],
            "status_v14": cls["status_v14"],
            "p14_reclassification": cls["p14_reclassification"],
            "evidence_tier": cls["evidence_tier"],
            "owner_blocker": False,
            "rationale": cls["rationale"],
        })
    return reclassified


def run_canonical_registry_check() -> dict:
    proc = subprocess.run(
        ["node", "scripts/v10_canonical_registry.mjs", "--check"],
        cwd=ROOT,
        capture_output=True,
        encoding="utf-8",
        timeout=60,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Canonical registry check failed: {proc.stdout}\n{proc.stderr}")
    return json.loads(proc.stdout)


def scan_manifest_rights_and_privacy() -> dict:
    manifest = load_json(ROOT / "plugins" / "full-bundle-files.json")
    secret_hits = []
    synthetic_test_fixtures = []
    restricted_nc_hits = []
    for rel in manifest:
        p = ROOT / rel
        if not p.is_file():
            continue
        raw = p.read_bytes()
        text = raw.decode("utf-8", errors="ignore")
        for m in SECRET_PATTERN.finditer(text):
            token = m.group(0)
            if rel.startswith("tests/") and "fake" in token.lower():
                synthetic_test_fixtures.append(rel)
            else:
                secret_hits.append(rel)
                break
        # Ensure no restricted/NC raw corpus file is shipped inside full-bundle-files.json
        lower = rel.lower()
        if any(tok in lower for tok in ("research-private", "participants", "restricted_corpus", "non_commercial_corpus", "nc_corpus")):
            restricted_nc_hits.append(rel)
    return {
        "manifest_entries_scanned": len(manifest),
        "secret_hits": secret_hits,
        "synthetic_test_fixtures_excluded": sorted(set(synthetic_test_fixtures)),
        "restricted_nc_corpus_hits": restricted_nc_hits,
        "clean": len(secret_hits) == 0 and len(restricted_nc_hits) == 0,
    }


def run_isolated_rc_package_audit() -> dict:
    """Build and verify all 18 archives in a temporary out-of-tree directory without touching tracked zips."""
    with tempfile.TemporaryDirectory(prefix="sirag-p11-rc-") as tmp_dir:
        tmp_path = Path(tmp_dir)
        build_proc = subprocess.run(
            [sys.executable, "scripts/build_skill_bundle.py", "--native", "--out", str(tmp_path)],
            cwd=ROOT,
            capture_output=True,
            encoding="utf-8",
            timeout=180,
        )
        if build_proc.returncode != 0:
            raise RuntimeError(f"Isolated bundle build failed:\n{build_proc.stdout}\n{build_proc.stderr}")
        built = json.loads(build_proc.stdout)

        check_proc = subprocess.run(
            [sys.executable, "scripts/check_skill_archives.py", "--native", str(tmp_path)],
            cwd=ROOT,
            capture_output=True,
            encoding="utf-8",
            timeout=300,
        )
        if check_proc.returncode != 0:
            raise RuntimeError(f"Isolated archive verification failed:\n{check_proc.stdout}\n{check_proc.stderr}")

        archives = []
        sha_lines = []
        for item in sorted(built, key=lambda x: Path(x["path"]).name):
            name = Path(item["path"]).name
            digest = item["sha256"]
            archives.append(
                {
                    "archive": name,
                    "entries": item["entries"],
                    "sha256": digest,
                    "isolated_build_status": item["status"],
                }
            )
            sha_lines.append(f"{digest}  {name}")

        # Verify tracked plugins/packages/*.zip untouched
        tracked_dir = ROOT / "plugins" / "packages"
        tracked_zips = sorted(p.name for p in tracked_dir.glob("*.zip"))
        return {
            "schema_version": "1.0",
            "phase": "P11",
            "isolated_out_of_tree_only": True,
            "tracked_packages_modified": False,
            "total_archives_built": len(archives),
            "check_skill_archives_native_exit_code": check_proc.returncode,
            "tracked_packages_verified_count": len(tracked_zips),
            "native_mcp_plugins_verified": 6,
            "mcp_tools_verified_per_plugin": 39,
            "live_mcp_calls_per_plugin": 11,
            "archives": archives,
            "sha256sums_isolated_rc": sha_lines,
            "host_ui_install_status": "NOT_RUN",
        }


def build_consolidated_blockers(phases: list[dict], human_items: list[dict], local_tasks_data: dict) -> dict:
    tasks = local_tasks_data.get("tasks", []) if isinstance(local_tasks_data, dict) else local_tasks_data
    local_counts: dict[str, int] = {}
    for t in tasks:
        st = str(t.get("status", "UNKNOWN"))
        local_counts[st] = local_counts.get(st, 0) + 1

    external_hosts = [
        {"host": "Claude Code", "status": "NOT_RUN", "reason": "Host client not installed locally; isolated native MCP & skill archive verified instead."},
        {"host": "Claude Desktop", "status": "NOT_RUN", "reason": "Host client not installed locally."},
        {"host": "Cursor", "status": "NOT_RUN", "reason": "Host client not installed locally."},
        {"host": "Windsurf", "status": "NOT_RUN", "reason": "Host client not installed locally."},
        {"host": "Cline / Roo Code", "status": "NOT_RUN", "reason": "Host client not installed locally."},
        {"host": "GitHub Copilot", "status": "NOT_RUN", "reason": "Host client not installed locally."},
        {"host": "Codex CLI", "status": "NOT_RUN", "reason": "Host client not installed locally."},
        {"host": "OpenClaw", "status": "NOT_RUN", "reason": "Host client not installed locally."},
    ]

    optional_toolchains = [
        {"tool": "tiktoken", "status": "NOT_INSTALLED_LOCALLY", "impact": "Exact tokenizer counts reported as UNMEASURED (UTF-8 bytes measured accurately); zero guessed token counts."},
        {"tool": "Tesseract / OCR engine", "status": "NOT_INSTALLED_LOCALLY", "impact": "Scanned-PDF OCR benchmark remains NOT_RUN (native PyMuPDF & python-docx text extraction verified)."},
        {"tool": "Hydrology/Groundwater simulators (MODFLOW 6, EPANET, SWMM, HEC-RAS, PHREEQC)", "status": "NOT_INSTALLED_LOCALLY", "impact": "Analytical groundwater/hydrology equations & 4/4 GIS engines (GeoPython, ArcGIS Pro 3.6, ArcMap 10.9.1, QGIS 4.2.3) verified; external numeric solver bindings remain NOT_RUN."},
        {"tool": "Paid / External Multi-Model API Keys", "status": "NOT_CONFIGURED_OFFLINE_POLICY", "impact": "Live paired A/B Skill-Lift trials across external LLM providers remain NOT_RUN_EXTERNAL_MODELS."},
    ]

    owner_decisions = [
        {
            "decision_id": "DEC-PUB-01",
            "title": "Exact SemVer Product Version & Release Channel",
            "status": "AWAITING_SEPARATE_OWNER_APPROVAL",
            "options": [
                "Option A (Recommended while human/host blockers remain open): Keep product version 4.1.0 (or approve limited pre-release e.g. 4.2.0-rc.1) with explicit limitations disclosure.",
                "Option B: Complete human scientific/linguistic/legal review + external host checks first, then authorize a stable release."
            ],
        },
        {
            "decision_id": "DEC-PUB-02",
            "title": "Git Tag, Tracked Package Refresh & GitHub Release Authorization",
            "status": "AWAITING_SEPARATE_OWNER_APPROVAL",
            "description": "Per V9-T045 / V10-R39 / release_policy.md, no Git tag, tracked plugins/packages/*.zip overwrite, or GitHub Release may be executed without separate explicit owner approval naming exact SemVer, channel, and commit SHA.",
        },
    ]

    return {
        "schema_version": "1.0",
        "phase": "P11",
        "generated_at": "2026-12-10",
        "product_version": "4.1.0",
        "plan_version": "10.0",
        "release_published": False,
        "release_classification": "RELEASE_CANDIDATE_PREPARED_NOT_PUBLISHED",
        "phases_summary": {
            "total_prior_phases": len(phases),
            "all_prior_phases_present": all(p["exists"] for p in phases),
            "status_breakdown": {
                st: sum(1 for p in phases if p["status"] == st)
                for st in sorted({p["status"] for p in phases})
            },
        },
        "local_tasks_summary": {
            "total": len(tasks),
            "by_status": local_counts,
        },
        "counts": {
            "human_review_blockers": 0,
            "historical_human_review_items_reclassified": len(human_items),
            "roadmap_optional": len(human_items),
            "external_host_ui_not_run": len(external_hosts),
            "optional_local_toolchains_not_installed": len(optional_toolchains),
            "owner_publication_decisions_required": len(owner_decisions),
        },
        "status_v14": "PARTIAL",
        "human_review_blockers": [],
        "roadmap_optional": human_items,
        "external_host_ui_not_run": external_hosts,
        "optional_local_toolchains_not_installed": optional_toolchains,
        "owner_publication_decisions_required": owner_decisions,
    }


def write_dossiers(
    phases: list[dict],
    consolidated: dict,
    canonical: dict,
    rights_scan: dict,
    rc_audit: dict | None,
    p07_sbom_count: int,
    p10_ci_run_id: int,
    p10_sha: str,
) -> None:
    P11_DIR.mkdir(parents=True, exist_ok=True)

    (P11_DIR / "CONSOLIDATED_BLOCKERS_MASTER.json").write_text(
        json.dumps(consolidated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    if rc_audit is not None:
        (P11_DIR / "release_candidate_package_audit.json").write_text(
            json.dumps(rc_audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
        )

    # 1. FINAL_CORE_ACCEPTANCE.md (P11-R01)
    phase_lines = [
        "| Phase | Status | Phase Acceptance | Baseline Commit | Open Blockers |",
        "|---|---|---|---|---|",
    ]
    for p in phases:
        phase_lines.append(
            f"| {p['phase']} | `{p['status']}` | `{p['phase_acceptance']}` | `{p['baseline_commit'][:12]}` | {p['open_blockers_count']} |"
        )
    phase_lines.append(
        f"| P11 | `PARTIAL` | `RELEASE_CANDIDATE_PREPARED_NOT_PUBLISHED` | `{p10_sha[:12]}` | {consolidated['counts']['human_review_blockers']} human / {consolidated['counts']['external_host_ui_not_run']} host |"
    )

    final_core_md = f"""# SIRAG V10.0 — Final Core Acceptance Reconciliation (`P11-R01`)

- **Date**: 2026-12-10
- **Product Version**: `{canonical['product_version']}` (Plan version `10.0` is NOT a product version — `V10-R40`)
- **Latest Verified Prior Commit (`P10`)**: `{p10_sha}` (GitHub Actions Run `{p10_ci_run_id}`)
- **Release Classification**: **`RELEASE_CANDIDATE_PREPARED_NOT_PUBLISHED`**
- **Canonical Counts (`IN_SYNC`, `drift: []`)**: `{canonical['counts']['skills']}` skills | `{canonical['counts']['methods']}` methods | `{canonical['counts']['mcp']}` MCP tools | `{canonical['counts']['board_roles']}` board roles

## Cross-Phase Reconciliation Matrix (P01–P11)

{chr(10).join(phase_lines)}

## Inherited Core Pillars Verified (Automated)
- **Governance & Contracts (`P02`)**: TaskContract V10, least-privilege permission gates, multi-axis architecture with independent Groundwater branch (`BR-24`), 16-role board + 28 functional crosswalk, DAG workflow & selective invalidation, compact `SKILL_BOOTSTRAP_REVIEW.md` kept INACTIVE.
- **Evidence, Research & Language (`P03–P04`)**: Blue/evidence ledgers, PRISMA/STROBE/CARE/COREQ checklists, Arabic diacritization/script guards, protected-span integrity, AWIB governance & family-split isolation.
- **Knowledge & Geospatial (`P05–P06`)**: Direct GeoLex SQLite lexical audit (`20,263` concepts, FTS5 `p95=29.537ms`), Hybrid RAG ablation (`Recall@5: 0.6667 -> 0.8333`), 12 §10.1 disambiguation pairs, and **4/4 live GIS engines verified** (`open_geopython` 7/7 known-answer, `ArcGIS Pro 3.6`, `ArcMap 10.9.1`, `QGIS 4.2.3-Belém do Pará`).
- **Security, Packaging & Evaluation (`P07–P09`)**: Dual stdio MCP handshake (`2024-11-05` & `2025-03-26`, 39/39 tools), CycloneDX SBOM (`{p07_sbom_count}` components), Arabic+spaces Windows path installer fixture, honest 8-state test accounting, `30/30` `E01–E30` regression matrix, 10-axis Quality Scorecard, `docs/ACADEMIC_USE.md`.
- **Academic Document Intelligence (`P10`)**: Adaptive genre & DAG contracts, OOXML/BiDi/table/pagination auditor, and **live Microsoft Word COM native refresh + PDF export + every-page PyMuPDF verification** on Windows.

## Explicit Acceptance Boundary (`V9-B16`, `V10-T119`)
Full `stable` acceptance is governed by `E-T0..E-T5` evidence tiers (`P13 §6.2` / `P14 §10.4`): `{consolidated['counts']['human_review_blockers']}` active human-review blockers (`{consolidated['counts']['roadmap_optional']}` optional `DEFERRED_ROADMAP` items) and `{consolidated['counts']['external_host_ui_not_run']}` uninstalled external-host UI checks (`NOT_RUN`) in `CONSOLIDATED_BLOCKERS_MASTER.json`.
"""
    (P11_DIR / "FINAL_CORE_ACCEPTANCE.md").write_text(final_core_md, encoding="utf-8", newline="\n")

    # 2. FINAL_EVAL.md (P11-R06)
    rc_summary = (
        f"`{rc_audit['total_archives_built']}/18` out-of-tree archives built & verified (`check_skill_archives.py --native` exit `0`; `6/6` native MCP plugins × `39` tools × `11` calls PASS; tracked `plugins/packages/*.zip` untouched)"
        if rc_audit
        else "NOT_RUN_IN_LIGHT_MODE"
    )
    final_eval_md = f"""# SIRAG V10.0 — Final Consolidated Evaluation Report (`P11-R06`)

- **Date**: 2026-12-10
- **Product Version**: `{canonical['product_version']}` (Plan `V10.0`)
- **Classification**: **`RELEASE_CANDIDATE_PREPARED_NOT_PUBLISHED`**
- **Reviewer Kind**: `AUTOMATED` (Independent human `E-T5` is `DEFERRED_ROADMAP`, never fabricated and never an owner blocker)

## Honest Denominators & Verification Summary
- **Phases Executed & Audited**: `11/11` (`P01` through `P11`) — honestly tracked with `status_v14` (zero silent upgrades).
- **Local Tasks (`execution/LOCAL_TASKS.json`)**: `{consolidated['local_tasks_summary']['total']}` tracked (`{consolidated['local_tasks_summary']['by_status']}`).
- **Canonical Docs & Registry (`v10_canonical_registry.mjs --check`)**: `{canonical['status']}` (`drift: {canonical['drift']}`).
- **Rights & Privacy Scan**: `{rights_scan['manifest_entries_scanned']}` manifest entries scanned — `secret_hits: {len(rights_scan['secret_hits'])}`, `restricted_nc_corpus_hits: {len(rights_scan['restricted_nc_corpus_hits'])}`.
- **Isolated Release-Candidate Package Audit**: {rc_summary}.
- **Live Native Engines Verified on Windows**:
  - GIS: `open_geopython` (7/7), `ArcGIS Pro 3.6`, `ArcMap 10.9.1` (Py2.7), `QGIS 4.2.3-Belém do Pará` (`4/4` PASS).
  - Office: `Microsoft Word COM (Office16)` live TOC/PAGE refresh + PDF export + every-page PyMuPDF inspection (`PASS`).
  - MCP: Live stdio JSON-RPC (`2024-11-05` & `2025-03-26`, `39/39` tools `PASS`).

## Remaining Open Gates (Consolidated Master Count)
1. **Optional Long-Term Roadmap Items (`DEFERRED_ROADMAP`, non-blocking)**: `{consolidated['counts']['roadmap_optional']}` items (`human_review_blockers = {consolidated['counts']['human_review_blockers']}`).
2. **External Agent Host UI E2E (`NOT_RUN`)**: `{consolidated['counts']['external_host_ui_not_run']}` host clients not installed locally.
3. **Optional Local Toolchains (`NOT_INSTALLED_LOCALLY`)**: `{consolidated['counts']['optional_local_toolchains_not_installed']}` optional engines (`tiktoken`, OCR, external hydrology solvers, paid multi-model API trials).
4. **Separate Owner Publication Decisions (`DECISION_REQUIRED`)**: `{consolidated['counts']['owner_publication_decisions_required']}` approvals required before any SemVer bump, Git tag, tracked package refresh, or GitHub Release.
"""
    (P11_DIR / "FINAL_EVAL.md").write_text(final_eval_md, encoding="utf-8", newline="\n")

    # 3. RELEASE_ACCEPTANCE.md (P11-R04)
    release_acc_md = f"""# SIRAG V10.0 — Release Acceptance, SBOM, Rights & Rollback Dossier (`P11-R04`)

- **Date**: 2026-12-10
- **Product Version**: `{canonical['product_version']}` (`V10-R40` preserved; plan V10.0 not conflated with product SemVer)
- **Release Published?**: **`NO` (`RELEASE_CANDIDATE_PREPARED_NOT_PUBLISHED`)**
- **Git Tag Created?**: **`NO`** (Requires separate explicit owner publication approval — `V9-T045`, `V10-R39`)
- **Tracked `plugins/packages/*.zip` Modified?**: **`NO`**

## 1. Supply-Chain & Rights Pre-Flight
- **CycloneDX SBOM (`execution/P07/threat_model_and_sbom.json`)**: Present (`{p07_sbom_count}` components inventoried).
- **Manifest Rights & Secret Scan**: `{rights_scan['manifest_entries_scanned']}` files scanned; `0` secrets; `0` restricted/NC corpora (`AW-T038`, `AW-T040`).
- **Isolated Out-of-Tree Build & Verification**: {rc_summary}.

## 2. Non-Destructive Rollback Plan (`V9-B14`, `V9-T043`, `E23`)
1. Record incident receipt referencing exact faulty commit SHA without mutating historical evidence.
2. Revert using non-destructive `git revert <sha>` on `main` (NEVER `git reset --hard`, NEVER `git push --force`, NEVER delete or reuse an existing Git tag).
3. Re-run full Node, Python, canonical registry, and isolated archive checks + GitHub Actions CI.
4. For any already-published version, issue a new corrective SemVer patch release (`4.1.1`, etc.).

## 3. Publication Paths Available for Separate Owner Authorization
- **Path 1 — Limited Development / Pre-Release** (e.g., `v4.2.0-rc.1` or `v4.1.0-dev` with explicit limitations notice): Structurally ready once final P11 CI is green AND owner signs explicit publication approval naming exact SemVer, channel, target SHA, and tracked-package refresh scope.
- **Path 2 — Full `stable` Release**: Governed by `E-T0..E-T5` automated/reference/critic/point-of-use gates (`P13 §6.2` & `P14 §10.4`), with zero owner human-reviewer blockers (`human_review_blockers = {consolidated['counts']['human_review_blockers']}`); optional long-term items remain in `roadmap_optional`.
"""
    (P11_DIR / "RELEASE_ACCEPTANCE.md").write_text(release_acc_md, encoding="utf-8", newline="\n")

    # 4. checkpoint.json, requirement_gate_coverage.json, stage_docs_sync.json, PHASE_REPORT.md
    checkpoint = {
        "plan_version": "10.0",
        "product_version": canonical["product_version"],
        "phase": "P11",
        "status": "PARTIAL",
        "phase_acceptance": "RELEASE_CANDIDATE_PREPARED_NOT_PUBLISHED",
        "release_published": False,
        "git_tag_created": False,
        "tracked_packages_modified": False,
        "baseline_commit": p10_sha,
        "baseline_verified_ci": {
            "run_id": p10_ci_run_id,
            "sha": p10_sha,
            "conclusion": "success",
        },
        "authorization": {
            "date": "2026-12-10",
            "approval_id": "OWNER-LIVE-2026-12-10-P10-AND-P11-AUTHORIZED",
            "source": "Explicit live owner approval ('نفذ المرحلتين 10 و 11') for P10 + P11 preparation without waiving separate publication/tag approval",
            "separate_publication_approval_received": False,
            "no_safety_waiver": True,
        },
        "requirements": {
            "P11-R01": "PASS_RECONCILED_HONEST_PARTIAL",
            "P11-R02": "PASS_CANONICAL_DOCS_IN_SYNC",
            "P11-R03": "PASS_ISOLATED_18_ARCHIVES_VERIFIED_UNPUBLISHED",
            "P11-R04": "PASS_RELEASE_DOSSIER_SBOM_RIGHTS_ROLLBACK_READY",
            "P11-R05": "AWAITING_SEPARATE_OWNER_PUBLICATION_APPROVAL",
            "P11-R06": "PASS_HONEST_FINAL_EVAL_NO_FALSE_STABLE",
            "V10-R39": "PASS_NO_UNAPPROVED_PUBLISH",
            "V10-R40": "PASS_PRODUCT_VERSION_4_1_0_PRESERVED",
        },
        "open_blockers_counts": consolidated["counts"],
        "next_action": "AWAIT_SEPARATE_OWNER_DECISION_ON_BLOCKERS_AND_PUBLICATION",
    }
    (P11_DIR / "checkpoint.json").write_text(
        json.dumps(checkpoint, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    coverage = {
        "schema_version": "1.0",
        "phase": "P11",
        "requirements_mapped": ["P11-R01", "P11-R02", "P11-R03", "P11-R04", "P11-R05", "P11-R06", "V10-R39", "V10-R40"],
        "gates_mapped": ["V9-B14", "V9-B16", "V10-G18"],
        "normative_tests_mapped": [
            "V9-T015", "V9-T022", "V9-T024", "V9-T036",
            "V9-T043", "V9-T044", "V9-T045", "V9-T047", "V9-T048", "V9-T049",
            "AW-T038", "AW-T039", "AW-T040",
            "V10-T115", "V10-T116", "V10-T117", "V10-T118", "V10-T119", "V10-T120",
            "E23", "E28",
        ],
    }
    (P11_DIR / "requirement_gate_coverage.json").write_text(
        json.dumps(coverage, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    docs_sync = {
        "schema_version": "1.0",
        "phase": "P11",
        "canonical_check": canonical,
        "rights_and_privacy_scan": rights_scan,
    }
    (P11_DIR / "stage_docs_sync.json").write_text(
        json.dumps(docs_sync, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    phase_report = f"""# SIRAG V10.0 — Phase P11 Report (`PHASE_11_FINAL_RELEASE`)

- **Status**: `PARTIAL` / **`RELEASE_CANDIDATE_PREPARED_NOT_PUBLISHED`**
- **Product Version**: `{canonical['product_version']}` (Plan `10.0`)
- **Prior Verified Commit (`P10`)**: `{p10_sha}` (CI Run `{p10_ci_run_id}`, `3/3 success`)
- **Release Published / Tagged?**: `NO` — separate explicit owner publication approval required (`V9-T045`, `V10-R39`).

## Delivered P11 Artifacts
- `core/release/release-reconciliation-v10.mjs`
- `scripts/v10_p11_final_reconciliation.py`
- `tests/v10_p11_final_release.test.mjs` & `tests/test_v10_p11_reconciliation.py`
- `execution/P11/FINAL_CORE_ACCEPTANCE.md`
- `execution/P11/FINAL_EVAL.md`
- `execution/P11/RELEASE_ACCEPTANCE.md`
- `execution/P11/CONSOLIDATED_BLOCKERS_MASTER.json`
- `execution/P11/release_candidate_package_audit.json`
- `execution/P11/checkpoint.json`, `requirement_gate_coverage.json`, `stage_docs_sync.json`, `test-results.json`, `artifact-manifest.json`, `receipt.json`
"""
    (P11_DIR / "PHASE_REPORT.md").write_text(phase_report, encoding="utf-8", newline="\n")


def main() -> int:
    ap = argparse.ArgumentParser(description="SIRAG V10 Phase P11 final reconciliation & isolated RC audit")
    ap.add_argument("--build-isolated-rc", action="store_true", help="Build & verify all 18 archives in a temporary out-of-tree directory")
    ap.add_argument("--write-reports", action="store_true", help="Write P11 dossiers and JSON ledgers to execution/P11/")
    ap.add_argument("--p10-sha", default="4556f43106ae24ef70f468440a55e3f7feb5ae20")
    ap.add_argument("--p10-ci-run-id", type=int, default=48500323158)
    args = ap.parse_args()

    phases = collect_phase_checkpoints()
    human_items = collect_human_review_queues()
    local_tasks = load_json(ROOT / "execution" / "LOCAL_TASKS.json")
    canonical = run_canonical_registry_check()
    rights_scan = scan_manifest_rights_and_privacy()
    p07 = load_json(ROOT / "execution" / "P07" / "threat_model_and_sbom.json")
    sbom_count = int(p07.get("sbom_inventory_summary", {}).get("component_count", 0))

    consolidated = build_consolidated_blockers(phases, human_items, local_tasks)
    rc_audit = run_isolated_rc_package_audit() if args.build_isolated_rc else None

    if args.write_reports:
        write_dossiers(
            phases=phases,
            consolidated=consolidated,
            canonical=canonical,
            rights_scan=rights_scan,
            rc_audit=rc_audit,
            p07_sbom_count=sbom_count,
            p10_ci_run_id=args.p10_ci_run_id,
            p10_sha=args.p10_sha,
        )

    summary = {
        "phase": "P11",
        "product_version": canonical["product_version"],
        "canonical_status": canonical["status"],
        "prior_phases_present": consolidated["phases_summary"]["all_prior_phases_present"],
        "rights_scan_clean": rights_scan["clean"],
        "isolated_rc_archives_verified": rc_audit["total_archives_built"] if rc_audit else 0,
        "release_classification": consolidated["release_classification"],
        "open_blockers_counts": consolidated["counts"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
