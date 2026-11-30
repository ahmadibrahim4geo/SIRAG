---
name: data-source-discovery
description: "Find original producers and metadata, coverage, access, license and resolution; no download without policy permission."
metadata:
  version: "0.2.0-dev"
---
# data-source-discovery

## Activation and input
Theme, AOI, dates, resolution, access policy. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Search pinned catalog locally if available
2. identify original publisher and dataset product
3. inspect access, license, coverage, effective accuracy and sample
4. separate reference search from data download.

## Output contract
DatasetRecord and alternative options. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
Catalog link is not proof of availability or permission.

## Resources
Detailed governing requirements: [master plan §9](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Expanded implementation path
Use official registry evidence, `powerRequest` for authorized request planning and `powerDaily` for user-provided local JSON; no automatic download.
See [analysis extensions](../../docs/ANALYSIS_EXTENSIONS.md), [method index](../../docs/METHOD_INDEX.md), [scientific native](../../docs/SCIENTIFIC_NATIVE.md), [equations](../../docs/EQUATION_LIBRARY.md), and [provider adapters](../../docs/PROVIDER_ADAPTERS.md).

## Expanded geographic discovery
Use [geographic discovery workflow](../../docs/GEOGRAPHIC_DATA_DISCOVERY.md), owner's current catalog and GIS skills, bilingual candidate directory, and approved STAC metadata search. Distinguish catalog, original producer, dataset and asset; retain unknown rights/coverage/sample status; never fetch assets automatically. Use source-specific provenance template and compare scientific suitability.

See [review and service discovery extensions](../../docs/REVIEW_AND_SERVICE_DISCOVERY.md). Distinguish declared record/report counts or service metadata from actual verified research and data access.
