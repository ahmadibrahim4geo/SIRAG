"""Temporal choropleth series on identical polygon support and common breaks."""
import argparse,json,math,tempfile,shutil
from pathlib import Path
from research_io import digest

def render_series(source,target_dir,spec,font,layer=None):
    from map_native import render
    import geopandas as gpd
    import pandas as pd
    s=Path(source).resolve(strict=True);t=Path(target_dir)
    if s.suffix.lower()!=".gpkg" or t.exists() or t.is_symlink() or not t.parent.is_dir() or spec.get("common_support_reviewed") is not True or spec.get("comparable_definition_reviewed") is not True:raise ValueError("Existing GPKG, new directory and reviewed common support/definition required")
    periods=spec.get("periods")
    if not isinstance(periods,list) or not 2<=len(periods)<=30 or any(not isinstance(p,dict) or set(p)!={"id","field","label","source"} or any(not isinstance(v,str) or not v for v in p.values()) for p in periods):raise ValueError("Explicit ordered periods required")
    import re
    if len({p["id"] for p in periods})!=len(periods) or len({p["field"] for p in periods})!=len(periods) or any(not re.fullmatch(r"[a-zA-Z0-9_-]{1,40}",p["id"]) for p in periods):raise ValueError("Unique safe period IDs and fields required")
    common=spec.get("map")
    if not isinstance(common,dict) or not isinstance(spec.get("id_field"),str):raise ValueError("Shared map specification and stable ID field required")
    before=digest(s);g=gpd.read_file(s,layer=layer);key=spec["id_field"]
    if key not in g or g[key].isna().any() or g[key].duplicated().any() or any(p["field"] not in g for p in periods):raise ValueError("Stable unique polygon IDs and all period fields required")
    result=[]
    with tempfile.TemporaryDirectory(dir=t.parent) as tmp:
        stage=Path(tmp)/"series";stage.mkdir()
        for p in periods:
            # Single geometry layer ensures fixed extent, scale and spatial support.
            m={**common,"field":p["field"],"title":common["title"]+" — "+p["label"],"source":p["source"]}
            out=stage/(p["id"]+".png");r=render(s,out,m,font,layer);result.append({"period":p["id"],"field":p["field"],**r})
        if len({(x["projection"],x["scale_bar_grid_metres"],x["source_sha256"]) for x in result})!=1 or digest(s)!=before:raise RuntimeError("Series support/scale changed")
        report={"status":"PARTIAL","source_sha256":before,"breaks":common["breaks"],"colors":common["colors"],"periods":result,"limitations":"Identical geometry layer and shared breaks, colors, extent and scale. Comparable definitions asserted; scientific and visual/print QA remain required."}
        (stage/"series-evidence.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        t.mkdir()
        try:
            for p in stage.iterdir():
                with (t/p.name).open("xb") as dst,p.open("rb") as src:shutil.copyfileobj(src,dst)
        except Exception:raise RuntimeError("Incomplete output copy; inspect new directory")
    return report
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("source");a.add_argument("target");a.add_argument("spec");a.add_argument("font");a.add_argument("--layer");x=a.parse_args();print(json.dumps(render_series(x.source,x.target,json.loads(Path(x.spec).read_text(encoding="utf-8")),x.font,x.layer),ensure_ascii=False,indent=2))
