# -*- coding: utf-8 -*-
"""
ArcGIS Desktop / ArcMap 10.x Worker (STRICTLY Python 2.7 + arcpy.mapping).
NEVER imports arcpy.mp or Python 3 libraries. Does not overwrite originals.
Reads a JSON job spec path via sys.argv[1] and prints clean JSON result to stdout.
"""
from __future__ import print_function
import json
import os
import sys

def run_job(spec):
    if sys.version_info[0] != 2 or sys.version_info[1] != 7:
        return {"status": "INCOMPATIBLE_RUNTIME", "python": sys.version}
    try:
        import arcpy
    except Exception as exc:
        return {"status": "INITIALIZATION_FAILED", "error": str(exc)}

    arcpy.env.overwriteOutput = False
    info = arcpy.GetInstallInfo()
    lic = arcpy.ProductInfo()
    action = spec.get("action", "probe")

    base = {
        "engine": "arcmap_10x",
        "python": "%d.%d.%d" % sys.version_info[:3],
        "version": info.get("Version"),
        "license": lic,
        "has_arcpy_mapping": hasattr(arcpy, "mapping"),
    }

    if lic not in ("ArcView", "ArcEditor", "ArcInfo"):
        base["status"] = "DESKTOP_LICENSE_NOT_CONFIRMED"
        return base

    if action == "probe":
        base["status"] = "INITIALIZED"
        return base

    if action == "inspect_layer":
        src = spec["input_path"]
        if not os.path.exists(src):
            return dict(base, status="INPUT_MISSING", path=src)
        desc = arcpy.Describe(src)
        fields = [f.name for f in arcpy.ListFields(src)]
        cnt = int(arcpy.GetCount_management(src).getOutput(0))
        sr = desc.spatialReference
        return dict(base, status="PASS", path=src, shape_type=getattr(desc, "shapeType", None),
                    crs_name=getattr(sr, "name", None), factory_code=getattr(sr, "factoryCode", None),
                    feature_count=cnt, fields=fields)

    if action == "buffer":
        src = spec["input_path"]
        dst = spec["output_path"]
        dist = spec["distance_str"]
        if os.path.exists(dst):
            return dict(base, status="TARGET_EXISTS_REFUSED", output_path=dst)
        arcpy.Buffer_analysis(src, dst, dist, "FULL", "ROUND", spec.get("dissolve", "NONE"))
        cnt = int(arcpy.GetCount_management(dst).getOutput(0))
        return dict(base, status="PASS", output_path=dst, feature_count=cnt, tool="arcpy.Buffer_analysis")

    if action == "inspect_mxd":
        mxd_path = spec["mxd_path"]
        if not os.path.exists(mxd_path):
            return dict(base, status="INPUT_MISSING", mxd_path=mxd_path)
        mxd = arcpy.mapping.MapDocument(mxd_path)
        dfs = [df.name for df in arcpy.mapping.ListDataFrames(mxd)]
        lyrs = [{"name": l.name, "visible": l.visible, "dataSource": l.dataSource if l.supports("DATASOURCE") else None}
                for l in arcpy.mapping.ListLayers(mxd)]
        del mxd
        return dict(base, status="PASS", data_frames=dfs, layers=lyrs)

    return dict(base, status="UNSUPPORTED_ACTION", action=action)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"status": "ERROR", "reason": "JSON job file argument required"}))
        sys.exit(1)
    with open(sys.argv[1], "r") as f:
        job_spec = json.load(f)
    res = run_job(job_spec)
    print(json.dumps(res, ensure_ascii=True))
