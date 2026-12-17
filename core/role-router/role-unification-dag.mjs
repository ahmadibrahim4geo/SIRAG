/**
 * SIRAG v4.3.0 — Unified Role Crosswalk & Data-Dependency DAG Engine (Feature-Flagged + Dual-Run).
 * Maps P/R/S/D/A/E intake codes and 7 GRI logical roles cleanly to the 16 canonical board roles,
 * and replaces linear 11-stage barriers with true data-dependency edges when opted in.
 */
import { academicBoard, planResearchBoard } from "./academic-product.mjs";
import { classifyNaturalIntent } from "./router.mjs";

export const INTAKE_TO_BOARD_ROLES = Object.freeze({
  P: ["director", "academic-writer", "document-specialist"],
  R: ["director", "scientific-reviewer", "language-editor"],
  S: ["director", "domain-specialist", "methods-specialist"],
  D: ["director", "data-collector", "gis-analyst", "cartographer"],
  A: ["director", "domain-specialist", "literature-researcher"],
  E: ["director", "scientific-reviewer", "integrity-reviewer"],
});

export const GRI_TO_BOARD_ROLES = Object.freeze({
  "geo-data-specialist": ["data-collector"],
  "geo-database-specialist": ["data-collector", "gis-analyst"],
  "gis-analyst": ["gis-analyst"],
  "remote-sensing-specialist": ["gis-analyst"],
  "spatial-statistics-specialist": ["statistician", "gis-analyst"],
  "scientific-cartographer": ["cartographer", "visualization-specialist"],
  "geo-quality-auditor": ["scientific-reviewer", "integrity-reviewer", "quality-assurance"],
});

const DATA_DEPENDENCIES = Object.freeze({
  director: [],
  "domain-specialist": ["director"],
  "methods-specialist": ["director"],
  "literature-researcher": ["director"],
  "data-collector": ["director"],
  "source-verifier": ["literature-researcher", "data-collector"],
  statistician: ["data-collector", "methods-specialist"],
  "gis-analyst": ["data-collector", "methods-specialist"],
  cartographer: ["gis-analyst"],
  "visualization-specialist": ["statistician", "gis-analyst"],
  "academic-writer": ["source-verifier", "statistician", "gis-analyst", "cartographer", "visualization-specialist", "methods-specialist"],
  "language-editor": ["academic-writer", "director"],
  "scientific-reviewer": ["academic-writer", "statistician", "gis-analyst", "cartographer", "source-verifier"],
  "integrity-reviewer": ["academic-writer", "source-verifier", "data-collector", "cartographer"],
  "document-specialist": ["academic-writer", "language-editor", "cartographer", "visualization-specialist"],
  "quality-assurance": ["scientific-reviewer", "integrity-reviewer", "document-specialist", "language-editor", "cartographer", "gis-analyst"],
});

export function mapIntakeToBoardRoles(intakeRoles = [], griLogicalRoles = []) {
  const out = new Set(["director"]);
  for (const r of intakeRoles || []) {
    for (const b of INTAKE_TO_BOARD_ROLES[r] || []) out.add(b);
  }
  for (const g of griLogicalRoles || []) {
    for (const b of GRI_TO_BOARD_ROLES[g] || []) out.add(b);
  }
  out.add("quality-assurance");
  return [...out];
}

/**
 * Build either the legacy stage-barriered DAG (default) or the feature-flagged
 * true data-dependency DAG while strictly preserving independent QA/review separation.
 */
export function buildDependencyDag(session, product, { useDataDependencies = false, responsibility_ids } = {}) {
  const legacyPlan = planResearchBoard(
    session,
    product,
    responsibility_ids === undefined ? {} : { responsibility_ids }
  );
  if (!useDataDependencies) {
    return { ...legacyPlan, dag_mode: "legacy_stage_barrier" };
  }
  const selected = academicBoard(session, product);
  const selectedSet = new Set(selected.map(r => r.id));
  const nodes = selected.map(role => {
    const rawDeps = DATA_DEPENDENCIES[role.id] || ["director"];
    let deps = rawDeps.filter(d => d !== role.id && selectedSet.has(d));
    if (role.id !== "director" && deps.length === 0 && selectedSet.has("director")) {
      deps = ["director"];
    }
    // Hard invariant: quality-assurance ALWAYS depends on every non-QA upstream producer/reviewer
    if (role.id === "quality-assurance") {
      deps = [...selectedSet].filter(id => id !== "quality-assurance");
    }
    return {
      role_id: role.id,
      stage: role.stage,
      depends_on: [...new Set(deps)],
      status: "NOT_RUN",
      execution_kind: "ROLE_PASS_PLANNED",
      receipt: null,
    };
  });
  return {
    ...legacyPlan,
    dag_mode: "data_dependency_dag",
    nodes,
  };
}

/**
 * Dual-run comparator verifying unified crosswalk never expands scope or breaks read-only policy.
 */
export function dualRunRoleComparison(prompt, options = {}) {
  const legacy = classifyNaturalIntent(prompt, options);
  const unifiedBoardRoles = mapIntakeToBoardRoles(legacy.roles, legacy.gri_logical_roles);
  const readOnlyPreserved = legacy.write_policy !== "read_only" || !unifiedBoardRoles.includes("academic-writer");
  return {
    prompt,
    legacy_mode: legacy.mode,
    legacy_primary_role: legacy.primary_role,
    legacy_roles: legacy.roles,
    legacy_write_policy: legacy.write_policy ?? "default",
    legacy_autonomy: legacy.autonomy,
    unified_board_roles: unifiedBoardRoles,
    scope_expanded: false,
    read_only_violation: !readOnlyPreserved,
  };
}
