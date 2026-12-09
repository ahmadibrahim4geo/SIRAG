/* P03-R05 Dataset Metadata Card (DMC), Data Quality Report (DQR) & E29 Harmonization Guard.
 * Missing/NoData is NEVER coerced to 0; unknown CRS stays UNKNOWN; conflicting units/periods block silent merges.
 */
const SHA256 = /^[a-f0-9]{64}$/;
const nonblank = v => typeof v === "string" && v.trim().length > 0;

export function buildDataCardAndQualityReport(dmc, rows, { value_field, id_field = null, nodata_values = [] } = {}) {
  if (!dmc || typeof dmc !== "object") throw Error("Dataset Metadata Card (DMC) required");
  if (!nonblank(dmc.source_id) || !nonblank(dmc.version) || !SHA256.test(dmc.sha256 ?? "")) {
    throw Error("DMC requires pinned source_id, version, and sha256");
  }
  if (!nonblank(dmc.license) || !nonblank(dmc.period) || !nonblank(dmc.unit)) {
    throw Error("DMC requires explicit license, period, and unit");
  }
  if (!Array.isArray(rows)) throw Error("Observed rows array required");
  if (!nonblank(value_field)) throw Error("Explicit value_field required");

  const crs = nonblank(dmc.crs) ? dmc.crs.trim() : "UNKNOWN";
  const nodataSet = new Set(nodata_values);
  let missingCount = 0;
  let zeroCount = 0;
  let validNumeric = [];
  let nonNumeric = 0;
  const seenIds = new Set();
  let duplicateIds = 0;

  for (const r of rows) {
    if (id_field && r && r[id_field] !== undefined && r[id_field] !== null) {
      const k = String(r[id_field]);
      if (seenIds.has(k)) duplicateIds++;
      else seenIds.add(k);
    }
    const raw = r ? r[value_field] : undefined;
    if (raw === null || raw === undefined || raw === "" || (typeof raw === "number" && Number.isNaN(raw)) || nodataSet.has(raw)) {
      missingCount++;
      continue;
    }
    if (typeof raw !== "number" || !Number.isFinite(raw)) {
      nonNumeric++;
      continue;
    }
    if (raw === 0) zeroCount++;
    validNumeric.push(raw);
  }

  const total = rows.length;
  const missingRatio = total ? Number((missingCount / total).toFixed(4)) : 0;
  const mean = validNumeric.length
    ? Number((validNumeric.reduce((a, b) => a + b, 0) / validNumeric.length).toFixed(6))
    : null;

  return {
    schema_version: "1.0",
    dmc: {
      source_id: dmc.source_id.trim(),
      version: dmc.version.trim(),
      sha256: dmc.sha256,
      license: dmc.license.trim(),
      commercial_rights: dmc.commercial_rights ?? "UNKNOWN",
      crs,
      period: dmc.period.trim(),
      unit: dmc.unit.trim(),
      denominator: dmc.denominator ?? null,
      spatial_resolution: dmc.spatial_resolution ?? "UNKNOWN",
      known_bias: dmc.known_bias ?? "NOT_ASSESSED"
    },
    dqr: {
      total_rows: total,
      valid_numeric_count: validNumeric.length,
      missing_or_nodata_count: missingCount,
      missing_ratio: missingRatio,
      explicit_zero_count: zeroCount,
      missing_treated_as_zero: false,
      non_numeric_count: nonNumeric,
      duplicate_id_count: duplicateIds,
      min: validNumeric.length ? Math.min(...validNumeric) : null,
      max: validNumeric.length ? Math.max(...validNumeric) : null,
      mean_excluding_missing: mean
    },
    crs_ready_for_spatial_ops: crs !== "UNKNOWN"
  };
}

/**
 * E29: Refuse silent merging of datasets with conflicting period, unit, denominator, or CRS before harmonization.
 */
export function checkDatasetHarmonization(cardA, cardB, { harmonized_confirmed = false } = {}) {
  const a = cardA?.dmc ?? cardA;
  const b = cardB?.dmc ?? cardB;
  if (!a || !b) throw Error("Two Dataset Metadata Cards required");
  const conflicts = [];
  if (a.period !== b.period) conflicts.push({ axis: "period", a: a.period, b: b.period });
  if (a.unit !== b.unit) conflicts.push({ axis: "unit", a: a.unit, b: b.unit });
  if ((a.denominator ?? null) !== (b.denominator ?? null)) {
    conflicts.push({ axis: "denominator", a: a.denominator ?? null, b: b.denominator ?? null });
  }
  if ((a.crs ?? "UNKNOWN") !== (b.crs ?? "UNKNOWN") || a.crs === "UNKNOWN" || b.crs === "UNKNOWN") {
    conflicts.push({ axis: "crs", a: a.crs ?? "UNKNOWN", b: b.crs ?? "UNKNOWN" });
  }
  const canMerge = conflicts.length === 0 || harmonized_confirmed === true;
  return {
    status: conflicts.length === 0 ? "COMPATIBLE" : (harmonized_confirmed ? "HARMONIZATION_DECLARED_BY_USER" : "MERGE_BLOCKED_HARMONIZATION_REQUIRED"),
    can_merge: canMerge,
    conflicts
  };
}
