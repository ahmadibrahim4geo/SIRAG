"""Availability probe, not proof of algorithm or license support."""
import importlib.util, importlib.metadata, shutil, json, sys
from importlib.metadata import PackageNotFoundError
def probe():
    result=[]
    for name in ("arcpy","qgis","osgeo","rasterio","pyogrio","geopandas","pyproj","numpy","scipy","networkx","xarray","docx"):
        try: found=importlib.util.find_spec(name) is not None
        except (ImportError,ValueError): found=False
        try: version=importlib.metadata.version(name)
        except PackageNotFoundError: version=None
        result.append({"module":name,"discoverable":found,"distribution_version":version,"license_status":"UNVERIFIED","algorithm_status":"NOT_RUN"})
    return {"python":sys.version,"modules":result,"commands":{x:bool(shutil.which(x)) for x in ("qgis","gdalinfo","Rscript","grass","whitebox_tools","node")},"limitations":"Discovery only; native initialization, tool availability and licensing require independent checks."}
if __name__=="__main__": print(json.dumps(probe(),indent=2))
