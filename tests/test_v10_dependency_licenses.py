"""Offline fixtures for license evidence; CI logs actual installed declarations."""
import json
import os
import unittest
from email.message import Message
from importlib import metadata
from scripts.v10_dependency_licenses import inventory, inspect_distribution, short_metadata

BASELINE_DISTRIBUTIONS = [
    "affine",
    "arabic-reshaper",
    "attrs",
    "certifi",
    "click",
    "cligj",
    "cloudpickle",
    "contourpy",
    "cycler",
    "defusedxml",
    "et-xmlfile",
    "fonttools",
    "geopandas",
    "joblib",
    "jsonschema",
    "jsonschema-specifications",
    "kiwisolver",
    "lxml",
    "matplotlib",
    "narwhals",
    "networkx",
    "numpy",
    "openpyxl",
    "packaging",
    "pandas",
    "pillow",
    "pyarrow",
    "pymupdf",
    "pyogrio",
    "pyparsing",
    "pyproj",
    "python-bidi",
    "python-dateutil",
    "python-docx",
    "pytz",
    "rasterio",
    "referencing",
    "rpds-py",
    "scikit-learn",
    "scipy",
    "shapely",
    "threadpoolctl",
    "typing-extensions",
    "tzdata",
    "xarray",
    "xgboost-cpu"
]

class V10DependencyLicenseTests(unittest.TestCase):
    def test_declared_metadata_never_authorizes_redistribution(self):
        class Fixture:
            version = "1.0"
            metadata = Message()
        Fixture.metadata["License-Expression"] = "MIT"
        Fixture.metadata["License-File"] = "LICENSE"
        row = inspect_distribution("Demo_Pkg", lambda _: Fixture())
        self.assertEqual(row["name"], "demo-pkg")
        self.assertEqual(row["license_expression"], "MIT")
        self.assertFalse(row["redistribution_authorized"])
        self.assertEqual(row["status"], "DECLARED_METADATA_REVIEW_REQUIRED")

    def test_missing_duplicate_and_long_metadata(self):
        def absent(name):
            raise metadata.PackageNotFoundError(name)
        self.assertEqual(inspect_distribution("missing", absent)["status"], "NOT_INSTALLED")
        with self.assertRaises(ValueError):
            inventory(["Demo_Pkg", "demo-pkg"], absent)
        self.assertEqual(short_metadata("x"*200)["kind"], "long_metadata_not_reproduced")

    def test_current_ci_metadata_snapshot(self):
        rows = inventory(BASELINE_DISTRIBUTIONS)
        self.assertEqual(len(rows), len(BASELINE_DISTRIBUTIONS))
        self.assertTrue(all(not row["redistribution_authorized"] for row in rows))
        if os.environ.get("GITHUB_ACTIONS") == "true":
            for row in rows:
                print("V10_LICENSE_METADATA " + json.dumps(row, ensure_ascii=True, sort_keys=True))
