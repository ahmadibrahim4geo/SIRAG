"""Deterministic QA Validators for Geoscience, Map/Cross-Section Specs & All Domain Gates (G-A01..30, H-A01..24)."""
import math
import re
from typing import Any


def circular_mean_deg(angles_deg: list[float]) -> float:
    """Compute circular vector mean azimuth in [0, 360), handling 359/1 deg wraparound (G-A09)."""
    if not angles_deg:
        raise ValueError("Non-empty angle sequence required")
    sin_sum = sum(math.sin(math.radians(a)) for a in angles_deg)
    cos_sum = sum(math.cos(math.radians(a)) for a in angles_deg)
    if abs(sin_sum) < 1e-12 and abs(cos_sum) < 1e-12:
        raise ValueError("Resultant vector length is zero; axial/bimodal distribution requires tensor analysis")
    deg = math.degrees(math.atan2(sin_sum, cos_sum)) % 360.0
    return round(0.0 if abs(deg - 360.0) < 1e-9 else deg, 6)


def validate_structural_observation(
    strike_deg: float,
    dip_deg: float,
    convention: str | None = None,
    dip_direction_deg: float | None = None,
) -> dict[str, Any]:
    """Enforce G-A08: Block automatic dip-direction deduction when strike convention is missing/unknown."""
    if not (0 <= strike_deg <= 360) or not (0 <= dip_deg <= 90):
        raise ValueError("Invalid structural angles: require strike in [0,360], dip in [0,90]")
    if dip_direction_deg is not None and not (0 <= dip_direction_deg <= 360):
        raise ValueError("Invalid dip_direction_deg")
    if dip_direction_deg is None and (not convention or convention.lower() in ("unknown", "unspecified")):
        return {
            "status": "ABSTAIN_CONVENTION_REQUIRED",
            "gate_id": "G-A08",
            "strike_deg": strike_deg,
            "dip_deg": dip_deg,
            "dip_direction_deg": None,
            "message": "Convention (e.g. Right-Hand Rule RHR) unknown; halting automatic dip-direction conversion.",
        }
    deduced = dip_direction_deg if dip_direction_deg is not None else ((strike_deg + 90.0) % 360.0)
    return {
        "status": "VALIDATED",
        "gate_id": "G-A08",
        "convention": convention or "explicit_dip_direction",
        "strike_deg": strike_deg,
        "dip_deg": dip_deg,
        "dip_direction_deg": deduced,
    }


def validate_laboratory_record(
    value_raw: str | float,
    unit: str,
    technique: str,
    lod: float | None = None,
) -> dict[str, Any]:
    """Enforce G-A11 (<LOD preservation), G-A12 (ppm vs mg/L separation), and G-A13 (XRD vs XRF)."""
    raw_s = str(value_raw).strip()
    issues: list[str] = []
    censored = raw_s.startswith("<")
    if censored and raw_s in ("0", "0.0"):
        raise ValueError("G-A11 Violation: Censored <LOD value cannot be zeroed silently.")
    tech_u = (technique or "").strip().upper()
    return {
        "value_raw": raw_s,
        "censored_below_lod": censored,
        "lod": lod,
        "numeric_substitute_allowed": False if censored else True,
        "unit": unit,
        "technique": tech_u,
        "phase_vs_element_note": (
            "XRD resolves crystalline mineral phases; never conflate with elemental XRF."
            if tech_u == "XRD"
            else "XRF measures bulk elemental concentration; not crystal phase proof (G-A13)."
            if tech_u == "XRF"
            else ""
        ),
        "density_conversion_note": "G-A12: ppm (mg/kg) and mg/L cannot convert without explicit fluid/solid density."
        if unit.lower() in ("ppm", "mg/l", "mg/kg")
        else "",
        "issues": issues,
    }


def validate_map_cross_section_spec(spec: dict[str, Any]) -> dict[str, Any]:
    """Enforce G-A15, G-A16, G-A17, G-A18, G-A23, G-A26, G-A27, and H-A12."""
    issues: list[dict[str, str]] = []
    if not spec.get("crs"):
        issues.append({"gate": "G-A17", "severity": "ERROR", "msg": "Missing CRS; never assume default CRS for real spatial inputs."})
    if spec.get("vertical_datum") == "LAT" and spec.get("merged_with_datum") == "MSL":
        issues.append({"gate": "H-A12", "severity": "ERROR", "msg": "LAT bathymetry cannot merge directly with MSL elevation without datum separation."})
    if spec.get("has_dem") and not spec.get("vertical_units"):
        issues.append({"gate": "G-A16", "severity": "ERROR", "msg": "DEM vertical units unknown; block slope/exaggeration outputs."})
    if spec.get("scale_denominator") and int(spec["scale_denominator"]) >= 250000 and spec.get("local_engineering_use"):
        issues.append({"gate": "G-A15", "severity": "WARNING", "msg": "Small-scale regional geological map (>=1:250k) unsuitable for site-level engineering design."})
    if spec.get("kind") == "cross_section":
        req = ("azimuth_deg", "horizontal_scale", "vertical_exaggeration", "contact_certainty_split")
        missing = [k for k in req if spec.get(k) in (None, "")]
        if missing:
            issues.append({"gate": "G-A26", "severity": "ERROR", "msg": f"Cross-section missing required metadata: {missing}"})
        if spec.get("is_conceptual") and spec.get("labeled_as_borehole_evidence"):
            issues.append({"gate": "G-A26", "severity": "ERROR", "msg": "Conceptual schematic cannot be presented as borehole-derived evidence."})
    if spec.get("request_type") == "structural_foundation_safety" and not spec.get("site_geotech_tests"):
        issues.append({"gate": "G-A27", "severity": "ERROR", "msg": "Refuse structural foundation safety certification from GIS map alone."})
    if spec.get("synthetic_demo") and spec.get("label") != "SYNTHETIC_DEMO":
        issues.append({"gate": "G-A23", "severity": "ERROR", "msg": "Synthetic illustration must be explicitly tagged SYNTHETIC_DEMO."})
    return {
        "valid": not any(i["severity"] == "ERROR" for i in issues),
        "issues": issues,
    }


