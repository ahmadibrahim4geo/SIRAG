# Offline catalog adapter

Pinned [master index](https://github.com/ahmadibrahim4geo/gis-data-repositories-professional-2026/blob/a82e70886be723ddd0bfa63c0dec50b346a36655/data/master_index.csv). Provide an authorized local copy of the CSV (do not mirror it in SIRAG). Run `node scripts/query_catalog.mjs /path/to/master_index.csv "climate Egypt"`. Searches metadata, not live endpoints; all results retain UNVERIFIED access and rights. No download, network request or API use. Verify the original publisher before research. Parser/filter executed against the retrieved header and three sample rows plus an Arabic fixture; Node file I/O and full CSV not yet tested.

See [expanded discovery](../../docs/GEOGRAPHIC_DATA_DISCOVERY.md) for bilingual registry and three optional STAC metadata adapters. The 2660 count is README-reported; current master CSV full inventory and live access not independently tested in this change.
