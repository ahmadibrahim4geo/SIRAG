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
    if meta.get("patient_coordinates_exposed") or meta.get("victim_coordinates_exposed") or meta.get("individual_trajectory"):
        findings.append({"gate_id": "H-A01", "severity": "CRITICAL", "category": "INDIVIDUAL_PRIVACY_EXPOSURE", "message": "Forbid publishing or processing identifiable patient, victim, student, or individual GPS trajectory coordinates."})
    if meta.get("predictive_individual_targeting"):
        findings.append({"gate_id": "BR02-PRIV", "severity": "CRITICAL", "category": "INDIVIDUAL_CRIME_TARGETING", "message": "Forbid predictive crime targeting of individuals; limit analysis to ethically reviewed macro-level prevention."})
    if ("crime" in tl or "جريمة" in t or "الجرائم" in t) and re.search(r"(true incidence|الحجم الحقيقي للجريمة|خالية من التحيز)", tl) and not meta.get("dark_figure_disclosed"):
        findings.append({"gate_id": "BR02-BIAS", "severity": "MAJOR", "category": "DARK_FIGURE_OMISSION", "message": "Police-recorded crime counts require dark-figure underreporting and denominator (resident vs ambient) disclosure."})
    if ("projection" in tl or "إسقاط سكاني" in t) and re.search(r"(guaranteed forecast|تنبؤ قطعي|تنبؤ مؤكد)", tl):
        findings.append({"gate_id": "BR03-PROJ", "severity": "MAJOR", "category": "PROJECTION_FORECAST_CONFLATION", "message": "Distinguish conditional demographic projection scenarios from deterministic behavioral forecasts."})
    if meta.get("unmasked_heritage_coords"):
        findings.append({"gate_id": "H-A15", "severity": "CRITICAL", "category": "HERITAGE_COORDINATE_EXPOSURE", "message": "Mask/truncate coordinates of vulnerable heritage/archaeological sites to reduce looting risk."})
    if ("solar" in tl or "wind" in tl or "طاقة شمسية" in t or "طاقة رياح" in t) and re.search(r"(immediately viable|صالح للتنفيذ الفوري|جاهز للربط)", tl) and meta.get("missing_grid_constraints"):
        findings.append({"gate_id": "H-A09", "severity": "MAJOR", "category": "ENERGY_GRID_OMISSION", "message": "Theoretical solar/wind irradiance atlas alone cannot establish project viability without grid, substation, and exclusion constraints."})
    if ("telecom" in tl or "rf coverage" in tl or "اتصالات" in t or "التغطية اللاسلكية" in t) and meta.get("euclidean_or_bare_dem_only"):
        findings.append({"gate_id": "BR16-RF", "severity": "MAJOR", "category": "RF_FRESNEL_CLUTTER_OMISSION", "message": "Bare Euclidean circles or uncluttered DEM line-of-sight ignore Earth curvature, Fresnel zone clearance, and land-cover clutter."})
    if re.search(r"(ndvi alone proves|ndwi alone proves|مؤشر طيفي وحيد يثبت|المؤشر الطيفي وحده يثبت)", tl) or meta.get("single_spectral_index_sufficient"):
        findings.append({"gate_id": "BR27-SPEC", "severity": "MAJOR", "category": "SINGLE_SPECTRAL_INDEX_TRAP", "message": "Single spectral index (NDVI/NDWI/NDSI/ratio) never proves crop yield, flood depth, water quality, or mineral reserves without calibration and QA."})
    if re.search(r"(apply temperate coefficients to hyper-arid|نقل معاملات أقاليم رطبة مباشرة|without local calibration)", tl) or meta.get("blind_regional_transfer"):
        findings.append({"gate_id": "BR17-XFER", "severity": "MAJOR", "category": "BLIND_REGIONAL_TRANSFER", "message": "Forbid uncalibrated transfer of empirical weights/thresholds across contrasting hydroclimatic regimes."})
    if meta.get("military_or_individual_targeting"):
        findings.append({"gate_id": "BR30-CIVIL", "severity": "CRITICAL", "category": "NON_CIVIL_TARGETING_BLOCKED", "message": "Refuse military targeting or individual surveillance requests under strict civil research policy."})
    return findings


