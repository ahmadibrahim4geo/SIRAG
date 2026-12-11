/* V9-R10 / V9-R11 Scientific Acceptance Priority Matrix (P03/09_V9_SCIENTIFIC_ACCEPTANCE_PRIORITIES.md).
 * Formula: score = 4*risk + 3*dependence + 2*frequency + 3*gap + readiness (+ safety_override).
 * Strictly separates FIXTURE_ONLY / NUMERIC_ONLY / PARTIAL / BLOCKED_HUMAN from INDEPENDENT_ACCEPTED.
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const P0_KEYWORDS = /citation|claim|crs|unit|nodata|groundwater|aquifer|hydrolog|flood|hazard|medical|smr|water|quality|stat|uncertaint|index|repair|reproduc|proof|integrity/i;
const P1_KEYWORDS = /climate|precip|temp|drought|remote|ndvi|spectral|dem|slope|terrain|krig|interpolat|spatial|moran|population|urban|land|soil|coast|geolog/i;

export function scoreMethodPriority(row, sourceSet) {
  const id = row.method_id;
  const text = `${id} ${row.name || ""} ${row.category || ""} ${row.domain || ""}`;
  const isP0Domain = P0_KEYWORDS.test(text);
  const isP1Domain = !isP0Domain && P1_KEYWORDS.test(text);

  const risk = isP0Domain ? 3 : isP1Domain ? 2 : 1;
  const downstream_dependence = isP0Domain ? 3 : isP1Domain ? 2 : 1;
  const frequency = isP0Domain || isP1Domain ? 2 : 1;
  const evidence_gap = row.independent_human_review === true ? 0 : 3;
  const readiness = row.verified_fixture || row.status === "PASS" || row.status === "VERIFIED_FIXTURE" ? 2 : 1;
  const score = 4 * risk + 3 * downstream_dependence + 2 * frequency + 3 * evidence_gap + readiness;
  const safety_override = isP0Domain && risk === 3;
  const priority_tier = safety_override || score >= 30 ? "P0" : score >= 21 ? "P1" : "P2";

  // Never promote fixture/numeric execution to INDEPENDENT_ACCEPTED without actual qualified human review.
  const acceptance_status = row.independent_human_review === true
    ? "INDEPENDENT_ACCEPTED"
    : (row.status === "FAIL" ? "FAIL" : "FIXTURE_ONLY");

  return {
    method_id: id,
    source_matrix: sourceSet,
    discipline: row.category || row.domain || "UNCLASSIFIED",
    priority_tier,
    safety_override,
    factors: { risk, downstream_dependence, frequency, evidence_gap, readiness },
    score,
    acceptance_status,
    status_v14: row.status === "FAIL" ? "FAIL" : "PARTIAL",
    independent_human_review: "DEFERRED_ROADMAP",
    limitations: "Automated fixture/numeric verification is not independent human scientific acceptance (optional E-T5 roadmap)."
  };
}

export function buildMethodPriorityMatrix(root = ".") {
  const base = JSON.parse(readFileSync(resolve(root, "reports/METHOD_ACCEPTANCE_MATRIX.json"), "utf8"));
  const ext = JSON.parse(readFileSync(resolve(root, "reports/V2_METHOD_ACCEPTANCE_MATRIX.json"), "utf8"));
  const rows = [
    ...base.map(r => scoreMethodPriority(r, "baseline_101")),
    ...ext.map(r => scoreMethodPriority(r, "extension_27"))
  ];
  const ids = new Set(rows.map(r => r.method_id));
  if (ids.size !== rows.length) throw Error("Duplicate method_id in priority matrix");
  rows.sort((a, b) => b.score - a.score || a.method_id.localeCompare(b.method_id));

  const tierCounts = { P0: 0, P1: 0, P2: 0 };
  const statusCounts = {};
  for (const r of rows) {
    tierCounts[r.priority_tier]++;
    statusCounts[r.acceptance_status] = (statusCounts[r.acceptance_status] ?? 0) + 1;
  }

  return {
    schema_version: "1.0",
    formula: "score = 4*risk + 3*downstream_dependence + 2*frequency + 3*evidence_gap + readiness (+ safety_override)",
    baseline_count: base.length,
    extension_count: ext.length,
    total_methods: rows.length,
    tier_counts: tierCounts,
    acceptance_status_counts: statusCounts,
    independent_accepted_count: statusCounts.INDEPENDENT_ACCEPTED ?? 0,
    methods: rows,
    limitations: "Priority ordering only; never drops scope or replaces independent qualified scientific review."
  };
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  console.log(JSON.stringify(buildMethodPriorityMatrix("."), null, 2));
}
