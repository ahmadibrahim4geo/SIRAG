# SIRAG DIA Recipes Index (DIA1–DIA17)

Each recipe maps an Arabic diacritization request pattern to `scripts/diacritization/` operations (`D0–D5` + 9 independent ops), protected-span rules, and deterministic verification criteria.

| Recipe | Mode / Op | Purpose | Test / Entrypoint |
|---|---|---|---|
| `DIA1` | `ADD` / `D1` | Smart selective disambiguation | `DIA01-selective-d1.md` |
| `DIA2` | `ADD` / `D2` | Extended partial (terms + verified names) | `DIA02-partial-d2.md` |
| `DIA3` | `ADD` / `D4` | Full morphological + syntactic vocalization | `DIA03-full-d4.md` |
| `DIA4` | `ADD` / `D3` | Morphological internal stem + structural endings | `DIA04-morphological-d3.md` |
| `DIA5` | `ADD` / `D5` | Case endings preserving internal marks | `DIA05-case-endings-d5.md` |
| `DIA6` | `REVIEW` / `EXPLAIN` | Diagnose existing diacritics & justify marks | `DIA06-review-explain.md` |
| `DIA7` | `CORRECT` | Fix wrong marks only under explicit scope | `DIA07-correct.md` |
| `DIA8` | `COMPLETE` | Complete missing marks keeping existing marks 100% | `DIA08-complete.md` |
| `DIA9` | `REMOVE` | Strip ordinary marks (`all`/`keep_shadda`/`keep_tanwin`/`custom`) | `DIA09-remove.md` |
| `DIA10` | `CUSTOM_SCOPE` | Target only approved sentences/paragraphs/spans | `DIA10-custom-scope.md` |
| `DIA11` | `ADD`/`D2` (glossary+names) | Scientific terms & verified toponym abstention | `DIA11-terms-names.md` |
| `DIA12` | `PRONUNCIATION_GUIDE` | Connected vs pause delivery guide without altering text | `DIA12-pronunciation-guide.md` |
| `DIA13` | `COMPARE` | Side-by-side candidate readings without forced edit | `DIA13-compare-readings.md` |
| `DIA14` | Document adapter | DOCX/MD/TXT/HTML/CSV/XLSX non-destructive DIA copy | `DIA14-document-dia.md` |
| `DIA15` | Translation integration | S1b source disambiguation & S6b Arabic target DIA | `DIA15-translation-integration.md` |
| `DIA16` | Preference profile | First-mention vs per-occurrence & local policy storage | `DIA16-researcher-profile.md` |
| `DIA17` | `COMPARE`/`REVIEW` | Read-only ambiguity diagnosis without modifying input | `DIA17-ambiguity-analysis.md` |

## Canonical Execution Flow (Applicable to DIA01–DIA17)
1. **Inputs:** Source text/file, `diacritization-brief.schema.json` parameters (`mode`, `operation`, `scope`, `preserve_existing_marks`, `allow_mark_correction`, `protect_quotes`, `names_policy`, `external_services_allowed=false`).
2. **Outputs:** Non-destructive copy (`output_text` or new document copy), `issues[]` aligned to `diacritization-issue.schema.json`, `abstained_tokens`, `base_text_unchanged`, `protected_spans_preserved`.
3. **Failure / Abstention Rules:** Abort immediately if base letters, hamza, protected spans (`EPSG`, `DOI`, URLs, math, code, Quranic `﴿...﴾`), or out-of-scope spans change; emit `NAME_UNVERIFIED` or `AMBIGUOUS_READING` and abstain on uncertain tokens; mark `D4` as `partial_completion=true` when unresolved ambiguity remains.
4. **Verification:** Covered by `tests/test_diacritization_engine.py` and `benchmarks/fixtures/dia_b0_diagnostic.jsonl`.
