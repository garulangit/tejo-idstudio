"""One local render to validate the KruID geometry. No network or batch collection."""
import argparse, hashlib, io, json, os, unicodedata
from pathlib import Path
from functools import lru_cache
import pymupdf as pdf
from PIL import Image, ImageOps
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
ROOT=Path(__file__).resolve().parent
M=json.loads((ROOT/'mapping.json').read_text(encoding='utf-8'))

LEGACY_BOARD=M['templates']['board']
M['templates']['board']=json.loads((ROOT/'board-v11.json').read_text(encoding='utf-8'))
M['version']='1.1.0'

def source(spec):
    path=ROOT/spec['path']
    if hashlib.sha256(path.read_bytes()).hexdigest()!=spec['sha256']:
        raise ValueError(f"Template berubah, kalibrasi ulang {path.name}")
    return path

def rect(v):
    x,y,w,h=v
    return pdf.Rect(x,y,x+w,y+h)

@lru_cache(None)
def fontdata(path):
    t=TTFont(path)
    return t,t.getBestCmap(),t.getGlyphSet(),t['head'].unitsPerEm

def layout(f,value,path):
    if not isinstance(value,str) or not value.strip() or any(ord(i)<32 for i in value):
        raise ValueError(f"Periksa teks {f['key']}")
    value=unicodedata.normalize('NFC',value.strip())
    if f['key']=='nik' and value.upper().startswith('ID '):
        raise ValueError("Isi nik tanpa awalan ID dan spasi")
    text=f['prefix']+(value.upper() if f['uppercase'] else value)
    t,cmap,gs,upem=fontdata(str(path))
    cur=0
    ink=pdf.Rect()
    for ch in text:
        if ord(ch) not in cmap:
            raise ValueError(f"Glif tidak tersedia untuk {ch!r}")
        glyph=gs[cmap[ord(ch)]]
        pen=BoundsPen(gs)
        glyph.draw(pen)
        if pen.bounds:
            l,b,r,u=pen.bounds
            ink |= pdf.Rect(cur+l,-u,cur+r,-b)
        cur+=glyph.width
    if ink.is_empty:raise ValueError('Teks kosong')
    safe=rect(f['safe_box'])
    x,y=f['center_x'],f['baseline_y']
    sx=f['scale_x']
    size=min(f['size_pt'],(2*min(x-safe.x0,safe.x1-x)-.15)*upem/(cur*sx))
    while size>=f['min_pt']:
        pt=pdf.Point(x-cur*size*sx/upem/2,y)
        bounds=ink*pdf.Matrix(size*sx/upem,size/upem)+(pt.x,pt.y,pt.x,pt.y)
        if safe.contains(bounds):return text,pt,size
        size-=.05
    raise ValueError(f"REVIEW • {f['key']} terlalu panjang. Minta nama cetak resmi atau koreksi manual.")

def photo(page,spec,path):
    frame=rect(spec['frame_centerline'])
    target=rect(spec['inner'])
    if spec['draw_frame']:
        page.draw_rect(frame,width=spec['stroke_pt'],color=spec['stroke_cmyk'],fill=(1,1,1))
    with Image.open(path) as im:
        raw=ImageOps.exif_transpose(im).convert('RGBA')
    image=Image.new('RGB',raw.size,spec['matte'])
    image.paste(raw,mask=raw.getchannel('A'))
    ppi=min(image.width*72/target.width,image.height*72/target.height)
    if ppi<299.9:print('Periksa resolusi pasfoto, ppi efektif',round(ppi,1))
    dims=tuple(round(i*min(ppi,600)/72) for i in (target.width,target.height))
    dest=ImageOps.fit(image,dims,method=Image.Resampling.LANCZOS,centering=tuple(spec['gravity_default']))
    out=io.BytesIO()
    dest.save(out,format='PNG')
    page.insert_image(target,stream=out.getvalue(),keep_proportion=False)

def render(kind,values,picture,impact=None,preview=False,*,mapping=None,simulation=False):
    M=mapping or globals()["M"]
    spec=M['templates'][kind]
    doc=pdf.open(source(spec))
    if kind=='back':return doc
    page=doc[0]
    fallback=False
    for f in spec['fields']:
        key=f['font_key']
        info=M['fonts'][key]
        if key=='impact':
            path=Path(impact) if impact else Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/'impact.ttf'
            if simulation or not path.is_file():
                if not preview:raise ValueError('Impact belum tersedia. Gunakan --impact PATH atau --preview untuk simulasi Oswald.')
                path=ROOT/info['preview_alternative']
                fallback=True
            elif fontdata(str(path))[0]['name'].getDebugName(6)!='Impact':
                raise ValueError('File bukan Impact reguler')
        else:path=ROOT/info['file']
        text,point,pt=layout(f,values[f['key']],path)
        page.insert_text(point,text,fontname='TJ'+key.replace('_',''),fontfile=str(path),fontsize=pt,
                         color=f['cmyk'],morph=(point,pdf.Matrix(f['scale_x'],1)))
    photo(page,spec['photo'],picture)
    if simulation:
        page.insert_text((10,22),"SIMULASI - BUKAN UNTUK CETAK",fontsize=10,color=(1,0,0))
    if fallback:
        page.insert_text((172,273),'PRATINJAU  /  OSWALD BOLD  /  BUKAN MASTER CETAK',fontsize=8,color=(.1,.15,.13))
    doc.subset_fonts()
    return doc

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--name',required=True)
    ap.add_argument('--position',required=True)
    ap.add_argument('--nik',required=True)
    ap.add_argument('--photo',required=True,type=Path)
    ap.add_argument('--out',required=True,type=Path)
    ap.add_argument('--impact')
    ap.add_argument('--preview',action='store_true')
    ap.add_argument('--only',choices=['front','board','both'],default='both')
    a=ap.parse_args()
    kinds={'front':['front','back'],'board':['board'],'both':['front','back','board']}[a.only]
    docs={k:render(k,vars(a),a.photo,a.impact,a.preview) for k in kinds}
    a.out.mkdir(parents=True,exist_ok=False)
    for k,d in docs.items():
        if k=='back':(a.out/'back.pdf').write_bytes(source(M['templates'][k]).read_bytes())
        else:d.save(str(a.out/(k+'.pdf')),garbage=3,deflate=True)
        d[0].get_pixmap(dpi=300).save(str(a.out/(k+'.jpg')),jpg_quality=97)
        d.close()
if __name__=='__main__':main()
