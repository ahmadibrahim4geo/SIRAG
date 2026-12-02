# SIRAG Multi-Platform Installation & Invocation Guide (Phase 4)

> **Official documentation verification date:** `2026-12-02`
> **Verification scope:** Canonical skill manifests, `install_local_skill.py`, stdio MCP (`scripts/sirag_mcp.mjs`), and all 10 platform bundles are validated locally. Actual execution inside third-party desktop/IDE clients remains `NOT_RUN`.

---

## 1. Explicit Chat Invocation & Discovery

| Platform | Local / Plugin Staging | Explicit Chat Invocation | Automatic Activation |
|---|---|---|---|
| **Antigravity** | `.agents/skills/sirag/` or `~/.gemini/config/skills/sirag/` | `/sirag` or `@standalone/SKILL.md` | Triggers on academic writing, DOCX proofreading, or geodata/literature discovery prompts |
| **Claude Code** | `.claude/skills/sirag/` + `.claude-plugin/marketplace.json` | `/sirag`, `/sirag:sirag`, or `/sirag-review` | Auto-invoked via `SKILL.md` frontmatter description |
| **Claude.ai / Claude Desktop** | Upload `sirag-claude-ai-dev.zip` in Capabilities -> Skills; register `plugins/claude-ai/claude_desktop_config.json` | Mention `SIRAG` / attach manuscript with `[Mode: Guided]` | Active whenever skill toggle is enabled |
| **OpenAI Codex CLI / App** | `.agents/skills/sirag/` or `~/.agents/skills/sirag/` + `.agents/plugins/marketplace.json` | `$sirag` (`/skills` or `/plugins`) | Matches task description automatically |
| **ChatGPT (Web / Custom GPT)** | Upload `sirag-chatgpt-dev.zip` or use optional `plugins/chatgpt/custom-gpt-instructions.md` | Mention `SIRAG` or start with `[Mode: Guided]` / `[Mode: Expert]` | Active within uploaded chat or Custom GPT session |
| **Cursor** | `.cursor/skills/sirag/` + `.cursor-plugin/marketplace.json` + `plugins/cursor/mcp.json` | `/sirag` or `@sirag` in Agent Chat | Discovers `.cursor/skills/sirag/SKILL.md` |
| **Gemini CLI** | `.gemini/skills/sirag/` or `plugins/gemini-cli/gemini-extension.json` | `@sirag` + `activate_skill` / MCP tool call | Discovers `.gemini/skills/` or workspace extension |
| **GitHub Copilot (VS Code / CLI)** | `.github/skills/sirag/` + `.github/plugin/marketplace.json` + `plugins/github-copilot/mcp.json` | `/sirag` or `#file:standalone/SKILL.md` | Reads `.github/skills/sirag/SKILL.md` automatically |
| **OpenCode v2** | `.opencode/skills/sirag/` or `~/.config/opencode/skills/sirag/` + `plugins/opencode/opencode.json` | `@sirag` or the `skill` tool with ID `sirag` | Windows v2.4.3 recognized the project archive and connected to local MCP. [Native verification](opencode/README.md#windows-verification) |
| **Portable / Agent Skills** | `sirag/` folder (`SKILL.md` + `NOTICE.md`) | Reference `@sirag/SKILL.md` or copy prompt from `index.html` | Depends on host Agent Skills support |

---

## 2. Quick CLI Installation

Run from the `SIRAG` repository root:

```bash
# Project-local workspace & Codex staging
python scripts/install_local_skill.py --target workspace --force
python scripts/install_local_skill.py --target workspace --check

# Host-specific staging targets
python scripts/install_local_skill.py --target claude-code --force
python scripts/install_local_skill.py --target cursor --force
python scripts/install_local_skill.py --target gemini-cli --force
python scripts/install_local_skill.py --target github-copilot --force
python scripts/install_local_skill.py --target opencode --force
python scripts/install_local_skill.py --target opencode-global --force
python scripts/install_local_skill.py --target antigravity-global --force
```

---

## 3. Local Stdio MCP Server (`scripts/sirag_mcp.mjs`)

The Node JSON-RPC 2.0 server (`node scripts/sirag_mcp.mjs`) exposes **17 tools**. Document and reference-folder operations use the local Python runtime.

1. `sirag_discover_geodata` — bilingual aviation, geospatial, and earth-observation catalog search filtered by `access_tier`.
2. `sirag_discover_literature` — explicit-gate Crossref, OpenAlex, and DOAJ metadata discovery (`approve_network: true` & `query_contains_private_data: false` required).
3. `sirag_audit_source_report` — audits source portal reports for layer decomposition, 3-tier access classification, caveats, and rhetoric alerts.
4. `sirag_audit_academic_text` — audits academic manuscripts for genre structure, citation reconciliation, fluff, and Arabic/English syntax/rhetoric rules.
5. `sirag_plan_page_budget` — allocates word and section budgets for page-capped manuscripts.
6. `sirag_source_learning_plan` — builds analytical source-learning matrices separating `FULL_TEXT/ABSTRACT` from `METADATA_ONLY` and excluding `UNAVAILABLE`.
7. `sirag_search_methods` — searches SIRAG's 101 bilingual geographic and statistical method cards.
8. `sirag_advisory_session` — bidirectional research dialogue, product and outline decisions, and research-board role evidence. See the [dialogue actions](../docs/RESEARCH_PRODUCTION_ROUTES.md#researcher-dialogue-and-research-board).
9. `sirag_review_manuscript` — reviews raw text or `.docx` manuscripts (`audit`, `mark-red`, `red-comments`, `track`, `corrected-copy`, `corrected-paragraphs` with explicit approval flags for writing).
10. `sirag_build_formatted_docx` — builds formatted academic DOCX manuscripts with profile fallback transparency (`write_approved: true` required).
11. `sirag_audit_academic_evidence` — validates claim, paragraph, source and objective links in a structured ledger.
12. `sirag_review_flow` — reconciles systematic review counts and relationships.
13. `sirag_export_references` — exports draft RIS, BibTeX and CSL JSON.
14. `sirag_verify_reference` — verifies public DOI metadata with Crossref under the network contract.
15. `sirag_discover_data_sources` — searches candidates for multiple data topics.
16. `sirag_data_source_product` — builds a numbered table or extended report with a linked index.
17. `sirag_read_source_folder` — reads an authorized local reference folder with bounded locators.

> Note: To extract typography rules from a university guide or sample DOCX, run `python scripts/extract_style_profile.py <path>`.

---

## 4. Sample Dialogues

- **Zero-Topic Guided Mode:** `/sirag Start in [Mode: Guided] — help me define a focused GIS/hydrology thesis topic from scratch.` -> Returns a Goal-First Understanding Card, 3 concrete viable options, free/open dataset candidates, and 1 focused question.
- **DOCX Redline Preservation:** `/sirag Audit thesis_draft.docx and generate mark-red + comments highlighting confirmed errors in #C00000 while keeping original wording and references intact.` -> Produces hashed copy with `word/comments.xml` and leaves the input DOCX byte-identical.
- **Aviation Source Taxonomy:** `$sirag Compile an academic report on aviation, airport, and airspace datasets grouped by FREE_OPEN, FREEMIUM_CONDITIONAL, and PAID_RESTRICTED with UNVERIFIED live-status tags.` -> Emits bilingual classified report with non-fabricated URLs and explicit verification limits.
