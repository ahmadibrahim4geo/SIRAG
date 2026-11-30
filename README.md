# SIRAG | سِرَاج

**SIRAG — Scientific Intelligence for Research and Analysis in Geography.**

**سِرَاج — الذكاء العلمي للبحث والتحليل الجغرافي.**

*Illuminating Geographic Knowledge — إنارة المعرفة الجغرافية.*

Geographic research intelligence framework — development snapshot `0.2.0-dev`. 54 specialized workflows, 29 task modes, evidence and GIS helpers, optional local Python adapters, and seven portable ZIP packages. **Not a fully accepted scientific or platform release.**

## Start
- [Main skill](SKILL.md), [standalone skill](standalone/SKILL.md), [Arabic README](README.ar.md)
- [Portable platform packages](plugins/packages/), [distribution](docs/SKILL_DISTRIBUTION.md)
- [Tools](docs/EXECUTABLE_TOOLS.md), [native GIS](docs/NATIVE_GIS.md), [DOCX review](docs/DOCUMENT_REVIEW.md)
- [Master plan](docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md), [tracker](docs/IMPLEMENTATION_TRACKER.md), [acceptance report](reports/08_FINAL_ACCEPTANCE_REPORT.md)

## Optional local checks
```sh
node --test tests/*.test.mjs
python -m unittest discover -s tests -p 'test_*.py' -v
python scripts/build_skill_bundle.py --out dist
```

No automatic installation, no mandatory paid service. Native integrations depend on real installed tools and licensing. 52 V8 component checks and 10 native Python fixture checks passed across development batches; all 60 scenarios have partial evidence, none fully certified. The final license and visual branding remain pending.

## Native extension update

Seven new native fixture checks passed on actual synthetic PDF, DOCX, XLSX, GeoTIFF and GeoPackage files. Includes real OOXML revision markup and Arabic map rendering. [Usage](docs/NATIVE_EXTENSIONS.md) · [Evidence](reports/native-extension-evidence.json).

## Research and governance update

[Coordinate, style and writing quality checks](docs/QUALITY_EXTENSIONS.md) · [Privacy and governance](docs/GOVERNANCE_EXTENSIONS.md) · [Five Word review modes](docs/REVIEW_MODES.md) · [Local research project delivery](docs/RESEARCH_PROJECT.md). These are bounded development tools; they do not replace scientific acceptance or native host tests.
