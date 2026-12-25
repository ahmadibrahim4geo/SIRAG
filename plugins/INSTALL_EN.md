# Install SIRAG `v4.7.0` — 100% 44-Tool Parity Across Every Mode

**SIRAG `v4.7.0`** runs at **identical 100% capability (`44` local tools, `61` specialist skills, `128` tracked methods, `7` interaction modes, `Skill Control Plane`, `ALKP`, `ACR++`, `GeoLex`, and Hybrid 3-Tier Local OCR `Waraqa/Tesseract`)** whether installed as a **Native MCP Plugin**, a **Global Skill**, or a **Project-Level Skill**:
- **Tier 1 — Native Plugin or Global `mcp_config.json`:** Connects all `44` tools directly over stdio MCP (`scripts/sirag_mcp.mjs`).
- **Tier 2 — Global Skill or Project Skill (Zero-Gap CLI Parity):** `install_local_skill.py` installs `SKILL.md`, all `7` bundled `references/01..07-*.md`, and `sirag_runtime.json` (`LINKED_ENGINE` or `--self-contained`) so the agent invokes the exact same `44` tools via `scripts/sirag_cli.mjs` locked safely to `--workspace <project_dir>`.
- **Tier 3 — Closed Web Chat Hosts Without Shell (`ChatGPT Web` / `Claude.ai Web`):** Uses the tracked portable ZIPs in [`plugins/packages/`](packages/) with honest `NOT_RUN` reporting for local tool gates.