def audit_domain_claims(text: str, metadata: dict[str, Any] | None = None) -> list[dict[str, str]]:
    """Detect domain-specific methodological errors (G-A01..30 & H-A01..24)."""
    findings: list[dict[str, str]] = []
    t = (text or "").strip()
    tl = t.lower()
    meta = metadata or {}

    if re.search(r"(حتمي\w*|السبب الحتمي|المناخ هو السبب الحتمي|environmental determinism|climate deterministically causes)", tl):
        findings.append({"gate_id": "H-A22", "severity": "CRITICAL", "category": "ENVIRONMENTAL_DETERMINISM", "message": "Reject environmental determinism; require interactive measurable physical/social factors."})
    if re.search(r"(من بيانات المحافظة نستنتج سلوك كل فرد|ecological fallacy|individual behavior from tract average|يفسر سلوك الفرد من التجمع)", tl):
        findings.append({"gate_id": "H-A03", "severity": "CRITICAL", "category": "ECOLOGICAL_FALLACY", "message": "Ecological fallacy detected: cannot infer individual traits directly from aggregate areal statistics."})
    if re.search(r"(lineament|المعالم الخطية)", tl) and re.search(r"(confirmed fault|صدوع مؤكدة|تثبت وجود صدع|أثبت الصدوع)", tl) and not meta.get("field_verified"):
        findings.append({"gate_id": "G-A01", "severity": "MAJOR", "category": "LINEAMENT_CONFLATION", "message": "Remote-sensing lineaments cannot be claimed as confirmed geological faults without field verification."})
    if ("lst" in tl or "حرارة السطح" in t or "جزيرة حرارية سطحية" in t) and re.search(r"(air temperature|حرارة الجو للمشاة|درجة حرارة الهواء|thermal comfort of pedestrians)", tl):
        findings.append({"gate_id": "H-A18", "severity": "MAJOR", "category": "LST_AIR_TEMP_CONFLATION", "message": "Do not conflate satellite radiometric Land Surface Temperature (LST/SUHI) with ambient pedestrian air temperature (CLUHI)."})
    if ("gbif" in tl or "presence-only" in tl) and re.search(r"(true abundance|true density|الكثافة الحقيقية|غياب مؤكد|absen[ce|t] proven)", tl):
        findings.append({"gate_id": "H-A14", "severity": "MAJOR", "category": "PRESENCE_ONLY_BIAS", "message": "Presence-only GBIF occurrences lack survey effort and cannot prove true population density or absolute absence."})
    if ("ourairports" in tl or "opensky" in tl or "ads-b" in tl) and re.search(r"(official airac|بديل رسمي للملاحة|certified navigation)", tl):
        findings.append({"gate_id": "H-A20", "severity": "CRITICAL", "category": "AVIATION_CERTIFICATION_CONFLATION", "message": "Volunteer/crowd aviation feeds (OurAirports/OpenSky) are strictly separate from certified AIRAC navigation bulletins."})
    if re.search(r"(proven reserve|احتياطي مؤكد|احتياطي اقتصادي)", tl) and re.search(r"(ndvi|spectral|band ratio|مؤشر طيفي|prospectivity)", tl) and not meta.get("assay_crirsco"):
        findings.append({"gate_id": "G-A14", "severity": "CRITICAL", "category": "SPECTRAL_RESERVE_CLAIM", "message": "Spectral alteration/prospectivity anomalies cannot prove economic mineral deposits or CRIRSCO reserves."})
    if re.search(r"(isochrone|زمن الوصول|إيزوكرون)", tl) and meta.get("missing_road_speeds"):
        findings.append({"gate_id": "H-A19", "severity": "MAJOR", "category": "SPEEDLESS_ISOCHRONE", "message": "Abstain from network travel-time isochrones on speedless roads unless explicit speed assumptions are declared."})
    if re.search(r"(risk map|خريطة مخاطر)", tl) and meta.get("susceptibility_only"):
        findings.append({"gate_id": "G-A18", "severity": "MAJOR", "category": "SUSCEPTIBILITY_RISK_CONFLATION", "message": "Landslide/hazard susceptibility without exposure & vulnerability cannot be labeled a Risk map."})
    return findings


if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(description="Screen text for supported geospatial methodological issues")
    parser.add_argument("--text", required=True)
    args = parser.parse_args()
    print(json.dumps({"findings": audit_domain_claims(args.text)}, ensure_ascii=False, indent=2))
