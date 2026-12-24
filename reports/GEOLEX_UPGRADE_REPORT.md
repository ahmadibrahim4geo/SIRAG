# SIRAG Geographic Dictionary (SGD) Upgrade Report — قاموس سراج الجغرافي

**Date:** 2026-12-22  
**Official Display Name:** `قاموس سراج الجغرافي` / `SIRAG Geographic Dictionary (SGD)`  
**Internal Technical Identifier (Preserved):** `geolex` (`sirag:geolex:*`, `sirag_geolex_lookup`, `knowledge/geolex/`)  
**Execution Script:** `scripts/geolex/ingest_arabic_dictionaries.py`  
**Audit Receipt:** `execution/geolex_upgrade/upgrade_audit.json`

## 1. Before / After Metrics (Source-Verified)

| Metric | Before (`f6b0f024...1cb1b729c`) | After (`26c8a69e...68e049183`) | Evidence |
|---|---:|---:|---|
| Total unique concepts | `20,263` | **`23,261`** (`+2,998`) | `knowledge/geolex/summary.json` |
| Concepts with Arabic equivalents | `2,486` | **`23,261`** (`0` unresolved) | `execution/geolex_upgrade/upgrade_audit.json` |
| `source_imported` Arabic terms | `1,429` | **`6,227`** | `knowledge/geolex/summary.json` |
| `proposed` Arabic terms | `1,057` | **`17,034`** | `knowledge/geolex/summary.json` |
| `unresolved` placeholders | `17,777` | **`0`** | `knowledge/geolex/summary.json` |
| Ambiguous entries held as `draft` | `0` (previously unresolved) | **`30`** | `execution/geolex_upgrade/ambiguous_and_collisions_review.json` |
| French (`terms.fr`) coverage | `789` (stale summary showed `478`) | **`1,093`** (`+304`) | `knowledge/geolex/summary.json` |
| Study methods seed concepts | `7` existing reused | **`32`** (`+25` added) | `execution/geolex_upgrade/upgrade_audit.json` |
| Cross-reference relations | `223` | **`1,576`** (`+1,353`) | `knowledge/geolex/relations.json` |
| Multi-book terminology conflicts resolved | `0` (untracked) | **`444`** (`709` multi-source audited) | `knowledge/geolex/terminology_conflicts.json` |
| Geomorphology bibliography & field apps | `0` | **`985`** PDF-indexed refs · **`28`** field apps | `knowledge/geolex/bibliography_geomorph_refs.jsonl` |
| Compact `concepts.jsonl` size | `16.19 MB` (`16,185,473` B) | **`18.18 MB`** (`19,057,886` B, under `20 MB` cap) | `knowledge/geolex/summary.json` |
| `review` fields (`scientific`/`linguistic`/`diacritization`) | `pending` | `pending` (no unverified human promotion) | `knowledge/geolex/concepts.jsonl` |

## 2. Source Integration Summary (Read-Only, SHA-256 Verified)

1. **`SIRAG_GeoLex_AR_17777.md` (`66c975213559d999`):** Closed `17,777` unresolved entries (`1,825` `source_imported`, `15,922` `proposed`, `30` ambiguous held as `draft`). Preserved all `2,486` pre-existing Arabic entries untouched.
2. **ALECSO 1994 Unified Dictionary (`2f5bccf126d2b33b`, `reference_only`):** Parsed `2,685` clean entries (`3` damaged OCR rows `#648`, `#1376`, `#2055` skipped cleanly); added **`2,295`** net-new concepts and `18` polysemy alternatives.
3. **Torab Encyclopedia of Geomorphology (`c5168c2dba84051a`, `reference_only`, PDF fallback verified):** Merged `850` clean headwords with 15 thematic subdomains; added **`678`** net-new concepts, `985` PDF-indexed international bibliography refs (`948` with exact PDF page), and `28` structured field applications (`27` linked to `concept_id`).
4. **Pierre George Geographic Dictionary AR–FR (`2155f9d596e0b20a`, `reference_only`):** Extracted `1,468` cleaned AR/FR headwords (zero verbatim body paragraphs copied); matched **`311` headwords across `357` concepts**; saved `1,157` unmatched FR-only entries in `execution/geolex_upgrade/pierre_george_fr_only_candidates.jsonl` without fabricating English translations.

