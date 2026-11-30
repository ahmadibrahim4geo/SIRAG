# Scoped Word review modes

Run `python scripts/review_modes.py manuscript.docx` to inspect eligible single runs without modifying the input. Prepare an explicitly approved edit list:
```json
[{"index":0,"original":"بإرتفاع","replacement":"بارتفاع","category":"spelling","explanation":"همزة وصل"}]
```
Then run `python scripts/review_modes.py manuscript.docx --target reviewed.docx --edits edits.json --category spelling --mode comments`.

Modes: `highlight` marks the original run yellow without replacing text; `red` replaces and colors it; `red-underline` replaces, colors and underlines; `comments` adds classic Word comment range and comment part while keeping original text; `clean` replaces only text. For tracked insertion/deletion markup use the distinct `word_revisions.py` adapter. Existing output paths are rejected.

Two actual Python tests passed on generated Arabic DOCX with image, table, header and formatting, and on a DOCX with an existing comment. Untouched ZIP parts remained byte-identical. Native Word layout and accept/reject UI, modern threaded comments, cross-run edits and complex fields remain outside acceptance. Do not claim a whole-manuscript review from eligible runs alone.

Test: `python -m unittest discover -s tests -p 'test_review_modes.py' -v`. [Evidence](../reports/review-modes-evidence.json).
