# 03 — Arabic Review, Content Reduction (ACR++), Diacritization & DOCX Deliverables

## Context-First & Protected-Span Gate
Never edit or delete text from an isolated sentence alone. Inspect the paragraph, neighbors, and chapter dependencies first, and strictly protect:
- Attributed Quranic verses (never alter rasm or vocalization) and verbatim quotations.
- Numerical values, percentages, dates, statistical metrics, equations, units, DOIs, URLs, and `EPSG` codes.
- Valid Arabic linguistic variants and intentional diacritics.

## Scope Lock by Language Category
- **Spelling-only (`spelling`):** Fix confirmed orthographic errors (hamza, ta marbuta/ha, alif maqsura, typos) only.
- **Grammar & Punctuation (`grammar`, `punctuation`):** Fix syntactic/morphological agreement and punctuation without rewriting valid prose.
- **Formal Academic Arabic Style (`style` / `ALKP`):** Improve clarity and geographic/academic register while respecting permissible variants (`OFF/AUTO/LITE/STANDARD/EXPERT`).
- **Content Reduction (`redundancy` / `ACR++`):** Classify candidates explicitly (`KEEP`, `CONDENSE`, `REPHRASE`, `MERGE`, `RELOCATE`, `APPENDIX`, `DELETE`, `DEFER`). Never auto-delete negative results, methodology parameters, CRS/DEM details, or hedging qualifiers.
- **Academic Writing Authenticity (`authenticity` / `AWT v2.0` — `H01–H08` & Always-ON Natural Human Prose):** Runs `30` contextual rules (`AWT-01..30` in `scripts/academic_writing_authenticity.mjs`) with UTF-16 offset preservation, `AWT-PRE` pre-draft cards, `H05` consented style-guided minimal proposals, `H07` post-edit claim-strength/protected-span verification (`detectClaimStrengthDrift`), and `H08` direct `--findings` export to `scripts/unified_docx_review.py` (`terminology`, `scientific_hedging`, and `methodology` stay Comments-only). Acts both as an explicit review category AND as an **Always-ON natural human academic prose discipline across all 9 SIRAG modes** (eliminating AI-style cosmic openings, stacked transitions, hype padding, robotic signposting, and uniform cadence via `selfAuditAgentProse` / `AWT-REV`). Always returns `ai_probability: null` and `authorship: "NOT_DETERMINED"`.

