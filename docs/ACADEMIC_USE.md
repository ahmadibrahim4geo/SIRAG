# SIRAG Academic Use, Disclosure & Continuous Gold Privacy Protocol (`P09-R07` / §15.4)

## 1. Truthful Dynamic Academic Disclosure Template
Researchers using SIRAG for academic manuscripts, theses, or geographic studies should disclose **only** the actual operations performed (never a generic boilerplate claim):

> *«استُخدمت مهارة SIRAG (الإصدار 4.1.0) بصفة أداة مساعدة محلية في نطاق محدد: [اذكر النطاق الفعلي فقط، مثل: التحقق من البنية الإملائية / فحص الاتساق الإحداثي / تنظيم جدول المصادر]، وبقيت القرارات العلمية والمنهجية والنتائج والمراجعة النهائية تحت المسؤولية الكاملة للباحث.»*

## 2. Suggest-Only Default & Local Audit Log
- **Default Policy:** SIRAG defaults to **suggest-only**; no manuscript edit, download, external search, or file overwrite occurs without explicit researcher authorization.
- **Local Audit Log Contents:** Records original text SHA-256 hash, exact suggestion, rule ID and source locator, researcher decision (`ACCEPT` / `REJECT` / `DEFER`), verified source references, and alternatives.
- **Explicit Limits:** A local audit log is **not** proof of exclusive human authorship, **not** an institutional ethics approval, and **never** records model chain-of-thought or secrets.

## 3. Continuous Gold & Privacy-Preserving Human Review Protocol
- **Strict Separation:**
  - `USER_FEEDBACK` (anonymous or researcher feedback) goes through triage -> reproduction -> qualified review and is **never** counted as `Human Gold` (`E26`).
  - Researcher self-checks are separated from **independent qualified human expert review** (`>= 2` reviewers for critical samples + adjudication + inter-rater agreement).
  - Automated checks and blind LLM-as-judge runs are strictly auxiliary (`SILVER`) and **never** promoted to `Human Gold` (`AW-T036` / `V9-T027`).
- **Privacy Guarantees & Honest Limits:**
  - Reviewers use pseudonymized IDs (`REV-xxx`); use consent and distribution consent are collected separately.
  - All manuscript review runs locally on the researcher's device; zero automatic telemetry, zero auto-upload, and zero storage of unpublished theses in public benchmarks.
  - Any opt-in aggregated export applies preview inspection and small-cell suppression, and **never** promises absolute mathematical anonymity.

## 4. Evidence Tier Ladder & Truthful Release Disclosure (`P13 G2 / §9`)
- **No Pre-Release Independent Human Certification Claimed:** SIRAG releases without claiming independent human expert review (`INDEPENDENT_HUMAN_REVIEWED = 0` unless explicitly signed by `>= 2` independent qualified human reviewers).
- **Evidence Tier Ladder (`core/quality-gates/evidence-tiers.mjs`):**
  - `E-T0`: `AUTOMATED_FIXTURE` (deterministic CI suites).
  - `E-T1`: `EXTERNAL_GOLD_EVALUATED`, `SOURCE_ATTESTED`, `SOURCE_CORROBORATED`, `PUBLISHED_EXAMPLE_REPRODUCED` (published human-created benchmarks including Tanzil Quran text for `classical_quranic` checks, ISO/TC 211 MLGT, Crossref/Retraction Watch CC0, and worked USGS/textbook examples).
  - `E-T2` (`SILVER`): `AI_CRITIC_REVIEWED` / `AI_JURY_REVIEWED` (isolated-session automated critical review; `human_reviewed: false`, never promoted to `E-T4`/`E-T5`).
  - `E-T3`: `POINT_OF_USE_ACCEPTED` (researcher's own opt-in local accept/reject decisions during `suggest-only` use).
  - `E-T4` / `E-T5`: `OWNER_CHECKED` / `INDEPENDENT_HUMAN_REVIEWED` (human-only, optional post-release).
- **Unified Arabic Disclosure (`P13 §9`):**
  > *«عن طريقة التحقق في سِرَاج: لم تخضع هذه المهارة لاعتماد بشري مستقل من محكّمين متخصصين. جرى التحقق منها عبر: (1) اختبارات آلية حتمية، (2) قياس مقابل مراجع منشورة صنعها بشر — منها نص المصحف المدقق (Tanzil) وتحليله الصرفي والنحوي (Quranic Arabic Corpus) مرجعًا للنحو والتشكيل، ومسارد مصطلحات دولية، وأمثلة علمية محلولة منشورة، (3) مراجعة نقدية آلية موثقة بأدلة. كل اقتراح تقدمه المهارة يبقى اقتراحًا يقبله الباحث أو يرفضه، والمسؤولية العلمية النهائية للباحث. نرحب بملاحظات الباحثين عبر قناة الملاحظات.»*

