# SIRAG Arabic Diacritization Engine (`DIA / سِرَاج ضَبْط`)

`DIA` is a standalone, composable Arabic vocalization engine accessible directly via `arabic-diacritization` (`Mode DIA` / `sirag_diacritize_arabic` MCP tool) as well as inside Translation (`S1b` source analysis / `S6b` target vocalization), Academic Writing, Proofreading, and GIS Cartographic Labeling.

## Display Modes (`D0–D5`)
| Mode | Name | Academic Default & Behavior |
|---|---|---|
| `D0` | No added marks | Preserves existing text unchanged; stripping is an explicit `REMOVE` operation |
| `D1` | **Smart Selective (Default)** | Adds minimum marks required to eliminate lexical/morphological/passive ambiguity |
| `D2` | Extended Partial | `D1` + verified difficult scientific terms (`terms_500.json`) & verified geographical names |
| `D3` | Morphological | Internal stems/prefixes & indeclinable `مبني` endings without mechanical final-char deletion |
| `D4` | Full Connected | Morphological + syntactic case endings; marks `partial_completion=true` when doubtful |
| `D5` | Case Endings Only | Inflectional endings (`ُ/َ/ِ/ْ/ًا/ٌ/ٍ`) preserving existing internal marks |

## Nine Independent Operations (§4.3)
`ADD`, `COMPLETE` (100% preservation of existing marks), `REVIEW` (11 §14.2 issue types), `CORRECT` (explicit scope), `REMOVE` (`all`, `keep_shadda`, `keep_tanwin`, `custom`), `COMPARE`, `EXPLAIN`, `PRONUNCIATION_GUIDE` (parallel pause/connected notes keeping scientific body text untouched), and `CUSTOM_SCOPE`.

## Core Safeguards
- **Unicode Cluster & Base-Text Invariant:** Operates only within `U+064B..U+0652` (unless protected); preserves `أ/إ/آ/ا`, `ي/ى`, `ة/ه`, hamza, tatweel, madda, dagger alif (`U+0670`), punctuation, BiDi marks, URLs, DOIs, `EPSG` codes, math `$...$`, Quranic spans `﴿...﴾`, and literal quotations `«...»`.
- **Proper Name & Ambiguity Abstention:** Never invents vowels on unknown local villages/people (`NAME_UNVERIFIED`) or tied undecidable contexts (`AMBIGUOUS_READING`).
- **Executable Modules & Recipes:** `scripts/diacritization/` (`9` Python modules) + `knowledge/arabic/diacritization/` (`19` ambiguity seeds, `561` unique non-inflected starter terms, gazetteer, morphology/grammar/phonology rules) + `workflows/recipes/diacritization/DIA01..DIA17.md`.
