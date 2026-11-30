# General native GIS workflow / سير عمل GIS على الملفات الفعلية

The numerical workflow and school example are not the general native engine. This independent local runner composes 23 built-in file adapters: raster alignment, slope/flow, proximity, depression fill, normalized overlay, NDVI, Landsat ST, categorical change; vector buffer, clip, reproject, intersect, union, erase, dissolve, join; normalized polygon choropleth. Each output is a real file; each step and its upstream provenance, hash, parameters and status are recorded. No arbitrary shell or network; unknown methods trigger discovery or separately reviewed implementation.

```sh
python scripts/native_workflow.py /private/authorized-config.json /private/new-output-folder
```

Example contract/config outline (replace with real authorized local paths and scientifically reviewed parameters):
```json
{"id":"terrain","question":"What is the local slope?","contract":{"task_id":"terrain","intent":"local terrain analysis","allowed_actions":["read","analyze","create_output"],"forbidden_actions":["publish","upload","overwrite"],"network_policy":"DENY","data_policy":"LOCAL_ONLY","contains_personal_data":false,"output_authorized":true,"input_paths":["/private/dem.tif"]},"inputs":{"dem":{"path":"/private/dem.tif","source_id":"D1","description":"Verified DEM, elevation in metres"}},"steps":[{"id":"slope","operation":"slope","method_id":"horn-slope","purpose":"Slope raster","inputs":["dem"],"parameters":{"vertical_metres":true}}]}
```

Output IDs can serve as later inputs. Preflight checks all input names, order, format, explicit paths and authorizations before creating a new private directory. Input hashes and output integrity checked. Self-contained TIFF/GPKG only; reject WAL and raster sidecars. Actual permissions, licenses, scientific fit, CRS suitability, map and host validation remain separate. Choropleth requires a supplied authorized local font. Clip and map preserve supplied rates, not re-estimate population after clipping. No automatic data download, rewriting of original files or publication. No dynamic installation.

Known-answer tests: terrain slope and categorical change chained to proximity; vector clip chained to map; unauthorized file, unsupported operation and failed-step termination. Results only after CI. All examples synthetic, not regional measurements.

See [raster science](RASTER_SCIENCE.md) for additional terrain, spectral, cost and drainage products.

Geometry repair is an explicit operation, never an implicit part of reprojection: `repair-polygons` with layer, ID field, recognized equal-area diagnostic CRS, max relative area change and explicit approval. See `scripts/geometry_repair.py`.
