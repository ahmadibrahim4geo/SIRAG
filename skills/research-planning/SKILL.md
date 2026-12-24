---
name: research-planning
description: "Define question, goals, geography, time, feasibility and question–data–method–output–validation matrix; distinguish expected from measured results. تخطيط البحث العلمي وإعداد خطة البحث والمقترح. DO NOT use to write fabricated results before data collection or bypass review of existing drafts first."
metadata:
  version: "4.7.0"
---
# research-planning

## Activation and input
Task question, audience, AOI and period. Activate only for the requested scope. Read the locked TaskContract and check actual capabilities.

## Procedure
1. Write problem and definitions
2. search literature for provisional gap
3. align objectives, questions and hypotheses
4. compare methods and data
5. write feasibility and decision gates.

## Output contract
Question–Data–Method–Output–Validation matrix; proposal outline; no invented results. Return only requested artifacts; record source and method evidence and PASS/PARTIAL/BLOCKED/NOT_RUN. Preserve original inputs and report coverage.

## Edge case and quality gate
A request for one research question does not trigger a full proposal.

## Resources
Detailed governing requirements: [master plan §3](../../docs/SIRAG_MASTER_DEVELOPMENT_PLAN_v1.0.md). Optional local tools: [tool documentation](../../docs/EXECUTABLE_TOOLS.md). If the standalone package lacks the full resources, use manual guidance or report unavailable capability. No native engine or host certification is implied.

## Additional validated component path
For an explicitly requested full local descriptive project, `research_project.py` creates the plan §23 folder structure, computes actual numeric results and checksums outputs. For a small task do not create this structure.
See [Quality](../../docs/QUALITY_EXTENSIONS.md), [Governance](../../docs/GOVERNANCE_EXTENSIONS.md), [Review modes](../../docs/REVIEW_MODES.md) and [Research project](../../docs/RESEARCH_PROJECT.md) as applicable. Fixtures are bounded; do not claim host acceptance.

## Full academic document route
For a full research paper, thesis, report, proposal or chapter, or authorized structural/formatting review, use [Arabic academic document workflow](../../docs/ARABIC_ACADEMIC_DOCUMENTS.md) and the six document specialists. Honor the supplied outline and institution rules. Do not deliver a few sample paragraphs when a complete document was requested; disclose missing evidence and native rendering limits. Preserve narrow proofreading/report-only scope.

## Standalone Plan Mode (`سراج خطة` / `SIRAG Plan`) & Handoff to `Research`
Use `core/role-router/research-blueprint.mjs` (and `sirag_advisory_session` actions `create_blueprint`, `revise_blueprint`, `approve_blueprint`, `handoff_to_research`) for standalone planning of a paper, thesis proposal, report, chapter, or literature review across **6 structured components**: (1) identity & bounds, (2) interactive outline & page budget with unlimited revision rounds before approval, (3) objective–data–method–validation feasibility matrix, (4) data strategy (`local_only` | `online_free_authorized` | `hybrid` | `literature_only`), (5) co-produced visuals matrix distinguishing `researcher_owned` reserved placeholders from SIRAG-produced visuals, and (6) explicit end-of-plan choice: export plan-only (`Research_Plan.docx` + SHA-256 blueprint JSON) OR hand off seamlessly into **`Research` (`وضع الباحث`)** without re-asking answered questions.

## Interactive inception
Use [docs/INTERACTIVE_ADVISORY.md](../../docs/INTERACTIVE_ADVISORY.md), [interactive dialogue engine](../../knowledge/disciplinary-guides/interactive-research-dialogue-engine.md), and `advisory-session.mjs` (`Quick / Guided / Expert` + Goal-First Understanding Card + `user_turn` mid-session Q&A). Ask 1–3 high-impact unanswered questions per round; accept delegated unknowns (`delegate_unknowns`) without silently expanding network or file-write authority, offer evidence-grounded feasible alternatives and open-science routes (Crossref, OpenAlex, DOAJ without paid Consensus dependency), and work gracefully in plain text when Node/Python/MCP are absent.

## Study Methods Blueprint & `method_ledger` (`v1.5`)
Populate optional five-tier fields (`study_design`, `methodology`, `techniques`, `data_instruments`, `software_tools`) inside `normalizeObjectiveMatrix()` while keeping `method` and `geo-research-plan.schema.json` compatible. Call `draftPlannedMethodologySection(blueprint)` in `Plan` mode to emit strictly future-tense text (`executed_claimed: false`, automatic heading switch to «مناهج وأساليب وأدوات الدراسة» when instruments exist) and a `method_ledger` (`status: "مخطط"`) populated from live `SGD/GeoLex` (`32` canonical concepts) and `128`-method registries via `core/role-router/method-ledger.mjs`. In `Research` mode, map executed `analysis-run` records with `buildMethodLedgerFromAnalysisRuns()` and export via `sirag_export_provenance` (`run_spec.method_ledger`).
