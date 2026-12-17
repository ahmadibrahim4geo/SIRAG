# 05 — GIS, Cartography, Hydrology, Groundwater & Geoscience Invariants

## Spatial Data & CRS Invariants
- Always record AOI, period, variable, denominator, units, CRS (`EPSG`), scale, accuracy, data origin, and license.
- **Unknown CRS stays unknown:** Never guess or silently assign a projection; inspect `.prj`, GeoPackage SRS, or raster metadata first.
- Inventory authorized local paths only; reject symlink/junction escapes and protect raw inputs as read-only copies.
- Default to verified local libraries (GDAL, GeoPandas, Shapely, Rasterio, PROJ, PyQGIS/Python) unless the user explicitly requires a desktop GIS backend (QGIS/ArcGIS Pro/ArcMap).
- Distinguish road-network distance from straight-line Euclidean distance, susceptibility from risk, and missing data (`NoData`) from zero.

## Cartography & Visual Quality
- Use normalized choropleth maps for **rates/ratios** and proportional symbols for **counts** — never map raw totals as unnormalized choropleths.
- Match palette type to data scale (sequential for ordered magnitudes, diverging around meaningful midpoints, categorical for nominal classes) and screen grayscale/color-vision contrast.
- Every measured map requires data provenance, CRS, scale/units, readable legend, NoData handling, and alignment between legend classes and underlying values. Conceptual diagrams must be labeled as conceptual, never as measured maps.

## Terrain, Hydrology, Groundwater & Remote Sensing Guards
- **DEM & Terrain:** Verify DEM source, vertical datum, cell size, projected metric CRS, and slope units before computing derivatives.
- **Hydrology:** Flow accumulation is **not** discharge and **not** flood depth; document sink filling, flow algorithm, and stream threshold explicitly.
- **Groundwater:** Treat hydrogeology/groundwater research as an independent domain (no forced GIS/MODFLOW when not requested); check units, hydraulic head datum, charge balance error (CBE), and boundary conditions.
- **Remote Sensing:** Check sensor bands, acquisition dates, cloud/QA masks, reflectance scale/offset factors, and spectral index validity; never mix unharmonized products silently.
- **Spatial Statistics & MCDA:** Verify spatial weights, edge effects, MAUP, autocorrelation assumptions, criteria normalization, and weight sum (= 1.0) with sensitivity disclosure.
