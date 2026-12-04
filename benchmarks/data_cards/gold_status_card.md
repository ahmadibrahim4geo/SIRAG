# Data Card: Gold Human-Reviewed Corpora Status (`DIA` & `TR`)

- **Current Status:** `BLOCKED` (awaiting human specialist linguists, translators, and domain reviewers)
- **Targets (`B4`):**
  - `DIA`: `20,000` human-reviewed sentences across 12 geographic/scientific domains + cross-cutting quotas (§8.3)
  - `TR`: `20,000` human-reviewed directional pairs (`AR↔EN` 8,000, `AR↔FR/ES/DE/RU/ZH` 2,000 each, `T3` 2,000 conditional) + 14 planted error types (§8.4, §12.1)
- **Integrity Gate (§1.2, §8.1, §10.2, §10.3):**
  - **0** synthetic or AI-generated samples are promoted to `Gold`.
  - Promotion to `Gold` requires verified `reviewer_ids`, qualification metadata, dual-review/adjudication on critical & multi-reading items (≥20% initial double annotation), and explicit source license clearance.
- **Owner Decision (`A1`, 2026-12-04):** Execute `B0` and `B1` deterministic/synthetic and diagnostic fixtures locally; keep `Gold` and `human_eval` gates strictly marked `BLOCKED`.
