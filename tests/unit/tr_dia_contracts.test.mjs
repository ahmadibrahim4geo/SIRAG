import test from "node:test";
import assert from "node:assert/strict";
import { classifyNaturalIntent, resolveRoute } from "../../core/role-router/router.mjs";
import { startSession } from "../../core/role-router/advisory-session.mjs";

test("Mode DIA routing separates diacritization from Role D GIS and map form requests", () => {
  const dia = classifyNaturalIntent("شكّل هذه الفقرة تشكيلاً انتقائياً لمنع اللبس مع حفظ المحميات");
  assert.equal(dia.mode, "arabic-diacritization");
  assert.deepEqual(dia.skills, ["arabic-diacritization"]);
  assert.equal(dia.subroute.mode_code, "Mode DIA");
  assert.equal(dia.subroute.display_mode, "D1");
  assert.equal(dia.subroute.operation, "ADD");

  const caseEndings = classifyNaturalIntent("Please vocalize and add case endings to this Arabic abstract");
  assert.equal(caseEndings.mode, "arabic-diacritization");
  assert.equal(caseEndings.subroute?.intent, "diacritization");

  const mapShape = classifyNaturalIntent("صمم شكل الخريطة الكارتوجرافية ومفتاحها");
  assert.equal(mapShape.mode, "map-production");
  assert.equal(mapShape.subroute, undefined);

  const compound = classifyNaturalIntent("ترجم هذه الفقرة واضبطها بالحركات الانتقائية");
  assert.equal(compound.mode, "academic-translation");
  assert.deepEqual(compound.skills, ["academic-translation", "arabic-diacritization"]);
  assert.deepEqual(compound.subroute.order, ["translation", "diacritization"]);
  assert.equal(compound.subroute.translation_action, "draft");

  assert.deepEqual(resolveRoute("arabic-diacritization", "ar"), ["arabic-diacritization"]);
});

test("Arabic short commands keep numbering, writing, translation and diacritization scopes", () => {
  const route = prompt => classifyNaturalIntent(prompt,{hasAttachment:true});
  assert.equal(route("أصلح الفهرس فقط وحافظ على النص").subroute.intent, "academic_document_repair");
  assert.equal(route("اضبط الصياغة بالفصحى الأكاديمية مع إبقاء الأرقام").mode, "academic-editing");
  assert.deepEqual(route("صحّح الإملاء فقط وسيب الأسلوب").subroute.categories, ["spelling"]);
  assert.equal(route("اقرأ الرسالة فقط").write_policy, "read_only");
  assert.equal(route("راجع الترجمة واقترح فقط").subroute.translation_action, "audit_pair");
  assert.equal(route("ترجم واضبط").subroute.translation_action, "draft");
  assert.deepEqual(route("ترجم واضبط").subroute.order, ["translation","diacritization"]);
  assert.equal(route("شكّل الفقرة بالكامل").subroute.display_mode, "D4");
  assert.equal(route("شكّل الكلمات الملتبسة فقط").subroute.display_mode, "D1");
  assert.equal(route("اضبط أواخر الكلمات فقط").subroute.display_mode, "D5");
  assert.equal(route("احذف التشكيل").subroute.operation, "REMOVE");
});

test("Advisory session supports diacritization and translation categories", () => {
  const contract = {
    task_id: "DIA-TEST-1",
    intent: "arabic-diacritization",
    allowed_actions: ["read"],
    forbidden_actions: ["network"],
    network_policy: "DENY",
    data_policy: "LOCAL_ONLY"
  };
  const s = startSession({
    id: "sess-dia-1",
    contract,
    mode: "review-only",
    categories: ["diacritization", "translation"],
    entry: "idea"
  });
  assert.deepEqual(s.categories, ["diacritization", "translation"]);
});
