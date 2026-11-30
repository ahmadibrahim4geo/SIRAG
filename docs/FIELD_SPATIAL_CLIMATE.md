# Field research, spatial services, climate and landscape analysis

These optional, local numeric helpers use researcher-approved input and explicit parameters. None downloads observations, generates participant responses, or establishes scientific validity merely by running. For larger datasets, real GIS layers and inferential analysis, select a verified engine and complete the MethodCard.

| Operation (CLI) | Input and result | Boundary |
|---|---|---|
| sampleSize | Probability-sample proportion precision, finite population correction, design effect and response assumption | Not a statistical power calculation or representativeness guarantee |
| allocateStrata | Integer population sizes and total sample; exact proportional allocation | No sampling of people |
| codebook | Survey items, explicit objectives, codes, missingness and sensitive flags | Structural review only |
| cronbachAlpha | Authorized complete reviewed item matrix | Internal consistency, not validity or unidimensionality |
| networkCosts | Explicit directed graph, costs, origin/destination sets and unit | No topology, travel speed or service-area polygon inferred |
| weakComponents | Weak components, isolates and distinct-neighbor counts | Not directed connectivity |
| quadrat | Half-open rectangular metric grid and counts | No inference, clipped quadrats or edge correction |
| localMoran | Values and nonnegative, zero-diagonal supplied weights | Descriptive statistic and quadrants, no significance |
| serviceCoverage | Population and verified zone costs at an explicit threshold | Null costs are reported separately |
| dailyClimate | Daily Gregorian series, interval, period, variable unit and aggregation | Incomplete periods yield null; DJF named by January year |
| categoricalChange | Equal-area aligned grids, explicit cell area and class IDs | No independent classification validation |
| landscapePatches | Class area, patch counts, largest/mean patch area under 4/8 adjacency | Not ecological connectivity or habitat quality |

Run `node scripts/sirag.mjs OPERATION authorized-input.json`. Payload keys are defined in the CLI dispatch and individual module signatures. Review the documented limitations and use `node --test tests/field_research.test.mjs tests/spatial_services.test.mjs tests/climate_landscape.test.mjs` for known-answer tests. The 13 test cases passed in an isolated V8 harness; native Node runner and actual regional data remain unverified. Evidence: field-research-evidence.json, spatial-services-evidence.json and climate-landscape-evidence.json in reports/.

For fieldwork, collect only necessary data, document permission, consent and sampling design, keep identifiable records local, and perform a genuine pilot. For spatial work, verify CRS, topology, resolution and weights. For climate aggregation, confirm whether observations are accumulated amounts, means, extrema or instantaneous measurements before choosing the calculation; do not use a simple mean for accumulated precipitation. For landscape work, document class definitions, resolution and adjacency, and review classification accuracy and study boundaries.

## Hydrology extension

`d8Catchment` accepts a bounded metric DEM array, explicit horizontal and vertical metre confirmation, zero-based outlet row/column IDs, and a stream threshold in contributing cells. Returns directions, accumulation, upstream cell membership and area at each outlet, and a binary stream mask with null NoData. Strict downhill paths only: no depression fill, breach, flat routing, external inflow or discharge. Nested basins can overlap. It is not a flood forecast or a complete watershed GIS export. Three V8 known-answer/refusal cases passed; see `reports/hydrology-extension-evidence.json`.

## Source evidence

See [field-spatial-climate-sources.json](../knowledge/methodologies/field-spatial-climate-sources.json). Primary scientific article metadata/abstract excerpts (Cronbach, Anselin, O'Callaghan and Mark) are separate from operational and official documentation (CDC, Esri, GeoDa, FRAGSTATS and NOAA). No full-text scientific support review or native software equivalence is claimed. DJF is a calendar grouping; the names of seasons depend on hemisphere and local climate.
