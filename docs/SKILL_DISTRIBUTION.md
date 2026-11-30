# Distribution

`standalone/SKILL.md` is the canonical portable guidance. The repository-root `SKILL.md` is generated from it with framework references by `scripts/build_skill_bundle.py --sync-root`; build without that flag verifies equality. ZIP staging normalizes the package directory to `sirag`. No native platform adapters or release yet. Archive construction is limited to selected development files, excludes private research data and does not grant a license. Do not publish a release before tests and owner approval.
