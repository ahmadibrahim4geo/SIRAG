import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";

import {
  DELIVERABLE_PROFILES,
  compileMixPlan,
  exportMixProfile,
  isMixProfileValidForSource,
  renderAdaptiveMixMenu,
} from "../core/role-router/mix-planner.mjs";
import { setMixSelection, startSession } from "../core/role-router/advisory-session.mjs";
import { classifyNaturalIntent, extractTaskContract } from "../core/role-router/router.mjs";
import {
  adaptManifestV1ToV2,
  deliveryGate,
  finalizeDelivery,
  redactLocalPath,
} from "../core/quality-gates/delivery.mjs";
import { resolveContainedPath } from "../scripts/sirag_mcp.mjs";

const SAMPLE_SHA = "a".repeat(64);
const OTHER_SHA = "b".repeat(64);

test("Wave 2 Mix Mode: deterministic 6-stage order, Scope Lock, Tiered Apply Policy, and Conflict Guard", () => {
  const plan = compileMixPlan(
    {
      preset: "custom",
      scope_granularity: "chapter",
      locations: ["section:ch02"],
      source_sha256: SAMPLE_SHA,
      selected_categories: ["diacritization", "spelling", "redundancy", "style", "scientific_hedging", "numbering"],
      single_select: {
        diacritization_mode: "D2",
        alkp_mode: "STANDARD",
        write_mode: "apply",
        deliverable_profile: "clean-revised-copy",
      },
    },
    { network_policy: "DENY" }
  );

  assert.equal(plan.valid, true);
  assert.equal(plan.status, "READY");
  // Verify strict stage ordering: 0 -> 1 (hedging) -> 2 (ACR) -> 3 (language/style) -> 4 (DIA) -> 5 (formatting/render)
  assert.deepEqual(
    plan.stages.map(s => s.stage),
    [0, 1, 2, 3, 4, 5]
  );
  assert.ok(plan.stages[1].categories.includes("scientific_hedging"));
  assert.ok(plan.stages[2].categories.includes("redundancy"));
  assert.ok(plan.stages[3].categories.includes("spelling"));
  assert.ok(plan.stages[4].categories.includes("diacritization"));
  assert.ok(plan.stages[5].categories.includes("numbering"));

  // Scope Lock: unchecked categories explicitly excluded
  assert.ok(plan.excluded_categories.includes("similarity"));
  assert.ok(plan.excluded_categories.includes("maps"));
  assert.ok(plan.excluded_categories.includes("translation"));

  // Tiered Apply Policy: high-risk scientific hedging & redundancy stay propose-only
  assert.equal(plan.tiered_apply_policy.never_auto_mutate_scientific_claims, true);
  assert.ok(plan.tiered_apply_policy.safe_auto_apply_categories.includes("spelling"));
  assert.ok(plan.tiered_apply_policy.propose_only_categories.includes("scientific_hedging"));
  assert.ok(plan.tiered_apply_policy.propose_only_categories.includes("redundancy"));

  // Saved Mix Profile requires consent and invalidates on new source SHA
  assert.throws(() => exportMixProfile(plan, { consent: false }), /consent/i);
  const saved = exportMixProfile(plan, { consent: true });
  assert.equal(saved.contains_manuscript_text, false);
  assert.equal(isMixProfileValidForSource(saved, SAMPLE_SHA), true);
  assert.equal(isMixProfileValidForSource(saved, OTHER_SHA), false);

  // Conflict Guard: suggest + clean-revised-copy blocked
  const bad1 = compileMixPlan({
    selected_categories: ["spelling"],
    single_select: { write_mode: "suggest", deliverable_profile: "clean-revised-copy" },
  });
  assert.equal(bad1.valid, false);
  assert.equal(bad1.status, "CONFLICT_BLOCKED");
  assert.ok(bad1.conflicts.some(c => c.code === "WRITE_MODE_PROFILE_CONFLICT"));

  // Conflict Guard: conflicting diacritization levels blocked
  const bad2 = compileMixPlan({
    selected_categories: ["diacritization"],
    diacritization_modes: ["D4", "REMOVE"],
    single_select: { diacritization_mode: "D4", write_mode: "suggest", deliverable_profile: "audit" },
  });
  assert.equal(bad2.valid, false);
  assert.ok(bad2.conflicts.some(c => c.code === "CONFLICTING_DIACRITIZATION_LEVELS"));

  // Adaptive menu renders both UI groups and numbered text menu
  const menu = renderAdaptiveMixMenu({ hasDocx: true, hasGis: true, locale: "ar" });
  assert.equal(menu.mode, "mix");
  assert.ok(menu.presets.length >= 4);
  assert.ok(menu.text_menu.includes("scientific_hedging"));
  assert.ok(DELIVERABLE_PROFILES.includes("track-and-comments"));
  assert.ok(menu.text_menu.includes("track-and-comments"));

  // Default Microsoft Word editorial presets & apply fallback use track-and-comments (Accept/Reject + RTL comments)
  const thesisPlan = compileMixPlan({ preset: "thesis-pre-submission" });
  assert.equal(thesisPlan.valid, true);
  assert.equal(thesisPlan.single_select.deliverable_profile, "track-and-comments");
  assert.equal(thesisPlan.unified_docx_review_spec.mode, "track-and-comments");
  assert.equal(thesisPlan.unified_docx_review_spec.author_by_category, true);
  assert.equal(thesisPlan.unified_docx_review_spec.attach_rationale_comments, true);

  const applyFallback = compileMixPlan({
    selected_categories: ["spelling", "grammar"],
    single_select: { write_mode: "apply" },
  });
  assert.equal(applyFallback.valid, true);
  assert.equal(applyFallback.single_select.deliverable_profile, "track-and-comments");

  // Stage 1 diagnostic color-coded preset & color-by-category map cleanly to red-comments + RTL comments
  const diagPlan = compileMixPlan({ preset: "diagnostic-color-review" });
  assert.equal(diagPlan.valid, true);
  assert.equal(diagPlan.single_select.deliverable_profile, "color-by-category");
  assert.equal(diagPlan.unified_docx_review_spec.workflow_stage, "stage1_diagnostic");
  assert.equal(diagPlan.unified_docx_review_spec.mode, "red-comments");
  assert.equal(diagPlan.unified_docx_review_spec.color_by_category, true);
  assert.equal(diagPlan.unified_docx_review_spec.author_by_category, true);
  assert.equal(diagPlan.unified_docx_review_spec.attach_rationale_comments, true);

  // Natural-language Arabic & English routing maps Stage 1 color review and Word Track Changes cleanly
  const nlColorAr = classifyNaturalIntent("اعمل نسخة ملونة بالتعليقات للمرحلة الأولى");
  assert.equal(nlColorAr.deliverable_profile, "color-by-category");
  const nlTrackAr = classifyNaturalIntent("راجع الملف بتتبع التغييرات عشان أعمل قبول ورفض في وورد");
  assert.equal(nlTrackAr.deliverable_profile, "track-and-comments");
  const nlTrackEn = classifyNaturalIntent("Review this docx with Track Changes");
  assert.equal(nlTrackEn.deliverable_profile, "track-and-comments");
});

