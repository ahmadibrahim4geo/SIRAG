# Advanced local geography components / التحليلات الجغرافية المحلية

Invoke `python scripts/geographic_native.py OP authorized.json`. The JSON keys match the explicit function arguments in the module. Optional dependencies: pyproj, NetworkX, SciPy, NumPy, Shapely, Rasterio. Use only authorized local data. The following are **bounded components**, not completed regional analyses.

| Operation | Requirements and result |
|---|---|
| geodesic | a/b [lon,lat], geographic degree CRS, axis_order=lon_lat; ellipsoidal inverse distance/azimuth |
| centrality | nodes, edges, directed, weighted; degree/in-out degree and normalized betweenness |
| kernel-density | points, targets, bandwidth_m, weights, projected metre CRS; quartic intensity at coordinates |
| rbf | points, values, targets, crs, smoothing, allow_extrapolation; thin-plate RBF with convex-hull check |
| curvature | 3x3 window, dx_m, dy_m, vertical_metres; second derivative and Laplacian (not plan/profile curvature) |
| profile | local GeoTIFF source, start/end grid XY, step_m, vertical_metres; sampled distances/elevations with missing values |
| sampled-los | distance_m/elevation_m, observer_height_m, target_height_m, flat_earth_confirmed; sampled obstruction only, no curvature/refraction |
| areal-interpolation | source_zones [{id,wkt,total}], target_zones [{id,wkt}], equal-area CRS, uniform_density_confirmed; estimated totals plus unallocated residual |
| landsat-temperature | raw local ST GeoTIFF, new target, product=C2_L2_ST, valid_range, unit K/C, qa_confirmed; scale existing USGS ST product, preserve NoData |

## Evidence and references

- Geod official API: https://pyproj4.github.io/pyproj/stable/api/geod.html
- NetworkX centrality: https://networkx.org/documentation/stable/reference/algorithms/centrality.html
- Quartic KDE: https://pro.arcgis.com/en/pro-app/3.3/tool-reference/spatial-analyst/how-kernel-density-works.htm
- RBF API: https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.RBFInterpolator.html
- Areal weighting concept: https://gistbok-ltb.ucgis.org/current/concept/AM-02-040
- USGS ST product: https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature
- USGS fill/scale: https://www.usgs.gov/faqs/why-are-fill-values-and-scaling-factors-landsat-collection-2-level-2-products-different-those

Operational documentation and teaching reference were consulted for method selection; full primary scientific literature and regional independent validation remain required. No weights, smoothing, QA or uniform population distribution are inferred from the algorithm. Unknown values stay unknown. The LOS result must never be relabeled a full viewshed or a safe real-world line of sight.

Run `python -m unittest discover -s tests -p 'test_geographic_native.py' -v`. The native CI runner fails on skips. See current GitHub Actions evidence.
