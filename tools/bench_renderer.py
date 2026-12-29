"""Exercise the kit renderer, not the future application. Test files are ephemeral."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import tempfile, time, sys, argparse, json, io
from openpyxl import load_workbook
from simulate import ROOT,chart
sys.path.insert(0,str(ROOT/'renderer'))
import render as rr

def pair(row):
    nik,name,position,operator,division,printed=row
    data=dict(nik=nik,name=printed,position=position)
    with tempfile.TemporaryDirectory() as d:
        photo=Path(d)/'chart.jpg'
        photo.write_bytes(chart(int(nik)))
        for kind in ('front','board'):
            with rr.render(kind,data,photo,preview=True) as doc:
                pdf=doc.tobytes(garbage=3,deflate=True)
            with rr.pdf.open(stream=pdf,filetype='pdf') as reopened:
                pg=reopened[0]
                text=pg.get_text()
                if printed not in text or position not in text: raise ValueError((nik,'identity'))
                if kind=='front' and 'ID '+nik not in text:raise ValueError((nik,'NIK'))
                pix=pg.get_pixmap(dpi=300)
                if [pix.width,pix.height]!=rr.M['templates'][kind]['pymupdf_300dpi_px']:raise ValueError('dimensions')
                for ext in ['jpg','png']:
                    with rr.Image.open(io.BytesIO(pix.tobytes(ext))) as im:
                        im.load()
                        if im.size!=(pix.width,pix.height):raise ValueError('raster')
    return nik,'Oswald' if 'OSWALD BOLD' in text else 'Impact'

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--workers',type=int,choices=range(1,5),default=2)
    ap.add_argument('--limit',type=int,choices=range(1,601),default=600,metavar='N')
    args=ap.parse_args()
    start=time.monotonic()
    w=load_workbook(ROOT/'sample-data/Dummy_600_Karyawan.xlsx',read_only=True)
    rows=list(w['Karyawan'].values)[1:args.limit+1]
    w.close()
    seen=set()
    fonts=set()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i,(nik,font) in enumerate(pool.map(pair,rows),1):
            if nik!=f'{i:06d}' or nik in seen:raise ValueError('identifier')
            seen.add(nik)
            fonts.add(font)
            if i%25==0:print(i,file=sys.stderr,flush=True)
    if len(seen)!=args.limit:raise ValueError('count')
    print(json.dumps(dict(scope='renderer-only synthetic JPEG test charts, transient files',pairs=len(seen),board_fonts=sorted(fonts),pdf_reopened=2*len(seen),jpeg_decoded=2*len(seen),png_decoded=2*len(seen),seconds=round(time.monotonic()-start,2),hardware_tested=False,app_tested=False),indent=2))
