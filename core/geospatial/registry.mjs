/**
 * SIRAG Phase 16 (P16.04) — Unified Canonical Geospatial Capability Registry.
 * Single source linking engines, providers, capabilities, and scientific methods
 * without inflating scientific capability counts across backend bindings.
 */
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REGISTRY_PATH = path.join(HERE, "capability-registry.json");

let cachedRegistry = null;

export function loadGeospatialRegistry({ reload = false } = {}) {
  if (!cachedRegistry || reload) {
    cachedRegistry = JSON.parse(readFileSync(REGISTRY_PATH, "utf8"));
  }
  return cachedRegistry;
}

export function validateGeospatialRegistry(reg = loadGeospatialRegistry()) {
  const errors = [];
  if (!reg || typeof reg !== "object") {
    return { valid: false, errors: ["Registry must be a JSON object"] };
  }
  const seenCaps = new Set();
  const seenMethods = new Set();
  for (const cap of reg.capabilities || []) {
    if (!cap.capability_id || seenCaps.has(cap.capability_id)) {
      errors.push(`Duplicate or missing capability_id: ${cap.capability_id}`);
    }
    seenCaps.add(cap.capability_id);
    if (!reg.engines?.[cap.engine_id]) {
      errors.push(`Unknown engine_id '${cap.engine_id}' on '${cap.capability_id}'`);
    }
    if (!reg.providers?.[cap.provider_id]) {
      errors.push(`Unknown provider_id '${cap.provider_id}' on '${cap.capability_id}'`);
    }
    if (cap.status === "VERIFIED" && cap.license_status !== "VERIFIED") {
      errors.push(`Capability '${cap.capability_id}' cannot be VERIFIED with unverified license`);
    }
    for (const mid of cap.method_ids || []) {
      seenMethods.add(mid);
    }
  }
  return {
    valid: errors.length === 0,
    errors,
    counts: {
      engines: Object.keys(reg.engines || {}).length,
      providers: Object.keys(reg.providers || {}).length,
      capabilities: (reg.capabilities || []).length,
      unique_methods_bound: seenMethods.size,
    },
  };
}

export function getCapability(capabilityId, reg = loadGeospatialRegistry()) {
  return (reg.capabilities || []).find(c => c.capability_id === capabilityId) || null;
}

export function findCapabilitiesByMethod(methodId, reg = loadGeospatialRegistry()) {
  return (reg.capabilities || []).filter(c => Array.isArray(c.method_ids) && c.method_ids.includes(methodId));
}
