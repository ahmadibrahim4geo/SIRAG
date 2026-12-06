---
description: "Run SIRAG manuscript language/rhetoric review (audit, mark-red, red-comments, track, or corrected copy)."
---
Inspect the supplied `.docx` or manuscript excerpt with SIRAG's unified V4.1 multi-layer review protocol (`L1–L5`, `WP-01..10`, `Role E` discussant when requested):
1. Read the file or text first; confirm scope (`spelling`, `grammar`, `punctuation`, `style`, `scientific`, `examiner`) and output format (`audit`, `mark-red` `#C00000`, `red-comments`, `track`, `corrected-copy`, `corrected-paragraphs`).
2. Use `sirag_review_manuscript`, `sirag_multi_layer_review`, `sirag_numeric_consistency`, `sirag_term_consistency`, `sirag_examiner_review`, `sirag_review_flow` (including dual-rater Cohen's `kappa` & `RoB 2`/`ROBINS-I` domain audits), or `sirag_export_references` (`RIS`, `BibTeX`, `CSL JSON`, & `apa`/`chicago`/`ieee`/`arabic_academic` rendered bibliography) for the selected scope. Use a fresh output path and preserve the original wording in `mark-red` and `red-comments`.
3. Protect URLs, DOIs, numbers, Quranic `﴿...﴾`, math `$...$`, citations, equations, `EPSG:\d+`, and headers/footers/footnotes; disclose unreviewed parts and visual rendering limits.
