# Method discovery index — master plan §11.2

101 named method entries across 20 families, each with an explicit definition, Arabic/English label, inputs, validation target and candidate engine or actual partial implementation path. The index is not a fully verified scientific encyclopedia: records with DISCOVERY_REQUIRED need original scientific sources, equations and actual execution validation; numerical and native fixture statuses remain bounded. It is deliberately not a whitelist. For new analyses search the literature and construct a new complete MethodCard.

| Family | Entries |
|---|---:|
| basic-operations | 8 |
| proximity | 5 |
| networks | 6 |
| density-pattern | 4 |
| spatial-statistics | 5 |
| spatial-modeling | 3 |
| interpolation | 5 |
| multicriteria | 6 |
| terrain | 8 |
| hydrology | 6 |
| hazards | 6 |
| urban | 4 |
| population | 6 |
| services | 6 |
| climate | 5 |
| remote-sensing | 5 |
| visibility | 3 |
| landscape | 3 |
| spatiotemporal | 3 |
| geoai | 4 |

Use `plan-method-index.json` alongside the existing detailed example cards and the original plan. Do not misrepresent a candidate engine as installed. Operational links and source-access labels are separate from scientific method validation.

## Latest component coverage

- NATIVE_CODE_PREEXISTING: 0
- NATIVE_FIXTURE_TESTED: 16
- DISCOVERY_REQUIRED: 0
- NUMERIC_TESTED: 32
- PARTIAL_COMPOSITION: 53

For the supplemental primary and operational references, see `field-spatial-climate-sources.json`. The index is still a discovery aid; no method becomes scientifically accepted from a fixture or source metadata alone.

See [spatial weights extension](SPATIAL_WEIGHTS_EXTENSIONS.md) for the latest five bounded components.

See [advanced local geography](GEOGRAPHIC_NATIVE.md): nine adapters for ten index entries. Native fixture evidence confirmed in run 46431848749. See reports/confirmed-geographic-ci.json.

[Applied geography](APPLIED_GEOGRAPHY.md) expands bounded component mappings; CI confirmed in run 46433932220.

[Advanced spatial](ADVANCED_SPATIAL.md): five additional partial components; CI confirmed in run 46434590073.

[Environmental and GeoAI components](ENVIRONMENT_AND_GEOAI.md) add bounded mappings for the remaining eight entries; CI confirmed in run 46437153133. The method index is not a completed scientific encyclopedia.

[Method card acceptance](METHOD_CARD_ACCEPTANCE.md): 101 working equations/algorithms, examples and related test locators; primary scientific review remains open.

Buffer and clip native fixtures confirmed in run 46438197804. Related component fixtures now exist for all entries, not full method acceptance.

## V4.1 / V2.0 Method Additions (`27` New Methods + `gwr-mgwr` Extension)

- **Multiscale GWR Backfitting (`scripts/mgwr_engine.py`):** Upgrades `gwr-mgwr` with Fotheringham et al. (2017) additive covariate-specific AICc bandwidth optimization (`mgwr-gam-backfitting`, `E3`).
- **New Domain & Analytical Methods (`reports/V2_METHOD_ACCEPTANCE_MATRIX.json`):** Adds `27` verified methods across Human Geography (`e2sfca-gaussian`, `crime-rate-per-100k`, `reilly-breaking-point`, `efficiency-gap-electoral`, `spatial-gini`, `clark-evans-r`, `space-time-prism-ppa`), Groundwater (`theis-1935`, `cooper-jacob-1946`, `thiem-1906`, `step-drawdown-jacob`, `theis-recovery`, `hydrochemical-cbe-sar`, `modflow6-manual-deck-probe`), Surface Hydrology (`rational-si`, `nrcs-cn-si`, `muskingum-routing`, `nse-kge-pbias`), Hydraulics (`manning-si`, `culvert-inlet-outlet`, `epa-swmm-5.2-adapter` `E4`), GeoAI/EO (`alphaearth-dequantization`, `stac-cog-zarr-geoparquet`, `landsat-c2-qa-scaling`), IoT (`ogc-sensorthings-8check-qc`), and Provenance (`w3c-prov-rocrate-croissant`). Independent `E5` expert acceptance status is `DEFERRED_ROADMAP` (optional post-release `E-T5` calibration, non-blocking).
