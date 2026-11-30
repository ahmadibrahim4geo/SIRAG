"""Read-only local inventory with explicit format recognition and bounded optional readers."""
import argparse,csv,importlib.util,json,os,zipfile
from pathlib import Path
FORMATS={}
for kind,exts in {'table':'csv tsv xls xlsx dbf parquet','vector':'shp geojson gpkg kml kmz gml fgb geoparquet','database':'gdb mdb sqlite db duckdb','raster':'tif tiff img asc grd jp2 vrt dem','multidimensional':'nc nc4 grib grb grib2 hdf hdf4 hdf5 h5 zarr','cad':'dxf dwg landxml','point-cloud':'las laz e57 copc','project':'aprx mxd qgz qgs lyrx lyr qml sld','symbology':'style stylx serverstyle svg ttf otf','document-image':'pdf docx png jpg jpeg'}.items():
    for e in exts.split():FORMATS['.'+e]=kind
CONTAINERS={'.gdb','.zarr'}
SENSITIVE={'.git','.env','secrets','credentials','participants','research-private','__pycache__'}

def inspect(root,max_files=2000,max_depth=8,deep=False):
    p=Path(root)
    if p.is_symlink():raise ValueError('Root symlink not allowed')
    root=p.resolve(strict=True)
    if not root.is_dir() or not isinstance(max_files,int) or not 1<=max_files<=100000 or not isinstance(max_depth,int) or not 0<=max_depth<=30:raise ValueError('Explicit bounded local directory required')
    rows=[];depth_limited=False;skipped=0
    def has(n):return importlib.util.find_spec(n) is not None
    for folder,dirs,files in os.walk(root,followlinks=False):
        here=Path(folder);depth=len(here.relative_to(root).parts)
        candidates=[];kept=[]
        for n in sorted(dirs):
            p=here/n
            if p.is_symlink() or n.lower() in SENSITIVE:skipped+=1;continue
            if p.suffix.lower() in CONTAINERS:candidates.append(n)
            elif depth<max_depth:kept.append(n)
            else:depth_limited=True
        dirs[:]=kept
        for n in sorted(files+candidates):
            p=here/n;ext=p.suffix.lower()
            if p.is_symlink() or n.lower() in SENSITIVE or n.lower().startswith('.env.') or not p.resolve().is_relative_to(root):skipped+=1;continue
            if ext not in FORMATS:continue
            if len(rows)>=max_files:return {'records':rows,'file_limit_reached':True,'depth_limited':depth_limited,'skipped_sensitive_or_symlink':skipped,'status':'PARTIAL'}
            row={'path':str(p.relative_to(root)),'kind':FORMATS[ext],'status':'RECOGNIZED_ONLY','issues':[],'crs':None,'reader':None,'capabilities':[]}
            if p.is_file():row['size_bytes']=p.stat().st_size
            if ext=='.shp':
                siblings={f.name.casefold() for f in here.iterdir() if f.is_file() and not f.is_symlink()}
                row['issues']=[f'Missing {s}' for s in ('.shx','.dbf','.prj') if (p.stem+s).casefold() not in siblings]
            if deep:
                try:
                    if ext in ('.csv','.tsv') and p.stat().st_size<=10*1024*1024:
                        with p.open(encoding='utf-8-sig',newline='') as f:
                            reader=csv.reader(f,delimiter='\t' if ext=='.tsv' else ',',strict=True);header=next(reader,[])
                            if not header or any(not h.strip() for h in header) or len(set(header))!=len(header):raise ValueError('Invalid header')
                            nrows=0;malformed=0
                            for values in reader:nrows+=1;malformed+=len(values)!=len(header)
                        row.update(reader='csv',status='METADATA_READ',fields=header,records=nrows,malformed_records=malformed,capabilities=['READ_METADATA'])
                    elif ext=='.xlsx' and has('openpyxl') and p.stat().st_size<=50*1024*1024:
                        with zipfile.ZipFile(p) as z:
                            if sum(x.file_size for x in z.infolist())>256*1024*1024 or any('vbaproject' in x.filename.lower() for x in z.infolist()):raise ValueError('Oversized or macro package')
                        from openpyxl import load_workbook
                        w=load_workbook(p,read_only=True,data_only=False,keep_links=False)
                        try:
                            row.update(reader='openpyxl',status='METADATA_READ',sheets=[{'name':s.title,'reported_rows':s.max_row,'reported_columns':s.max_column,'first_row':[str(v)[:200] if v is not None else None for v in next(s.iter_rows(max_row=1,max_col=min(s.max_column or 100,100),values_only=True),[])]} for s in w.worksheets[:100]],sheet_limit_reached=len(w.worksheets)>100,capabilities=['READ_METADATA'])
                        finally:w.close()
                    elif ext in ('.gpkg','.gdb','.shp','.geojson','.fgb') and has('pyogrio') and not any(s in row['issues'] for s in ('Missing .shx','Missing .dbf')):
                        import pyogrio
                        layers=[]
                        for layer,_ in pyogrio.list_layers(p)[:100]:
                            i=pyogrio.read_info(p,layer=layer);layers.append({'name':str(layer),'features':int(i.get('features',-1)),'fields':list(i.get('fields',[])),'dtypes':list(i.get('dtypes',[])),'geometry_type':i.get('geometry_type'),'crs':i.get('crs'),'extent':i.get('total_bounds')})
                        row.update(reader='pyogrio',status='METADATA_READ',layers=layers,capabilities=['READ_METADATA'])
                    elif ext in ('.tif','.tiff','.img','.asc','.jp2') and has('rasterio'):
                        import rasterio
                        with rasterio.open(p) as d:row.update(reader='rasterio',status='METADATA_READ',crs=str(d.crs) if d.crs else None,width=d.width,height=d.height,bands=d.count,dtypes=list(d.dtypes),bounds=list(d.bounds),transform=list(d.transform),nodata=[str(x) if x is not None else None for x in d.nodatavals],scales=list(d.scales),offsets=list(d.offsets),units=list(d.units),capabilities=['READ_METADATA'])
                    elif ext=='.nc' and has('xarray'):
                        from scientific_native import netcdf_inventory
                        row.update(reader='xarray',status='METADATA_READ',netcdf=netcdf_inventory(p),capabilities=['READ_METADATA'])
                except Exception as e:row['status']='READER_FAILED';row['issues'].append(type(e).__name__)
            if row['status']=='RECOGNIZED_ONLY':row['issues'].append('No metadata reader executed; format support not established')
            rows.append(row)
    return {'records':rows,'file_limit_reached':False,'depth_limited':depth_limited,'skipped_sensitive_or_symlink':skipped,'status':'PARTIAL','limitations':'Metadata only; row counts may be declared by drivers, not verified. No data repair, write, analysis, remote service or native rendering.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root');p.add_argument('--max-files',type=int,default=2000);p.add_argument('--max-depth',type=int,default=8);p.add_argument('--deep',action='store_true');a=p.parse_args();print(json.dumps(inspect(a.root,a.max_files,a.max_depth,a.deep),ensure_ascii=False,indent=2,default=str))
