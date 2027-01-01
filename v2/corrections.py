"""Koreksi per UUID dengan pemeriksaan snapshot di worker."""

import io
import json
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Protection
from PIL import Image

import autocenter
import layout
from identity import check, require, uuid

FIELDS = ["NIK", "Nama", "Jabatan", "Operator", "Divisi", "Nama cetak"]
HEADER = ["Proyek", "Format", "Snapshot", "UID", "NIK lama", *FIELDS]


def records(p):
    return {
        n: [json.loads(d), k, seq]
        for n, d, k, seq in p.q("""
    select n,d,active,coalesce(seq,0) from employee left join
    (select n,max(rowid) seq from changes group by n) using(n) order by nik""")
    }


def captured_at(p, key):
    if key:
        try:
            h = p.q("select h from revision where id=?", (key,)).fetchone()[0]
            with Image.open(io.BytesIO(p.original(h))) as im:
                stamp = im.getexif().get_ifd(34665).get(36867)
                if stamp:
                    return datetime.strptime(stamp, "%Y:%m:%d %H:%M:%S").isoformat(
                        sep=" "
                    )
        except (ValueError, TypeError, KeyError, OSError, SyntaxError):
            return None
    return None


def excel(p, file, summary=False):
    book = Workbook()
    ws = book.active
    ws.title = "Rekap" if summary else "Koreksi"
    ws.freeze_panes = "F2"
    rows = records(p)
    sid = uuid()
    if summary:
        ws.append(
            [
                "UID",
                *FIELDS,
                "Hadir",
                "Foto disetujui",
                "Auto Center",
                "Render",
                "Diekspor",
                "Waktu foto (EXIF asli)",
            ]
        )
        statuses = autocenter.status(p)
        present = dict(p.q("select n,at from attendance"))
        jobs = {k: (s, e) for k, s, e in p.q("select id,state,exported from job")}
        for n, (d, k, _) in rows.items():
            ai = statuses.get(n, {})
            ws.append(
                [
                    n,
                    *d,
                    present.get(n, "Belum"),
                    bool(k),
                    (
                        "Perlu tinjau · " + ai["reason"]
                        if ai.get("reason")
                        else "Usulan"
                        if ai.get("token")
                        else ai.get("action") or "Belum"
                    ),
                    *jobs.get(k, ["Belum", 0]),
                    captured_at(p, k),
                ]
            )
    else:
        ws.append(HEADER)
        for n, (d, _, _) in rows.items():
            ws.append([p.project_id, "1", sid, n, d[0], *d])
        ws.protection.sheet = True
        ws.protection.selectUnlockedCells = False
        for row in ws.iter_rows(min_row=2, min_col=6):
            for cell in row:
                cell.protection = Protection(locked=False)
                cell.number_format = "@"
        with p.db:
            p.q("insert into snapshots values(?,?)", (sid, json.dumps(rows)))
    for cell in ws[1]:
        ws.column_dimensions[cell.column_letter].width = 40 if cell.column <= 4 else 24
    out = io.BytesIO()
    book.save(out)
    require(Path(file).suffix.lower() == ".xlsx", "Gunakan .xlsx")
    with Path(file).open("xb") as f:
        f.write(out.getvalue())


def read(p, file, lines=None):
    with zipfile.ZipFile(file) as z:
        require(
            sum(x.file_size for x in z.infolist()) <= 64000000
            and not any(
                "vba" in x.lower() or "externalLinks" in x for x in z.namelist()
            ),
            "Excel tidak aman",
        )
    book = load_workbook(file, read_only=True, keep_links=False)
    try:
        require(book.sheetnames == ["Koreksi"], "Pilih Excel Koreksi")
        ws = book.active
        require(
            ws.max_column == len(HEADER) and ws.max_row <= 100001, "Ukuran lembar salah"
        )
        it = iter(ws.rows)
        require([c.value for c in next(it)] == HEADER, "Kolom berubah")
        sid = None
        edits = {}
        current = records(p)
        for line, row in enumerate(it, 2):
            if all(c.value is None for c in row):
                continue
            require(
                all(
                    c.value is None or (c.data_type == "s" and isinstance(c.value, str))
                    for c in row
                ),
                f"Baris {line}: gunakan teks, tanpa formula",
            )
            project, v, key, n, old, *d = [c.value or "" for c in row]
            if sid is None:
                snap = p.q("select data from snapshots where id=?", (key,)).fetchone()
                require(snap, "Snapshot tidak dikenal")
                expected = json.loads(snap[0])
                sid = key
            require(
                project == p.project_id
                and v == "1"
                and sid == key
                and n in expected
                and n not in edits
                and expected[n] == current.get(n)
                and old == expected[n][0][0],
                f"Baris {line}: UID ganda, proyek salah atau data kedaluwarsa",
            )
            edits[n] = [x.strip() for x in d]
            if lines is not None:
                lines[n] = line
        require(edits, "Lembar kosong")
        return edits
    finally:
        book.close()


