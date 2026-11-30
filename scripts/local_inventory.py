"""Read-only local inventory, optional GIS engines. Python 3.10+."""
import argparse, csv, hashlib, json, os, importlib.util
from pathlib import Path
SUPPORTED={".csv":"table",".tsv":"table",".shp":"vector",".geojson":"vector",".gpkg":"container",".kml":"vector",".kmz":"archive",".tif":"raster",".tiff":"raster",".nc":"multidimensional",".xlsx":"table",".pdf":"document",".docx":"document",".gdb":"container",".las":"point-cloud",".laz":"point-cloud",".aprx":"project",".qgz":"project"}
def inspect(root, max_files=2000, max_depth=8):
    root=Path(root).resolve(strict=True)
    if not root.is_dir(): raise ValueError("Authorized root must be a directory")
    rows=[]
    for folder,dirs,files in os.walk(root,followlinks=False):
        here=Path(folder)
        depth=len(here.relative_to(root).parts)
        dirs[:]=sorted(d for d in dirs if not (here/d).is_symlink() and depth<max_depth)
        gdb=[d for d in dirs if d.lower().endswith(".gdb")]
        dirs[:]=[d for d in dirs if d not in gdb]
        for name in sorted(files+gdb):
            p=here/name
            if p.is_symlink() or not p.resolve().is_relative_to(root): continue
            suffix=p.suffix.lower()
            row={"path":str(p.relative_to(root)),"kind":SUPPORTED.get(suffix,"unclassified"),"crs":None,"status":"METADATA_ONLY","issues":[]}
            if p.is_file(): row["size_bytes"]=p.stat().st_size
            if suffix==".shp":
                siblings={f.name.casefold() for f in here.iterdir()}
                row["issues"]=[f"Missing {s}" for s in (".shx",".dbf",".prj") if (p.stem+s).casefold() not in siblings]
            if suffix in (".csv",".tsv") and p.stat().st_size<=10*1024*1024:
                try:
                    with p.open(encoding="utf-8-sig",newline="") as f:
                        reader=csv.reader(f,delimiter="\t" if suffix==".tsv" else ",")
                        fields=next(reader,[])
                        row["fields"]=fields
                        row["records"]=sum(1 for _ in reader)
                        row["status"]="TABLE_HEADER_AND_COUNT"
                except (UnicodeError,csv.Error,OSError) as e: row["issues"].append(type(e).__name__)
            if suffix in (".tif",".tiff") and importlib.util.find_spec("rasterio"):
                try:
                    import rasterio
                    with rasterio.open(p,"r") as ds:
                        row.update(crs=ds.crs.to_string() if ds.crs else None,bands=ds.count,width=ds.width,height=ds.height,nodata=ds.nodata,transform=list(ds.transform),status="RASTER_METADATA")
                except Exception as e: row["issues"].append(type(e).__name__)
            if suffix in (".gpkg",".shp",".geojson") and importlib.util.find_spec("pyogrio"):
                try:
                    import pyogrio
                    layers=pyogrio.list_layers(p)
                    row["layers"]=[]
                    for layer,_ in layers:
                        info=pyogrio.read_info(p,layer=layer)
                        row["layers"].append({"name":str(layer),"crs":info.get("crs"),"fields":list(info.get("fields",[])),"features":int(info.get("features",-1)),"geometry_type":info.get("geometry_type")})
                    row["status"]="VECTOR_METADATA"
                except Exception as e: row["issues"].append(type(e).__name__)
            rows.append(row)
            if len(rows)>=max_files: return {"records":rows,"truncated":True,"limits":{"max_files":max_files,"max_depth":max_depth}}
    return {"records":rows,"truncated":False,"limits":{"max_files":max_files,"max_depth":max_depth}}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root")
    p.add_argument("--max-files",type=int,default=2000)
    p.add_argument("--max-depth",type=int,default=8)
    a=p.parse_args()
    if not 1<=a.max_files<=100000 or not 0<=a.max_depth<=30: p.error("Invalid traversal limits")
    print(json.dumps(inspect(a.root,a.max_files,a.max_depth),ensure_ascii=False,indent=2,default=str))
