# Native raster scientific products / التحليلات الراسترية

Use the explicit file and authorization contract in [native workflow](NATIVE_RESEARCH_WORKFLOW.md) to produce checked GeoTIFFs.
- terrain-product: aspect, TPI, Riley TRI, hillshade, Laplacian and directional second derivatives; no flat aspect or unsupported edge extrapolation.
- spectral-product: NDVI, NDMI, NBR, NBR2, NDSI, MNDWI, NDWI-McFeeters, NDBI, SAVI, EVI, MSAVI, BSI. Declare ordered band roles and QA-reviewed already scaled surface reflectance. SAVI requires L. No sensor band assumption, no automatic masking or harmonization.
- cost-distance: explicit resistance/cost per metre and source raster; Dijkstra, 4/8 connectivity, optional diagonal corner barriers. Unreachable cells NoData.
- drainage-product: D8 direction, accumulation, single outlet basin mask, stream mask. Optional flat routing toward cells draining to lower elevations; unresolved flats remain terminal. No assumed outlet outside grid, no breach/hydraulic simulation. Counts conserved and watershed agrees with accumulation.
- `viewshed` calculates visibility from one cell centre on a north-up metre-projected DEM. Values are `0` blocked, `1` visible, `2` outside the analysis radius, and raster NoData for unresolved visibility. The output preserves the source extent, grid and CRS.

### Visibility step

Provide a scaled, single-band elevation GeoTIFF with up to 128 rows and 128 columns, elevation in metres, and a study radius of at most 20 km. Supply observer coordinates in the DEM projection, heights above the surface in metres, and the reviewed flat-earth assumption. The workflow records the input coordinates, the containing zero-based row and column, and the cell-centre coordinates used by the model. Select the radius based on resolution and whether ignoring curvature, refraction, structures and vegetation is suitable for the study.

```json
{
  "id": "park-visibility",
  "operation": "viewshed",
  "method_id": "viewshed",
  "purpose": "Visibility from a synthetic scenic viewpoint",
  "inputs": ["dem"],
  "parameters": {
    "observer_xy": [300004, 3299973],
    "observer_height_m": 1,
    "target_height_m": 1,
    "max_distance_m": 31,
    "vertical_metres": true,
    "flat_earth_confirmed": true
  }
}
```

The model casts rays between cell centres over piecewise-constant elevations. A known obstruction blocks the ray even if another intersected cell is missing. Other rays crossing unknown terrain produce NoData. The rectangular-grid fixture verifies classes, input integrity, location and readback of the raster. Site suitability and field validation remain separate.

Operational source references reviewed:
https://gdal.org/en/stable/programs/gdaldem.html (terrain derivatives);
https://www.usgs.gov/landsat-missions/landsat-surface-reflectance-derived-spectral-indices (Landsat index family);
https://grass.osgeo.org/grass-stable/manuals/r.cost.html and https://pro.arcgis.com/en/pro-app/3.4/tool-reference/spatial-analyst/how-the-cost-distance-tools-work.htm (cost accumulation);
https://grass.osgeo.org/grass-stable/manuals/r.watershed.html (drainage and flat-area limitations).
The implementations are explicit bounded variants, not asserted equivalent to commercial/GRASS/GDAL results. Tests use synthetic GeoTIFFs; primary literature, real regional validation and scale suitability remain separate.
