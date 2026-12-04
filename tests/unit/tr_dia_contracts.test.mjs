import test from "node:test";
import assert from "node:assert/strict";
import { classifyNaturalIntent, resolveRoute } from "../../core/role-router/router.mjs";
import { startSession } from "../../core/role-router/advisory-session.mjs";

test("Mode DIA routing separates diacritization from Role D GIS and map form requests", () => {
  const dia = classifyNaturalIntent("شكّل هذه الفقرة تشكيلاً انتقائياً لمنع اللبس مع حفظ المحميات");
  assert.equal(dia.mode, "arabic-diacritization");
  assert.deepEqual(dia.skills, ["arabic-diacritization"]);
  assert.deepEqual(dia.subroute, { mode_code: "Mode DIA", intent: "diacritization" });

  const caseEndings = classifyNaturalIntent("Please vocalize and add case endings to this Arabic abstract");
  assert.equal(caseEndings.mode, "arabic-diacritization");
  assert.equal(caseEndings.subroute?.intent, "diacritization");

  const mapShape = classifyNaturalIntent("صمم شكل الخريطة الكارتوجرافية ومفتاحها");
  assert.equal(mapShape.mode, "map-production");
  assert.equal(mapShape.subroute, undefined);

  const compound = classifyNaturalIntent("ترجم هذه الفقرة واضبطها بالحركات الانتقائية");
  assert.equal(compound.mode, "academic-translation");
  assert.deepEqual(compound.skills, ["academic-translation", "arabic-diacritization"]);
  assert.deepEqual(compound.subroute, {
    mode_code: "Mode DIA",
    intent: "diacritization",
    order: ["translation", "diacritization"]
  });

  assert.deepEqual(resolveRoute("arabic-diacritization", "ar"), ["arabic-diacritization"]);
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
