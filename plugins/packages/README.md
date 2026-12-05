# SIRAG 4.0.1 development archives

The ten portable ZIPs contain the canonical workflow and notice, staged for each platform. Match your download against the [SHA-256 list](SHA256SUMS). The verification script compares the archives with those digests and the canonical source bytes.

For the six host-specific packages that include a local MCP runtime, use the `sirag-development-packages` artifact from a successful [GitHub Actions run](https://github.com/ahmadibrahim4geo/SIRAG/actions/workflows/validate.yml) or build locally with `python scripts/build_skill_bundle.py --native --out dist/native`. Their filenames end with `-plugin-dev.zip`. [Installation instructions](../INSTALL_EN.md#native-plugins-with-local-mcp)
