"""Build 34 Applied Workflows (GEO-W01..18 + HG-W01..16, D10/D11) and factual ENGINE_CAPABILITIES.json (D12)."""
import importlib.util
import json
import platform
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

GEO_WORKFLOWS = [
    ("GEO-W01", "أثر الصخر والبنية في التضاريس والتصريف", "Lithology & Structure Control on Morphometry", "G-02", ["DEM", "Geological map unit polygon layer", "Delineated drainage network"], ["Harmonize CRS & pixel grid", "Zonal morphometric stats per lithology", "Control basin area & precipitation gradient"], ["G-A15", "G-A16", "G-A19"], {"fixture": "drainage-density", "input": {"stream_length_km": 48, "basin_area_km2": 16}, "expected": 3.0}),
    ("GEO-W02", "الخرائط الجيولوجية الرقمية", "Digital Geological Mapping & Topology", "G-14", ["Georeferenced base map", "Field stations/contacts", "Unit classification"], ["Validate polygon topology & contact confidence (observed vs inferred)", "Enforce GeMS/GeoSciML attributes"], ["G-A15", "G-A17", "G-A26"], {"fixture": "area-percent", "input": {"part_km2": 25, "total_km2": 100}, "expected": 25.0}),
    ("GEO-W03", "استخراج المعالم الخطية", "Structural Lineament Extraction & Validation", "G-14", ["Multi-azimuth shaded relief DEM", "Multispectral imagery"], ["Directional edge enhancement", "Mask roads/pipelines/shadow artifacts", "Retain confidence score without equating lineament to fault"], ["G-A01", "G-A08"], {"fixture": "slope-degrees", "input": {"rise_m": 100, "run_m": 100}, "expected": 45.0}),
    ("GEO-W04", "التراكيب والاتجاهات", "Structural Orientation (Rose Diagram & Stereonet)", "G-03", ["Strike/Dip/Trend/Plunge measurements with declared convention"], ["Validate RHR/convention before dip conversion", "Compute circular vector mean & resultant length"], ["G-A08", "G-A09"], {"fixture": "circular_mean", "angles": [359.0, 1.0], "expected_deg_near": 0.0}),
    ("GEO-W05", "القطاعات الجيولوجية", "Geological Cross Sections", "G-02", ["Section profile line + DEM", "Surface contacts & dips", "Boreholes if available"], ["Sample elevation profile along azimuth", "Project true/apparent dip explicitly", "Mark observed vs inferred boundaries & VE"], ["G-A16", "G-A26"], {"fixture": "relief-ratio", "input": {"max_elev_m": 500, "min_elev_m": 100, "basin_length_km": 20}, "expected": 0.02}),
    ("GEO-W06", "خرائط التغير والتحول المعدني الطيفي", "Spectral Hydrothermal Alteration Mapping", "G-01", ["Atmospheric-corrected SWIR/TIR bands (Sentinel-2/ASTER)", "Spectral reference library"], ["Compute band ratios/Crosta PCA/SAM", "Tag spectral hotspots as exploration targets pending XRD/assay"], ["G-A13", "G-A14"], {"fixture": "ndvi_check", "input": {"nir": 0.6, "red": 0.2}, "expected": 0.5}),
    ("GEO-W07", "خرائط قابلية الانزلاق", "Landslide Susceptibility Modeling", "G-12", ["Verified landslide inventory", "DEM/Slope/Aspect", "Lithology & Rainfall"], ["Spatial block CV split (no random spatial leak)", "Label output Susceptibility rather than Risk unless Exposure+Vulnerability joined"], ["G-A18", "G-A19"], {"fixture": "slope-percent", "input": {"rise_m": 15, "run_m": 50}, "expected": 30.0}),
    ("GEO-W08", "الهيدروجيولوجيا والمناسيب الجوفية", "Hydrogeology & Groundwater Potential", "G-09", ["Borehole water levels relative to vertical datum", "Lithologic logs", "Recharge/Rainfall"], ["Convert depth-to-water to hydraulic head on shared datum", "Do not assert proven aquifer reserve from desktop GIS alone"], ["G-A10", "G-A16", "G-A27"], {"fixture": "runoff-volume", "input": {"runoff_depth_mm": 12, "area_km2": 5}, "expected": 60000}),
    ("GEO-W09", "الجيوكيمياء المكانية وضبط الجودة", "Spatial Geochemistry & QA/QC", "G-11", ["Geochemical assay table (units + LOD/LOQ + blanks/CRMs)", "Sample coordinates"], ["Preserve <LOD flags (no silent zeroing)", "Separate ppm from mg/L", "Compute local anomaly threshold against regional background"], ["G-A11", "G-A12", "G-A13"], {"fixture": "censored_lod", "value_raw": "<0.05", "lod": 0.05, "must_preserve": True}),
    ("GEO-W10", "الجيوفيزياء الحقلية والتفسير العكسي", "Applied Geophysics & Inversion Workflow", "G-10", ["Survey stations (Gravity/Magnetic/ERT/GPR/Seismic)", "Reduction datum & calibration"], ["Separate measured field values from filtered and non-unique inverted models"], ["G-A17", "G-A26"], {"fixture": "population-density", "input": {"population": 400, "area_km2": 20}, "expected": 20.0}),
    ("GEO-W11", "التحليل الطباقي والأحواض", "Stratigraphic Correlation & Basin Analysis", "G-04", ["Measured sections & well logs", "Chronostratigraphic & lithostratigraphic constraints"], ["Separate time-rock chronostratigraphy (Stage/Period vs Age/Epoch)", "Declare lithologic correlation vs time correlation"], ["G-A03", "G-A05", "G-A06", "G-A07"], {"fixture": "interval_range", "age_max_ma": 66.0, "age_min_ma": 56.0, "expected_duration_myr": 10.0}),
    ("GEO-W12", "الجيولوجيا الساحلية والرباعية", "Coastal & Quaternary Geomorphology", "G-13", ["Multi-date shorelines & Quaternary terrace DEM", "Tidal/vertical datum"], ["Separate registration RMSE from net shoreline change", "Harmonize LAT chart datum before merging with MSL"], ["H-A12", "H-A13"], {"fixture": "shoreline-epr-rate", "input": {"distance_m": -30, "years_elapsed": 15, "rmse_m": 4}, "expected": -2.0}),
    ("GEO-W13", "الاستكشاف المكاني متعدد المعايير", "Mineral Prospectivity MCDA Modeling", "G-07", ["Weighted geologic/geophysical/geochemical evidence layers"], ["Run weight sensitivity & spatial CV", "Classify output Prospectivity — strictly not CRIRSCO Resource/Reserve"], ["G-A14", "G-A27"], {"fixture": "location-quotient", "input": {"regional_sector": 30, "regional_total": 100, "national_sector": 60, "national_total": 400}, "expected": 2.0}),
    ("GEO-W14", "تقييم تدهور الأراضي والتعرية", "Soil Erosion & Land Degradation Assessment", "G-12", ["DEM/LS factor", "Rainfall erosivity", "Soil erodibility & cover"], ["Declare unit conventions (t/ha/yr) and empirical RUSLE sheet-erosion validity scope"], ["G-A16", "G-A19"], {"fixture": "aridity-index-unesco", "input": {"precipitation_mm": 150, "pet_mm": 1500}, "expected": 0.1}),
    ("GEO-W15", "الجيولوجيا الهندسية والتوسع العمراني", "Engineering Geology Constraints for Urban Planning", "G-08", ["Geologic units", "Slope", "Borehole RQD / core logs"], ["Maintain MD vs TVD separation", "Mark map as preliminary constraints — forbid structural foundation certification without site geotech"], ["G-A10", "G-A27"], {"fixture": "elongation-ratio", "input": {"basin_area_km2": 3.141592653589793, "basin_length_km": 2}, "expected": 1.0}),
    ("GEO-W16", "الجيومورفولوجيا الكمية", "Quantitative Basin Morphometry", "G-13", ["Hydro-conditioned DEM", "Strahler stream orders & basin polygon"], ["Check metric equal-area projection", "Report scale sensitivity across DEM resolution & flow threshold"], ["G-A16", "G-A17"], {"fixture": "circularity-ratio", "input": {"basin_area_km2": 3.141592653589793, "perimeter_km": 6.283185307179586}, "expected": 1.0}),
    ("GEO-W17", "خرائط الزلازل والبراكين", "Earthquake & Volcanic Hazard Mapping", "G-12", ["Event catalog with magnitude types, depth, epoch"], ["Preserve magnitude scale separation (Mw vs ML vs mb) and catalog completeness limits; never claim deterministic prediction"], ["G-A20", "G-A24"], {"fixture": "area-percent", "input": {"part_km2": 10, "total_km2": 50}, "expected": 20.0}),
    ("GEO-W18", "النماذج الجيولوجية ثلاثية الأبعاد", "3D Geological Modeling & Borehole Integration", "G-14", ["Surface DEM & outcrop map", "Collar survey & inclined borehole litho/assay logs"], ["Enforce MD-to-TVD desurveying before 3D surface fit", "Distinguish borehole-constrained volumes from extrapolated subsurface zones"], ["G-A10", "G-A26"], {"fixture": "form-factor", "input": {"basin_area_km2": 25, "basin_length_km": 10}, "expected": 0.25}),
]

