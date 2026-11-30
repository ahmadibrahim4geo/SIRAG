"""Offline metadata inspection for OGC capabilities and ArcGIS REST.
Reads explicitly supplied local files; does not follow links or fetch service data."""
import argparse,json,re
from pathlib import Path
from lxml import etree
from research_io import digest

def inspect(source,protocol):
    p=Path(source)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>10*1024*1024:raise ValueError("Bounded local metadata file required")
    before=digest(p);raw=p.read_bytes();rows=[]
    if protocol=="arcgis-rest":
        data=json.loads(raw)
        if not isinstance(data,dict) or "error" in data:raise ValueError("Successful service metadata required")
        layers=data.get("layers")
        if layers is not None:
            if not isinstance(layers,list) or len(layers)>10000:raise ValueError("Invalid layers")
            for layer in layers:
                if type(layer.get("id")) is not int or not isinstance(layer.get("name"),str):raise ValueError("Malformed layer")
                rows.append({"id":layer["id"],"name":layer["name"],"type":layer.get("type"),"geometry_type":layer.get("geometryType"),"fields_status":"NEEDS_LAYER_METADATA"})
        else:
            if type(data.get("id")) is not int or not isinstance(data.get("name"),str):raise ValueError("Expected layer metadata")
            fields=data.get("fields",[])
            if not isinstance(fields,list) or len(fields)>10000:raise ValueError("Invalid fields")
            rows.append({"id":data["id"],"name":data["name"],"geometry_type":data.get("geometryType"),"fields":[{"name":v.get("name"),"type":v.get("type"),"alias":v.get("alias")} for v in fields],"spatial_reference":data.get("extent",{}).get("spatialReference"),"capabilities":data.get("capabilities"),"max_record_count":data.get("maxRecordCount")})
    elif protocol in ("wms","wfs","wcs"):
        if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():raise ValueError("DTD/entities prohibited")
        root=etree.fromstring(raw,etree.XMLParser(resolve_entities=False,no_network=True,huge_tree=False))
        local=lambda e:etree.QName(e).localname
        if local(root) not in {"wms":{"WMS_Capabilities","WMT_MS_Capabilities"},"wfs":{"WFS_Capabilities"},"wcs":{"Capabilities","WCS_Capabilities"}}[protocol]:raise ValueError("Protocol capabilities root mismatch")
        kind={"wms":"Layer","wfs":"FeatureType","wcs":"CoverageSummary"}[protocol]
        for e in root.xpath("//*[local-name()=$kind]",kind=kind):
            def vals(names):return [v.text.strip() for v in e if local(v) in names and v.text and v.text.strip()]
            ids=vals({"Name","CoverageId","Identifier"});titles=vals({"Title","label"})
            if not ids:continue
            rows.append({"id":ids[0],"title":titles[0] if titles else None,"declared_crs":vals({"CRS","SRS","DefaultCRS","OtherCRS","DefaultSRS","OtherSRS","SupportedCRS"})})
            if len(rows)>10000:raise ValueError("Layer cap")
    elif protocol=="ogc-records":
        data=json.loads(raw)
        if data.get("type")!="FeatureCollection" or not isinstance(data.get("features"),list) or len(data["features"])>10000:raise ValueError("Expected bounded Records FeatureCollection")
        for row in data["features"]:
            if not isinstance(row.get("id"),(str,int)):raise ValueError("Record ID required")
            a=row.get("properties") or {};rows.append({"id":row["id"],"title":a.get("title"),"description":a.get("description"),"type":a.get("type"),"bbox":row.get("bbox")})
    else:raise ValueError("Explicit supported protocol required")
    if digest(p)!=before:raise RuntimeError("Source changed")
    return {"status":"METADATA_ONLY","protocol":protocol,"source_sha256":before,"records":rows,"network_performed":False,"data_downloaded":False,"sample":"NOT_RUN","license":"UNVERIFIED","limitations":"Declared metadata only. WMS imagery is not analytical vector/raster data. WFS/WCS/REST access, paging, CRS inheritance, axis order, full schema, quality and rights require separate verification. No links followed."}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("source");a.add_argument("protocol");x=a.parse_args();print(json.dumps(inspect(x.source,x.protocol),ensure_ascii=False,indent=2))
