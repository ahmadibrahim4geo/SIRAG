# Optional GIS adapters

Install nothing automatically. `python scripts/inspect_engines.py` probes availability only. With authorized local GeoPandas-compatible data use `python scripts/native_gis.py buffer input.gpkg output.gpkg --distance 100`; source CRS must be projected meters. Clip and reproject are available with explicit mask/target CRS. Rasterio NDVI: `python scripts/native_gis.py ndvi nir.tif output.tif --red red.tif` with explicit scale/offset and already masked reflectance data. New outputs only, no implicit resampling, no unknown CRS. These adapters have not been executed on a native Python GIS environment in this run; fixture tests are provided. Pure numerical scientific tools in `scripts/scientific.mjs` were exercised on known-answer arrays, not native GIS data. No ArcPy/PyQGIS, licensed extensions, regional model, or product-level validation claim.

## Tested native extensions

Separate local tools `terrain_native.py`, `network_native.py` and `map_native.py` have now run successfully on synthetic real GeoTIFF/GeoPackage files. They cover Horn slope, strictly descending D8 flow, aligned weighted overlay, nearest directed road facility and Arabic choropleth PNG. These are distinct from the earlier untested `native_gis.py` functions. See [Native extensions](NATIVE_EXTENSIONS.md) and the evidence report.