test("Wave 2 Mix Mode integrates cleanly with advisory-session and router autonomy detection", () => {
  const contract = extractTaskContract("شغّل وضع الميكس لمراجعة الفصل الثاني إملاء وحشو وتشكيل");
  assert.equal(contract.dialogue_depth, "Mix");

  const sess = startSession({
    id: "S-MIX-1",
    contract,
    mode: "propose",
    categories: ["spelling", "scientific_hedging"],
    entry: "manuscript",
    consent: true,
    dialogue_mode: "mix",
    document: { id: "ch02.docx", sha256: SAMPLE_SHA },
  });
  const res = setMixSelection(
    sess,
    {
      preset: "thesis-pre-submission",
      single_select: { write_mode: "suggest", deliverable_profile: "audit" },
    },
    { saveProfile: true }
  );
  assert.equal(res.status, "READY");
  assert.equal(res.session.dialogue_mode, "mix");
  assert.ok(res.session.saved_mix_profile);
});

test("Wave 2 Delivery Finalizer v2: adapts v1 manifests, redacts paths, and wires domain gates", () => {
  assert.equal(redactLocalPath("C:\\Users\\alice\\Research\\out.docx"), "<USER_HOME>/Research/out.docx");
  assert.equal(redactLocalPath("/home/bob/data/map.png"), "<USER_HOME>/data/map.png");

  const legacyGri = {
    run_id: "GRI-001",
    deliverables: [
      { id: "MAP-1", path: "C:\\Users\\alice\\proj\\07_Final_Maps\\map.png", purpose: "Final map", status: "DELIVERED", sha256: SAMPLE_SHA },
    ],
  };
  const v2 = adaptManifestV1ToV2(legacyGri);
  assert.equal(v2.schema_version, "2.0");
  assert.equal(v2.redacted_paths, true);
  assert.equal(v2.artifacts[0].status_v14, "PASS");
  assert.ok(!v2.artifacts[0].path.includes("C:/Users/alice"));

  // Legacy deliveryGate remains compatible AND supports canonical status_v14
  const g1 = deliveryGate({
    artifacts: [{ artifact_id: "A-1", status_v14: "PASS" }],
    checks: [
      { gate: "integrity", status_v14: "PASS", evidence: "sha256" },
      { gate: "technical", status_v14: "PASS", evidence: "ooxml" },
      { gate: "scientific", status_v14: "BLOCKED_EXTERNAL", evidence: "human" },
    ],
  });
  assert.equal(g1.status, "PARTIAL");

  // Unified finalizeDelivery wires academic + visual + GIS checks
  const fin = finalizeDelivery({
    manifest: legacyGri,
    gisDeliveryChecks: { step_output_hashes: "PASS", artifact_structure: "PASS" },
    checks: [
      { gate: "technical", status_v14: "PASS", evidence: "qa" },
      { gate: "scientific", status_v14: "PASS", evidence: "review" },
    ],
  });
  assert.equal(fin.schema_version, "2.0");
  assert.equal(fin.gate.status, "ELIGIBLE_FOR_FINAL_REVIEW");
  assert.equal(fin.manifest.status_v14, "PASS");
  assert.equal(fin.publication_allowed, false);
});