HG_WORKFLOWS = [
    ("HG-W01", "الوبائيات المكانية وإتاحة الخدمات الصحية", "Spatial Epidemiology & Healthcare Accessibility", "DP-01", ["smr-standardized-mortality", "two-step-floating-catchment"], ["H-A01", "H-A02", "H-A03"], {"fixture": "smr-standardized-mortality", "input": {"observed_cases": 45, "expected_cases": 30}, "expected": 1.5}),
    ("HG-W02", "الجغرافيا الانتخابية وتحليل الدوائر وMAUP", "Electoral Districts, MAUP & Gerrymandering", "DP-02", ["polsby-popper-compactness"], ["H-A04", "H-A05", "H-A06"], {"fixture": "polsby-popper-compactness", "input": {"area_m2": 3.141592653589793, "perimeter_m": 6.283185307179586}, "expected": 1.0}),
    ("HG-W03", "توطين الأنشطة الاقتصادية والجاذبية التجارية", "Industrial Localization & Huff Gravity", "DP-03", ["location-quotient", "herfindahl-hirschman-index", "huff-retail-probability"], ["H-A07", "H-A08"], {"fixture": "location-quotient", "input": {"regional_sector": 40, "regional_total": 200, "national_sector": 100, "national_total": 1000}, "expected": 2.0}),
    ("HG-W04", "تقييم مواقع الطاقة المتجددة وسلاسل الإمداد", "Solar/Wind Siting & Supply Chain MCDA", "DP-03", ["gdp-per-capita", "huff-retail-probability"], ["H-A07", "H-A09"], {"fixture": "gdp-per-capita", "input": {"gdp": 100000, "population": 100}, "expected": 1000.0}),
    ("HG-W05", "الزراعة الدقيقة المقياس والتعدي العمراني على الأراضي الزراعية", "Precision Agriculture, Phenology & Urban Encroachment", "DP-04", ["crop-water-productivity", "vegetation-condition-index"], ["H-A10", "H-A11"], {"fixture": "crop-water-productivity", "input": {"yield_kg": 6000, "water_m3": 4000, "denominator_type": "ETa"}, "expected": 1.5}),
    ("HG-W06", "ديناميكا خط الساحل والهشاشة الساحلية", "Shoreline Dynamics (EPR) & Coastal Vulnerability", "DP-05", ["shoreline-epr-rate", "coastal-vulnerability-index"], ["H-A12", "H-A13"], {"fixture": "coastal-vulnerability-index", "input": {"a": 2, "b": 3, "c": 4, "d": 2, "e": 3, "f": 4}, "expected": 9.797958971132712}),
    ("HG-W07", "الجغرافيا الحيوية وتجزئة المواطن والمحميات", "Biogeography, Landscape Fragmentation & SDM", "DP-06", ["shannon-landscape-diversity"], ["H-A05", "H-A14"], {"fixture": "shannon-landscape-diversity", "input": {"class_areas": [100]}, "expected": 0.0}),
    ("HG-W08", "تخطيط السياحة وحماية التراث ونطاق الرؤية", "Tourism Carrying Capacity & Heritage Protection", "DP-07", ["tourism-carrying-capacity", "herfindahl-hirschman-index"], ["H-A15"], {"fixture": "tourism-carrying-capacity", "input": {"area_m2": 5000, "area_per_visitor_m2": 10, "rotation_factor": 2}, "expected": 1000.0}),
    ("HG-W09", "الجغرافيا التاريخية وHGIS ومواءمة التعدادات", "Historical GIS, Georeferencing & Dasymetric Transfer", "DP-08", ["area-percent", "population-density"], ["H-A16", "H-A17"], {"fixture": "population-density", "input": {"population": 5000, "area_km2": 10}, "expected": 500.0}),
    ("HG-W10", "العزل السكني والعدالة البيئية والمكانية الحضرية", "Residential Segregation & Environmental Justice", "DP-09", ["dissimilarity-index", "two-step-floating-catchment"], ["H-A03", "H-A04"], {"fixture": "dissimilarity-index", "input": {"group_a_counts": [100, 0], "group_b_counts": [0, 100]}, "expected": 1.0}),
    ("HG-W11", "الجزر الحرارية الحضرية والراحة الحرارية", "Urban Heat Island (SUHI vs CLUHI) & Thermal Stress", "DP-09", ["temperature-range", "temperature-celsius-kelvin"], ["H-A18"], {"fixture": "temperature-range", "input": {"max_c": 38, "min_c": 24}, "expected": 14.0}),
    ("HG-W12", "طوبولوجيا شبكات النقل وإمكانية الوصول الزمني", "Transport Network Topology & Travel Isochrones", "DP-10", ["transport-detour-index", "network-gamma-connectivity"], ["H-A19"], {"fixture": "transport-detour-index", "input": {"network_distance_m": 1300, "euclidean_distance_m": 1000}, "expected": 1.3}),
    ("HG-W13", "جغرافية الطيران والمجالات الجوية والأثر المكاني", "Aviation Network, Airspace FIR/TMA & Noise Buffers", "DP-10", ["network-gamma-connectivity"], ["H-A20"], {"fixture": "network-gamma-connectivity", "input": {"edges": 9, "vertices": 5}, "expected": 1.0}),
    ("HG-W14", "البيئات الجافة والتصحر والجفاف المركب", "Arid Lands, Aridity Index & Drought Assessment", "DP-10", ["aridity-index-unesco", "vegetation-condition-index"], ["H-A10"], {"fixture": "aridity-index-unesco", "input": {"precipitation_mm": 100, "pet_mm": 1000}, "expected": 0.1}),
    ("HG-W15", "الجغرافيا الجليدية والكرايوسفير والتغير الثلجي", "Cryosphere Snow & Glacier Mapping (NDSI)", "DP-10", ["ndsi-snow-index"], ["H-A21"], {"fixture": "ndsi-snow-index", "input": {"green": 0.8, "swir": 0.2}, "expected": 0.6}),
    ("HG-W16", "الدراسة الجغرافية الإقليمية التكاملية", "Integrated Physical-Human-Historical Regional Synthesis", "DP-10", ["population-growth-percent", "location-quotient"], ["H-A22", "H-A23"], {"fixture": "population-growth-percent", "input": {"first_population": 1000, "last_population": 1250}, "expected": 25.0}),
]