def issues(p, file):
    book = Workbook()
    book.active.append(["Baris", "Masalah"])
    for row in p.issues:
        book.active.append([row["line"], row["reason"]])
    book.active.column_dimensions["B"].width = 74
    require(Path(file).suffix.lower() == ".xlsx", "Gunakan .xlsx")
    with Path(file).open("xb") as f:
        book.save(f)


def plan(p, edits, validate, lines=None):
    require(
        not p.active
        and not p.watch
        and not any(not i["done"] and not i["error"] for i in p.batch),
        "Selesaikan sesi, pemantauan dan impor dahulu",
    )
    current = records(p)
    require(edits.keys() <= current.keys(), "UID tidak dikenal")
    counts = Counter(edits.get(n, item[0])[0].lower() for n, item in current.items())
    errors = []
    for n, d in edits.items():
        try:
            validate(d)
            require(counts[d[0].lower()] == 1, "Konflik NIK tujuan " + d[0])
        except ValueError as err:
            if lines is None:
                raise
            errors.append(dict(line=lines[n], reason=str(err)))
    if errors:
        p.issues = errors
        raise ValueError("Periksa konflik pada Excel")
    return {n: (current[n], d) for n, d in edits.items() if current[n][0] != d}


def apply(p, changes, source, validate):
    require(changes, "Tidak ada perubahan")
    edits = {n: d for n, (_, d) in changes.items()}
    require(plan(p, edits, validate) == changes, "Tinjau ulang data terbaru")
    batch = uuid()
    backup = p.backup(p.root.parent)
    with p.db:
        p.q("begin immediate")
        require(plan(p, edits, validate) == changes, "Snapshot berubah")
        p.db.executemany(
            "update employee set nik=NULL where n=?", [(n,) for n in changes]
        )
        for n, ((old, k, _), d) in changes.items():
            data = json.dumps(d)
            if k:
                h, c = p.q(
                    "select h,c from revision where id=? and n=?", (k, n)
                ).fetchone()
                k = uuid().replace("-", "")
                p.q("insert into revision values(?,?,?,?,?)", (k, n, data, h, c))
                layout.stamp(p, n, k)
                autocenter.inherit(p, changes[n][0][1], k)
                p.q("insert into job(id,state) values(?,'Antre')", (k,))
            p.q("update employee set nik=?,d=?,active=? where n=?", (d[0], data, k, n))
            p.q(
                "insert into changes(batch,n,source,before,after) values(?,?,?,?,?)",
                (batch, n, source, json.dumps(old), data),
            )
        p.q("update project set saved=current_timestamp")
        check(p.q)
    p.batch = []
    p.pending_changes = None
    return dict(batch=batch, backup=backup, count=len(changes))


def history(p):
    return [
        dict(batch=b, uid=n, source=s, old=json.loads(o), new=json.loads(d), at=t)
        for b, n, s, o, d, t in p.q("select * from changes order by rowid desc")
    ]


def undo(p, batch, owner, validate):
    edits = {}
    for n, old, new, seq in p.q(
        "select n,before,after,rowid from changes where batch=?", (batch,)
    ):
        if owner and owner != n:
            continue
        require(
            p.q("select max(rowid) from changes where n=?", (n,)).fetchone() == (seq,)
            and p.q("select d from employee where n=?", (n,)).fetchone() == (new,),
            "Ada koreksi lebih baru",
        )
        edits[n] = json.loads(old)
    return apply(p, plan(p, edits, validate), "Urungkan " + batch, validate)
