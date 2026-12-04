# Recipe P3: Authorized Data to Scientific Maps & Charts (MAP_FROM_DATA)

## Purpose
Turn verified spatial or tabular data cleanly into publication-grade Arabic/English maps and charts without generating an unsolicited full thesis.

## Workflow Steps
1. Verify CRS, attributes, NoData sentinel, units, and normalization (`count` vs `rate/km2`).
2. Query `lookupGeospatialVisualAndMethodGuidance` (`map-type-bank.json`, `palette-bank.json`).
3. Render with verified local libraries and include attribution, CRS and units. Read the output back against source values and inspect the layout before marking it `DELIVERED`. Select a desktop tool only for an explicit native requirement.
