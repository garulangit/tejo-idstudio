"""Offline checks of the shipped fixtures, templates and rendering reference."""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv, hashlib, json, sys
from openpyxl import load_workbook
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from renderer.render import render, source, M, pdf

def check(ok,msg):
    if not ok: raise ValueError(msg)

def read_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.reader(f))

def check_kit():
    initial=ROOT/'KIT.sha256'
    if initial.exists():
        for line in initial.read_text(encoding='utf-8').splitlines():
            h,rel=line.split('  ',1)
            check(hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==h,rel)
        print('PASS  initial manifest')
    base=['NIK','Nama','Jabatan','Operator','Divisi','Nama Cetak']
    for name,h in [('Master-Karyawan',base),('Photo-Merge',base+['PhotoPath'])]:
        fmt=ROOT/'formats'/name
        check(read_csv(fmt.with_suffix('.csv'))==[h],name)
        wb=load_workbook(fmt.with_suffix('.xlsx'))
        sheet=wb.active
        check(list(next(sheet.values))==h,name)
        check(all(sheet.cell(i,1).number_format=='@' for i in range(2,602)),name)
        check(not any(any(row) for row in list(sheet.values)[1:]),name)
        wb.close()
    print('PASS  2 paired CSV/XLSX templates with NIK text')
    sample=ROOT/'sample'
    wb=load_workbook(sample/'Dummy_600_Karyawan.xlsx')
    rows=list(wb.active.values)
    wb.close()
    bulk=read_csv(sample/'Merge-600.csv')
    check(len(bulk)==len(rows)==601 and bulk[0]==base+['PhotoPath'] and list(rows[0])==base,'600 rows')
    for i,(a,b) in enumerate(zip(rows[1:],bulk[1:]),1):
        check(a[0]==f'{i:06d}' and list(a)==b[:6] and b[6]==f'Batch/TEST_{i:06d}.JPG',str(i))
    print('PASS  600 NIK and merge paths aligned')
    check(M['templates']['board']==json.loads((ROOT/'renderer/board-v11.json').read_text(encoding='utf8')),'board revision')
    for k,s in M['templates'].items():
        with pdf.open(source(s)) as doc:
            check(len(doc)==1 and doc[0].rotation==0,k)
            check(all(abs(a-b)<.01 for a,b in zip((doc[0].rect.width,doc[0].rect.height),s['size_pt'])),k)
    print('PASS  3 PDF digests, page geometry and board v1.1')
    demo=read_csv(sample/'Merge-3.csv')
    check(len(demo)==4 and demo[0]==bulk[0],'sample')
    with TemporaryDirectory() as out:
        for i,r in enumerate(demo[1:],1):
            check(r[:6]==bulk[i][:6],'identity')
            p=sample/(r[6] or ('Photos/'+r[0]+'.jpg'))
            with Image.open(p) as im: im.verify()
            v=dict(nik=r[0],position=r[2],name=r[5] or r[1])
            for k in ('front','board','back'):
                if k=='back' and i>1:continue
                b=Path(out)/(r[0]+k)
                with render(k,v,p,preview=True) as doc:
                    doc.save(str(b)+'.pdf',garbage=3,deflate=True)
                with pdf.open(str(b)+'.pdf') as reloaded:
                    page=reloaded[0]
                    if k!='back':
                        txt=page.get_text()
                        check(v['name'] in txt and v['position'] in txt,k)
                        if k=='front':check('ID '+r[0] in txt,k)
                    pix=page.get_pixmap(dpi=300)
                    check([pix.width,pix.height]==M['templates'][k]['pymupdf_300dpi_px'],k)
                    for ext in ('.jpg','.png'):
                        pix.save(str(b)+ext)
                        with Image.open(str(b)+ext) as im:im.verify()
    print('PASS  3 synthetic records, 7 PDF pages with JPEG and PNG at 300 dpi')
if __name__=='__main__':check_kit()
