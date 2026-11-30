# P0 GIS Development Skills crosswalk

Source commit: `ff570b724e353f78eb324d93c8454b06f4f49a21`. Nine first-50-line excerpts inspected in this batch, in addition to earlier data-discovery/catalog/API excerpts. The upstream material is reference-only. No source copied, code executed, dependencies installed or native host acceptance asserted.

| Upstream component | Blob SHA | SIRAG adaptation or outstanding gap |
|---|---|---|
| geospatial-data-processing | `911ccfa54869d0540477fc6bc9a20ecc6d38347e` | Explicit CRS/axis/units, geometry and NoData checks; deterministic core plus native adapters. |
| remote-sensing-pipelines | `312ba958cc21793888a6573b91d517a7f74c60d9` | Product-specific scaling, masks, band mappings and index interpretation; current SIRAG NDVI subset does not establish comprehensive remote-sensing coverage. |
| terrain-hydrology-lidar | `fc8e7a71bbc8bc99f627e6595f48c6374ddd882e` | Elevation datum, resolution, unit validation and known-answer slope fixtures; full hydrology and point-cloud analysis still open. |
| arcgis-toolbox-engineering | `a1ddd9d33ac99d28db104464f08aa7e3f0a4a0af` | Version-specific ArcPy and real project/toolbox examples; no native ArcGIS test inferred. |
| qgis-plugin-development | `90288e90e12af55fb10cde80a8626f33e31299e2` | QGIS version, Processing algorithm and GUI acceptance; distinguish headless engines and installed host. |
| geospatial-web-mapping | `0a611835f7c9f0658a68ae29665daad8d4d85d0e` | Web products only when requested; basemap license, offline constraints and real rendering validation. |
| kml-kmz-engineering | `8361e62569acbdb7187c0ddf84de263592eb020c` | Separate parse/render/edit/roundtrip status; preserve KML extensions, hierarchy and assets; ZIP safety. |
| geospatial-ai-agents | `32db36a1030740edad68918d84c4529e595cf611` | Typed actions, deterministic spatial engine, actual capabilities, bounded retry, journal and evidence; no arbitrary external execution. |
| AAREF | `8fc90063e188884d0d98c364e6831236e13918dc` | Adaptive effort separate from impact/authorization. Reuse canonical owners and evidence rather than duplicating skills. |