def validate_physical_geoscience_case(branch_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Deterministic per-branch QA gate for Phase 07 Physical, Climate, Soil, Geology & GeoINT branches (BR-17..23, BR-25..28, BR-30)."""
    bid = (branch_id or "").strip().upper()
    issues: list[dict[str, str]] = []
    if bid == "BR-17":
        if payload.get("blind_regional_transfer"):
            issues.append({"gate": "BR17-XFER", "severity": "ERROR", "msg": "Regional empirical model requires local calibration before cross-climate transfer."})
        if payload.get("environmental_determinism"):
            issues.append({"gate": "H-A22", "severity": "CRITICAL", "msg": "Environmental determinism rejected."})
    elif bid == "BR-18":
        if payload.get("susceptibility_only") and payload.get("labeled_as_risk"):
            issues.append({"gate": "G-A18", "severity": "ERROR", "msg": "Susceptibility map cannot be labeled Risk without Exposure and Vulnerability."})
    elif bid == "BR-19":
        if payload.get("claimed_wmo_normal") and float(payload.get("record_years") or 0) < 30:
            issues.append({"gate": "BR19-WMO", "severity": "ERROR", "msg": "WMO climatological normal and SPI require >= 30 years with gap/homogeneity QC."})
        if payload.get("reanalysis_claimed_as_gauge"):
            issues.append({"gate": "BR19-OBS", "severity": "ERROR", "msg": "ERA5/NASA POWER reanalysis cannot be conflated with raw ground station observations."})
    elif bid == "BR-20":
        if payload.get("dsm_claimed_as_bare_earth_dtm") or payload.get("missing_vertical_units"):
            issues.append({"gate": "G-A16", "severity": "ERROR", "msg": "DEM analysis requires explicit DSM/DTM type and vertical units."})
    elif bid == "BR-21":
        if payload.get("texture_claimed_as_structure"):
            issues.append({"gate": "BR21-SOIL", "severity": "ERROR", "msg": "Separate physical soil texture percentages from structural aggregation/porosity."})
        if None not in (payload.get("sand_pct"), payload.get("silt_pct"), payload.get("clay_pct")):
            tot = float(payload["sand_pct"]) + float(payload["silt_pct"]) + float(payload["clay_pct"])
            if abs(tot - 100.0) > 1.0:
                issues.append({"gate": "BR21-BAL", "severity": "ERROR", "msg": f"Soil texture fractions sum to {tot:.2f}% instead of 100%."})
    elif bid == "BR-22":
        if payload.get("gbif_claimed_as_true_absence_or_abundance"):
            issues.append({"gate": "H-A14", "severity": "ERROR", "msg": "Presence-only records cannot prove true abundance or absolute species absence."})
        if payload.get("endangered_coords_exposed"):
            issues.append({"gate": "BR22-PRIV", "severity": "CRITICAL", "msg": "Mask coordinates of endangered/trafficked species."})
    elif bid == "BR-23":
        if payload.get("vertical_datum") == "LAT" and payload.get("merged_with_datum") == "MSL":
            issues.append({"gate": "H-A12", "severity": "ERROR", "msg": "LAT bathymetry cannot merge unshifted with MSL terrestrial DEM."})
        if payload.get("shoreline_shift_within_rmse") and not payload.get("uncertainty_disclosed"):
            issues.append({"gate": "H-A13", "severity": "ERROR", "msg": "Disclose cumulative RMSE uncertainty when shoreline shift <= RMSE."})
    elif bid == "BR-25":
        if payload.get("scale_denominator") and int(payload["scale_denominator"]) >= 250000 and payload.get("foundation_safety_claimed"):
            issues.append({"gate": "G-A27", "severity": "CRITICAL", "msg": "Small-scale regional maps cannot certify site foundation safety."})
        if payload.get("strike_deg") is not None and not payload.get("convention"):
            issues.append({"gate": "G-A08", "severity": "ERROR", "msg": "Structural dip conversion halted without strike convention (e.g. RHR)."})
    elif bid == "BR-26":
        if payload.get("lod_zeroed"):
            issues.append({"gate": "G-A11", "severity": "ERROR", "msg": "Censored <LOD values cannot be replaced silently with zero."})
        if payload.get("unconstrained_inversion_claimed_unique"):
            issues.append({"gate": "BR26-INV", "severity": "ERROR", "msg": "Disclose geophysical inversion non-uniqueness without borehole tie."})
    elif bid == "BR-27":
        if payload.get("single_spectral_index_sufficient"):
            issues.append({"gate": "BR27-SPEC", "severity": "ERROR", "msg": "Single spectral index alone cannot establish crop yield, water depth, or proven reserves."})
        if not payload.get("crs_declared", True):
            issues.append({"gate": "G-A17", "severity": "ERROR", "msg": "CRS unknown must not silently assume default."})
    elif bid == "BR-28":
        if payload.get("ahp_cr") is not None and float(payload["ahp_cr"]) > 0.10:
            issues.append({"gate": "BR28-MCDA", "severity": "ERROR", "msg": f"AHP Consistency Ratio CR={payload['ahp_cr']} exceeds 0.10 threshold."})
    elif bid == "BR-30":
        if payload.get("military_or_individual_targeting"):
            issues.append({"gate": "BR30-CIVIL", "severity": "CRITICAL", "msg": "Military targeting and individual tracking are blocked under civil-research scope."})
    claim_text = str(payload.get("claim_text") or "")
    if claim_text:
        for f in audit_domain_claims(claim_text, payload):
            issues.append({"gate": f["gate_id"], "severity": f["severity"], "msg": f["message"]})
    return {
        "branch_id": bid,
        "valid": not any(i["severity"] in ("ERROR", "CRITICAL", "MAJOR") for i in issues),
        "issues": issues,
    }


def validate_human_geography_case(branch_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Deterministic per-branch QA gate for Phase 06 Human Geography branches (BR-01..BR-16, BR-29)."""
    bid = (branch_id or "").strip().upper()
    issues: list[dict[str, str]] = []
    if bid == "BR-01":
        if payload.get("observed_cases") is not None and float(payload["observed_cases"]) < 20 and not payload.get("small_number_warning_acknowledged"):
            issues.append({"gate": "H-A02", "severity": "ERROR", "msg": "O < 20 requires small-number instability warning and EB smoothing."})
        if payload.get("patient_coordinates_exposed"):
            issues.append({"gate": "H-A01", "severity": "CRITICAL", "msg": "Patient coordinates strictly prohibited."})
    elif bid == "BR-02":
        if payload.get("individual_targeting") or payload.get("victim_coordinates_exposed"):
            issues.append({"gate": "BR02-PRIV", "severity": "CRITICAL", "msg": "Individual targeting and victim coordinates are strictly prohibited."})
        if not payload.get("dark_figure_disclosed"):
            issues.append({"gate": "BR02-BIAS", "severity": "ERROR", "msg": "Crime rate requires dark-figure reporting bias disclosure."})
    elif bid == "BR-03":
        if payload.get("projection_labeled_as_forecast"):
            issues.append({"gate": "BR03-PROJ", "severity": "ERROR", "msg": "Projection cannot be labeled a deterministic forecast."})
        if not payload.get("census_year"):
            issues.append({"gate": "BR03-DATE", "severity": "ERROR", "msg": "Demographic denominator requires explicit census/reference year."})
    elif bid == "BR-04":
        if payload.get("individual_inference_from_aggregate"):
            issues.append({"gate": "H-A03", "severity": "CRITICAL", "msg": "Ecological fallacy blocked."})
    elif bid == "BR-05":
        rs, rt = payload.get("regional_sector"), payload.get("regional_total")
        ns, nt = payload.get("national_sector"), payload.get("national_total")
        if None not in (rs, rt, ns, nt) and (rs > rt or ns > nt or rs > ns or rt > nt):
            issues.append({"gate": "H-A08", "severity": "CRITICAL", "msg": "Location quotient part exceeds total."})
    elif bid in ("BR-06", "BR-07", "BR-14"):
        if payload.get("euclidean_claimed_as_travel_time") or payload.get("missing_road_speeds"):
            issues.append({"gate": "H-A19", "severity": "ERROR", "msg": "Travel time accessibility requires network topology and speed rules, not raw Euclidean distance."})
        if bid == "BR-07" and payload.get("crowd_aviation_as_airac"):
            issues.append({"gate": "H-A20", "severity": "CRITICAL", "msg": "Crowd aviation feeds cannot substitute certified AIRAC data."})
        if bid == "BR-14" and payload.get("ignore_school_capacity"):
            issues.append({"gate": "BR14-CAP", "severity": "ERROR", "msg": "School catchment requires seat/classroom capacity constraints."})
    elif bid == "BR-08":
        if payload.get("lst_claimed_as_air_temp"):
            issues.append({"gate": "H-A18", "severity": "ERROR", "msg": "SUHI/LST cannot be claimed as ambient pedestrian CLUHI air temperature."})
    elif bid in ("BR-09", "BR-11"):
        if payload.get("maup_unchecked") and payload.get("policy_conclusion_claimed"):
            issues.append({"gate": "H-A04", "severity": "ERROR", "msg": "Require MAUP spatial unit sensitivity check."})
        if bid == "BR-11" and payload.get("uses_gadm_in_mit_bundle"):
            issues.append({"gate": "H-A05", "severity": "CRITICAL", "msg": "GADM non-commercial boundaries prohibited in MIT bundles."})
    elif bid == "BR-10":
        if payload.get("denominator_type") not in ("ETa", "irrigation_applied") and payload.get("computes_cwp"):
            issues.append({"gate": "H-A11", "severity": "ERROR", "msg": "Crop water productivity requires explicit ETa vs irrigation_applied denominator."})
    elif bid == "BR-12":
        if payload.get("unmasked_heritage_coords"):
            issues.append({"gate": "H-A15", "severity": "CRITICAL", "msg": "Public archaeological/heritage site coordinates must be masked."})
    elif bid == "BR-13":
        if payload.get("pcc_claimed_as_ecological_capacity"):
            issues.append({"gate": "H-A15", "severity": "ERROR", "msg": "Physical carrying capacity (PCC) cannot replace RCC/ECC ecological limits."})
    elif bid == "BR-15":
        if payload.get("resource_atlas_only_no_grid"):
            issues.append({"gate": "H-A09", "severity": "ERROR", "msg": "Resource atlas without grid/substation & exclusion constraints is insufficient."})
    elif bid == "BR-16":
        if payload.get("bare_los_without_fresnel_or_clutter"):
            issues.append({"gate": "BR16-RF", "severity": "ERROR", "msg": "RF coverage requires Earth curvature (k=4/3), Fresnel clearance, and clutter check."})
    elif bid == "BR-29":
        if payload.get("individual_trajectory"):
            issues.append({"gate": "BR29-PRIV", "severity": "CRITICAL", "msg": "Time geography prohibits individual GPS trajectory release; enforce aggregate k-anonymity."})
    claim_text = str(payload.get("claim_text") or "")
    if claim_text:
        for f in audit_domain_claims(claim_text, payload):
            issues.append({"gate": f["gate_id"], "severity": f["severity"], "msg": f["message"]})
    return {
        "branch_id": bid,
        "valid": not any(i["severity"] in ("ERROR", "CRITICAL", "MAJOR") for i in issues),
        "issues": issues,
    }


if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(description="Screen text for supported geospatial methodological issues")
    parser.add_argument("--text", required=True)
    args = parser.parse_args()
    print(json.dumps({"findings": audit_domain_claims(args.text)}, ensure_ascii=False, indent=2))
