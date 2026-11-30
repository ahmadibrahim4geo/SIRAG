# Local scientific native adapters

Install only the explicitly needed optional libraries in an authorized environment. These are bounded development adapters.

| Operation | Invocation | Evidence and limit |
|---|---|---|
| Mixed inventory | `python scripts/inventory_extended.py /authorized/data --deep` | CSV, XLSX, GPKG, NetCDF and GeoTIFF metadata tested; recognition is not reading. |
| NetCDF | `python scripts/scientific_native.py netcdf data.nc` | CF attributes, dimensions, calendar, fill value; no aggregation. |
| Align raster | `python scripts/scientific_native.py align source.tif --reference grid.tif --target new.tif --kind categorical` | Nearest for categorical; bilinear for continuous. Not mass-conserving. |
| Welch test | `python scripts/scientific_native.py welch authorized.json` | Two-sided p-value, df, mean difference and CI; explicit assumptions required. |
| Polygon overlay | `python scripts/vector_native.py intersect areas.gpkg areas result.gpkg --other mask.gpkg --other-layer mask` | Intersect/union/erase; valid polygon partitions and projected metre CRS. |
| Dissolve | `python scripts/vector_native.py dissolve areas.gpkg areas result.gpkg --group category` | Only grouping and geometry retained; no silent aggregation. |
| Spatial join | `python scripts/vector_native.py spatial-join a.gpkg areas result.gpkg --other b.gpkg --other-layer areas --predicate intersects` | Left join retains unmatched records and pair counts. |

Welch input: arrays `a`, `b`, optional `confidence`, and `assumptions` object with true `independent_groups`, `independent_observations`, `distribution_appropriate`, `no_unmodeled_spatial_temporal_dependence`, `sampling_design_reviewed`. These flags must follow actual scientific review, not be set by default. Evidence: `reports/scientific-native-evidence.json`, `reports/vector-native-evidence.json`, `reports/inventory-extended-evidence.json`. Optional dependencies: SciPy, Xarray, NumPy, Rasterio, GeoPandas, pyogrio, Shapely, openpyxl. No proprietary host acceptance.
