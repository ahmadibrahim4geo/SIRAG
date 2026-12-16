"""Run the native fixture suite and enforce its declared scope."""
import argparse
import os
import sys
import unittest
from pathlib import Path

DESKTOP_FIXTURES = {
    "test_academic_document_repair.ExistingRepairTests.test_word_refreshes_repaired_index_after_pagination_changes",
    "test_p15b_alkp.TestAlkpIntegrationsPackagingAndUi.test_live_browser_edge_writing_panel_and_rtl",
    "test_phase18_22_gri_engines.TestPhases20To22GRI.test_02_capability_probe_and_isolated_pro_honesty",
    "test_phase18_22_gri_engines.TestPhases20To22GRI.test_03_live_arcmap_qgis_python_charts_and_gri10_delivery_with_rerun",
    "test_phase26_27_e2e_pipeline.TestPhases26To27E2EPipelines.test_02_full_integrated_research_gis_review_examiner_docx_pipeline",
    "test_tr_dia_documents.TestTrDiaDocuments.test_microsoft_word_com_opens_and_exports_diacritized_docx",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library-ci", action="store_true", help="Defer named desktop host checks")
    args = parser.parse_args()
    if args.library_ci:
        os.environ["SIRAG_VALIDATION_DEFER_DESKTOP_GIS"] = "1"
        os.environ["SIRAG_VALIDATION_DEFER_WORD_COM"] = "1"
        os.environ["SIRAG_VALIDATION_DEFER_BROWSER_UI"] = "1"

    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    suite = unittest.defaultTestLoader.discover(str(root / "tests"), pattern="test_*.py")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    unexpected = []
    for test, reason in result.skipped:
        expected = args.library_ci and test.id() in DESKTOP_FIXTURES and (
            reason == "Desktop GIS host tests deferred for this run"
            or reason == "Desktop Word COM host test deferred for this run"
            or reason == "Desktop browser host test deferred for this run"
        )
        status = "NOT_RUN" if expected else "UNEXPECTED_SKIP"
        print(f"{status}: {test.id()}: {reason}", file=sys.stderr)
        if not expected:
            unexpected.append(test.id())
    passed_scope = result.testsRun > len(result.skipped) and not unexpected
    return int(not (result.wasSuccessful() and passed_scope))


if __name__ == "__main__":
    sys.exit(main())
