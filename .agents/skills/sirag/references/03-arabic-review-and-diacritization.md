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

## Arabic Diacritization (`arabic-diacritization`)
Offer explicit vocalization levels:
- `D1` (`CRITICAL`): Ambiguous homographs and passive voice only.
- `D2` (`MEDIUM`): Balanced readable vocalization.
- `D3`: Morphological stem vocalization.
- `D4` (`EVERY_WORD`): Full vocalization.
- `D5` (`CASE_ENDINGS`): Syntactic case endings (i'rab).
- `SHADDA_ONLY` or `REMOVE` (`D0`): Shadda only or removal.
Always preserve base letters untouched; when translating + diacritizing, finish translation first, then apply diacritization, then verify numbers and meaning.

## Word (DOCX) Deliverable Modes & Category Colors
Never overwrite the original file; always write to a new copy and record source `SHA-256`.
- `audit`: Read-only report; zero file edits.
- `mark-red` / `red-comments` / `comments-only`: Highlight errors and/or anchor Word comments without mutating original wording.
- `color-by-category`: Color-code with a top RTL Legend:
  - Spelling: `#C00000` (Red) · Grammar: `#1D4ED8` (Blue) · Style: `#B45309` (Amber) · Redundancy/Padding: `#7C3AED` (Purple strikethrough) · Diacritization: `#0B4D2C` (Emerald) · Scientific Hedging: `#0F4C81` (Navy) · Scientific Alert: `#8B0000`.
- `annotated-full-copy`: Original paragraph in black + non-heading proposal below + anchored comment.
- `track-and-comments` *(recommended native Word editorial review)*: Writes direct textual fixes (spelling, punctuation, explicit grammar, requested diacritization, optional redundancy) as **exact span-level OOXML Track Changes (`w:del`/`w:ins`)** supporting multiple edits per paragraph/run, cross-run spans, and table cells (individually actionable via Word **Accept / Reject**) with optional linked clean-Arabic RTL rationale comments, while keeping methodology/evidence/claim-strength/citation/style notes as **Word Comments (`w:comment`) only** (safe even under Word's *Accept All*). Supports `author_by_category` (for Word *Show Markup → Specific People* filtering), preserves existing supervisor comments and Modern Comments (`commentsExtended.xml`/`commentsIds.xml`), and sets `w:bidi`/`ar-SA` RTL metadata with zero raw developer codes.
- `track`: Span-level OOXML Track Changes (`w:del`/`w:ins`) for direct textual replacements only.
- `decision-audit`: Read-only round-trip auditor on a researcher-saved `.docx` (with optional `review_manifest.json`) reporting accepted, rejected, and pending revisions, resolved vs. open comments, and a **Pre-Submission Cleanliness Gate** (`submission_ready`).
- `clean-revised-copy`: Single-pass revised copy containing zero review blocks (scientific/hedging proposals remain outside auto-apply).
- `corrected-paragraphs`: Only modified paragraphs in original order with changed words highlighted.
