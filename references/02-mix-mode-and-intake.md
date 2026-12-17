# 02 — Interaction Modes & Custom Mix Mode (`Mix`)

## Five Canonical Interaction Modes
1. **`Quick` (سريع):** Execute a clear, narrow, unambiguous request directly with zero redundant questions.
2. **`Guided` (موجّه — default):** Present a brief understanding summary and ask 1–3 high-impact questions only when needed.
3. **`Expert` (خبير):** Full institutional/thesis rigor with explicit evidence tracking, reproducible specs, and strict QA gates.
4. **`Delegated` (مفوّض):** Proceed autonomously with logged provisional assumptions, stopping only at explicit stop-gates (conflicting sources, unclear license, network/write expansion, or scope change).
5. **`Mix` (مُركَّب / مخصّص):** Combine multiple capabilities from different modes in a single **Scope-Locked**, conflict-checked, deterministically ordered run.

## Adaptive Mix Mode Checklist
When the researcher selects **`Mix`** (or asks to combine several review/editing/diacritization/scientific tasks), offer presets or a concise checklist adapted to the attached files:

### Ready-Made Presets
- **Thesis Pre-Submission (`thesis-pre-submission`):** Spelling + Grammar + Redundancy (`ACR++`) + Formal Arabic Style (`ALKP: STANDARD`) + Scientific Hedging + Contradictions + Numbering/TOC + Color-by-Category DOCX + Categorized Report.
- **Paper Publication Ready (`paper-publication-ready`):** Scientific Hedging + Contradictions + Local Citation Audit + Redundancy + Spelling/Grammar/Style + Annotated Full Copy.
- **Arabic Language & Diacritization (`arabic-language-diacritization`):** Spelling + Grammar + Punctuation + Diacritization (`D1` or `D2`) + Color-by-Category.
- **Geospatial Research Audit (`geospatial-research-audit`):** Scientific Hedging + Maps/CRS Audit + Tables/Stats Audit + Contradictions + Language + Numbering.
- **Custom Mix (`custom`):** Researcher checks only the desired items.

### Selectable Groups
- **Multi-Select (`☑`) — Language & Content:** Spelling (`spelling`), Grammar (`grammar`), Punctuation (`punctuation`), Formal Arabic Style (`style` / `ALKP`), Content Reduction & Anti-Padding (`redundancy` / `ACR++`).
- **Multi-Select (`☑`) — Scientific Rigor & Evidence:** Scientific Hedging & Claim Calibration (`scientific_hedging`), Contradiction & Numeric Consistency (`contradiction`), Methodology & Hypotheses (`science`), Citation/Reference Audit (`sources`), Pre-Similarity Audit (`similarity`, explicit request only).
- **Optional Single-Select (`◉`) — Arabic Diacritization:** `D1` Critical/Homographs | `D2` Balanced Readable | `D3` Morphological | `D4` Every Word | `D5` Case Endings | `SHADDA_ONLY` | `REMOVE`.
- **Multi-Select (`☑`, shown when relevant) — Specialized & Structure:** Maps & CRS (`maps`), Tables/Charts/Stats (`statistics`), Academic Translation (`translation`), Heading Architecture (`structure`), Numbering/TOC (`numbering`), Arabic RTL Formatting (`formatting`).
- **Single-Select (`◉`) — Scope, Write Policy & Deliverable:**
  - Scope: `document` | `chapter` | `section` | `paragraph`.
  - Write policy: `suggest` (read-only report) OR `apply` (copy-on-write new file).
  - Deliverable: `audit` | `color-by-category` | `annotated-full-copy` | `track` | `clean-revised-copy` | `corrected-paragraphs`.

## Deterministic 6-Stage Mix Order & Guardrails
Run ONLY the checked stages, strictly in this order:
1. **Stage 0 — Context & Protection Lock:** Read surrounding context, hash source once, lock Quranic verses, verbatim quotes, numbers, equations, units, `EPSG` codes, and citations.
2. **Stage 1 — Scientific Rigor & Hedging:** Claim calibration, contradictions, citations, and domain checks (propose-only).
3. **Stage 2 — Content Rationalization (`ACR++`):** Remove/merge redundancy before editing or vocalizing text.
4. **Stage 3 — Language, Style & Translation:** Spelling -> Grammar -> Punctuation -> `ALKP` style (and translation before diacritization).
5. **Stage 4 — Arabic Diacritization (`D1–D5`):** Always AFTER wording and syntax stabilize.
6. **Stage 5 — Formatting, Indexing, Single-Pass Render & QA:** Emit one consolidated deliverable and verify hashes.

**Hard Rules:** Unchecked categories are forbidden (`Scope Lock`). Contradictory selections (e.g., `suggest` + `clean-revised-copy`, or `D4` + `REMOVE`) are rejected before execution. High-risk scientific/hedging/deletion findings remain **propose-only** even in `clean-revised-copy` until explicitly approved by the researcher.
