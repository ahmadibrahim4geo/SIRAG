# -*- coding: utf-8 -*-
"""Synchronize v4.1.0 plugin/marketplace manifests, full-bundle-files.json, and root SKILL.md."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import build_skill_bundle

VERSION_TARGET_FILES = [
    "plugins/platforms.json",
    "plugins/antigravity/plugin.json",
    "plugins/chatgpt/openapi-actions.json",
    "plugins/chatgpt/custom-gpt-instructions.md",
    "plugins/codex/plugin.json",
    "plugins/gemini-cli/gemini-extension.json",
    "plugins/gemini-cli/README.md",
    "plugins/github-copilot/plugin.json",
    "plugins/portable/gemini-extension.json",
    ".claude-plugin/marketplace.json",
    ".cursor-plugin/marketplace.json",
    ".github/plugin/marketplace.json",
    "plugins/INSTALL_AR.md",
    "plugins/INSTALL_EN.md",
    "plugins/claude-code/README.md",
    "plugins/claude-code/.claude-plugin/plugin.json",
    "plugins/codex/README.md",
    "plugins/cursor/README.md",
    "plugins/cursor/.cursor-plugin/plugin.json",
    "plugins/packages/README.md",
]

V2_BUNDLE_ADDITIONS = [
    "benchmarks/fixtures/quality_max_sample_200.jsonl",
    "benchmarks/manifests/quality_max_v2.json",
    "core/capability-discovery/extras.json",
    "core/contracts/quality-max-case.schema.json",
    "core/evidence-contracts/evidence-tiers.json",
    "core/quality-gates/quality-max.mjs",
    "integrations/a2a/agent-card.json",
    "knowledge/branches/human_geography_branches.json",
    "knowledge/branches/physical_geoscience_branches.json",
    "knowledge/geoai/eo_cloud_formats.json",
    "knowledge/geoai/foundation_models_registry.json",
    "knowledge/gis/desktop_execution_guide.json",
    "knowledge/groundwater/analytical_specs.json",
    "knowledge/groundwater/research_field.json",
    "knowledge/groundwater/research_indexes.json",
    "knowledge/hydraulics/country_profiles.json",
    "knowledge/hydraulics/report_review_template.json",
    "knowledge/hydrology/specs.json",
    "knowledge/indexes/master_indexes.json",
    "knowledge/iot/sensorthings_contracts.json",
    "knowledge/quality/axes_registry.json",
    "knowledge/quality/branch_coverage_cards.json",
    "knowledge/translation/language_capability_matrix.json",
    "knowledge/translation/packs/african_and_other/pack.json",
    "knowledge/translation/packs/cjk/pack.json",
    "knowledge/translation/packs/rtl_non_ar/pack.json",
    "knowledge/translation/packs/south_asia/pack.json",
    "libraries/data-source-registry/v2_sources_r01_r60.json",
    "reports/quality_max_receipt.json",
    "reports/SIRAG_V2_EXECUTION_TRACKER.json",
    "reports/V2_METHOD_ACCEPTANCE_MATRIX.json",
    "reports/v2_requirements_crosswalk.json",
    "scripts/arabic_independent_eval.py",
    "scripts/branches_qa.py",
    "scripts/capability_probe.py",
    "scripts/generate_indexes.py",
    "scripts/geoai_eo_pipeline.py",
    "scripts/geolex/expand_v2_geolex.py",
    "scripts/geolex/exporters.py",
    "scripts/groundwater_pipeline.py",
    "scripts/groundwater_research_qa.py",
    "scripts/hydraulics_pipeline.py",
    "scripts/hydrology_pipeline.py",
    "scripts/iot_aiot_pipeline.py",
    "scripts/mgwr_engine.py",
    "scripts/native_gis_qa.py",
    "scripts/quality_max_registry.py",
    "scripts/security_and_provenance.py",
    "scripts/sync_v2_bundle_and_versions.py",
    "scripts/translation/multilingual_router.py",
    "scripts/upgrade_method_matrix.py",
    "templates/academic-documents/independent_arabic_evaluation_protocol.json",
    "tests/test_phase01_architecture.py",
    "tests/test_phase02_quality_max.py",
    "tests/test_phase03_geolex_indexes.py",
    "tests/test_phase04_arabic_docx.py",
    "tests/test_phase05_multilingual.py",
    "tests/test_phase06_human_branches.py",
    "tests/test_phase07_physical_geoscience_branches.py",
    "tests/test_phase08_groundwater_research.py",
    "tests/test_phase09_groundwater_analytical.py",
    "tests/test_phase10_hydrology.py",
    "tests/test_phase11_hydraulics.py",
    "tests/test_phase12_native_gis_mgwr.py",
    "tests/test_phase13_geoai_eo.py",
    "tests/test_phase14_iot_aiot.py",
    "tests/test_phase15_security_provenance.py",
    "tests/test_phase16_quality_max_v2.py",
    "tests/test_phase17_cross_domain_ux.py",
    "tests/unit/phase01_architecture.test.mjs",
    "tests/unit/phase02_quality_max.test.mjs",
    "tests/unit/phase03_geolex.test.mjs",
    "tests/unit/phase05_multilingual.test.mjs",
    "tests/unit/phase06_human_branches.test.mjs",
    "tests/unit/phase07_physical_branches.test.mjs",
    "tests/unit/phase08_groundwater_research.test.mjs",
    "tests/unit/phase09_groundwater_analytical.test.mjs",
    "tests/unit/phase10_hydrology.test.mjs",
    "tests/unit/phase11_hydraulics.test.mjs",
    "tests/unit/phase13_geoai_eo.test.mjs",
    "tests/unit/phase14_iot_aiot.test.mjs",
    "tests/unit/phase15_mcp_security.test.mjs",
    "tests/unit/phase16_sirag_bench_2000.test.mjs",
    "tests/unit/phase17_workbench_ux.test.mjs",
]


def sync_all() -> dict:
    updated_files = []
    for rel in VERSION_TARGET_FILES:
        p = ROOT / rel
        if not p.is_file():
            continue
        orig = p.read_text(encoding="utf-8")
        new = (
            orig.replace("4.0.1", "4.1.0")
            .replace("20,165", "20,263")
            .replace("20,225", "20,263")
            .replace("37-tool MCP", "39-tool MCP")
            .replace("37 local MCP tools", "39 local MCP tools")
            .replace("37 MCP tools", "39 MCP tools")
            .replace("37 bundled MCP tools", "39 bundled MCP tools")
            .replace("37 declared tools", "39 declared tools")
            .replace("37 tools", "39 tools")
            .replace("37 أداة", "39 أداة")
        )
        if new != orig:
            p.write_text(new, encoding="utf-8")
            updated_files.append(rel)

    bundle_path = ROOT / "plugins/full-bundle-files.json"
    entries = json.loads(bundle_path.read_text(encoding="utf-8"))
    seen = set(entries)
    added = []
    for rel in V2_BUNDLE_ADDITIONS:
        if (ROOT / rel).is_file() and rel not in seen:
            entries.append(rel)
            seen.add(rel)
            added.append(rel)
    entries = sorted(e for e in entries if (ROOT / e).is_file())
    bundle_path.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Regenerate canonical root SKILL.md strictly from standalone/SKILL.md
    standalone = ROOT / "standalone/SKILL.md"
    root_text = build_skill_bundle.root_skill(standalone.read_text(encoding="utf-8"))
    (ROOT / "SKILL.md").write_text(root_text, encoding="utf-8")

    return {
        "updated_version_files": updated_files,
        "added_bundle_entries": len(added),
        "total_bundle_entries": len(entries),
        "antigravity_skill_bytes": (ROOT / "plugins/antigravity/SKILL.md").stat().st_size,
        "root_skill_bytes": (ROOT / "SKILL.md").stat().st_size,
    }


if __name__ == "__main__":
    print(json.dumps(sync_all(), ensure_ascii=False, indent=2))
