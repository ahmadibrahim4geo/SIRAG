# Recipe R2: Scoped Arabic/English Language Proofreading Only

## Purpose
Strict L1 spelling, contextual grammar, and punctuation audit without structural rewriting or unsolicited scientific alterations.

## Defaults
- `categories`: `["spelling", "grammar", "punctuation"]` (strictly scoped)
- `auto_apply`: `false`

## Workflow Steps
1. Enforce protected spans (`﴿...﴾`, `«...»`, `` `...` ``, `$...$`, `EPSG:...`, DOIs, URLs).
2. Filter permissive variants (`disputed-variants.json` -> NEVER flag `PERMISSIBLE_VARIANT` as `CONFIRMED_ERROR`).
3. If an obvious scientific defect appears outside scope, attach a non-intrusive out-of-scope notice (`auto_apply: false`) without modifying it.