All platform plugins and framework bundles are published in **[GitHub Release `v4.7.0`](https://github.com/ahmadibrahim4geo/SIRAG/releases/tag/v4.7.0)** with `SHA256SUMS.txt`. See [compatibility and verification](../docs/PLATFORM_COMPATIBILITY.md) for Linux + Windows CI (`6/6` jobs).

---

## 1. Explicit Chat Invocation & Discovery

| Platform | Local / Plugin Staging | Explicit Chat Invocation | Automatic Activation |
|---|---|---|---|
| **Antigravity** | Native plugin or the compact workspace skill with `WORKFLOW.md` alongside it | `/sirag` | [Staging and host verification](antigravity/README.md) |
| **Claude Code** | `.claude/skills/sirag/` or the native plugin | `/sirag` for the workspace skill. `/sirag:sirag` or `/sirag:sirag-review` for the plugin | Auto-invoked via `SKILL.md` frontmatter description |
| **Claude.ai / Claude Desktop** | Upload `sirag-claude-ai-dev.zip` in Capabilities -> Skills; register `plugins/claude-ai/claude_desktop_config.json` | Mention `SIRAG` / attach manuscript with `[Mode: Guided]` | Active whenever skill toggle is enabled |
| **OpenAI Codex CLI / App** | `.agents/skills/sirag/` or `~/.agents/skills/sirag/` + `.agents/plugins/marketplace.json` | `$sirag` (`/skills` or `/plugins`) | Matches task description automatically |
| **ChatGPT (Web / Custom GPT)** | Upload `sirag-chatgpt-dev.zip` or use optional `plugins/chatgpt/custom-gpt-instructions.md` | Mention `SIRAG` or start with `[Mode: Guided]` / `[Mode: Expert]` | Active within uploaded chat or Custom GPT session |
| **Cursor** | `.cursor/skills/sirag/` or the native plugin, plus project MCP setup | `/sirag` or attach `SKILL.md` in desktop chat | [Project setup and verified CLI checks](cursor/README.md) |
| **Gemini CLI** | `.gemini/skills/sirag/` or `plugins/gemini-cli/gemini-extension.json` | `@sirag` + `activate_skill` / MCP tool call | Discovers `.gemini/skills/` or workspace extension |
| **GitHub Copilot (VS Code / CLI)** | `.github/skills/sirag/` + `.github/plugin/marketplace.json` + `plugins/github-copilot/mcp.json` | `/sirag` or `#file:standalone/SKILL.md` | Reads `.github/skills/sirag/SKILL.md` automatically |
| **OpenCode v2** | `.opencode/skills/sirag/` or `~/.config/opencode/skills/sirag/` + `plugins/opencode/opencode.json` | `@sirag` or the `skill` tool with ID `sirag` | Windows `opencode v2.4.5` CLI live MCP connected (`✓ sirag connected`) & isolated layout verified. [Native verification](opencode/README.md#windows-verification) |
| **Portable / Agent Skills** | `sirag/` folder (`SKILL.md` + `NOTICE.md`) | Reference `@sirag/SKILL.md` or copy prompt from `index.html` | Depends on host Agent Skills support |

---

## 2. Unified Full-Parity CLI Installation (Plugin · Global Skill · Project Skill)

Run from the `SIRAG` repository root:

```bash
# A) Global Skill + all 7 references + sirag_runtime.json + Global MCP registration (100% parity in every project):
python scripts/install_local_skill.py --target antigravity-global --register-mcp --force

# B) Full Native Antigravity Plugin (~/.gemini/config/plugins/sirag):
python scripts/install_local_skill.py --target antigravity-plugin --force

# C) Project-level Skill in ANY external research directory (linked 44-tool CLI parity):
python scripts/install_local_skill.py --target antigravity --project-dir "/path/to/MyResearch" --force

# D) Self-contained portable Project Skill (embeds full runtime inside the skill for any machine):
python scripts/install_local_skill.py --target codex --project-dir "/path/to/MyResearch" --self-contained --force

# E) Verify 44-tool unified CLI health immediately:
node scripts/sirag_cli.mjs --doctor
node scripts/sirag_cli.mjs --list

# F) Repo workspace staging & global targets for other hosts:
python scripts/install_local_skill.py --target workspace --force
python scripts/install_local_skill.py --target workspace --check
python scripts/install_local_skill.py --target claude-global --force
python scripts/install_local_skill.py --target codex-global --force
python scripts/install_local_skill.py --target cursor-global --force
python scripts/install_local_skill.py --target gemini-global --force
python scripts/install_local_skill.py --target copilot-global --force
python scripts/install_local_skill.py --target opencode-global --force
```

### Native plugins with local MCP

Download the separate `.zip` package for your host directly from **[GitHub Release `v4.7.0`](https://github.com/ahmadibrahim4geo/SIRAG/releases/tag/v4.7.0)** (or build locally from the repository with the commands below). Each `sirag-<host>-plugin-v4.7.0.zip` contains the host manifest, the SIRAG skill, the unified CLI (`scripts/sirag_cli.mjs`), and the full local MCP runtime (`44` tools).

```bash
python scripts/build_skill_bundle.py --native --out dist/native
python scripts/check_skill_archives.py dist/native --native --built-only
python scripts/check_skill_archives.py --tracked-only
python -m zipfile -e dist/native/sirag-codex-plugin-dev.zip dist/native
```

Point the client at the extracted `sirag-<host>-plugin` folder. The repo marketplace files for Codex, Claude Code, Cursor and Copilot point to that folder under `dist/native`. Extract the corresponding ZIP there to use them.

| Client | Plugin installation |
|---|---|
| Codex | Add the checkout as a marketplace and install `sirag@sirag-agents-marketplace`. The installed skill appears as `sirag:sirag`. [Codex packaging](https://developers.openai.com/plugins/build/plugins) |
| GitHub Copilot CLI | From the checkout, run `copilot plugin marketplace add .` and then `copilot plugin install sirag@sirag-copilot-plugins`. The plugin must be extracted into `dist/native` first. [Copilot adapter](github-copilot/README.md) |
| Claude Code | Run `claude plugin marketplace add ./.claude-plugin/marketplace.json` and `claude plugin install sirag@sirag-local-plugins` from the checkout after extraction. For one session, use `claude --plugin-dir ./dist/native/sirag-claude-code-plugin`. [Claude Code adapter](claude-code/README.md) |
| Cursor / Grok Build | Use the client's local plugin folder on desktop or `agent --plugin-dir <extracted-folder>` in Cursor CLI. See the [Cursor adapter](cursor/README.md) for the tested project MCP route and the native verification limits. |
| Antigravity CLI | Run `agy plugin validate --strict ./dist/native/sirag-antigravity-plugin`, then `agy plugin install ./dist/native/sirag-antigravity-plugin`. [Antigravity plugin guide](https://antigravity.google/docs/build-plugins) |
| Gemini CLI | Run `gemini extensions install ./dist/native/sirag-gemini-cli-plugin`. [Gemini CLI extension reference](https://geminicli.com/docs/extensions/reference/) |

Use Node.js 22 or newer and Python 3.13 for the local runtime. For document and translation checks, install `lxml`, `python-docx`, `Pillow`, and `defusedxml` in an isolated Python environment. The framework has a [pinned core validation profile](../requirements-core-ci.txt) that also includes Parquet benchmark support. Set `SIRAG_PYTHON` to the environment interpreter when the client would otherwise select another runtime.

Set `SIRAG_WORKSPACE_ROOT` in the MCP process environment to the authorized project's absolute path when working with files. Relative file inputs resolve under this workspace. GeoLex writes its versioned SQLite lookup cache to a temporary location. Set `SIRAG_GEOLEX_CACHE_DIR` to another writable location if required. ChatGPT Web and Claude.ai use the portable workflow. OpenCode uses its workspace skill and `opencode.json` adapter. [Dependency guide](../docs/DEPENDENCIES.md)

---

## 3. Local Stdio MCP Server (`scripts/sirag_mcp.mjs`)

The Node JSON-RPC 2.0 server (`node scripts/sirag_mcp.mjs`) exposes **44 tools**. Document, TR, DIA, GeoLex, Entity Resolver, Equation, QA, Benchmark, SGME, and reference-folder operations use the local Python runtime.

1. `sirag_discover_geodata` — bilingual aviation, geospatial, and earth-observation catalog search filtered by `access_tier`.
2. `sirag_discover_literature` — explicit-gate Crossref, OpenAlex, and DOAJ metadata discovery (`approve_network: true` & `query_contains_private_data: false` required).
3. `sirag_audit_source_report` — audits source portal reports for layer decomposition, 3-tier access classification, caveats, and rhetoric alerts.
4. `sirag_audit_academic_text` — audits academic manuscripts for genre structure, citation reconciliation, fluff, and Arabic/English syntax/rhetoric rules.
5. `sirag_plan_page_budget` — allocates word and section budgets for page-capped manuscripts.
6. `sirag_source_learning_plan` — builds analytical source-learning matrices separating `FULL_TEXT/ABSTRACT` from `METADATA_ONLY` and excluding `UNAVAILABLE`.
7. `sirag_search_methods` — searches SIRAG's 101 baseline method cards (part of 128 tracked methods including 27 v2.0 methods).
8. `sirag_advisory_session` — bidirectional research dialogue, product and outline decisions, and research-board role evidence. See the [dialogue actions](../docs/RESEARCH_PRODUCTION_ROUTES.md#researcher-dialogue-and-research-board).
9. `sirag_review_manuscript` — reviews raw text or `.docx` manuscripts (recommended default for Microsoft Word: `track-and-comments` for native Accept/Reject Track Changes + RTL comments; also supports `audit`, `track`, `decision-audit`, `clean-revised-copy`, `corrected-paragraphs`, and explicit visual-only `mark-red`/`red-comments` with explicit approval flags for writing).
10. `sirag_build_formatted_docx` — builds formatted academic DOCX manuscripts with profile fallback transparency (`write_approved: true` required).
11. `sirag_audit_academic_evidence` — validates claim, paragraph, source and objective links in a structured ledger.
12. `sirag_review_flow` — reconciles systematic review counts, dual-rater Cohen's `kappa`, and domain-bound Risk of Bias (`RoB 2` / `ROBINS-I` / `NOS` / `QUADAS-2`).
13. `sirag_export_references` — exports draft RIS, BibTeX, CSL JSON, and rendered bibliographies (`apa`, `chicago`, `ieee`, `arabic_academic`).
14. `sirag_verify_reference` — verifies public DOI metadata with Crossref under the network contract.
15. `sirag_discover_data_sources` — searches candidates for multiple data topics.
16. `sirag_data_source_product` — builds a numbered table or extended report with a linked index.
17. `sirag_read_source_folder` — reads an authorized local reference folder with bounded locators.
18. `sirag_lookup_knowledge` — queries shared Arabic rhetoric/phrase/error and geospatial map/palette/method knowledge banks (`V4.1`).
19. `sirag_term_consistency` — runs bilingual terminology consistency validation (`N14`) respecting protected spans.
20. `sirag_session_charter` — binds `SessionCharter` scope, deliverables, and `Delegated` stop gates.
21. `sirag_numeric_consistency` — executes deterministic SciPy/GRIM test recomputation and abstract-table checks.
22. `sirag_multi_layer_review` — runs layered manuscript review (`L1–L5` + `WP-01..10` weak-paragraph detector).
23. `sirag_examiner_review` — executes standalone Academic Examiner (`Role E`), `RECONCILED_R_PLUS_E` merge, and viva defense safety checks.
24. `sirag_diacritize_arabic` — runs Arabic Diacritization (`DIA`, `D0–D5`, `ADD..CUSTOM_SCOPE`) preserving base letters, hamza, Quranic spans, and unknown-name abstentions.
25. `sirag_translate_audit` — runs `S0–S8` translation verification (entity–value swaps, units, claim strength, negation, glossary inflections, MQM, `S1b`/`S6b` DIA hooks).
26. `sirag_translation_memory` — lookups and exports project-isolated TMX/CSV translation memories enforcing confidential project boundaries.
27. `sirag_benchmark_status` — inspects `B0–B5` benchmark manifests, B4 targets vs local B0/B1 executed runs, and honest `BLOCKED` Gold gate status.
28. `sirag_verify_claim_support` — verifies claim-to-passage support against recorded source access and adjudication metadata.
29. `sirag_review_reporting` — lists source-linked reporting checklist items or validates section-linked judgments per research design.
30. `sirag_supervision` — manages supervision draft rounds and location-bound revision verification.
31. `sirag_audit_long_pdf` — inspects text layers of authorized local PDFs with SHA-256 binding and chapter page ranges.
32. `sirag_repair_academic_numbering` — audits existing DOCX numbering/indexes or writes a reviewed numbering-only repair copy.
33. `sirag_apply_advisory_edits` — applies only accepted advisory session issues to a new DOCX copy.
34. `sirag_geolex_lookup` — searches unified GeoLex (`20,263` concepts, `2,484` Arabic equivalents, `134` acronyms) via SQLite FTS5 and lazy-loads `DP-01..10` packs, `G-01..14` tracks, and `30` §5.1 branches.
35. `sirag_resolve_entity` — disambiguates `gazetteer.json` (`15,873` places with `valid_from`/`valid_to` & heritage masking) from `geoscience_entities.jsonl` (`4,741` lithostratigraphic/geomorphic units, `G-A04`).
36. `sirag_compute_equation` — computes domain-guarded geographic, hydrological & demographic equations (`42` domain + `3` core equations) with invariant checks.
37. `sirag_domain_qa` — runs deterministic `G-A01..30` and `H-A01..24` checks (circular azimuth mean `G-A09`, structural conventions `G-A08`, `<LOD` `G-A11`, domain traps).
38. `sirag_extract_task_contract` — classifies natural-language requests into typed `TaskContract` JSON (`role_primary`, `mode`, `compute_tier` `T0/T1/T2`, selective `modules`, excluded heavy engines).
39. `sirag_export_provenance` — exports verifiable W3C PROV / RO-Crate / Croissant metadata manifests and deterministic dependency lineage records.
40. `sirag_reduce_content` — runs ACR copy-on-write academic content rationalization across text and DOCX while preserving all facts, citations, numbers, and protected spans.
41. `sirag_similarity_audit` — checks copy/similarity & duplication signals safely without unverified external scraping.
42. `sirag_geo_capabilities` — queries the SGME unified capability registry (`core/geospatial/capability-registry.json`, `15` engines, `8` providers, `133` capabilities) and runtime readiness.
43. `sirag_geo_plan` — compiles typed `geo-research-plan` spatial DAGs enforcing metric CRS, vertical datum, units, and strict intent scope locks (`SpatialTypeContract`).
44. `sirag_geo_execute` — executes authorized local geospatial pipelines and owner/engine adapters with SQLite run-store lineage, geodetic precision checks, and W3C PROV/RO-Crate bundles.

> Note: To extract typography rules from a university guide or sample DOCX, run `python scripts/extract_style_profile.py <path>`.

---

## 4. Sample Dialogues

- **Zero-Topic Guided Mode:** `/sirag Start in [Mode: Guided] — help me define a focused GIS/hydrology thesis topic from scratch.` -> Returns a Goal-First Understanding Card, 3 concrete viable options, free/open dataset candidates, and 1 focused question.
- **DOCX Redline Preservation:** `/sirag Audit thesis_draft.docx and generate mark-red + comments highlighting confirmed errors in #C00000 while keeping original wording and references intact.` -> Produces hashed copy with `word/comments.xml` and leaves the input DOCX byte-identical.
- **Aviation Source Taxonomy:** `$sirag Compile an academic report on aviation, airport, and airspace datasets grouped by FREE_OPEN, FREEMIUM_CONDITIONAL, and PAID_RESTRICTED with UNVERIFIED live-status tags.` -> Emits bilingual classified report with non-fabricated URLs and explicit verification limits.
