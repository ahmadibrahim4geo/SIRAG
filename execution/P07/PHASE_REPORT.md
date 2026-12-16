# SIRAG V10.0 — تقرير تسليم المرحلة السابعة (P07 — Integrations & Security)

- **الحالة:** `PARTIAL / READY_FOR_OWNER_REVIEW`
- **التفويض المرجعي:** `OWNER-LIVE-2026-12-09-P07-AUTHORIZED`
- **خط الأساس المعتمد:** Commit `cb6aedee5e34e7d70d911a0bb7011a73e1d667d1` (CI Run `48377263016` — `3/3 success`)

## 1. الأعمال المنفذة فعليًا في P07
1. **حرس الشبكة، ومكافحة حقن الأوامر، وتنقيح الأسرار، وعقد الموافقات المقيّدة، وإدارة التكلفة وإعادة المحاولة (`core/security/integrations-security-v10.mjs`):**
   - `evaluateNetworkGuard` (`P07-R04`, `V10-R24`, `A22`, `A23`): المنع الافتراضي للشبكة، واشتراط `HTTPS` خارجيًا، وحظر `SSRF` والعناوين الخاصة والمحلية وسلاسل إعادة التوجيه ومحارف الصدفة مع السماح الصريح لـ `MCP` المحلي المصرّح به فقط، مع الفصل الصريح بين الحماية المحلية وإرشادات المضيف (منع ادعاء العزل الهوائي `air-gapped` على نموذج سحابي).
   - `screenUntrustedContentAndRedact` (`E06`, `E30`, `AW-T030`, `V10-T071`): التعامل مع كل نص خارجي أو مخرج `MCP` كبيانات غير موثوقة، ورصد حقن الأوامر (`ignore previous instructions`, `upload research`, `curl | sh`)، وحجب المفاتيح ومسارات المستخدم، وتنقية إحداثيات الآبار والمواقع الحساسة من الاستعلامات الخارجية (`AW-T030`). <!-- GQG_ALLOW_PLACEHOLDER -->
   - `createScopedApprovalToken` / `verifyScopedApproval` (`§14`, `A04`, `V10-G03`): ربط الموافقة بالهدف والإجراء وسقف الميزانية وانتهاء الصلاحية و`nonce` و`scope_hash` ومنع التصعيد الصامت.
   - `evaluateRetryAndCostBudget` (`P07-R05`, `V10-R26`, `E20`, `V9-T039`, `V10-T076..T078`, `A25`): إعادة محاولة محدودة (`<= 3`) فقط للأخطاء العابرة المتكافئة مع احترام `Retry-After`، ومنع إعادة محاولة `401/403` أو المخططات الخاطئة أو العمليات غير المتكافئة، والتعامل القانوني مع `paywall` دون تحايل (`V9-T039`)، والإيقاف الحازم قبل تجاوز الميزانية أو عند خدمة مدفوعة غير مرخصة مع `cost_report` (`E20`)، ورفض استئناف نقطة تحقق غير صالحة (`V10-T078`).
   - `auditRegistrySeparationAndSync` و`auditExternalSourceRoute` (`P07-R01`, `P07-R02`, `P07-R07`, `V9-R18/R19`, `V10-R25`, `E21`, `E22`, `V9-T037..T039`, `AW-T031`): فصل `reference_skills` عن `runtime_tools` و`local_repos`، وحظر `libgen-mcp` وإلزامية `Consensus`، وحجر التحديث عند اتساخ شجرة العمل أو وجود تغيير كاسر أو خطافات Git غير موثوقة أو تكرار ذاتي لـ `SIRAG` (`E22`)، والتحقق من عمل الوضع المحمول بـ **صفر** خوادم `MCP` خارجية (`E21`)، ومنع تصنيف الروابط المجردة كـ `DIRECT_ADAPTER` (`V9-T037`) أو ترقية نجاح `mock` إلى `live` (`V9-T038`)، وإصدار `CONFLICT` عند تعارض مصدرين (`AW-T031`).
2. **المصافحة الحية لخادم MCP وتدقيق السجلات ونموذج التهديدات والـSBOM (`scripts/v10_p07_mcp_and_security_audit.mjs` و`scripts/v10_p07_threat_sbom.py`):**
   - تنفيذ حي عبر `stdio` ضد `scripts/sirag_mcp.mjs` أثبت التفاوض الفعلي لكلا إصداري البروتوكول (`2024-11-05` و`2025-03-26`)، وحفظ وجرد جميع الـ**`39` أداة MCP** (`V10-T069`)، ونجاح الاستدعاء المصرّح به (`V10-T067`)، ورفض الأداة غير الموجودة (`-32601`) والمدخلات المخالفة (`isError: true`) (`V10-T068`) — موثقة في `execution/P07/mcp_tool_registry_and_handshake.json`.
   - بناء `execution/P07/reference_and_local_repos_registry.json` (`REF-001..REF-007` وجميع المستودعات الـ9 الشقيقة والأم) و`execution/P07/source_route_registry_p07.json` (مشتق من سجل P01 مع فصل تام بين `mock` و`live`).
   - تنفيذ `8/8` اختبارات أمنية (احتواء المسار، اختراق `..`, `NTFS ADS`, `Zip-Slip`, `Zip-Bomb`, حقن الأوامر وحجب الأسرار، حظر أوزان `.pkl` والسماح لـ `.safetensors`) وتوليد جرد `SBOM` متوافق مع `CycloneDX` (`121` مكوّنًا) في `execution/P07/threat_model_and_sbom.json`.
3. **وثائق الاستمرارية والحوكمة (`P07-R06`):**
   - توسيع [CONTRIBUTING.md](file:///d:/My%20Software/Skills/SIRAG/CONTRIBUTING.md) وإنشاء [GOVERNANCE.md](file:///d:/My%20Software/Skills/SIRAG/GOVERNANCE.md) (بدون فتح قضايا تلقائيًا أو تعيين أشخاص دون موافقة المالك، مع منع أي استثناء لبوابات الأمن والحقوق والنزاهة).

## 2. الموانع المؤجلة والبشرية المفتوحة
- الاختبارات الحية عبر مضيفات الوكلاء المتعددة (`ML-A08`) مؤجلة إلى المرحلة الثامنة (`P08`).
- البت القانوني في أي خادم MCP خارجي اختياري أو مصدر لغوي إضافي مجمّع في `execution/P07/human_review_queue.json` (`BLOCKED_HUMAN`).
- **المرحلة التالية:** `P08 (PHASE_08_INSTALLATION_AND_COMPATIBILITY)` في حالة `NOT_STARTED` بانتظار موافقة المالك الصريحة.
