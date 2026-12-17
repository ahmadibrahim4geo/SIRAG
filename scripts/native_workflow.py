"""General, local, file-based GIS pipeline with explicitly approved paths.
Only built-in adapters; no shell, network, arbitrary imports, or overwritten inputs."""
import argparse,json,math,re,uuid,platform
from pathlib import Path
from datetime import datetime,timezone
from research_io import digest
from v10_local_policy import require_local_actions, require_output_directory
from importlib.metadata import version,PackageNotFoundError

def _name(s):
    return isinstance(s,str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,63}',s) is not None
def _timestamp():return datetime.now(timezone.utc).isoformat()
def _json(path,data):
    with path.open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
def _local_file(path):
    p=Path(path)
    if p.is_symlink():raise ValueError('Input symlink not permitted')
    p=p.resolve(strict=True)
    if not p.is_file() or p.stat().st_size>500*1024*1024:raise ValueError('Bounded local file required')
    return p
def _keys(p,allowed,required=()):
    if not isinstance(p,dict) or set(p)-set(allowed) or not set(required)<=set(p):raise ValueError('Unexpected/missing adapter parameters')
def _layer(p,k='layer'):
    v=p.get(k)
    if not isinstance(v,str) or not v or len(v)>100:raise ValueError('Explicit GeoPackage layer required')
    return v
def _require(p,k):
    if p.get(k) is not True:raise ValueError('Explicit reviewed condition required: '+k)
def _adapter(op,paths,out,p):
    if op in ('slope','flow','overlay'):
        from terrain_native import process
        if op=='overlay':
            _keys(p,['weights','normalization_reviewed'],['weights','normalization_reviewed']);_require(p,'normalization_reviewed')
            import rasterio,numpy as np
            for q in paths:
                with rasterio.open(q) as r:
                    if r.scales[0]!=1 or r.offsets[0]!=0:raise ValueError('Criterion must be scaled explicitly')
                    a=r.read(1,masked=True);v=a.compressed()
                    if not np.isfinite(v).all() or np.any((v<0)|(v>1)):raise ValueError('Criterion outside normalized [0,1]')
            return process(op,paths,out,p['weights'])
        _keys(p,['vertical_metres'],['vertical_metres']);_require(p,'vertical_metres')
        import rasterio
        with rasterio.open(paths[0]) as r:
            if r.scales[0]!=1 or r.offsets[0]!=0:raise ValueError('Explicit metre-scaled DEM required')
        return process(op,paths,out,vertical_metres=True)
    if op in ('proximity','fill'):
        from raster_operations import run
        if op=='proximity':
            _keys(p,['source_code'],['source_code']);return run(op,paths[0],out,source_code=p['source_code'])
        _keys(p,['connectivity','artificial_sinks_confirmed','vertical_metres'],['connectivity','artificial_sinks_confirmed','vertical_metres']);return run(op,paths[0],out,**p)
    if op=='align':
        from scientific_native import align_raster
        _keys(p,['kind'],['kind']);return align_raster(paths[0],paths[1],out,p['kind'])
    if op in ('buffer','clip','reproject'):
        from native_gis import vector_operation
        if op=='buffer':
            _keys(p,['layer','distance'],['layer','distance']);return vector_operation(op,paths[0],out,layer=_layer(p),distance=p['distance'])
        if op=='reproject':
            _keys(p,['layer','crs'],['layer','crs']);return vector_operation(op,paths[0],out,layer=_layer(p),crs=p['crs'])
        _keys(p,['layer','mask_layer'],['layer','mask_layer'])
        # Existing clip adapter accepts a mask file without layer selection. Refuse ambiguous masks.
        import pyogrio
        names=[str(row[0]) for row in pyogrio.list_layers(paths[1])]
        if names!=[_layer(p,'mask_layer')]:raise ValueError('Clip mask must have exactly the declared layer')
        return vector_operation(op,paths[0],out,layer=_layer(p),mask=paths[1])
    if op in ('intersect','union','erase','dissolve','spatial-join'):
        from vector_native import operate
        if op=='dissolve':
            _keys(p,['layer','group'],['layer','group']);return operate(op,paths[0],_layer(p),out,group=p['group'])
        allowed=['layer','other_layer']+(['predicate'] if op=='spatial-join' else [])
        _keys(p,allowed,allowed);return operate(op,paths[0],_layer(p),out,other=paths[1],other_layer=_layer(p,'other_layer'),predicate=p.get('predicate'))
    if op=='ndvi':
        from native_gis import raster_ndvi
        _keys(p,['nir_scale','nir_offset','red_scale','red_offset','qa_reviewed'],['nir_scale','nir_offset','red_scale','red_offset','qa_reviewed']);_require(p,'qa_reviewed')
        if not all(math.isfinite(p[k]) for k in ('nir_scale','nir_offset','red_scale','red_offset')):raise ValueError('Finite reflectance scale/offset required')
        return raster_ndvi(*paths,out,**{k:v for k,v in p.items() if k!='qa_reviewed'})
    if op=='landsat-temperature':
        from geographic_native import landsat_temperature
        _keys(p,['product','valid_range','unit','qa_confirmed'],['product','valid_range','unit','qa_confirmed']);return landsat_temperature(paths[0],out,**p)
    if op=='choropleth':
        from map_native import render
        _keys(p,['layer','spec'],['layer','spec']);return render(paths[0],out,p['spec'],paths[1],_layer(p))
    if op=='repair-polygons':
        from geometry_repair import repair_polygons
        _keys(p,['layer','id_field','diagnostic_crs','max_relative_area_change','repair_approved'],['layer','id_field','diagnostic_crs','max_relative_area_change','repair_approved']);return repair_polygons(paths[0],_layer(p),out,p['id_field'],p['diagnostic_crs'],p['max_relative_area_change'],p['repair_approved'])
    if op=='terrain-product':
        from raster_science import terrain_product
        _keys(p,['operation','vertical_metres','azimuth','altitude'],['operation','vertical_metres']);return terrain_product(paths[0],out,**p)
    if op == 'viewshed':
        from raster_science import viewshed_product
        allowed = ['observer_xy', 'observer_height_m', 'target_height_m', 'max_distance_m',
                   'vertical_metres', 'flat_earth_confirmed']
        _keys(p, allowed, allowed)
        return viewshed_product(paths[0], out, **p)
    if op=='spectral-product':
        from raster_science import spectral_product
        _keys(p,['index','band_roles','qa_reviewed','savi_l'],['index','band_roles','qa_reviewed']);return spectral_product(paths,out,**p)
    if op=='cost-distance':
        from raster_science import cost_distance
        _keys(p,['source_code','cost_unit_per_m','connectivity','forbid_corner_cutting'],['source_code','cost_unit_per_m']);return cost_distance(paths[0],paths[1],out,**p)
    if op=='drainage-product':
        from raster_science import drainage_product
        _keys(p,['operation','vertical_metres','flat_policy','outlets','stream_threshold_cells'],['operation','vertical_metres','flat_policy']);return drainage_product(paths[0],out,**p)
    if op=='raster-change':
        from raster_products import categorical_change
        _keys(p,['harmonized_classes_confirmed'],['harmonized_classes_confirmed']);return categorical_change(paths[0],paths[1],out,**p)
    raise ValueError('Unknown adapter; discover and review a suitable implementation')
