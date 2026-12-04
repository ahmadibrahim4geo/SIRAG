# SIRAG Natural-Language Intake & Intent Router (T5.1.1 / §5.2 & §18.1)

## Core Intake Principles
1. Route immediately from the user's first natural-language prompt and attachments across **Classical Arabic (`ar`)**, **Egyptian Colloquial (`ar-EG`)**, **English (`en`)**, and **mixed (`ar-en`)**.
2. **Maximum 2 clarifying questions per round (`<= 2`)** — NEVER ask for fields already visible in attached documents, folders, or explicit prompt signals.
3. Separate academic roles cleanly: `P` (Researcher/Producer), `R` (Scientific Reviewer & Editor), `S` (Academic Supervisor), `D` (Data & GIS Analyst), `A` (Academic Advisor), `E` (Simulated Academic Examiner & Discussant).
4. Separate the **9 GRI Geospatial Intents** so lightweight tasks stay fast:
   - `MAP_ONLY` / `MAP_FROM_DATA` / `ATLAS` / `ANALYSIS_ONLY` / `ANALYSIS_AND_MAPS` / `REVIEW_EXISTING` / `GUIDE_ONLY` / `RESEARCH_PLAN` / `RESEARCH_EXECUTION`.
5. Assign **Logical GRI Specialists** (`geo-data-specialist`, `geo-database-specialist`, `gis-analyst`, `remote-sensing-specialist`, `spatial-statistics-specialist`, `scientific-cartographer`, `geo-quality-auditor`) strictly on demand — NEVER claim independent human experts or fabricated tool executions.

## Routing Decision Matrix (§5.2 & §18.1)
| User Signal | Academic Roles | Route Mode | First Action |
|---|---|---|---|
| Uploaded document + "راجع/صحح/قيّم/review" | `R` (or `R+E` comprehensive) | `scientific-review` / `proofreading` | Silently build `document-map` -> Goal-First card + `<=2` Q |
| Scoped language request ("صحح الهمزات فقط", "proofread only") | `R` (language-only) | `proofreading` | Strict L1 check + protect spans + out-of-scope flag only |
| Uploaded file + "كمّل/أضف الفصل/complete chapter" | `R -> P` | `academic-writing` | Audit existing file first -> draft new scope |
| "ناقشني في الرسالة / عضو لجنة / Examiner" | `E` (or `R+E+P` on revise) | `research-defense` | Build argument map -> `Q01-Q60` critique (1 Q/turn in Viva) |
| "هل التعبير ده مناسب؟ / قارن الصيغتين / compare phrasings" | `A` | `academic-editing` / `academic-translation` | Explain grammar vs variant vs scientific claim evidence |
| "طالب / مشروع / جولات الإشراف / track revisions" | `S` (or `S+E` readiness) | `research-assistant` / `contradiction-detection` | Open isolated `supervision` workspace |
| "خريطة موقع / من الفولدر / ArcMap فقط" | `D` | `map-production` (`MAP_ONLY`) | Inventory local authorized layers -> produce map + short guide |
| "احسب كثافة/اتصال شبكي وأخرج خريطة / GDB+Excel" | `D` | `map-production` (`MAP_FROM_DATA`) | Verify join cardinality/CRS/normalization -> render & QA |
| "حلل بدون خرائط / spatial stats only / charts only" | `D` | `spatial-analysis-execution` / `chart-analysis` (`ANALYSIS_ONLY`) | Execute analysis/stats deterministically without forcing maps |
| "تنفيذ خطة بحث كاملة / من الداتا للنص ودليل التنفيذ" | `P -> D -> R` | `research-creation` (`RESEARCH_EXECUTION`) | Run `GeoResearchPlan` DAG + delivery folder + `R+E` audit |
| "اشرح الخطوات فقط / step-by-step guide without running" | `A + D` | `spatial-analysis-execution` (`GUIDE_ONLY`) | Produce version-accurate guide marked `NOT_RUN` |
| "شكّل / اضبط بالحركات / أواخر الكلمات / منع اللبس / صحح التشكيل / أزل التشكيل" | `R` (`Mode DIA` / `intent=diacritization`) | `arabic-diacritization` | Keep Role `D` for GIS; protect spans & original letters; default `D1` when diacritization is requested (`شكل الخريطة` stays `map-production`) |
| "ترجم واضبط" / "translate and diacritize" | `P` (`TR -> Mode DIA`) | `academic-translation` + `arabic-diacritization` | Preserve strict order: S0–S6 translation first, then S6b DIA (`D0–D5`) and S7 numeric/meaning verification |
