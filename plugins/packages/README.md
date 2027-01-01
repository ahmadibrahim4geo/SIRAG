# SIRAG release and platform archives

The [literature update for SIRAG 4.8.0](https://github.com/ahmadibrahim4geo/SIRAG/releases/tag/v4.8.0-literature.1) includes the offline researcher package and world map in the local runtime. Install the framework or a native plugin for `/سراج باحث` and `/سراج أدبيات`. Use the LRA companion to run an independent literature review. The release provides SHA-256 checksums for all ZIPs. The [original 4.8.0 release](https://github.com/ahmadibrahim4geo/SIRAG/releases/tag/v4.8.0) remains available.

The ten tracked [portable ZIPs](https://github.com/ahmadibrahim4geo/SIRAG/tree/main/plugins/packages) in this directory contain the canonical `4.8.0` workflow and notice staged for each host and verified against [`SHA256SUMS`](https://ahmadibrahim4geo.github.io/SIRAG/plugins/packages/SHA256SUMS) by the `tracked-package-sync` CI gate (`python scripts/check_skill_archives.py --tracked-only`, `0` stale entries).

The six native plugin packages include the local MCP runtime with 45 tools and all 61 specialist skills. You can build them locally with `python scripts/build_skill_bundle.py --native --out dist/native`. [Installation instructions](../INSTALL_EN.md#native-plugins-with-local-mcp) · [دليل التثبيت بالعربية](../INSTALL_AR.md#native-plugins)