def _probe_module(mod_name: str) -> dict:
    spec = importlib.util.find_spec(mod_name)
    if spec is None:
        return {"installed": False, "version": None}
    try:
        m = __import__(mod_name)
        ver = getattr(m, "__version__", "installed")
    except Exception:
        ver = "installed"
    return {"installed": True, "version": str(ver)}


def probe_engine_capabilities() -> dict:
    qgis_exe = shutil.which("qgis") or shutil.which("qgis-bin")
    gdal_exe = shutil.which("gdalinfo") or shutil.which("ogr2ogr")
    node_exe = shutil.which("node")
    arcpy_pro = Path(r"C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe")
    arcmap_py = Path(r"C:\Python27\ArcGIS10.8\python.exe")

    word_ok = False
    try:
        res = subprocess.run(["powershell", "-NoProfile", "-Command", "$w = New-Object -ComObject Word.Application; $v = $w.Version; $w.Quit(); Write-Output $v"], capture_output=True, text=True, timeout=15)
        word_ver = res.stdout.strip() if res.returncode == 0 else None
        word_ok = bool(word_ver)
    except Exception:
        word_ver = None

    return {
        "schema_version": "1.0.0",
        "os": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "python": {"installed": True, "version": platform.python_version()},
        "node": {"installed": bool(node_exe), "path": node_exe},
        "python_geo_stack": {
            "json": _probe_module("json"),
            "sqlite3": _probe_module("sqlite3"),
            "numpy": _probe_module("numpy"),
            "scipy": _probe_module("scipy"),
            "pandas": _probe_module("pandas"),
            "geopandas": _probe_module("geopandas"),
            "rasterio": _probe_module("rasterio"),
            "shapely": _probe_module("shapely"),
            "pyproj": _probe_module("pyproj"),
            "xarray": _probe_module("xarray"),
        },
        "cli_engines": {
            "gdal_ogr": {"available": bool(gdal_exe), "path": gdal_exe, "status": "AVAILABLE" if gdal_exe else "NOT_INSTALLED"},
            "qgis": {"available": bool(qgis_exe), "path": qgis_exe, "status": "AVAILABLE" if qgis_exe else "NOT_INSTALLED"},
            "arcgis_pro": {"available": arcpy_pro.exists(), "path": str(arcpy_pro), "status": "AVAILABLE" if arcpy_pro.exists() else "NOT_INSTALLED"},
            "arcmap_desktop": {"available": arcmap_py.exists(), "path": str(arcmap_py), "status": "AVAILABLE" if arcmap_py.exists() else "NOT_INSTALLED"},
            "microsoft_word_com": {"available": word_ok, "version": word_ver, "status": "AVAILABLE" if word_ok else "NOT_INSTALLED"},
        },
        "fallback_policy": "Never require proprietary licenses; emit GUIDE_ONLY or open Python/QGIS alternatives when unavailable (§19.3).",
    }


