# Runtime dependencies and rights

Core guidance: Markdown-compatible agent; optional Node.js 20+ pure-function tools; Python 3.10+ inventory and archive builder; optional lxml for scoped DOCX; optional rasterio/pyogrio for native GIS metadata. No mandatory package download. Check actual installed versions via `python scripts/inspect_engines.py`; do not install on a user's system without permission. Native ArcGIS/QGIS/R/Word depend on their actual environments and licenses. Third-party package versions and transitive dependencies must be pinned per deployed environment, and license/security audit is not complete. No third-party code is vendored; final project license still pending.

Native extensions optionally use PyMuPDF, python-docx, openpyxl, lxml, numpy, rasterio, pyproj, geopandas, networkx, shapely, pyogrio, pandas, Pillow with RAQM, and fontTools; a local appropriately licensed font with Arabic and Latin coverage is needed for Arabic maps. Tested library versions are recorded in reports/native-extension-evidence.json. Map fixture uses Pillow's get_flattened_data method; older Pillow versions may require upgrading in an isolated test environment. No external packages or fonts vendored.

Scientific native additions: optional SciPy, Xarray, NumPy, Rasterio, GeoPandas, pyogrio, Shapely and openpyxl. Local fixture environment reported SciPy 1.17.0, Xarray 2026.4.0, Rasterio 1.5.0, NumPy 2.3.5. NetCDF fixture used scipy backend; netCDF4/h5netcdf were unavailable. No automatic installation or unsupported backend claim.

The isolated native CI job uses requirements-ci.txt with pinned direct dependencies, not a complete transitive lock or rights audit. No install on the researcher's computer. Optional fixtures must not be skipped in that job.
