"""Publication-draft PNG choropleth from local polygons; requires user-provided font.
Supports Arabic shaping through Pillow RAQM. Projected metre coordinates required."""
import argparse,json,math,bisect,re
from pathlib import Path
import geopandas as gpd
from PIL import Image,ImageDraw,ImageFont,features
from research_io import digest

def render(source,target,spec,font_path,layer=None):
    target=Path(target); source=Path(source).resolve(strict=True)
    if target.suffix.lower()!='.png' or target.exists() or target.is_symlink() or target.resolve()==source: raise ValueError('New PNG target required')
    if spec.get('value_kind') not in ('rate','density','percentage') or not spec.get('normalization'): raise ValueError('Normalized rate/density/percentage and denominator definition required')
    if any(not spec.get(k) for k in ('title','source','units','field')): raise ValueError('Map metadata required')
    breaks=spec['breaks']; palette=spec['colors']; field=spec['field']; lang=spec.get('language','en')
    if len(breaks)<2 or len(breaks)>8 or any(not math.isfinite(v) for v in breaks) or any(a>=b for a,b in zip(breaks,breaks[1:])) or len(palette)!=len(breaks)-1 or len(set(x.lower() for x in palette))!=len(palette) or '#bdbdbd' in [x.lower() for x in palette] or any(not re.fullmatch(r'#[0-9a-fA-F]{6}',x) for x in palette): raise ValueError('2–8 increasing breaks and distinct hex colors required')
    if lang not in ('ar','en') or lang=='ar' and not features.check('raqm'): raise ValueError('Arabic RAQM shaping unavailable or unsupported locale')
    font=Path(font_path).resolve(strict=True)
    if not font.is_file(): raise ValueError('Local licensed font required')
    direction='rtl' if lang=='ar' else 'ltr'; layout=ImageFont.Layout.RAQM if features.check('raqm') else ImageFont.Layout.BASIC
    # Without RAQM, English only and no direction option.
    options={'direction':direction} if features.check('raqm') else {}
    from fontTools.ttLib import TTFont
    with TTFont(font) as f: cmap=f.getBestCmap()
    fonts={n:ImageFont.truetype(str(font),n,layout_engine=layout) for n in (24,30,40)}
    before=digest(source); g=gpd.read_file(source,layer=layer)
    if g.empty or len(g)>10000 or field not in g or g.crs is None or not g.crs.is_projected or len(g.crs.axis_info)<2 or any(abs(a.unit_conversion_factor-1)>1e-10 for a in g.crs.axis_info[:2]): raise ValueError('Projected metre polygon data required')
    if not g.geom_type.isin(['Polygon','MultiPolygon']).all() or g.geometry.isna().any() or g.geometry.is_empty.any() or not g.geometry.is_valid.all(): raise ValueError('Valid polygons required')
    for i,geom in enumerate(g.geometry):
        for j in g.sindex.query(geom,predicate='intersects'):
            if j>i and geom.intersection(g.geometry.iloc[j]).area>1e-8: raise ValueError('Overlapping polygon areas unsupported')
    minx,miny,maxx,maxy=g.total_bounds
    if not all(math.isfinite(v) for v in (minx,miny,maxx,maxy)) or maxx<=minx or maxy<=miny: raise ValueError('Invalid map extent')
    W,H=1600,1200; L,T,R,B=90,150,1510,820
    scale=min((R-L)/(maxx-minx),(B-T)/(maxy-miny)); ox=(L+R-(maxx-minx)*scale)/2; oy=(T+B-(maxy-miny)*scale)/2
    def xy(coords): return [(ox+(x-minx)*scale,oy+(maxy-y)*scale) for x,y,*_ in coords]
    image=Image.new('RGB',(W,H),'white'); draw=ImageDraw.Draw(image)
    counts=[0]*len(palette); missing=0
    import pandas as pd
    for value,geom in zip(g[field],g.geometry):
        if pd.isna(value): color='#BDBDBD'; missing+=1
        else:
            v=float(value)
            if not math.isfinite(v) or v<breaks[0] or v>breaks[-1]: raise ValueError('Value outside explicit classification bounds')
            k=min(len(palette)-1,bisect.bisect_right(breaks,v)-1); color=palette[k]; counts[k]+=1
        for poly in geom.geoms if geom.geom_type=='MultiPolygon' else [geom]:
            mask=Image.new('L',(W,H),0); md=ImageDraw.Draw(mask); md.polygon(xy(poly.exterior.coords),fill=255)
            for hole in poly.interiors:md.polygon(xy(hole.coords),fill=0)
            image.paste(color,(0,0,W,H),mask); draw.line(xy(poly.exterior.coords),fill='#374151',width=2)
            for hole in poly.interiors:draw.line(xy(hole.coords),fill='#374151',width=2)
    def text(x,y,s,size=24,anchor='la',limit=1420,ltr=False):
        f=fonts[size]; s=str(s); opts={'direction':'ltr'} if ltr and features.check('raqm') else options
        if any(ord(c) not in cmap for c in s if not c.isspace()): raise ValueError('Font lacks required glyphs; choose a licensed Arabic/Latin font')
        if draw.textlength(s,font=f,**opts)>limit: raise ValueError('Text exceeds layout; shorten label or source')
        draw.text((x,y),s,font=f,fill='#17212B',anchor=anchor,**opts)
    text(800,75,spec['title'],40,'mm'); draw.rectangle((L,T,R,B),outline='#69737B',width=2)
    # Scale in projected grid metres, not geodesic distance.
    maxdist=240/scale; power=10**math.floor(math.log10(maxdist)); dist=max(n*power for n in (1,2,5) if n*power<=maxdist)
    x,y=120,845; draw.line((x,y,x+dist*scale,y),fill='#17212B',width=6); text(x,y+15,f'{dist:g} متر (الشبكة)' if lang=='ar' else f'{dist:g} m (grid)',24)
    text(1480,850,'شمال الشبكة ↑' if lang=='ar' else 'Grid north ↑',24,'ra')
    for i,c in enumerate(palette):
        col=i%4; row=i//4; x=100+col*360; y=900+row*54
        draw.rectangle((x,y,x+36,y+32),fill=c,outline='#374151'); label=f'[{breaks[i]:g}, {breaks[i+1]:g}'+(']' if i==len(palette)-1 else ')')
        text(x+48,y+2,label,24,limit=305,ltr=True)
    x=100+len(palette)%4*360; y=900+(len(palette)//4)*54
    draw.rectangle((x,y,x+36,y+32),fill='#BDBDBD',outline='#374151');text(x+48,y+2,'لا بيانات' if lang=='ar' else 'NoData',24,limit=305)
    text(800,1030,f"{spec['units']} | {spec['normalization']}",24,'mm');text(800,1075,spec['source'],24,'mm');text(800,1120,str(g.crs),24,'mm',ltr=True)
    if digest(source)!=before: raise RuntimeError('Source changed during rendering')
    with target.open('xb') as f:image.save(f,format='PNG',dpi=(300,300))
    with Image.open(target) as q:q.verify()
    return dict(status='PARTIAL',source_sha256=before,output_sha256=digest(target),class_counts=counts,nodata=missing,projection=str(g.crs),scale_bar_grid_metres=dist,arabic_shaping=lang=='ar',limitations='Draft map. Input normalization asserted by user; verify source, color accessibility, scale distortion, print and scientific suitability.')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('target');p.add_argument('spec');p.add_argument('font');p.add_argument('--layer');a=p.parse_args();print(json.dumps(render(a.source,a.target,json.loads(Path(a.spec).read_text(encoding='utf-8')),a.font,a.layer),ensure_ascii=False,indent=2))