## Arabic Diacritization (`arabic-diacritization`)
Offer explicit vocalization levels:
- `D1` (`CRITICAL`): Ambiguous homographs and passive voice only.
- `D2` (`MEDIUM`): Balanced readable vocalization.
- `D3`: Morphological stem vocalization.
- `D4` (`EVERY_WORD`): Full vocalization.
- `D5` (`CASE_ENDINGS`): Syntactic case endings (i'rab).
- `SHADDA_ONLY` or `REMOVE` (`D0`): Shadda only or removal.

### Three Register Profiles (`register_profile` / `variety`)
- **`msa_academic` (default):** Modern academic/scientific prose; consistent terminology across chapters, strict abstention on unverified proper names, full protection of numbers, units, equations, DOIs, URLs, and `EPSG`. *Calibration (`D1`):* «تُعَدُّ نظم المعلومات الجغرافية أداةً لتحليل عَرْض الطريق.»
- **`classical_heritage` (`classical_quoted`):** Classical, legal, historical, and religious prose; full morphological & syntactic `i'rab` rigor with verbatim protection of Quranic spans `﴿...﴾` and heritage quotes. *Calibration (`D4`):* «يُقَرِّرُ الْمُؤَلِّفُ أَنَّ الْعِلْمَ مَبْنِيٌّ عَلَى التَّحْقِيقِ وَصِحَّةِ النَّقْلِ.»
- **`balanced_mixed` (`mixed`):** Historical geography & humanities combining classical citations with modern scientific analysis; keep classical precision inside quotes and academic consistency outside. *Calibration (`D2`):* «تُشِيرُ المَصَادِرُ التاريخيَّة إلى تطوُّر استعمال المياه في مَنَاطِقَ شَاسِعَةٍ.»

### Two-Pass Agent Protocol (High-Focus Steering for All LLMs)
1. **Pass 1 — Parse & Lock:** Analyze clause syntax (verb/subject/object/passive, `مبتدأ/خبر`, `كان/إنَّ` vs negative `إنْ`, prepositions, `إضافة`, `نعت`, `تمييز`, subjunctive/jussive mood) and lock `﴿...﴾`, `«...»`, codes, math, URLs/DOIs, numbers, and unverified names.
2. **Pass 2 — Mark-Only & Self-Audit:** Insert only `U+064B..U+0652` (never alter base letters), place shadda before its single vowel, forbid definite `الـ` + tanwin (do not confuse Form VIII indefinite masdars such as `الْتِزَامًا`), check diptotes (`مَنَاطِقَ` vs `المَنَاطِقِ`), number-noun rules (`11–99` singular accusative vs `3–10`/`100`/`1000` genitive), active/passive pairs (`يَعُدُّ/يُعَدُّ/يَعِدُ`), participle voice (`مُعَدِّل/مُعَدَّل`), estimated endings (`مقصور/منقوص`), and cross-paragraph terminology consistency.

Always preserve base letters untouched; **mandatory across ALL modes (`D0–D5`) and ALL documents**: any unambiguous full Quranic verse detected (bracketed, cued, or unbracketed `>= 3` words across the `6,236` registered `Tanzil Simple` verses) is **automatically vocalized verbatim from the local SHA-256-verified cache, wrapped in a single pair of Quranic brackets `﴿...﴾`, and locked against edits** (`canonicalize_quran_quotations`; partial/ambiguous/letter-mismatch spans stay locked for review; verbatim Quranic text is never bundled inside the `MIT` repo per `DATA_LICENSES.md`). Keep restricted external corpora (`Tashkeela`, `QAC`, `SadeedDiac-25`, `OpenITI`, GPL `AWN`) outside MIT skill bundles (use distilled rules and local-cache evaluation only). When translating + diacritizing, finish translation first, then apply diacritization, then verify numbers and meaning.

## Word (DOCX) Two-Stage Deliverable Modes & Category Colors
Never overwrite the original file; always write to a new copy and record source `SHA-256`. Follow the **Two-Stage Review Separation** whenever reviewing an existing manuscript:
1. **Stage 1 — Clean Diagnostic Color-Coded Copy (`red-comments` with `color_by_category: true`, `author_by_category: true` — recommended first before editing text):**
   - Preserves **100% untouched original text** (zero word duplication, zero table distortion, exact category colors rendered in Microsoft Word without Track Changes author-color override).
   - Prepends a dedicated **review cover card** (RTL 2-column bordered color-legend mini-table with `w:noProof` + one-time Stage 1 Arabic usage guide) followed by a clean OOXML **Page Break** (`w:br w:type="page"`) so the manuscript's real cover page starts cleanly on Page 2.
   - Attaches clean Arabic RTL comments (`الأصل ← المقترح` + `السبب`, zero raw developer codes, categorized authors `SIRAG - إملاء وترقيم`, Modern Comments `commentsExtended.xml`/`commentsIds.xml` + `compatibilityMode=15`).
   - Flags non-black colored in-text citations (cross-run, Latin or Arabic-Indic years, and institutional citations) as `CITATION-COLOR-NONSTANDARD` without altering them in Stage 1.
   - **After delivering Stage 1, ALWAYS offer the researcher Stage 2** with an explicit choice between **`clean-revised-copy`** (clean final revised manuscript, zero colors/comments) OR **`track-and-comments`** (interactive Microsoft Word Accept/Reject Track Changes).
2. **Stage 2 Option A — Clean Final Revised Copy (`clean-revised-copy`):** Single-pass revised & formatted copy containing zero colors, zero comments, and zero review blocks (scientific/hedging proposals remain outside auto-apply), with all non-black/red in-text citations automatically normalized to standard academic black (`#000000`, supporting cross-run, Arabic-Indic years `٢٠٢١`/`ص١٣`, and institutional citations per APA/Chicago/IEEE).
3. **Stage 2 Option B — Interactive Word Track Changes (`track-and-comments` with `author_by_category: true`):** Writes direct textual fixes (spelling, punctuation, explicit grammar, requested diacritization, optional redundancy) as **exact span-level OOXML Track Changes (`w:del`/`w:ins`)** across runs, Word-saved `w:proofErr` paragraphs, and table cells—individually actionable via Microsoft Word's native **Accept / Reject** buttons—while keeping methodology/evidence/claim-strength/citation/style notes as **Word Comments (`w:comment`) only** (safe even under Word's *Accept All*), prepending the cover-card legend + Page Break, enabling `w:trackRevisions` + `w:revisionView`, and normalizing non-black in-text citations to `#000000`.
- `track`: Span-level OOXML Track Changes (`w:del`/`w:ins`) for direct textual replacements only.
- `decision-audit`: Read-only round-trip auditor on a researcher-saved `.docx` (with optional `review_manifest.json`) reporting accepted, rejected, and pending revisions, resolved vs. open comments, and a **Pre-Submission Cleanliness Gate** (`submission_ready`).
- `audit`: Read-only report; zero file edits.
- `mark-red` / `comments-only`: Passive visual highlighting or margin notes only (Word comments only show `Reply` / `Resolve` and never edit document text).
- `color-by-category` palette (high-contrast families, zero red/brown overlap, RTL 2-column legend with `w:noProof` + dedicated Page Break):
  - Spelling: `#C00000` (Red) · Grammar: `#1D4ED8` (Blue) · Punctuation: `#4D7C0F` (Olive) · Style: `#0E7490` (Teal) · Redundancy/Padding: `#7C3AED` (Purple strikethrough) · Diacritization: `#0B4D2C` (Emerald) · Scientific Alert: `#DB2777` (Pink) · Scientific Hedging/Methodology: `#334155` (Slate).
- `annotated-full-copy`: Original paragraph in black + non-heading proposal below + anchored comment.
- `corrected-paragraphs`: Only modified paragraphs in original order with changed words highlighted.