# Number of named file inputs and formats, fixed output suffix. Overlay accepts >=2 TIFFs.
OPS={'slope':(['.tif'],'.tif'),'flow':(['.tif'],'.tif'),'overlay':(None,'.tif'),'proximity':(['.tif'],'.tif'),'fill':(['.tif'],'.tif'),'align':(['.tif','.tif'],'.tif'),'buffer':(['.gpkg'],'.gpkg'),'clip':(['.gpkg','.gpkg'],'.gpkg'),'reproject':(['.gpkg'],'.gpkg'),'intersect':(['.gpkg','.gpkg'],'.gpkg'),'union':(['.gpkg','.gpkg'],'.gpkg'),'erase':(['.gpkg','.gpkg'],'.gpkg'),'dissolve':(['.gpkg'],'.gpkg'),'spatial-join':(['.gpkg','.gpkg'],'.gpkg'),'ndvi':(['.tif','.tif'],'.tif'),'landsat-temperature':(['.tif'],'.tif'),'choropleth':(['.gpkg','font'],'.png'),'raster-change':(['.tif','.tif'],'.tif'),'repair-polygons':(['.gpkg'],'.gpkg'),'terrain-product':(['.tif'],'.tif'),'spectral-product':(None,'.tif'),'cost-distance':(['.tif','.tif'],'.tif'),'drainage-product':(['.tif'],'.tif')}
OPS['viewshed'] = (['.tif'], '.tif')

