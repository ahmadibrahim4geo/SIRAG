# Native raster scientific products / التحليلات الراسترية

Four new native workflow adapters (22 total) produce actual checked GeoTIFFs. Use the explicit file/authorization contract in [native workflow](NATIVE_RESEARCH_WORKFLOW.md).
- terrain-product: aspect, TPI, Riley TRI, hillshade, Laplacian and directional second derivatives; no flat aspect or unsupported edge extrapolation.
- spectral-product: NDVI, NDMI, NBR, NBR2, NDSI, MNDWI, NDWI-McFeeters, NDBI, SAVI, EVI, MSAVI, BSI. Declare ordered band roles and QA-reviewed already scaled surface reflectance. SAVI requires L. No sensor band assumption, no automatic masking or harmonization.
- cost-distance: explicit resistance/cost per metre and source raster; Dijkstra, 4/8 connectivity, optional diagonal corner barriers. Unreachable cells NoData.
- drainage-product: D8 direction, accumulation, single outlet basin mask, stream mask. Optional flat routing toward cells draining to lower elevations; unresolved flats remain terminal. No assumed outlet outside grid, no breach/hydraulic simulation. Counts conserved and watershed agrees with accumulation.

Operational source references reviewed:
https://gdal.org/en/stable/programs/gdaldem.html (terrain derivatives);
https://www.usgs.gov/landsat-missions/landsat-surface-reflectance-derived-spectral-indices (Landsat index family);
https://grass.osgeo.org/grass-stable/manuals/r.cost.html and https://pro.arcgis.com/en/pro-app/3.4/tool-reference/spatial-analyst/how-the-cost-distance-tools-work.htm (cost accumulation);
https://grass.osgeo.org/grass-stable/manuals/r.watershed.html (drainage and flat-area limitations).
The implementations are explicit bounded variants, not asserted equivalent to commercial/GRASS/GDAL results. Tests use synthetic GeoTIFFs; primary literature, real regional validation and scale suitability remain separate.
