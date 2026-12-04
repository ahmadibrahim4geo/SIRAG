import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from inspect_engines import probe_esri_runtime


class EsriRuntimeProbeTests(unittest.TestCase):
    def test_arcmap_rejects_python_three_before_loading_arcpy(self):
        result = probe_esri_runtime("arcmap", sys.executable)
        self.assertEqual(result["status"], "INCOMPATIBLE_RUNTIME")
        self.assertEqual(result["algorithm_status"], "NOT_RUN")
        self.assertEqual(result["map_export_status"], "NOT_RUN")

    def test_reports_a_missing_executable(self):
        result = probe_esri_runtime("arcgis-pro", Path(sys.executable).with_name("python-nonexistent-sirag"))
        self.assertEqual(result["status"], "INTERPRETER_UNAVAILABLE")

    def test_reports_initialization_process_failure(self):
        with patch("inspect_engines.subprocess.run", return_value=subprocess.CompletedProcess(
            [sys.executable], returncode=3221225477, stdout=b"", stderr=b"",
        )):
            result = probe_esri_runtime("arcgis-pro", sys.executable)
        self.assertEqual(result["status"], "PROCESS_FAILED")
        self.assertEqual(result["exit_code"], 3221225477)
