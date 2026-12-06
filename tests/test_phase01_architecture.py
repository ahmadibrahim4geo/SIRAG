# -*- coding: utf-8 -*-
"""Phase 01 tests: lazy capability probe, T0 clean execution, and TaskContract schema validation."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import capability_probe


class Phase01ArchitectureTests(unittest.TestCase):
    def test_capability_probe_is_lazy_and_never_imports_heavy_libs(self):
        heavy = ("torch", "sklearn", "xgboost", "geopandas", "rasterio", "arcpy", "flopy", "xarray")
        before = {m for m in heavy if m in sys.modules}
        report = capability_probe.probe_capabilities()
        after = {m for m in heavy if m in sys.modules}
        self.assertEqual(before, after, "Probing must never import heavy packages into core process")
        self.assertIs(report["auto_install"], False)
        self.assertIs(report["elevated_privileges"], False)
        self.assertIs(report["lazy_probe_only"], True)
        for req_extra in ("core", "documents", "geolex", "geo", "geoai", "eo", "iot", "hydrology", "hydraulics", "groundwater"):
            self.assertIn(req_extra, report["extras"])
            self.assertIn("manual_fallback", report["extras"][req_extra])

    def test_t0_text_proofreading_runs_offline_without_gis_or_geoai(self):
        code = (
            "import json, sys; sys.path.insert(0, 'scripts'); "
            "import arabic_proofread; "
            "res = arabic_proofread.detect('تأثير العوامل علي التوزيع', ['spelling']); "
            "heavy = [m for m in ('torch','sklearn','xgboost','geopandas','rasterio','arcpy','flopy') if m in sys.modules]; "
            "print(json.dumps({'heavy': heavy, 'has_result': isinstance(res, dict)}))"
        )
        run = subprocess.run(
            [sys.executable, "-c", code],
            cwd=ROOT, capture_output=True, text=True, check=True, encoding="utf-8",
        )
        data = json.loads(run.stdout.strip().splitlines()[-1])
        self.assertEqual(data["heavy"], [])
        self.assertTrue(data["has_result"])

    def test_task_contract_schema_valid_json_and_required_fields(self):
        schema = json.loads((ROOT / "core/scope-contracts/task-contract.schema.json").read_text(encoding="utf-8"))
        for field in ("compute_tier", "compute_budget", "country_code", "code_standard", "loaded_modules", "excluded_modules"):
            self.assertIn(field, schema["properties"])


if __name__ == "__main__":
    unittest.main()
