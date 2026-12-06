# SIRAG 4.1.0 development archives

The ten [portable ZIPs](https://github.com/ahmadibrahim4geo/SIRAG/tree/main/plugins/packages) contain the canonical workflow and notice, staged for each platform. Match your download against the [SHA-256 list](https://ahmadibrahim4geo.github.io/SIRAG/plugins/packages/SHA256SUMS). The verification script compares the archives with those digests and the canonical source bytes.

For the six host-specific packages that include a local MCP runtime, sign in to download `sirag-development-packages` from **Artifacts** in a successful [GitHub Actions run on main](https://github.com/ahmadibrahim4geo/SIRAG/actions/workflows/validate.yml?query=branch%3Amain). The artifact expires after 14 days. Build locally at any time with `python scripts/build_skill_bundle.py --native --out dist/native`. The native filenames end with `-plugin-dev.zip`. [Installation instructions](../INSTALL_EN.md#native-plugins-with-local-mcp)
