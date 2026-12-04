# ArcGIS Desktop, ArcGIS Pro & QGIS Compatibility Notes

This document records actual runtime verification status across desktop GIS engines on the Windows validation environment (`0.9.0-rc`).

| Engine | Version / Binary Observed | Status | Verified Capabilities | Constraints & Routing Policy |
| --- | --- | --- | --- | --- |
| **ArcGIS Desktop / ArcMap** | `10.9.1` (`ArcInfo`, Python `2.7.18` at `C:\Python27\ArcGIS10.8\python.exe`) | `PASS` (Isolated Fixture) | Initialized `arcpy` and `arcpy.mapping`; executed verified vector buffer (`arcpy.Buffer_analysis`) in `arcmap_worker_py27.py`; compatible with Personal `.mdb` / `.mxd` bridges | Runs via Python 2.7 subprocess adapter so main Python 3 environment never imports Py2 bytecode; no fabricated MXD manipulation without real MXD target |
| **QGIS** | `4.2.3-Belém do Pará` (`python-qgis.bat`) | `PASS` (Isolated Fixture) | Qt6-compatible (`qgis.PyQt.QtGui`) project `.qgz` creation, `.qml` layer style binding, and 300-DPI `QgsPrintLayout` PNG/PDF rendering | PDF layout renders vector geometries without raster bloat; PDF readability verified independently via `pymupdf` vector bounding checks |
| **Python Geo Stack** | Python `3.14.7` (`geopandas`, `shapely`, `scipy`, `matplotlib`, `pymupdf`, `python-docx`, `arabic_reshaper`, `python-bidi`) | `PASS` (Native Fixture) | Normalized Arabic choropleths, shapefile/GPKG processing, SciPy `t`/`F`/`chi2`, publication charts (`chart_generator.py`), DOCX+PDF verification | Always leave `SIRAG_PYTHON` unset when invoking default system Python `3.14.7` unless targeting another virtual environment |
| **ArcGIS Pro** | `arcgispro-py3` | `BLOCKED` (`TIMED_OUT`) | Adapter (`adapters/geospatial/arcgis_pro_adapter.py`) implemented and timeout-guarded | Timed out on host license/init check; SIRAG fails closed, reports `BLOCKED`, and routes tasks to ArcMap `10.9.1` or QGIS `4.2.3` |
