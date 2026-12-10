/**
 * SIRAG P13 G5 — Opt-in local point-of-use decision summary exporter (E-T3).
 *
 * Reads a researcher's local opt-in decision ledger JSONL ({capability, decision: ACCEPT|REJECT|DEFER}),
 * computes acceptance rates per capability, and applies small-cell suppression (n < 5 -> SUPPRESSED).
 * Never reads or exports manuscript text, hashes, or user identifiers.
 */
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const VALID_DECISIONS = new Set(["ACCEPT", "REJECT", "DEFER"]);

export function summarizePointOfUseDecisions(records, { minCellSize = 5 } = {}) {
  const byCap = new Map();
  let invalid = 0;
  for (const r of records) {
    const cap = String(r?.capability || "unknown").trim() || "unknown";
    const dec = String(r?.decision || "").toUpperCase();
    if (!VALID_DECISIONS.has(dec)) {
      invalid += 1;
      continue;
    }
    if (!byCap.has(cap)) byCap.set(cap, { ACCEPT: 0, REJECT: 0, DEFER: 0, total: 0 });
    const bucket = byCap.get(cap);
    bucket[dec] += 1;
    bucket.total += 1;
  }
  const summary = {};
  for (const [cap, b] of byCap.entries()) {
    if (b.total < minCellSize) {
      summary[cap] = { status: "SUPPRESSED_SMALL_CELL", min_cell_size: minCellSize };
    } else {
      const decided = b.ACCEPT + b.REJECT;
      summary[cap] = {
        status: "AGGREGATED",
        total: b.total,
        accept_count: b.ACCEPT,
        reject_count: b.REJECT,
        defer_count: b.DEFER,
        acceptance_rate: decided > 0 ? Number((b.ACCEPT / decided).toFixed(4)) : null,
      };
    }
  }
  return {
    schema_version: "1.0",
    tier: "POINT_OF_USE_ACCEPTED",
    opt_in_local_only: true,
    privacy_note: "Aggregated counts only with small-cell suppression; never promises absolute mathematical anonymity and never counts as Human Gold.",
    invalid_records_skipped: invalid,
    capabilities: summary,
  };
}

if (import.meta.url === pathToFileURL(process.argv[1] || "").href) {
  const inFile = process.argv[2];
  const outFile = process.argv[3];
  if (!inFile) {
    console.error("Usage: node scripts/export_point_of_use_metrics.mjs <decisions.jsonl> [out.json]");
    process.exit(1);
  }
  const rows = readFileSync(inFile, "utf8").split(/\r?\n/).filter(Boolean).map((l) => JSON.parse(l));
  const res = summarizePointOfUseDecisions(rows);
  const json = JSON.stringify(res, null, 2) + "\n";
  if (outFile) writeFileSync(outFile, json, "utf8");
  process.stdout.write(json);
}
