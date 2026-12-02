---
description: "Run SIRAG manuscript language/rhetoric review (audit, mark-red, red-comments, track, or corrected copy)."
---
Inspect the supplied `.docx` or manuscript excerpt with SIRAG's unified review protocol:
1. Read the file or text first; confirm scope (`spelling`, `grammar`, `punctuation`, `style`, optional `scientific`) and output format (`audit`, `mark-red` `#C00000`, `red-comments`, `track`, `corrected-copy`, `corrected-paragraphs`).
2. When Python tools are available, run `python scripts/unified_docx_review.py` on an independent copy without altering original wording during `mark-red` / `red-comments`.
3. Protect URLs, DOIs, numbers, citations, equations, and headers/footers/footnotes; disclose unreviewed parts and visual rendering limits.
