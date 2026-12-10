import test from "node:test";
import assert from "node:assert/strict";
import { validateRecord, evaluateReleaseReadiness, normalizeTier, highestActualTier } from "../core/quality-gates/evidence-tiers.mjs";

const base = { evidence_locator: "receipt.json#L1", tool_version: "1.0", input_sha256: "abc" };

test("AI actor cannot grant human tiers (R-T1)", () => {
  for (const tier of ["OWNER_CHECKED", "INDEPENDENT_HUMAN_REVIEWED", "POINT_OF_USE_ACCEPTED"]) {
    const v = validateRecord({ ...base, tier, actor: { kind: "ai" } });
    assert.equal(v.ok, false, tier);
  }
});

test("legacy OWNER_REVIEWED by AI maps to AI_CRITIC_REVIEWED", () => {
  assert.equal(normalizeTier({ tier: "OWNER_REVIEWED", actor: { kind: "ai" } }), "AI_CRITIC_REVIEWED");
  assert.equal(normalizeTier({ tier: "OWNER_REVIEWED", actor: { kind: "human", role: "owner" } }), "OWNER_CHECKED");
});

test("independent human review needs two reviewers and agreement", () => {
  const one = validateRecord({ ...base, tier: "INDEPENDENT_HUMAN_REVIEWED", actor: { kind: "human" }, reviewers: [{ kind: "human", id: "REV-1" }], agreement: 0.8 });
  assert.equal(one.ok, false);
  const two = validateRecord({ ...base, tier: "INDEPENDENT_HUMAN_REVIEWED", actor: { kind: "human" }, reviewers: [{ kind: "human", id: "REV-1" }, { kind: "human", id: "REV-2" }], agreement: 0.8 });
  assert.equal(two.ok, true);
});

test("critic in producer session rejected (G11)", () => {
  const v = validateRecord({ ...base, tier: "AI_CRITIC_REVIEWED", actor: { kind: "ai" }, producer_session_id: "s1", critic_session_id: "s1" });
  assert.equal(v.ok, false);
});

test("jury needs two models", () => {
  assert.equal(validateRecord({ ...base, tier: "AI_JURY_REVIEWED", actor: { kind: "ai" }, models: ["m1"], agreement: 0.9 }).ok, false);
  assert.equal(validateRecord({ ...base, tier: "AI_JURY_REVIEWED", actor: { kind: "ai" }, models: ["m1", "m2"], agreement: 0.9 }).ok, true);
});

test("model-knowledge-only cannot reach E-T1; conflicted blocks; hash change invalidates", () => {
  assert.equal(validateRecord({ ...base, tier: "SOURCE_ATTESTED", actor: { kind: "ai" }, basis: "MODEL_KNOWLEDGE_ONLY" }).ok, false);
  assert.equal(validateRecord({ ...base, tier: "SOURCE_ATTESTED", actor: { kind: "ai" }, state: "CONFLICTED" }).ok, false);
  assert.equal(validateRecord({ ...base, tier: "SOURCE_ATTESTED", actor: { kind: "ai" } }, { currentInputSha256: "zzz" }).ok, false);
});

test("release readiness reports actual tier", () => {
  const caps = {
    g1: [{ ...base, tier: "AUTOMATED_FIXTURE", actor: { kind: "ai" } }, { ...base, tier: "SOURCE_ATTESTED", actor: { kind: "ai" } }],
    g2: [{ ...base, tier: "AUTOMATED_FIXTURE", actor: { kind: "ai" } }],
  };
  const r = evaluateReleaseReadiness(caps, { g1: "SOURCE_ATTESTED", g2: "EXTERNAL_GOLD_EVALUATED" });
  assert.equal(r.ready, false);
  assert.equal(r.results.g1.status, "PASS");
  assert.equal(r.results.g2.actual, "AUTOMATED_FIXTURE");
  assert.equal(highestActualTier([]), null);
});