# Map each operation to the exact adapter module(s) it executes so code_checksums stay scoped.
OP_MODULES={
    'slope':'terrain_native.py','flow':'terrain_native.py','overlay':'terrain_native.py',
    'proximity':'raster_operations.py','fill':'raster_operations.py',
    'align':'scientific_native.py',
    'buffer':'native_gis.py','clip':'native_gis.py','reproject':'native_gis.py','ndvi':'native_gis.py',
    'intersect':'vector_native.py','union':'vector_native.py','erase':'vector_native.py','dissolve':'vector_native.py','spatial-join':'vector_native.py',
    'landsat-temperature':'geographic_native.py',
    'choropleth':'map_native.py',
    'repair-polygons':'geometry_repair.py',
    'terrain-product':'raster_science.py','viewshed':'raster_science.py','spectral-product':'raster_science.py','cost-distance':'raster_science.py','drainage-product':'raster_science.py',
    'raster-change':'raster_products.py',
}

def _executed_code_checksums(steps):
    scripts_dir=Path(__file__).resolve().parent
    names={'native_workflow.py','research_io.py','v10_local_policy.py'}
    for step in steps:
        mod=OP_MODULES.get(step['operation'])
        if mod:
            names.add(mod)
    out={}
    for name in sorted(names):
        p=scripts_dir/name
        if p.is_file() and not p.is_symlink():
            out[name]=digest(p)
    return out

