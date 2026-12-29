"""Quick input and renderer checks, independent of the desktop application."""
from pathlib import Path
import sys, sqlite3, tempfile, json, platform, hashlib
from contextlib import closing
from openpyxl import load_workbook
from simulate import chart,ROOT
sys.path.insert(0,str(ROOT/'renderer'))
import render as rr

def check(cond,label):
    if not cond:raise AssertionError(label)

def denied(db,sql):
    try:db.execute(sql)
    except sqlite3.IntegrityError:return
    raise AssertionError(sql)

def main(tmp):
    for spec in rr.M['templates'].values():
        with rr.pdf.open(rr.source(spec)) as doc:
            check(len(doc)==1 and not doc[0].rotation and max(abs(a-b) for a,b in zip(doc[0].rect[2:],spec['size_pt']))<.001,'PDF geometry')
    rows=[]
    for label,n in [('Master_Karyawan',0),('Dummy_600_Karyawan',600)]:
        w=load_workbook(ROOT/'sample-data'/(label+'.xlsx'),read_only=True)
        try:
            it=w['Karyawan'].values
            check(tuple(next(it))==('NIK','Nama','Jabatan','Operator','Divisi','Nama Cetak'),'headers')
            rows=[r for r in it if any(r)]
            check(len(rows)==n and all(r[0]==f'{i:06d}' for i,r in enumerate(rows,1)),'employees')
        finally:w.close()
    with closing(sqlite3.connect(tmp/'test.db')) as db:
        db.executescript((ROOT/'tools/schema.sql').read_text(encoding='utf-8'))
        db.executemany('INSERT INTO employee(nik,name,position,operator,division,print_name) VALUES (?,?,?,?,?,?)',rows)
        db.execute("INSERT INTO attendance(employee_id,day,queue_no,arrived_utc) SELECT id,'2027-01-01',id,'2027-01-01T01:00:00Z' FROM employee")
        denied(db,"INSERT INTO employee(nik,name,position,operator) VALUES('000001','X','Y','AMI')")
        db.execute("INSERT INTO session VALUES('a',1,'active','2027-01-01T01:00:00Z',NULL,1)")
        denied(db,"INSERT INTO session VALUES('b',2,'active','2027-01-01T01:00:01Z',NULL,1)")
        denied(db,"INSERT INTO approval VALUES('z','a','x','{}','{}','t','now',NULL)")
        db.commit()
        with closing(sqlite3.connect(tmp/'backup.db')) as snapshot:
            db.backup(snapshot)
            check(snapshot.execute('PRAGMA integrity_check').fetchone()==('ok',),'backup')
            check(snapshot.execute('SELECT COUNT(*) FROM attendance').fetchone()==(600,),'restore count')
    for f in rr.M['templates']['front']['fields']:
        path=ROOT/'renderer'/rr.M['fonts'][f['font_key']]['file']
        for row in rows:
            rr.layout(f,dict(name=row[5],position=row[2],nik=row[0])[f['key']],path)
        try: rr.layout(f,'W'*120,path)
        except ValueError:pass
        else:raise AssertionError('text overflow not blocked')
    vals=dict(name=rows[0][5],position=rows[0][2],nik=rows[0][0])
    pic=tmp/'sample.jpg'
    pic.write_bytes(chart(1))
    preview=None
    for k in ('front','back','board'):
        with rr.render(k,vals,pic,preview=True) as d:
            if k=='back':continue
            out=tmp/(k+'.pdf')
            d.save(str(out),garbage=3,deflate=True)
        with rr.pdf.open(out) as d:
            page=d[0]
            check(vals['name'] in page.get_text(),'name')
            if k=='front':check('ID 000001' in page.get_text(),'leading zeros')
            if k=='board':preview='Oswald' if 'OSWALD BOLD' in page.get_text() else 'Impact'
            s=rr.M['templates'][k]
            check(max(abs(x-y) for x,y in zip(page.get_image_info()[-1]['bbox'],rr.rect(s['photo']['inner'])))<.002,'photo frame')
            pix=page.get_pixmap(dpi=300)
            check([pix.width,pix.height]==s['pymupdf_300dpi_px'],'300 dpi')
            for ext in ('jpg','png'):
                dst=tmp/(k+'.'+ext)
                pix.save(str(dst))
                with rr.Image.open(dst) as im:im.verify()
    print(json.dumps(dict(scope='kit only',system=platform.system(),python=platform.python_version(),templates=3,
        employee_rows=600,front_text_layouts=1800,sqlite_backup_rows=600,preview_pairs=1,board_font=preview,desktop_tested=False,hardware_tested=False),indent=2))

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:main(Path(tmp))
