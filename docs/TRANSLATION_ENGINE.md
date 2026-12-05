# SIRAG Scientific Translation Engine (`TR`)

SIRAG treats scientific translation as an evidence-preserving bilingual pipeline designed to protect quantitative measurements, causal/correlational hedging, negation polarity, statistical significance, locked domain terminology, and protected spans (`EPSG`, `DOI`, URLs, math, citations, and literal quotes).

## Assurance Levels (`L0–L3`)
| Level | Scope & Pipeline Stages | Status Tag |
|---|---|---|
| `L0` | Rapid comprehension only; no contrastive review | `For comprehension only` |
| `L1` | Direct translation + `S3b` self-check + deterministic `S7` checks | `Working draft (not contrastively reviewed)` |
| `L2` | `L1` + `S4` bilingual reviser (`RV`) + `S6` blind proofreader + language pack gate | `Machine-reviewed (requires researcher approval)` |
| `L3` | `L2` + `S5` domain reviewer (`RW`) + full `S7` + per-direction gate evidence | `Ready for final human review` *(never automatic certification)* |

## Language Tiers (`T1–T3`)
- **`T1` (`AR↔EN`):** Independent per-direction datasets/gates (`knowledge/translation/packs/en/pack.json`).
- **`T2` (`AR↔FR/ES/DE/RU/ZH`):** Direct bidirectional language packs (`knowledge/translation/packs/{fr,es,de,ru,zh}/pack.json`); hidden English pivots are prohibited.
- **`T3` (`AR↔TR/FA/UR/JA/PT`, etc.):** Experimental working drafts capped strictly at `L0–L1` until owner authorization and independent specialist Gold gates are satisfied (`knowledge/translation/packs/t3_experimental/pack.json`).

## Pipeline (`S0–S8`) & DIA Integration
`S0 Brief → S1 Segments & Protected Spans → S1b Arabic Source Disambiguation (immutable source) → S2 Locked Glossary & Names → S3/S3b Translate & Self-Check → S4 Reviser (MQM) → S5 Domain Reviewer → S6 Blind Proofreader → S6b Arabic DIA (per researcher preference) → S7 Deterministic Re-Verification → S8 Delivery`.

- **Executable Modules:** `scripts/translation/{pipeline,claim_and_numbers,glossary,translation_memory,evaluator,doc_pipeline,cli}.py`, MCP tools `sirag_translate_audit` and `sirag_translation_memory` in `scripts/sirag_mcp.mjs`.
- The host first drafts the translation when asked to translate. Calling `sirag_translate_audit` with only a source reports `TARGET_REQUIRED`. Pair audit reports the observed deterministic stages, caps its effective level at `L1`, and lists missing reviews for `L2/L3`. Critical detector failures remain visible as `FAILED_CHECKS`.
- The shared glossary applies entries within their declared translation direction. Verified, explicitly required forms are checked as adjacent words, with bounded Arabic inflection handling.
- **Recipes (`TR01–TR20`):** `workflows/recipes/translation/README.md` (`TR01–TR10` transparently reconstructed from the Master Addendum & `skills/academic-translation/SKILL.md` due to missing `SIRAG_TRANSLATION_ENGINE_PLAN_v1.md`).
- **TMX / XLIFF / CSV Safety:** Parsed solely via `defusedxml` (blocking XXE/DTD attacks) with strict confidential project isolation.
- **MQM Scoring:** Explicitly distinguishes `SIRAG-MQM-derived-1-5-10` vs `MQM-0-1-5-25` per 1,000 target words (or CJK characters for `zh`/`ja`).

## Audit aligned Word documents

```sh
python -m scripts.translation.cli document --source source.docx --target target.docx --direction en-ar
```

Use this command for a pair with corresponding Word paragraphs. IDs combine the XML part and paragraph position. The audit covers ordinary text in the body, tables, headers, footers, footnotes, and endnotes. It lists unmatched IDs on both sides and returns a nonzero exit code for incomplete coverage or a critical finding. Confirm alignment before using the command for independently edited layouts, including merged, inserted, or reordered paragraphs. Semantic equivalence and non-text content still require separate review.

The command reads both DOCX inputs and emits a JSON report. For long files, `--checkpoint path.json --resume` can reuse results for identical segment text and direction. Store the optional checkpoint locally alongside other protected research working files because issue details can contain excerpts.