def execute(spec,target):
    _keys(spec,['id','question','contract','inputs','steps'],['id','question','contract','inputs','steps'])
    if not _name(spec['id']) or not isinstance(spec['question'],str) or not spec['question'].strip() or len(spec['question'])>4000:raise ValueError('Explicit workflow ID and question required')
    contract=spec['contract']
    if not isinstance(contract,dict) or contract.get('data_policy')!='LOCAL_ONLY' or contract.get('network_policy')!='DENY' or contract.get('contains_personal_data') is not False or not isinstance(contract.get('allowed_actions'),list) or not isinstance(contract.get('forbidden_actions'),list) or not all(k in contract['allowed_actions'] and k not in contract['forbidden_actions'] for k in ('read','analyze','create_output')) or contract.get('output_authorized') is not True:raise ValueError('Explicit local-only read/analyze/create_output authorization and nonpersonal confirmation required')
    require_local_actions(contract, ('read','run','write'))
    require_output_directory(contract, target)
    authorized=contract.get('input_paths')
    if not isinstance(authorized,list) or not authorized or any(not isinstance(x,str) for x in authorized):raise ValueError('Explicit authorized input file paths required')
    allowed={_local_file(x) for x in authorized}
    t=Path(target);parent=t.parent.resolve(strict=True);t=parent/t.name
    if t.exists() or t.is_symlink() or any((a/'.git').exists() for a in (parent,*parent.parents)):raise ValueError('New private output directory outside Git required')
    if not isinstance(spec['inputs'],dict) or not 1<=len(spec['inputs'])<=50 or not isinstance(spec['steps'],list) or not 1<=len(spec['steps'])<=30:raise ValueError('Bounded input and step counts required')
    files={};source_records={};kinds={}
    for id,r in spec['inputs'].items():
        _keys(r,['path','source_id','description'],['path','source_id','description'])
        if not _name(id) or any(not isinstance(r[k],str) or not r[k].strip() or len(r[k])>500 for k in ('source_id','description')):raise ValueError('Named inputs and source metadata required')
        path=_local_file(r['path'])
        if path not in allowed or path.suffix.lower() not in ('.gpkg','.tif','.ttf','.otf'):raise ValueError('Input not authorized or unsupported format')
        # SQLite WAL and raster sidecars may alter interpretation outside the primary-file hash.
        if any(Path(str(path)+suffix).exists() for suffix in ('-wal','-shm','.aux.xml','.msk','.ovr')):raise ValueError('Use a closed self-contained input without WAL or raster sidecars')
        files[id]=path;kinds[id]=path.suffix.lower();source_records[id]={'source_id':r['source_id'],'description':r['description'],'sha256':digest(path)}
    if len(set(files.values()))!=len(files):raise ValueError('Duplicate input path aliases not permitted')
    # Validate entire ordered pipeline before creating files.
    for s in spec['steps']:
        _keys(s,['id','operation','method_id','purpose','inputs','parameters'],['id','operation','method_id','purpose','inputs','parameters'])
        id=s['id'];op=s['operation'];args=s['inputs']
        if not _name(id) or id in kinds or op not in OPS or any(not isinstance(s[k],str) or not s[k].strip() for k in ('method_id','purpose')) or not isinstance(args,list) or not args or not isinstance(s['parameters'],dict) or any(not _name(x) or x not in kinds for x in args):raise ValueError('Invalid step or forward reference')
        expected,suffix=OPS[op];actual=[kinds[x] for x in args]
        if op=='overlay':
            if not 2<=len(args)<=20 or any(x!='.tif' for x in actual):raise ValueError('Overlay needs 2–20 TIFFs')
        elif op=='spectral-product':
            if not 2<=len(args)<=4 or any(x!='.tif' for x in actual):raise ValueError('Spectral product needs 2–4 TIFFs')
        elif len(actual)!=len(expected) or any(a!=e and not(e=='font' and a in ('.ttf','.otf')) for a,e in zip(actual,expected)):raise ValueError('Adapter input format mismatch')
        kinds[id]=suffix
    # Record the environment and exact scripts used; missing versions remain null.
    versions={}
    for name in ('numpy','scipy','geopandas','pyogrio','rasterio','pyproj','shapely','Pillow','fonttools'):
        try:versions[name]=version(name)
        except PackageNotFoundError:versions[name]=None
    code=_executed_code_checksums(spec['steps'])
    run_id=str(uuid.uuid4());start=_timestamp();t.mkdir(exist_ok=False);records=[];artifacts=[];provenance={k:[v['source_id']] for k,v in source_records.items()}
    try:
        for s in spec['steps']:
            id=s['id'];op=s['operation'];args=s['inputs'];paths=[files[k] for k in args];hashes={k:digest(files[k]) for k in args};out=t/(id+kinds[id])
            rec={'step_id':id,'method_id':s['method_id'],'operation':op,'purpose':s['purpose'],'input_checksums':hashes,'parameters':s['parameters'],'status':'NOT_RUN'}
            records.append(rec)
            try:
                result=_adapter(op,paths,out,s['parameters'])
                if not out.is_file() or out.is_symlink() or any(digest(files[k])!=h for k,h in hashes.items()):raise RuntimeError('Adapter output or input integrity failed')
                if any(Path(str(out)+suffix).exists() for suffix in ('-wal','-shm','.aux.xml','.msk','.ovr')):raise RuntimeError('Output sidecar not captured by manifest')
                h=digest(out);files[id]=out;provenance[id]=sorted({x for k in args for x in provenance[k]})
                # Strip local absolute output path from result; artifacts use relative names.
                result={k:v for k,v in result.items() if k!='output'}
                rec.update(status='PARTIAL',result=result,output_checksum=h)
                artifacts.append({'artifact_id':id,'path':out.name,'media_type':{'.tif':'image/tiff','.gpkg':'application/geopackage+sqlite3','.png':'image/png'}[out.suffix],'purpose':s['purpose'],'source_ids':provenance[id],'run_id':run_id,'checksum':h,'status':'PARTIAL','limitations':['Synthetic or local technical execution; independent scientific and host acceptance required.']})
            except Exception as e:
                rec.update(status='FAIL',reason=type(e).__name__+': '+str(e)[:500]);break
        for s in spec['steps'][len(records):]:records.append({'step_id':s['id'],'method_id':s['method_id'],'status':'NOT_RUN','reason':'Prior step failed'})
        if any(digest(files[k])!=r['sha256'] for k,r in source_records.items()) or any(digest(t/a['path'])!=a['checksum'] for a in artifacts):raise RuntimeError('Final integrity verification failed')
        status='FAIL' if any(r['status']=='FAIL' for r in records) else 'PARTIAL'
        manifest={'run_id':run_id,'workflow_id':spec['id'],'status':status,'question':spec['question'],'source_records':source_records,'steps':records,'artifacts':artifacts,'environment_versions':{'python':platform.python_version(),**versions},'code_checksums':code,'start':start,'end':_timestamp(),'publication_allowed':False,'scientific_acceptance':'NOT_RUN','limitations':'Explicit local file workflow only, no automatic method discovery/selection or independent scientific review. Failed runs may have unregistered partial files; do not use them.'}
        _json(t/'DELIVERY_MANIFEST.json',manifest)
        if status=='FAIL':(t/'FAILED.txt').write_text('Partial outputs; do not publish.\n',encoding='utf-8')
        return manifest
    except Exception:
        with (t/'FAILED.txt').open('x',encoding='utf-8') as f:f.write('Execution failed; inspect locally. Do not publish.\n')
        raise
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('config');p.add_argument('target');a=p.parse_args();s=_local_file(a.config)
    if s.stat().st_size>20*1024*1024:raise ValueError('Configuration too large')
    result=execute(json.loads(s.read_text(encoding='utf-8')),a.target);print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    if result['status']=='FAIL':raise SystemExit(1)
