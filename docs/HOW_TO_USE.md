# Use SIRAG

Choose a mode, output language, source/search/review languages, scope and allowed files/actions. Use the portable skill alone for guidance or the full repository for optional executable tools. Arabic and English have dedicated guidance; other languages use supported language-aware workflows, with actual host capability checked. [Multilingual research](MULTILINGUAL_RESEARCH.md).

Example: `node scripts/sirag.mjs coordinates authorized-input.json` for explicit WGS84 column/axis checks; `python scripts/review_modes.py manuscript.docx` for report-only eligible runs; `python scripts/research_project.py config.json data.csv /private/new-project` for a bounded authorized descriptive project. See the tool-specific documentation, never assume a full research workflow is appropriate to a small request.

Run `node --test tests/*.test.mjs`, `python -m unittest discover -s tests -p 'test_*.py' -v` and `python scripts/build_skill_bundle.py --out dist` in an authorized local checkout. Prior native fixture tests and V8 rechecks are recorded, but full native checkout/host acceptance remains open. Do not install automatically or publish private data.
