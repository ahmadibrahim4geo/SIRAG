# GIS execution

1. Record the question and the requested outputs. Use the appropriate subject, statistics and cartography knowledge for the task.
2. Inventory authorized inputs. Record spatial/time coverage, field definitions, CRS, units, denominator, resolution, provenance, license, missing values and data readiness.
3. Choose the method by measurement scale, design assumptions, alternatives, uncertainty and the check needed to verify the result. Coordinate-dependent procedures require a verified CRS. Categorical rasters require category-preserving resampling. Document graph cost units.
4. Reuse verified local libraries and built-in file adapters first. Probe a desktop GIS only for an explicitly requested backend or a required native deliverable.
5. Execute on derived copies and record commands, versions, inputs, parameters and outputs. Independently reopen the results. Check counts, selected values, masks, units, denominators or geometry against a fixture or known observations.
6. Verify maps against class membership, legend, units, CRS, source and rendered labels. Verify tables against source values, totals and missingness. Verify the evidence for each scientific interpretation and record unresolved assumptions and limits.

## General composition
Use [general research workflow](../docs/GENERAL_RESEARCH_WORKFLOW.md) for chained authorized local numerical operations across disciplines. Use a reviewed MethodCard and the applicable file adapter or programming library for file-based work. Keep each calculation tied to the actual research question.

For actual local GeoTIFF/GeoPackage steps use [general native workflow](../docs/NATIVE_RESEARCH_WORKFLOW.md). Chain only methodologically compatible operations with explicit parameters and authorization; preserve input and output hashes. The workflow is not a scientific method selector. For typed geospatial MCP plans, bind `SpatialTypeContract` parameters (`sirag_geo_plan`), inspect engine readiness (`sirag_geo_capabilities`), and record deterministic SQLite lineage (`sirag_geo_execute`).