test("Wave 2 Path Containment: allows nested new subdirs and blocks UNC, reserved Windows names, and symlink/junction escapes", () => {
  const base = fs.mkdtempSync(path.join(os.tmpdir(), "sirag-path-sec-"));
  const ws = path.join(base, "workspace");
  const outside = path.join(base, "outside");
  fs.mkdirSync(ws, { recursive: true });
  fs.mkdirSync(outside, { recursive: true });
  fs.writeFileSync(path.join(outside, "secret.txt"), "OUTSIDE_SECRET", "utf8");

  const prevRoot = process.env.SIRAG_WORKSPACE_ROOT;
  process.env.SIRAG_WORKSPACE_ROOT = ws;
  try {
    // 1. Nested non-existent subdirectory inside authorized root is allowed
    const nested = resolveContainedPath("الأبحاث/الوصول إلى المدارس/النهائي/report_v02.docx");
    assert.ok(nested.endsWith("report_v02.docx"));

    // 2. UNC path rejected
    assert.throws(() => resolveContainedPath("\\\\evil-server\\share\\file.docx"), /relative or contained/i);

    // 3. Windows reserved device names & trailing dot rejected
    assert.throws(() => resolveContainedPath("CON.docx"), /reserved/i);
    assert.throws(() => resolveContainedPath("sub/NUL"), /reserved/i);
    assert.throws(() => resolveContainedPath("sub/bad."), /reserved/i);

    // 4. Traversal rejected
    assert.throws(() => resolveContainedPath("../outside/secret.txt"), /traversal/i);

    // 5. Real symlink / Windows NTFS junction escape rejected
    const linkDir = path.join(ws, "escape_link");
    let linkCreated = false;
    try {
      fs.symlinkSync(outside, linkDir, "dir");
      linkCreated = true;
    } catch {
      if (process.platform === "win32") {
        try {
          execFileSync(
            "powershell.exe",
            ["-NoProfile", "-NonInteractive", "-Command", `New-Item -ItemType Junction -Path '${linkDir}' -Target '${outside}' | Out-Null`],
            { stdio: "ignore" }
          );
          linkCreated = true;
        } catch {
          linkCreated = false;
        }
      }
    }
    if (linkCreated) {
      assert.throws(() => resolveContainedPath("escape_link/secret.txt", { mustExist: true }), /symlink|junction/i);
      assert.throws(() => resolveContainedPath("escape_link/new_out.docx", { mustExist: false }), /symlink|junction/i);
    }
  } finally {
    if (prevRoot === undefined) delete process.env.SIRAG_WORKSPACE_ROOT;
    else process.env.SIRAG_WORKSPACE_ROOT = prevRoot;
    fs.rmSync(base, { recursive: true, force: true });
  }
});
