# Applied geographic components / التحليلات الجغرافية التطبيقية

All are bounded development operations, not complete scientific models. JSON CLI: `node scripts/sirag.mjs OP authorized.json`. Use explicit scientific assumptions and authorized data; no external input inferred.

| Operation | Inputs and limit |
|---|---|
| rusle | factors R/K/LS/C/P, units; SI annual product, sheet/rill estimate only |
| populationDistribution | rows id/population/area_km2; density, shares, Hoover concentration |
| serviceEfficiency | rows id/input/output, inputUnit/outputUnit; simple ratio |
| capacityAllocation | demand, facilities, allocations, unit; audit supplied allocations only |
| singleSite | demand [{id,weight}], candidates [{id,eligible,costs}], unit; minimum cost, one facility |
| equityGroups | aggregate rows id/population/covered, minimumGroupSize; suppress small cells |
| precipitationAnomaly | baseline [{year,period,precip_mm}], observed, period; descriptive normal, not SPI |
| urbanGrowth | before/after flattened class cells, urbanCode, cellAreaM2, alignedEqualAreaConfirmed; paired valid support |
| temporalPanel | rows id/period/unit/value, ordered periods, unit, comparableSupport; missingness and descriptive change |
| landsat89Quality | qaPixel, qaRadsat, product=LANDSAT_8_9_C2_L2; conservative QA mask only |

Local GeoTIFF:
```sh
python scripts/raster_operations.py proximity classes.tif new-distance.tif --source-code 1
python scripts/raster_operations.py fill dem.tif new-filled.tif --connectivity 8 --vertical-metres --artificial-sinks-confirmed
```

Proximity uses projected metre cell-centre Euclidean distance, not barrier or network distance. Fill uses priority queue from valid outer-edge cells, NoData barriers, refuses disconnected components. Preserve real depressions outside this simple workflow; no flat routing, breach, discharge or hazard claim. Output source/output hashes and reopened raster check. 

Sources (operational reference/abstract, not independent calibration):
- https://doi.org/10.1016/j.cageo.2013.04.024 — Priority-Flood paper identity/abstract.
- https://www.fao.org/land-water/land/land-governance-and-planning/land-resources-planning-toolbox/detail/universal-soil-loss-equation/en — soil loss concept and factors.
- https://www.usgs.gov/landsat-missions/landsat-collection-2-quality-assessment-bands — sensor-specific QA flags.

Known-answer fixtures: `node --test tests/applied_geography.test.mjs`, `python -m unittest discover -s tests -p 'test_raster_operations.py' -v`. New native CI evidence required. Field ethics, thresholds, scientific sources, real data and independent validation remain mandatory when applicable.