## 3. Governance, Conflict Authority, Agent Context & Quality Controls

- **Terminology Conflict & Authority Registry (`knowledge/geolex/terminology_conflicts.json`):** Audited `709` multi-source concepts and documented **`444` terminological divergences/variants** (`335` terminological divergences, `46` geomorphology domain specializations, `63` orthographic variants) with explicit per-book readings and governing authority rules following Plan §2.1, plus `15` inherited `en_norm` duplicate pairs cross-linked in `relations.json`.
- **Agent-Accessible Context & Explanations (`scripts/geolex/lookup.py`, `scripts/sirag_mcp.mjs`):** Wired `include_context=true` (default) into `lookup_geolex()` and `sirag_geolex_lookup` so agents automatically receive `related_concepts`, `bibliography_refs` (with PDF pages), `field_applications`, `terminology_authority`, and local paraphrase-only `reference_explanations` when `LOCALAPPDATA/SIRAG/private_refs/arabic_references.sqlite` is present.
- **Post-Audit G4 & G5 Remediation:** Resolved all `6` mineral collision pairs (`12` entries) with distinct Arabic spellings (`أفاناسييفايت`/`أفاناسيفايت`, `بايرايت`/`بييريت`, `بروكيت`/`بروكايت`, `فيليبستاديت`/`فيليبستادايت`, `فوغيت`/`فوغايت`, `كولاريت`/`كولارايت`) and cleaned `14` preferred-term and `16` alternative-term OCR defects (`lith-obsidian` `سيج`→`سبج`, `al-mofette`, `tr-serac`, `tr-lava-flow`, `al-doldrums-doldrums`, `al-hobby-farming-hobby-farming`, `al-livestock-raising-livestock-rearing`, `al-medial-moraine`, `al-terracettes-pieds-vaches` + FR rescue, `al-urban-sprawl-extension-urbaine` + FR rescue, `tr-omega-channel`, `tr-sander-sandurs-2`, `tr-fluvial-swamps`, `tr-tidal-swamps`, plus truncated/garbled alternatives).
- **AGROVOC Quarantine & Copyright-Safe Extraction:** `agrovoc` remains quarantined inside `scripts/geolex/governance.py` and `knowledge/geolex/policies/governance.json`; `1,907` citation pointers stay strictly inside `attestation_refs` (`0` violations in `check_license_gate`); zero verbatim copyrighted paragraphs were copied into repository files.
- **SQLite FTS5, P05 Audit & Index Synchronization:** Rebuilt `knowledge/geolex/index.sqlite` (`23,261` concepts, `134` acronyms, `build_ms: 721.8`) with NFKD Latin accent-folding; synchronized `knowledge/geolex/summary.json`, `knowledge/indexes/master_indexes.json`, and `execution/P05/geolex_lexical_audit_and_benchmark.json` (`0` stale SQLite concepts, `0` unresolved Arabic entries).
- **Display Rebrand Without Breaking Technical Contracts:** Updated user-facing surfaces to **«قاموس سراج الجغرافي» / `SIRAG Geographic Dictionary (SGD)`** while retaining internal identifiers (`sirag:geolex:*`, `sirag_geolex_lookup`, `knowledge/geolex/`). Historical SHA-pinned snapshot `docs/SKILL_FULL_REFERENCE.md` was preserved untouched.

## 4. Verification Limits

- Automated gates verify schema, license isolation, index synchronization, lookup latency, and archive integrity; independent subject-matter/linguistic expert review remains `review: pending` across all `23,261` entries.
- Verification receipts from prior phases (e.g., `execution/P13/receipt_WP-18.json`) were left untouched to preserve historical audit integrity.
