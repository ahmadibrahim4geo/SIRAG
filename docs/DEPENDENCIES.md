# Runtime dependencies and rights

The standalone skill requires a Markdown-compatible host. The tested local configuration uses Node.js 22 or newer and Python 3.13. Create an isolated Python environment for local executable features and tests.

| Use | Prerequisites |
| --- | --- |
| Local MCP with text and document checks | Node.js and Python. Install `lxml`, `python-docx`, `Pillow`, and `defusedxml` for their document and translation-memory paths. Set `SIRAG_PYTHON` to the environment's interpreter if the host selects a different Python. |
| Offline validation and packaging | [Core CI dependencies](../requirements-core-ci.txt), including `pyarrow` for the Parquet benchmark fixture. |
| GIS and full library validation | [Full CI dependencies](../requirements-ci.txt). Optional desktop applications require their own supported runtimes and licenses. |
| GeoLex lookup | Python's SQLite must support FTS5. The runtime uses a source-versioned index under the system temporary directory. Set `SIRAG_GEOLEX_CACHE_DIR` if the host needs another writable cache. Optional source imports use `SIRAG_GEOLEX_SOURCE_CACHE` or `dist/geolex-source-cache`. |

Use `python scripts/inspect_engines.py` to inspect capabilities. The [MIT code license](../LICENSE) and [third-party data terms](../DATA_LICENSES.md) apply to their respective contents.

Native extensions optionally use PyMuPDF, python-docx, openpyxl, lxml, numpy, rasterio, pyproj, geopandas, networkx, shapely, pyogrio, pandas, Pillow with RAQM, and fontTools; a local appropriately licensed font with Arabic and Latin coverage is needed for Arabic maps. Tested library versions are recorded in reports/native-extension-evidence.json. Map fixture uses Pillow's get_flattened_data method; older Pillow versions may require upgrading in an isolated test environment. No external packages or fonts vendored.

Scientific native additions: optional SciPy, Xarray, NumPy, Rasterio, GeoPandas, pyogrio, Shapely and openpyxl. Local fixture environment reported SciPy 1.17.0, Xarray 2026.4.0, Rasterio 1.5.0, NumPy 2.3.5. NetCDF fixture used scipy backend; netCDF4/h5netcdf were unavailable. No automatic installation or unsupported backend claim.

The isolated native CI job uses requirements-ci.txt with pinned direct dependencies, not a complete transitive lock or rights audit. No install on the researcher's computer. Optional fixtures must not be skipped in that job.

## Dependency license evidence and distribution boundary

The [CI license receipt](../execution/P01/dependency_license_receipt_48317295970.json) records the installed declarations for 46 Python distributions in the full native fixture environment at commit `a6d65ef`. These are not license approvals. In particular, PyMuPDF declares AGPL/commercial dual licensing, python-bidi declares LGPL, and certifi declares MPL-2.0. The exact applicable obligations and embedded native components require review before any redistribution or integration-policy decision. SIRAG's MIT license does not relicense dependencies. The development archive builder excludes installed/vendored dependency paths; its source manifest is not itself proof that every third-party data item is cleared. No automatic package installation or license change is introduced.
