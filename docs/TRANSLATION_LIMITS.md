# SIRAG Scientific Translation Limits & Gates

1. **No Missing Base Plan Claim:** `SIRAG_TRANSLATION_ENGINE_PLAN_v1.md` is absent from disk and Git history; `TR01–TR10` recipes are explicitly documented as reconstructed from `SIRAG_TRANSLATION_AND_ARABIC_DIACRITIZATION_MASTER_ADDENDUM_v1.0.md` and `skills/academic-translation/SKILL.md`.
2. **Human Gold Gate Status (`BLOCKED`):** Zero independent human-reviewed Gold translations (`20,000` target at B4: `8k T1`, `10k T2`, `2k T3`) or human MQM evaluations exist on disk. Automated deterministic checks verify structural, numeric, entity-swap, unit, negation, claim-strength, glossary, BiDi, and protected-span invariants—they NEVER constitute human bilingual certification.
3. **High-Risk Texts:** Medical diagnoses, legal contracts, and regulatory filings remain capped at `L1` working drafts requiring certified human translators.
4. **Tier Caps & No Hidden Pivots:** `T3` pairs cannot exceed `L1`. No undisclosed English pivot is permitted on `T2↔AR`; if forced externally, assurance must be downgraded.
5. **External Evaluators Optional:** `sacreBLEU`, `COMET`, `xCOMET` are excluded as mandatory dependencies; user texts are never sent to external APIs without explicit authorization.
6. **Document Layout:** DOCX segment extraction/audit (`defusedxml`/`lxml`) preserves OOXML integrity on a new copy; scanned image-only PDFs lack installed Tesseract OCR (`NOT_RUN`) and emit warnings rather than fake editable layout parity.
