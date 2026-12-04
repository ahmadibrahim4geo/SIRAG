# Recipe R1: Comprehensive Manuscript Review (R + E)

## Purpose
Run end-to-end L1-L5 manuscript audit + Examiner `E` critical argument mapping without modifying original user files.

## Defaults (`sirag_advisory_session` / `session_charter`)
- `mode`: `"review-only"` -> `"edit"` upon explicit user approval
- `dialogue_mode`: `"guided"`
- `review_layers`: `["L1", "L2", "L3", "L4", "L5"]`
- `network_policy`: `"DENY"` (or `"METADATA_ONLY"` for citation checks)

## Workflow Steps
1. Verify SHA-256 of source document and build `document-map` (`paragraph:N`, headings, tables, figures, protected spans).
2. Present Goal-First Understanding Card + at most 2 concise questions (layers & institutional guide).
3. Run deterministic `arabic_proofread.py` / `academic_rigor.mjs` / `numeric_consistency.py` / `weak-paragraph-detector.mjs` / `citation_integrity.mjs`.
4. Run Examiner `E` critical lenses (`examiner.mjs`) and deduplicate overlapping R+E findings.
5. Present Top-5 Risks, Paragraph Health Map, and batched rounds (<= 10 items per round).
6. Apply only explicitly approved edits to a labeled copy and run post-edit delta re-verification.
