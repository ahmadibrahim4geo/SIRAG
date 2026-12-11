# تسليم المرحلة P03 — الأدلة والبحث والتوثيق العلمي (SIRAG V10.0)

- **الحالة:** `PARTIAL / READY_FOR_OWNER_REVIEW` (تم استكمال جميع الأعمال البرمجية والاختبارية الآلية لـP03؛ المراجعة البشرية العلمية/اللغوية المستقلة وOCR المحلي تبقى مفتوحة بوضوح).
- **معرف تفويض المالك الحي:** `OWNER-LIVE-2026-12-09-P03-AND-ADRS` (اعتماد `ADR-normative-precedence.md` و`release_policy.md` والانتقال إلى P03).
- **خط الأساس السابق:** `092df66178c7431584241b8d0399a01742767e1d` (CI `48362116691`: `success` في 3/3 وظائف).
- **إصدار المنتج:** محفوظ عند `4.1.0` دون تغيير؛ لا Release ولا Tag ولا تفعيل للمرشح المختصر.

## المكونات المنفذة وربطها بالموجود (Reuse Before Rebuild)

1. **`P03-R01` + `V10-R12` + `V5-R03` + `AW-R03`:**
   - مخطط بطاقة الاقتباس `core/contracts/citation-card.schema.json` (الإصدار `3.0` بثمانية محاور تحقق مستقلة: `identity/access/extraction/edition/support/quality/rights/review_kind`).
   - محرك سجل الادعاء والأدلة `core/evidence/evidence-ledger-v10.mjs` (رفض DOI/metadata-only كدعم، رفض المصادر المسحوبة والمتعارضة `E04`، إلزام الإفصاح عن الاقتباس الثانوي «نقلًا عن»، الفصل الصارم بين الشاهد اللغوي/أسلوب AWIB والدليل العلمي، ومنع اختلاق الأرقام `AW-T004`).
2. **`P03-R02`:** سجل البحث المدقق `buildSearchLog` و`renderSearchLogMarkdown` مع تنقيح الاستعلامات وSHA-256 ومنع الأسرار والبيانات الخاصة وفصل القراءة العامة عن التنزيل (`E01`, `E05`).
3. **`P03-R03` + `V5-R03` + `AW-R03` + `E02/E03/AW-T005`:**
   - محرك التوثيق الأزرق `scripts/blue_citation_annotator.py` (مع دعم `--v10-contract`): كشف طبقة النص في PDF عبر PyMuPDF، فحص توافر OCR محلي بصدق (`OCR_UNAVAILABLE_LOCAL` عند غياب Tesseract)، تظليل أزرق فاتح `#DDEBFF` وتعليق Word OOXML مربوط بالنص العربي المعياري في نسخة جديدة دون المساس بالأصل أو علامات المراجعة الحمراء `#C00000`، وتظليل وملاحظة مرئية في PDF و`[MANUAL_CHECK:CIT-XXX] 🔵` في Markdown و`integrity_report.md` مع مدقق readback مستقل.
4. **`P03-R04` + `V10-R13`:** محرك فصل الأدوار وسجل النزاعات `verifyRoleSeparationAndConflicts` (تغليب رفض المراجع على ثقة الكاتب `V10-T038`، رفض التصويت بالأغلبية وحفظ نطاق كل دليل متعارض `V10-T037`، منع ادعاء المراجعة البشرية من نموذج آلي `V10-T039`) بالتكامل مع `scripts/systematic_review_flow.mjs`.
5. **`P03-R05` + `E29`:** محرك بطاقة البيانات وتقرير الجودة `core/evidence/data-quality-v10.mjs` (تمييز القيم المفقودة عن الصفر، حفظ CRS المجهول `UNKNOWN`، منع دمج مصادر متعارضة في الفترة أو الوحدة أو المقام قبل التوفيق).
6. **`P03-R06` + `E17/E18/E19`:** التحقق من حفظ الأصل وتعقب التغييرات الحقيقي `w:ins`/`w:del` في DOCX (`word_revisions.py`) والمناقش الأكاديمي (`examiner.mjs`) مع أدلة Word COM الحية السابقة.
7. **`P03-R07` + `A09`:** محرك الإفصاح الصادق `buildDisclosureAndIntegrityReport` (رفض إفصاح «لم يولد نص» عند التوليد الفعلي ورفض ادعاءات ضمان تجاوز كاشفات AI أو نسب الانتحال العالمية).
8. **`V10-R14` (`V10-G06`):** ذاكرة الأدلة المحلية `core/evidence/evidence-memory-v10.mjs` و`core/contracts/evidence-memory.schema.json` (استرجاع بالموضع `V10-T040`، إبطال تلقائي عند تغير SHA-256 أو السحب أو انتهاء الصلاحية `V10-T041`، ومنع تخزين المتون غير المرخصة `V10-T042`).
9. **`V9-R10` / `V9-R11` (`V9-B08`):** مصفوفة أولويات القبول العلمي `scripts/v10_method_priority.mjs` و`execution/P03/method_priority_matrix.json` لجميع الـ128 منهجًا (101 أساسي + 27 توسعة، `P0=2, P1=31, P2=95`، و`independent_accepted_count=0` بصدق).

## الترحيل والرجوع ومدخلات P04

- **الأثر والترحيل:** إضافي (Additive، راجع `execution/P03/receipt.json`) دون كسر العقود القديمة أو تغيير الأعداد الموروثة (61 مهارة، 39 MCP، 128 منهجًا). الرجوع يتم عبر `git revert` نظيف.
- **الموانع المتبقية:** المراجعة البشرية المستقلة (العلمية لـ128 منهجًا، ومعيار AW-A05 الأعمى)، وعدم تثبيت محرك Tesseract OCR محليًا.
- **مدخلات P04:** عقود `citation-card.schema.json` و`evidence-memory.schema.json` ومحرك التوثيق الأزرق `scripts/blue_citation_annotator.py` وسجل الأدلة `core/evidence/evidence-ledger-v10.mjs`. لا تبدأ P04 إلا بعد موافقة المالك الصريحة.
