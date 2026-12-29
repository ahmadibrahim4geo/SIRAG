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
  - **Sentinel-2 L2A Baseline 04.00+ (since 2022-01-25):** Raw DN requires `(DN - 1000) / 10000` (never double-apply on harmonized/float reflectance); mask `SCL` codes `0, 1, 3, 8, 9, 10, 11`; verify clear-water NIR median (`<= 0.05`; `> 0.10` signals missing offset).
  - **Object Detection GSD Gate:** Require `3–5` pixels across the smallest target dimension for detection and `>= 10` pixels for clean outlines (e.g., `<= 0.5 m` for trees/houses, `<= 0.3 m` for cars/solar panels; never count individual trees on `10 m` Sentinel-2). Never analyze commercial basemap tiles (`Google`/`Bing`/`Esri`) or deliver raw chat-VLM counts; deduplicate tile-edge overlaps by `IoU` in a metric CRS and score 1-to-1 (`Precision`/`Recall`/`F1` at `IoU = 0.5`) against an independent reference sample.
- **CRS Measurement Safety & Vertical Datums:** Never measure planar area or distance in `EPSG:4326` or `EPSG:3857`; reproject (`-t_srs`) to the appropriate local UTM/national/equal-area grid and never mix `EGM2008` (Copernicus DEM), `EGM96` (SRTM), and ellipsoidal GPS heights without geoid transformation.
- **Climate, Weather & Reanalysis (`ECMWF / Copernicus CDS & ADS`):** Distinguish gridded reanalysis (`ERA5`/`ERA5-Land`, `0.25°`/`0.1°`, `K/m/Pa`) from direct station observations (`SYNOP`/`METAR`) and operational forecasts (`IFS`/`AIFS Open Data`, `CC-BY-4.0`) and air-quality products (`CAMS`). Validate requests and licences in keyless dry-run mode first (`~/.cdsapirc` vs `~/.adsapirc`; Lambert `CARRA`/`CERRA` require `area` + `grid` together), deaccumulate strictly within the same forecast cycle/member without converting missing hours to zero, and preserve mandatory Copernicus C3S/CAMS/ECMWF attributions and DOIs.
- **Reusable Research Scripts & GIS Tool Wrappers:** Organize produced scripts, data, imagery, and maps inside the project delivery structure (`DELIVERY_MANIFEST.json` v2) and optionally wrap parameterized scripts as ArcGIS Pro `.pyt` or QGIS Processing tools (disclosing `NOT_RUN` until executed in the target desktop engine).
- **Spatial Statistics & MCDA:** Verify spatial weights, edge effects, MAUP, autocorrelation assumptions, criteria normalization, and weight sum (= 1.0) with sensitivity disclosure.

## Unified Geo-Data, Statistics, GeoAI & Cartography Workbench (`/سراج بيانات` · `/SIRAG data`)
- One unified entry point (`/سراج بيانات`, `/SIRAG data`, plus aliases `/سراج جيو`, `/SIRAG geo`, `/سراج خرائط`, `/سراج إحصاء`, `/سراج geoai`, `/سراج gis`) automatically inspects data structure and researcher intent across all **30 geospatial, statistical, GeoAI, cartography, and spatial QA skills** and **8 internal pipelines** (inspection & data smells -> authorized discovery/PyGeoFetch -> ETL/derived layers -> statistics/MGWR/equations -> spatial/terrain/hydrology/groundwater/climate/IoT modeling -> remote sensing & GeoAI leakage QA -> scientific cartography/maps -> mandatory 5-axis post-run validation `sirag_geo_post_run_validate` & `DC-xxx`).
- Unifies execution across open Python libraries (default), optional PyGeoFetch EO streaming, localhost-only live ArcGIS Pro MCP (`127.0.0.1:6520` unbundled AGPL for 3.7+ with `execute_arcpy_code` blocked; MIT `sirag_pro_mcp_bridge.pyt` on `127.0.0.1:8765` for 3.0–3.8 with Dual-Key Safety Gate), headless ArcGIS Pro/ArcMap/QGIS/Global Mapper (`.gms`), and opt-in Esri Official MCP — with zero silent engine substitution.
- Integrates automatically into all 4 research personas: full plan-bound production inside `Researcher`, non-destructive table/map/CRS audit inside `Reviewer`, strict read-only critique inside `Examiner`, and guided training/result-drafting inside `Mentor & Writer`.