def main() -> dict:
    geo_out = {
        "schema_version": "1.0.0",
        "workflow_count": len(GEO_WORKFLOWS),
        "protocol_ref": "§19.1 Unified Protocol (Inventory -> CRS/Units -> Method -> Execute/GUIDE_ONLY -> Validate -> Reproducibility)",
        "workflows": [
            {
                "workflow_id": wid,
                "title_ar": tar,
                "title_en": ten,
                "geology_track": gtrack,
                "required_inputs": inputs,
                "stages": stages,
                "gate_ids": gates,
                "verification_fixture": fixture,
            }
            for wid, tar, ten, gtrack, inputs, stages, gates, fixture in GEO_WORKFLOWS
        ],
    }
    hg_out = {
        "schema_version": "1.0.0",
        "workflow_count": len(HG_WORKFLOWS),
        "workflows": [
            {
                "workflow_id": wid,
                "title_ar": tar,
                "title_en": ten,
                "domain_pack": dpack,
                "equation_ids": eqs,
                "gate_ids": gates,
                "verification_fixture": fixture,
            }
            for wid, tar, ten, dpack, eqs, gates, fixture in HG_WORKFLOWS
        ],
    }

    (ROOT / "knowledge/geoscience/workflows_geo_w01_18.json").write_text(
        json.dumps(geo_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (ROOT / "knowledge/domains/workflows_hg_w01_16.json").write_text(
        json.dumps(hg_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    caps = probe_engine_capabilities()
    (ROOT / "reports/ENGINE_CAPABILITIES.json").write_text(
        json.dumps(caps, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return {
        "geo_workflows": len(GEO_WORKFLOWS),
        "hg_workflows": len(HG_WORKFLOWS),
        "total_workflows": len(GEO_WORKFLOWS) + len(HG_WORKFLOWS),
        "word_com": caps["cli_engines"]["microsoft_word_com"]["status"],
        "arcgis_pro": caps["cli_engines"]["arcgis_pro"]["status"],
        "qgis": caps["cli_engines"]["qgis"]["status"],
    }


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False, indent=2))
