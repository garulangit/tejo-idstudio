"""Worker lokal satu penulis. Satu proses per proyek."""

import base64
import contextlib
import csv
import hashlib
import io
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import time
import uuid
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import load_workbook
from PIL import Image, ImageOps

import autocenter
import corrections
import framing
import identity
import layout
import print_package as package
import sdk_package
from camera import BRIDGE, Camera, detect, simulator
from renderer import render as R

HERE = Path(__file__).resolve().parent
FORMATS = sorted(p.name for p in (HERE / "formats").iterdir())
DEFAULT = [[1, 0.5, 0.5, 0], [1, 0.5, 0.5, 0]]
IMPACT = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/impact.ttf"


def uid():
    return uuid.uuid4().hex


def digest(b):
    return hashlib.sha256(b).hexdigest()


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def safe(root, rel):
    p = (root / rel).resolve()
    need(p.is_relative_to(root), "Di luar folder pilihan")
    return p


def write(p, b):
    p.parent.mkdir(exist_ok=True, parents=True)
    tmp = p.with_name(uid() + ".part")
    with tmp.open("xb") as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def photo(p):
    need(0 < p.stat().st_size <= 64000000, "Ukuran foto tidak valid")
    b = p.read_bytes()
    with Image.open(io.BytesIO(b), formats=["JPEG", "PNG"]) as im:
        need(
            im.width * im.height <= 50000000 and min(im.size) >= 80,
            "Ukuran gambar tidak sesuai",
        )
        im.load()
    return b


def thumb(b, size=100):
    with Image.open(io.BytesIO(b)) as im:
        im.thumbnail((size, size))
        out = io.BytesIO()
        ImageOps.exif_transpose(im).convert("RGB").save(out, "JPEG")
    return base64.b64encode(out.getvalue()).decode()


def rows(p):
    if p.suffix.lower() == ".xlsx":
        book = load_workbook(p, read_only=True, keep_links=False)
        try:
            need("Karyawan" in book.sheetnames, "Gunakan sheet Karyawan")
            yield from book["Karyawan"].values
        finally:
            book.close()
    else:
        with p.open(encoding="utf-8-sig", newline="") as f:
            sep = ";" if ";" in f.readline() else ","
            f.seek(0)
            yield from csv.reader(f, delimiter=sep, strict=True)


def validate(data):
    n, *rest = data
    need(
        isinstance(n, str)
        and re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]{0,47}", n)
        and not re.fullmatch("CON|NUL|AUX|PRN|COM[0-9]|LPT[0-9]", n, re.IGNORECASE),
        "Gunakan NIK teks yang aman, termasuk nol awal",
    )
    need(len(rest) == 5 and all(rest[:3]), "Lengkapi nama, jabatan dan operator")
    need(
        all(
            isinstance(x, str)
            and len(x) <= 180
            and not x.startswith(("=", "+", "-", "@"))
            for x in rest
        ),
        "Periksa teks atau formula",
    )
    for kind in ["front", "board"]:
        for field in R.M["templates"][kind]["fields"]:
            info = R.M["fonts"][field["font_key"]]
            path = (
                (IMPACT if IMPACT.exists() else R.ROOT / info["preview_alternative"])
                if field["font_key"] == "impact"
                else R.ROOT / info["file"]
            )
            R.layout(field, values(data)[field["key"]], path)


def values(d):
    return dict(nik=d[0], name=d[5] or d[1], position=d[2])


def design(kind, d, b, crop, preview):
    if kind == "board" and IMPACT.exists():
        need(
            not R.fontdata(str(IMPACT))[0]["OS/2"].fsType & (2 | 256 | 512),
            "Hak embedding Impact perlu diperiksa",
        )
    z, x, y, a = crop[:4]
    need(
        1 <= z <= 5 and 0 <= x <= 1 and 0 <= y <= 1 and a in (0, 90, 180, 270),
        "Crop tidak valid",
    )
    with Image.open(io.BytesIO(b)) as src:
        im = ImageOps.exif_transpose(src).rotate(-a, expand=True)
    w, h = R.M["templates"][kind]["photo"]["inner"][2:]
    scale = min(im.width / w, im.height / h) / z
    size = (round(w * scale), round(h * scale))
    target = framing.fit(im, size, crop, (x, y))
    buf = io.BytesIO()
    target.save(buf, "PNG")
    buf.seek(0)
    with contextlib.redirect_stdout(sys.stderr):
        doc = R.render(kind, values(d), buf, preview=preview)
    return doc, round(scale * 72)


class Project:
    def __init__(self, path, name="", sim=False):
        self.root = Path(path).resolve()
        if name:
            self.root = self.root / ("TJ-" + uid()[:10])
            identity.private_dir(self.root)
        db = safe(self.root, "studio.sqlite")
        need(name or db.is_file(), "Pilih folder proyek TJ")
        if not name:
            need(
                identity.version(self.root) == 4,
                "Buka salinan migrasi atau periksa versi",
            )
        self.lock = sqlite3.connect(safe(self.root, "lock.sqlite"), timeout=0)
        try:
            self.lock.execute("begin exclusive")
        except sqlite3.Error:
            self.lock.close()
            raise
        self.db = sqlite3.connect(db)
        self.q = self.db.execute
        self.db.executescript(
            "pragma foreign_keys=on;pragma journal_mode=WAL;pragma synchronous=FULL;pragma trusted_schema=off;"
        )
        if name:
            self.db.executescript("""
   begin;
   create table project(name text,sim integer,saved text);
   create table employee(n text primary key collate nocase,d text,active text references revision(id));
   create table attendance(n text primary key references employee,at text default current_timestamp);
   create table audit(at text default current_timestamp,event text,n text);
   create table asset(h text primary key,n text references employee,unique(h,n));
   create table revision(id text primary key,n text,d text,h text,c text,foreign key(h,n) references asset(h,n));
   create table job(id text primary key references revision,state text,proof text,exported integer default 0);
   create table inbox(h text primary key,at text default current_timestamp);
   pragma user_version=2;
   """)
            with self.db:
                self.q("insert into project values(?,?,current_timestamp)", (name, sim))
        need(
            self.q("pragma user_version").fetchone() == ((2,) if name else (4,)),
            "Versi proyek tidak sesuai",
        )
        self.name, self.sim, _ = self.q("select * from project").fetchone()
        self.active = None
        self.batch = []
        self.candidates = []
        self.watch = None
        self.paused = False
        self.db.executescript("""
        create table if not exists session(id text primary key,n text references employee,state text);
        create table if not exists transfer(h text primary key,session text references session);
        create table if not exists capture(session text references session,h text,primary key(session,h));
        create table if not exists import_row(batch text,line integer,n text,status text,primary key(batch,line));
        create table if not exists template_version(id text primary key,sha text);
        create table if not exists artifact(id text references revision,kind text,sha text,primary key(id,kind));
        update session set state='terputus' where state='aktif';
        update job set state='Antre' where state='Merender';
        """)
        if name:
            identity.upgrade(self.db)
            layout.schema(self.db)
        identity.check(self.q)
        autocenter.schema(self)
        self.project_id = self.q("select project from identity").fetchone()[0]
        for kind, spec in R.M["templates"].items():
            R.source(spec)
            self.q(
                "insert or ignore into template_version values(?,?)",
                (kind, spec["sha256"]),
            )
            need(
                self.q(
                    "select sha from template_version where id=?", (kind,)
                ).fetchone()
                == (spec["sha256"],),
                "Versi template proyek berbeda",
            )
        for (h,) in self.q(
            "select distinct h from capture where not exists(select 1 from asset where asset.h=capture.h)"
        ):
            if self.asset(h).is_file():
                self.q("insert or ignore into inbox(h) values(?)", (h,))

        for k, proof in self.q("select id,proof from job where state='Siap cetak'"):
            if not self.intact(k, proof):
                self.q("update job set state='Antre' where id=?", (k,))
        self.db.commit()

    def close(self):
        self.db.close()
        self.lock.close()

    def asset(self, h):
        need(re.fullmatch("[a-f0-9]{64}", h), "Hash tidak valid")
        return safe(self.root, "foto/" + h)

    def original(self, h):
        b = self.asset(h).read_bytes()
        need(digest(b) == h, "Foto berubah")
        return b

    def state(self):
        crew = [
            [json.loads(d), s or "Belum foto", a]
            for d, s, a in self.q(
                "select d,state,active from employee left join job on active=id order by nik"
            )
        ]
        return dict(
            name=self.name,
            sim=bool(self.sim),
            crew=crew,
            aiSettings=autocenter.options(self),
            aiDefaults=framing.DEFAULTS,
            ai=autocenter.status(self),
            owners=dict(self.q("select nik,n from employee")),
            attended=[n for (n,) in self.q("select n from attendance")],
            corrected=[n for (n,) in self.q("select distinct n from changes")],
            exported=[
                n
                for (n,) in self.q(
                    "select nik from employee join job on active=id where exported=1 and state='Siap cetak'"
                )
            ],
            saved=self.q("select saved from project").fetchone()[0],
            present=self.q("select count(*) from attendance").fetchone()[0],
            inbox=[h for (h,) in self.q("select h from inbox order by at desc")],
            paused=self.paused,
        )

    def owner(self, nik):
        row = self.q("select n from employee where nik=?", (nik,)).fetchone()
        return row[0] if row else None

    def get(self, n):
        r = self.q("select d,active from employee where nik=?", (n,)).fetchone()
        return (json.loads(r[0]), r[1]) if r else (None, None)

    def approve(self, d, b=None, c=DEFAULT, replace=False, ai_before=None):
        validate(d)
        n = d[0]
        old, k = self.get(n)
        n = self.owner(n) or identity.uuid()
        need(not old or old == d or replace, "Konflik data kru")
        if k:
            h0, c0 = self.q(
                "select h,c from revision where id=? and n=?", (k, n)
            ).fetchone()
            if b is None:
                if old == d:
                    return
                b = self.original(h0)
                c = json.loads(c0)
            if old == d and digest(b) == h0 and json.dumps(c) == c0:
                return
            need(replace, "Konfirmasi pengambilan ulang")
        if b:
            h = digest(b)
            owner = self.q("select n from asset where h=?", (h,)).fetchone()
            need(not owner or owner == (n,), "Foto sama dengan NIK lain")
            if not self.asset(h).exists():
                write(self.asset(h), b)
            self.original(h)
        with self.db:
            self.q(
                "insert into employee(n,d,nik) values(?,?,?) on conflict(n) do update set d=excluded.d",
                (n, json.dumps(d), d[0]),
            )
            if b:
                key = uid()
                self.q("insert or ignore into asset values(?,?)", (h, n))
                self.q(
                    "insert into revision values(?,?,?,?,?)",
                    (key, n, json.dumps(d), h, json.dumps(c)),
                )
                self.stamp_photo(n, key)
                if ai_before is not None:
                    autocenter.record(self, key, ai_before, "Diterapkan")
                self.q("update employee set active=? where n=?", (key, n))
                self.q("insert into job(id,state) values(?,'Antre')", (key,))
                self.q("delete from inbox where h=?", (h,))
            self.q("update project set saved=current_timestamp")
            self.q("insert into audit(event,n) values('simpan',?)", (n,))

    def inspect(self, file, root=None):
        need(not self.active, "Selesaikan sesi dahulu")
        self.batch = []
        idx = defaultdict(list)
        if root:
            root = Path(root).resolve()
            for p in root.rglob("*"):
                if p.suffix.lower() in (".jpg", ".jpeg", ".png"):
                    idx[p.stem].append(p)
        it = rows(Path(file))
        headers = [str(x).strip() for x in next(it, [])]
        need(
            "NIK" in headers and len(set(headers)) == len(headers),
            "Periksa header NIK dan kolom ganda",
        )
        for line, row in enumerate(it, 2):
            if not any(x is not None and str(x).strip() for x in row):
                continue
            r = dict(
                zip(
                    headers,
                    [str(x).strip() if x is not None else "" for x in row],
                    strict=False,
                )
            )
            n = r.get("NIK", "")
            item = dict(line=line, n=n, error="", done=False)
            self.batch.append(item)
            try:
                need(
                    isinstance(row[headers.index("NIK")], str),
                    "Format NIK sebagai teks lalu isi ulang",
                )
                need(
                    not any(x.startswith(("=", "+", "-", "@")) for x in r.values()),
                    "Hapus formula",
                )
                old, k = self.get(n)
                d = [
                    n,
                    r.get("Nama", ""),
                    r.get("Jabatan", r.get("Posisi", "")),
                    r.get("Operator", ""),
                    r.get("Divisi", ""),
                    r.get("Nama Cetak", ""),
                ]
                if old and not any(d[1:]):
                    d = old
                item["d"] = d
                if root:
                    rel = r.get("PhotoPath", "").replace("\\", "/")
                    need(
                        not rel.startswith("//")
                        and ".." not in rel.split("/")
                        and "://" not in rel,
                        "Path tidak aman",
                    )
                    if not rel:
                        need(len(idx[n]) == 1, "Foto tidak ditemukan atau ganda")
                    p = safe(root, rel or idx[n][0])
                    need(p.suffix.lower() in (".jpg", ".jpeg", ".png"), "Ekstensi foto")
                    b = photo(p)
                    h = digest(b)
                    item.update(path=p, root=root, h=h, thumb=thumb(b))
                    need(
                        not self.q(
                            "select 1 from asset where h=? and n<>?",
                            (h, self.owner(n) or ""),
                        ).fetchone(),
                        "Foto milik NIK lain",
                    )
                    if k:
                        need(
                            self.q("select h from revision where id=?", (k,)).fetchone()
                            == (h,),
                            "Konfirmasi ulang lewat Foto",
                        )
                validate(d)
                need(not old or d == old, "Konflik master, sunting kru dahulu")
            except Exception as e:
                item["error"] = (
                    str(e)
                    if isinstance(e, ValueError)
                    else "Periksa file dan isian baris"
                )
        ns = Counter(i["n"].casefold() for i in self.batch)
        hs = Counter(i.get("h") for i in self.batch)
        for i in self.batch:
            if ns[i["n"].casefold()] > 1 or ("h" in i and hs[i["h"]] > 1):
                i["error"] = "NIK atau foto ganda"
        self.batch_id = uid()
        with self.db:
            self.db.executemany(
                "insert into import_row values(?,?,?,?)",
                [
                    (self.batch_id, i["line"], i["n"], i["error"] or "Valid")
                    for i in self.batch
                ],
            )
        return self.report()

    def report(self):
        return [
            {k: v for k, v in i.items() if k not in ("root", "path")}
            for i in self.batch
        ]

    def process(self, limit=10):
        for i in [x for x in self.batch if not x["error"] and not x["done"]][:limit]:
            try:
                b = None
                if "h" in i:
                    b = photo(safe(i["root"], i["path"]))
                    need(digest(b) == i["h"], "Foto berubah")
                    if self.get(i["n"])[1] and self.get(i["n"])[0] == i["d"]:
                        need(
                            self.q(
                                "select h from revision where id=?",
                                (self.get(i["n"])[1],),
                            ).fetchone()
                            == (i["h"],),
                            "Revisi berubah",
                        )
                        i["done"] = True
                        continue
                self.approve(i["d"], b)
                i["done"] = True
                if b:
                    opts = autocenter.options(self)
                    if opts["enabled"] and opts["afterImport"]:
                        autocenter.analyze(
                            self, self.owner(i["n"]), self.get(i["n"])[1]
                        )
            except Exception as e:
                i["error"] = (
                    str(e) if isinstance(e, ValueError) else "Gagal menyimpan baris"
                )

        with self.db:
            self.db.executemany(
                "update import_row set status=?, n=coalesce(?,n) where batch=? and line=?",
                [
                    (
                        "Tersimpan" if i["done"] else i["error"] or "Valid",
                        self.owner(i["n"]) if i["done"] else None,
                        self.batch_id,
                        i["line"],
                    )
                    for i in self.batch
                ],
            )

    def select(self, n, retake=False, review=False):
        d, k = self.get(n)
        need(d and not self.active and (not k or retake), "Periksa pilihan kru")
        n = self.owner(n)
        self.thumbs = []
        self.active = d
        self.session = str(uuid.uuid4())
        self.candidates = []
        self.previewed = None
        self.ai_candidates = {}
        with self.db:
            self.q("insert into session values(?,?,'aktif')", (self.session, n))
            if not review:
                self.q("insert or ignore into attendance(n) values(?)", (n,))
            self.q(
                "insert into audit(event,n) values(?,?)",
                ("tinjau" if review else "mulai", n),
            )
        if k:
            h, c = self.q("select h,c from revision where id=?", (k,)).fetchone()
            try:
                return self.candidate(self.original(h), json.loads(c))
            except (OSError, ValueError):
                self.finish()
                raise

    def photo_layout(self, n):
        return layout.load(self, layout.assigned(self, n))

    def stamp_photo(self, n, key):
        layout.stamp(self, n, key)

    def proof(self, n, kind, data, b, crop):
        return layout.render(
            self, self.photo_layout(n), kind, n, data, b, crop, True, design
        )

    def auto_preview(self, index, c):
        n = self.owner(self.active[0])
        b = self.original(self.candidates[index])
        after, reason = framing.safe_proposal(
            b, c, autocenter.options(self), self.photo_layout(n)
        )
        if not reason:
            self.ai_candidates[index] = (after, c)
        view = self.preview(index, after, None if reason else c)
        view["aiReason"] = reason
        return view

    def candidate(self, b, c=DEFAULT, trigger=None):
        need(self.active, "Pilih kru")
        h = digest(b)
        if not self.asset(h).exists():
            write(self.asset(h), b)
        with self.db:
            self.q("insert or ignore into capture values(?,?)", (self.session, h))
        if h not in self.candidates:
            self.thumbs.append(thumb(b))
            self.candidates.append(h)
        index = self.candidates.index(h)
        if trigger:
            # File yang dipilih ulang mungkin sudah punya crop manual yang disetujui.
            row = self.q(
                "select c from employee e join revision r on e.active=r.id and e.n=r.n where e.n=? and r.h=?",
                (self.owner(self.active[0]), h),
            ).fetchone()
            if row:
                c = json.loads(row[0])
            opts = autocenter.options(self)
            if opts["enabled"] and opts[trigger]:
                return self.auto_preview(index, c)
        return self.preview(index, c)

    def revision(self, key):
        need(self.active, "Pilih kru")
        row = self.q(
            "select h,c from revision where n=? and id=?",
            (self.owner(self.active[0]), key),
        ).fetchone()
        need(row, "Revisi bukan milik kru aktif")
        return self.candidate(self.original(row[0]), json.loads(row[1]))

    def preview(self, index, c, ai_before=None):
        need(
            self.active and type(index) is int and 0 <= index < len(self.candidates),
            "Pilih kandidat yang tersedia",
        )
        self.previewed = None
        b = self.original(self.candidates[index])
        images = []
        ppi = []
        for j, kind in enumerate(("front", "board")):
            n = self.owner(self.active[0])
            doc, res = self.proof(n, kind, self.active, b, c[j])
            ppi.append(res)
            with doc:
                images.append(
                    base64.b64encode(doc[0].get_pixmap(dpi=90).tobytes("jpg")).decode()
                )
        token = uid()
        if ai_before is None and index in self.ai_candidates:
            previous, original = self.ai_candidates[index]
            if c == previous:
                ai_before = original
        self.previewed = (token, index, c, ai_before)
        return dict(
            token=token,
            aiBefore=ai_before,
            index=index,
            crop=c,
            count=len(self.candidates),
            images=images,
            photo=thumb(b, 960),
            thumbs=self.thumbs,
            history=[
                key
                for (key,) in self.q(
                    "select id from revision where n=? order by rowid",
                    (self.owner(self.active[0]),),
                )
            ],
            ppi=ppi,
        )

    def finish(self, token=None):
        need(self.active, "Sesi tidak aktif")
        if token:
            need(self.previewed and token == self.previewed[0], "Perbarui pratinjau")
            _, i, c, before = self.previewed
            self.approve(
                self.active, self.original(self.candidates[i]), c, True, before
            )
        else:
            with self.db:
                self.q(
                    "insert into audit(event,n) values('batal',?)",
                    (self.owner(self.active[0]),),
                )
        with self.db:
            self.q(
                "insert or ignore into inbox(h) select h from capture where session=? and not exists(select 1 from asset where asset.h=capture.h)",
                (self.session,),
            )
            self.q(
                "update session set state=? where id=?",
                ("simpan" if token else "batal", self.session),
            )
        self.active = None
        self.candidates = []
        self.previewed = None

    def out(self, k, kind):
        need(re.fullmatch("[a-f0-9]{32}", k), "ID revisi rusak")
        return safe(self.root, f"hasil/{k}/{kind}.pdf")

    def intact(self, k, proof):
        try:
            return json.loads(proof) == [
                digest(self.out(k, t).read_bytes()) for t in ("front", "board")
            ]
        except (OSError, ValueError, TypeError):
            return False

    def tick(self):
        if self.paused:
            return
        row = self.q(
            "select r.id,r.d,h,c,r.n from revision r join employee e on e.active=r.id and e.n=r.n join job j on j.id=r.id where state='Antre' limit 1"
        ).fetchone()
        if not row:
            return
        k, d, h, c, n = row
        with self.db:
            self.q("update job set state='Merender' where id=?", (k,))
        proof = []
        state = "Siap cetak"
        try:
            b = self.original(h)
            spec = layout.load(self, layout.revision(self, k))
            for j, t in enumerate(("front", "board")):
                if t == "board" and not IMPACT.exists() and not self.sim:
                    state = "Board tertahan • Impact"
                    break
                doc, ppi = layout.render(
                    self,
                    spec,
                    t,
                    n,
                    json.loads(d),
                    b,
                    json.loads(c)[j],
                    bool(self.sim),
                    design,
                )
                with doc:
                    if self.sim:
                        doc[0].insert_text((10, 20), "SIMULASI", color=(1, 0, 0))
                    data = doc.tobytes(deflate=True)
                write(self.out(k, t), data)
                proof.append(digest(data))
                if ppi < 300:
                    state = "Perlu tinjau • resolusi"
            if self.sim:
                state = "Simulasi"
        except Exception as e:
            state = "Gagal • " + (
                str(e) if isinstance(e, ValueError) else "Periksa disk dan foto"
            )
        with self.db:
            self.db.executemany(
                "insert or replace into artifact values(?,?,?)",
                [(k, t, h) for t, h in zip(("front", "board"), proof, strict=False)],
            )
            self.q(
                "update job set state=?,proof=? where id=?",
                (state, json.dumps(proof), k),
            )
        return state

    def monitor(self, folder):
        self.watch = Path(folder).resolve() if folder else None
        self.seen = {}
        self.pending = {}
        self.first_session = {}
        self.broken = set()
        if self.watch:
            need(
                not self.watch.is_relative_to(self.root),
                "Gunakan folder masuk terpisah",
            )
            self.scan(True)

    def scan(self, baseline=False):
        if not self.watch:
            return
        files = set(self.watch.iterdir())
        for missing in self.seen.keys() - files:
            self.pending.pop(missing, None)
            self.first_session.pop(missing, None)
            self.broken.discard(missing)
            self.seen.pop(missing)
        for p in files:
            if (
                p.is_symlink()
                or p.suffix.lower() not in (".jpg", ".jpeg")
                or p.name.lower().startswith(("thumb", "."))
            ):
                continue
            try:
                st = p.stat()
            except FileNotFoundError:
                continue
            sig = (st.st_size, st.st_mtime_ns)
            if self.seen.get(p) != sig:
                self.seen[p] = sig
                if not baseline:
                    self.pending[p] = time.monotonic()
                    self.first_session.setdefault(
                        p, self.session if self.active else None
                    )
                    self.broken.discard(p)
            elif p in self.pending and time.monotonic() - self.pending[p] > 1:
                try:
                    b = photo(p)
                    need(b.startswith(b"\xff\xd8"), "Gunakan JPEG")
                    current = p.stat()
                    if (current.st_size, current.st_mtime_ns) != sig:
                        continue
                except (OSError, ValueError):
                    if time.monotonic() - self.pending[p] > 8:
                        self.broken.add(p)
                        del self.pending[p]
                    continue
                h = digest(b)
                if not self.asset(h).exists():
                    write(self.asset(h), b)
                with self.db:
                    if not self.q("select 1 from asset where h=?", (h,)).fetchone():
                        self.q("insert or ignore into inbox(h) values(?)", (h,))
                        self.q(
                            "insert into transfer values(?,?) on conflict(h) do nothing",
                            (h, self.first_session.get(p)),
                        )
                self.first_session.pop(p, None)
                del self.pending[p]

    def backup(self, folder, *, checkpoint=False):
        # Titik crop lokal bergantung pada aset immutable di proyek ini.
        # Cadangan biasa tetap mandiri dan bisa dipindahkan ke drive lain.
        if checkpoint:
            need(Path(folder) == self.root, "Titik crop harus di proyek")
        dst = Path(folder) / (("Titik-Crop-" if checkpoint else "Cadangan-") + uid())
        with tempfile.TemporaryDirectory(dir=dst.parent) as staging:
            pending = Path(staging) / "Simpan"
            identity.private_dir(pending)
            self._snapshot(pending, checkpoint)
            pending.rename(dst)
        return dst.name

    def _snapshot(self, dst, checkpoint):
        with contextlib.closing(sqlite3.connect(dst / "studio.sqlite")) as db:
            self.db.backup(db)
        files = {"studio.sqlite": digest((dst / "studio.sqlite").read_bytes())}
        for (h,) in self.q(
            "select h from asset union select h from inbox union select h from capture union select h from transfer"
        ):
            rel = "foto/" + h
            if not checkpoint:
                write(dst / rel, self.original(h))
            files[rel] = h
        for key, kind, h in self.q(
            "select id,kind,sha from artifact where id in (select active from employee)"
        ):
            need(kind in ("front", "board"), "Jenis hasil tidak dikenal")
            if checkpoint:
                files[f"hasil/{key}/{kind}.pdf"] = h
                continue
            path = self.out(key, kind)
            if path.is_file():
                data = path.read_bytes()
                if digest(data) == h:
                    rel = f"hasil/{key}/{kind}.pdf"
                    write(dst / rel, data)
                    files[rel] = h
        if checkpoint:
            files = {"crop_v1": files}
        write(dst / "manifest.json", json.dumps(files).encode())

    def export_plan(self, mode, selection):
        need(not self.sim, "Ekspor simulasi dilarang")
        need(
            mode in ("all", "changed", "selected")
            and isinstance(selection, list)
            and all(isinstance(n, str) for n in selection),
            "Cakupan ekspor tidak valid",
        )
        records = list(
            self.q(
                "select nik,active,proof,exported,state from employee left join job on active=id order by nik"
            )
        )
        chosen = [
            (n, k)
            for n, k, p, e, s in records
            if s == "Siap cetak"
            and (
                mode == "all"
                or (mode == "changed" and not e)
                or (mode == "selected" and n in selection)
            )
            and self.intact(k, p)
        ]
        return chosen, len(records)

    def package_plan(self, mode, selection):
        chosen, total = self.export_plan(mode, selection)
        rows = []
        versions = {layout.revision(self, k) for _, k in chosen}
        need(len(versions) <= 1, "Pilih kru dengan satu versi template untuk ZIP")
        for version in versions:
            spec = layout.load(self, version)
            if spec:
                for asset in layout.assets(spec):
                    layout.media(self, asset)
        for nik, k in chosen:
            record = self.q(
                "select r.d,j.proof from revision r join job j on j.id=r.id where r.id=? and r.n=?",
                (k, self.owner(nik)),
            ).fetchone()
            need(record, "Identitas revisi berbeda")
            d, proof = map(json.loads, record)
            need(d[0] == nik, "NIK revisi berbeda")
            validate(d)
            rows.append(
                package.Entry(
                    nik,
                    d[1],
                    d[2],
                    (self.out(k, "front"), self.out(k, "board")),
                    tuple(proof),
                )
            )
        snapshot = digest(json.dumps([total, chosen, [r.proof for r in rows]]).encode())
        return (
            chosen,
            rows,
            dict(
                count=len(chosen),
                total=total,
                snapshot=snapshot,
                estimates=package.estimates(rows),
            ),
        )

    def export(
        self,
        folder,
        mode,
        selection,
        partial,
        control=None,
        expected=None,
        outputs=package.DEFAULT_OUTPUTS,
        snapshot=None,
    ):
        selected = package.checked(outputs)
        chosen, rows, plan = self.package_plan(mode, selection)
        need(
            (expected is None or expected == len(chosen))
            and (snapshot is None or snapshot == plan["snapshot"]),
            "Hasil berubah. Periksa jumlah dan pilihan kembali.",
        )

        def progress(count):
            if control:
                need(not (control / "cancel").exists(), "Pembuatan ZIP dibatalkan")
                write(control / "progress", str(count).encode())

        need(
            chosen and (len(chosen) == plan["total"] or partial is True),
            "Tidak ada hasil siap atau konfirmasi paket parsial diperlukan",
        )
        root = Path(folder)
        sizes = plan["estimates"]
        estimate = sum(sizes[k] for k in selected)
        # PDF gabungan memakai ruang sementara di volume yang sama.
        scratch = sum(sizes[k] for k in package.COLLECTIONS if k in selected)
        need(
            shutil.disk_usage(root).free > (estimate + scratch) * 1.2 + 1_000_000,
            "Ruang disk tidak cukup. Kurangi isi ZIP atau pilih drive lain.",
        )
        dest = root / ("Cetak-" + uid() + ".zip")
        manifest = dest.with_suffix(".json")
        with tempfile.TemporaryDirectory(dir=root) as work:
            tmp = Path(work) / "vendor.part"
            progress(0)
            spec = layout.load(self, layout.revision(self, chosen[0][1]))
            if spec and (
                "dupleks" in selected
                or any(k.startswith("belakang-") for k in selected)
            ):
                if "dupleks" in selected:
                    front, back = (spec["pages"][side] for side in ("front", "back"))
                    need(
                        all(abs(front[v] - back[v]) < 0.01 for v in ("w", "h")),
                        "Ukuran dupleks berbeda",
                    )
                doc, ppi = layout.render(
                    self, spec, "back", "", [""] * 6, None, None, False, design
                )
                with doc:
                    need(ppi >= 300, "Resolusi belakang di bawah 300 ppi")
                    package.build_archive(
                        tmp,
                        rows,
                        selected,
                        progress,
                        doc.tobytes(deflate=True),
                        spec["pages"],
                    )
            elif spec:
                package.build_archive(
                    tmp, rows, selected, progress, pages=spec["pages"]
                )
            else:
                package.build_archive(tmp, rows, selected, progress)
            write(manifest, json.dumps(chosen).encode())
            try:
                os.replace(tmp, dest)
            except OSError:
                manifest.unlink(missing_ok=True)
                raise
        # Menyalin master statis saja tidak mengekspor revisi milik kru.
        if any(not k.startswith("belakang-") for k in selected):
            with self.db:
                self.db.executemany(
                    "update job set exported=1 where id=?", [(k,) for _, k in chosen]
                )
        return dest.name


def _restore_files(src, files, dst, checkpoint):
    for rel, h in files.items():
        need(
            rel == "studio.sqlite"
            or re.fullmatch(
                r"foto/[a-f0-9]{64}|hasil/[a-f0-9]{32}/(front|board)\.pdf", rel
            ),
            "Manifest tidak valid",
        )
        shared = checkpoint and rel != "studio.sqlite"
        path = safe(src.parent if shared else src, rel)
        cached = shared and rel.startswith("hasil/")
        if cached and not path.is_file():
            continue
        b = path.read_bytes()
        if digest(b) != h:
            need(cached, "Checksum cadangan salah")
            continue  # PDF dapat dirender ulang. Foto asli wajib cocok.
        write(dst / rel, b)


def restore(src, parent):
    src = Path(src).resolve()
    manifest = json.loads(safe(src, "manifest.json").read_text())
    checkpoint = isinstance(manifest, dict) and set(manifest) == {"crop_v1"}
    if checkpoint:
        need(
            re.fullmatch("Titik-Crop-[a-f0-9]{32}", src.name)
            and (src.parent / "studio.sqlite").is_file(),
            "Pilih titik crop di dalam proyek asal",
        )
    files = manifest["crop_v1"] if checkpoint else manifest
    need(isinstance(files, dict) and "studio.sqlite" in files, "Cadangan tidak lengkap")
    dst = Path(parent) / ("Pulih-" + uid())
    with tempfile.TemporaryDirectory(dir=dst.parent) as staging:
        pending = Path(staging) / "Pulih"
        identity.private_dir(pending)
        _restore_files(src, files, pending, checkpoint)
        pending.rename(dst)
    if identity.version(dst) in (2, 3):
        dst = identity.migrate(dst)
    p = Project(dst)
    for (h,) in p.q(
        "select h from asset union select h from inbox union select h from capture union select h from transfer"
    ):
        p.original(h)
    return p


class Worker:
    p = None
    camera = None

    def stop(self):
        if self.camera:
            self.camera.close()
            self.camera = None

    def call(self, op, a):
        p = self.p
        result = None
        if op == "aiSmoke":
            return framing.smoke()
        if op == "info":
            version = sdk_package.runtime_status(BRIDGE.parent / "runtime")
            return dict(
                formats=FORMATS,
                canon=BRIDGE.is_file(),
                edsdk=version == sdk_package.VERSION,
                sdkVersion=version,
                impact=IMPACT.exists(),
            )
        if op in ("importSdk", "detect"):
            need(
                not self.camera and not (p and (p.active or p.watch)),
                "Selesaikan sesi atau pemantauan dahulu.",
            )
            if op == "detect":
                return detect(a.get("backend", "auto"))
            need(BRIDGE.is_file(), "Bridge memerlukan paket Windows lengkap.")
            sdk_package.install(a["file"], BRIDGE.parent / "runtime")
            return self.call("info", {})
        if op == "checkCamera":
            need(
                not self.camera and not (p and (p.active or p.watch)),
                "Selesaikan sesi dan hentikan pantauan folder dahulu.",
            )
            # Uji Live View tetap fisik. Simulator hanya atas permintaan di latihan.
            sim = a.get("simulator") is True
            need(not sim or (p and p.sim), "Uji simulator hanya untuk proyek latihan.")
            with contextlib.closing(Camera(sim, a.get("backend", "usb"))) as diagnostic:
                fps = diagnostic.measure_fps()
                frame = diagnostic.latest()
                return dict(
                    model=diagnostic.model,
                    frame=frame,
                    fps=fps,
                    frameBytes=len(frame) * 3 // 4 - frame.count("="),
                    battery=diagnostic.battery,
                )
        if op == "format":
            need(a["format"] in FORMATS, "Format tidak dikenal")
            write(Path(a["file"]), (HERE / "formats" / a["format"]).read_bytes())
            return
        if op in ("create", "open", "restore"):
            need(not p or not p.active, "Selesaikan sesi sebelum berpindah proyek")
            if p and op == "open" and Path(a["folder"]).resolve() == p.root:
                return dict(root=str(p.root), state=p.state())
            if op == "open" and identity.version(a["folder"]) in (2, 3):
                if not a.get("consent"):
                    return dict(migration=identity.migrate(a["folder"], True))
                a["folder"] = identity.migrate(a["folder"])
            new_project = (
                restore(a["source"], a["folder"])
                if op == "restore"
                else Project(
                    a["folder"],
                    a["name"].strip() if op == "create" else "",
                    a.get("sim", False),
                )
            )
            self.stop()
            if p:
                p.close()
            self.p = new_project
            return dict(root=str(new_project.root), state=new_project.state())
        need(p, "Buka proyek dahulu")
        if op == "production":
            need(p.sim, "Gunakan proyek simulasi sebagai sumber daftar kru")
            destination = Path(a["folder"]).resolve()
            need(
                not destination.is_relative_to(p.root),
                "Pilih folder di luar proyek simulasi",
            )
            crew = [
                json.loads(row[0]) for row in p.q("select d from employee order by nik")
            ]
            for d in crew:
                validate(d)
            real = Project(destination, p.name + " • Kamera", False)
            try:
                with real.db:
                    real.db.executemany(
                        "insert into employee(n,d,nik) values(?,?,?)",
                        [(identity.uuid(), json.dumps(d), d[0]) for d in crew],
                    )
                self.stop()
                if p.active:
                    p.finish()
            except Exception:
                real.close()
                raise
            p.close()
            self.p = real
            return dict(root=str(real.root), state=real.state())
        if op in (
            "library",
            "importArt",
            "readLayout",
            "importLayout",
            "exportLayout",
            "saveLayout",
            "layoutPreview",
            "applyLayout",
        ):
            result = layout.command(p, op, a, design)
        elif op == "aiPreview":
            need(p.previewed and p.previewed[0] == a["token"], "Perbarui pratinjau")
            _, index, c, _ = p.previewed
            result = p.auto_preview(index, c)
        elif op in ("aiSettings", "aiAnalyze", "aiCompare", "aiApply", "aiUndo"):
            need(not self.camera, "Tutup kamera dahulu")
            result = autocenter.command(p, op, a)
        elif op == "select":
            result = p.select(a["n"], a["retake"], a.get("review") is True)
        elif op == "revision":
            result = p.revision(a["id"])
        elif op == "edit":
            need(not p.active, "Selesaikan sesi")
            d = a["d"]
            validate(d)
            if a.get("original"):
                n = p.owner(a["original"])
                need(
                    n
                    and n == a.get("uid")
                    and p.get(a["original"])[0] == a.get("before"),
                    "Kru berubah. Pilih ulang.",
                )
                result = corrections.apply(
                    p, corrections.plan(p, {n: d}, validate), "Sunting", validate
                )
            else:
                need(not p.owner(d[0]), "NIK sudah ada")
                p.approve(d)
        elif op in ("sheet", "recap"):
            corrections.excel(p, a["file"], op == "recap")
        elif op == "portrait":
            row = p.q(
                "select h from employee join revision on active=id where employee.n=? and revision.n=employee.n",
                (a["uid"],),
            ).fetchone()
            result = thumb(p.original(row[0]), 240) if row else ""
        elif op == "reviewChanges":
            p.pending_changes = None
            p.issues = []
            lines = {}
            try:
                edits = corrections.read(p, a["file"], lines)
                changes = corrections.plan(p, edits, validate, lines)
            except ValueError as err:
                if not p.issues:
                    p.issues = [dict(line="—", reason=str(err))]
                if a.get("report"):
                    return dict(result=dict(issues=p.issues, rows=[]))
                raise
            token = uid()
            p.pending_changes = (token, changes)
            result = dict(
                token=token,
                same=len(edits) - len(changes),
                rows=[
                    dict(uid=n, old=item[0], new=d, line=lines[n])
                    for n, (item, d) in changes.items()
                ],
            )
        elif op == "applyChanges":
            pending = getattr(p, "pending_changes", None)
            need(pending and pending[0] == a["token"], "Tinjau ulang")
            result = corrections.apply(p, pending[1], "Excel", validate)
        elif op == "issues":
            need(getattr(p, "issues", None), "Validasi dahulu")
            corrections.issues(p, a["file"])
        elif op == "history":
            result = corrections.history(p)
        elif op == "undo":
            result = corrections.undo(p, a["batch"], a.get("uid"), validate)
        elif op == "originals":
            need(
                not p.sim and a.get("confirmed") is True and not p.active,
                "Konfirmasi privasi foto produksi",
            )
            dst = Path(a["folder"]) / ("Foto-Asli-" + uid() + ".zip")
            with tempfile.TemporaryDirectory(dir=dst.parent) as temp:
                tmp = Path(temp) / "foto.zip"
                with zipfile.ZipFile(tmp, "x") as archive:
                    for nik, h in p.q(
                        "select nik,h from employee e join revision r on e.active=r.id and e.n=r.n"
                    ):
                        if a["mode"] == "selected" and nik not in a["selection"]:
                            continue
                        data = p.original(h)
                        with Image.open(
                            io.BytesIO(data), formats=["JPEG", "PNG"]
                        ) as im:
                            im.verify()
                            archive.writestr(
                                nik + (".png" if im.format == "PNG" else ".jpg"), data
                            )
                    need(archive.namelist(), "Tidak ada foto")
                tmp.rename(dst)
            result = dst.name
        elif op == "manual":
            result = p.candidate(photo(Path(a["file"])), trigger="afterImport")
        elif op == "preview":
            result = p.preview(a["index"], a["crop"])
        elif op == "finish":
            p.finish(a.get("token"))
            self.stop()
        elif op == "watch":
            self.stop()
            p.monitor(a.get("folder"))
        elif op == "inbox":
            need(
                p.q("select 1 from inbox where h=?", (a["h"],)).fetchone(),
                "Foto tidak tersedia",
            )
            result = p.candidate(p.original(a["h"]), trigger="afterImport")
        elif op == "scan":
            p.scan()
            return dict(
                inbox=[h for (h,) in p.q("select h from inbox order by at desc")],
                pending=len(p.pending),
                broken=len(p.broken),
            )
        elif op == "adjust":
            need(p.active and self.camera, "Sambungkan kamera dahulu")
            return self.camera.adjust(a.get("action"), a.get("value"))
        elif op == "connect":
            need(not self.camera and not p.watch, "Putuskan koneksi aktif dahulu.")
            p.monitor(None)
            need(p.active, "Pilih kru sebelum membuka kamera")
            self.camera = Camera(
                p.sim, a.get("backend", "usb"), a.get("autofocus", True)
            )
            return dict(result=self.camera.model, settings=self.camera.settings())
        elif op == "stop":
            self.stop()
        elif op in ("capture", "frame"):
            try:
                need(self.camera, "Sambungkan kamera")
                if op == "frame":
                    return self.camera.latest()
                need(p.active, "Pilih kru")
                result = p.candidate(
                    self.camera.capture(p.session), trigger="afterCapture"
                )
            except Exception:
                self.stop()
                raise
        elif op == "inspect":
            result = p.inspect(a["file"], a.get("folder"))
        elif op == "process":
            need(not p.active, "Selesaikan sesi dahulu")
            p.process(20)
            result = [dict(done=i["done"], error=i["error"]) for i in p.batch]
        elif op == "corrections":
            out = io.StringIO()
            w = csv.writer(out)
            w.writerow(["Baris", "NIK", "Koreksi"])
            for i in p.batch:
                if i["error"]:
                    w.writerow([i["line"], "'" + i["n"], "'" + i["error"]])
            write(Path(a["file"]), out.getvalue().encode("utf-8-sig"))
        elif op == "tick":
            if not p.tick():
                return None
        elif op == "pause":
            p.paused = not p.paused
        elif op == "retry":
            with p.db:
                p.q(
                    "update job set state='Antre' where state not in ('Siap cetak','Simulasi')"
                )
        elif op == "backup":
            result = p.backup(a["folder"])
        elif op == "plan":
            _, _, result = p.package_plan(a["mode"], a["selection"])
        elif op == "export":
            need(
                type(a.get("expected")) is int and isinstance(a.get("snapshot"), str),
                "Periksa isi ZIP kembali.",
            )
            result = p.export(
                a["folder"],
                a["mode"],
                a["selection"],
                a["partial"],
                Path(a["control"]),
                a["expected"],
                outputs=a.get("outputs"),
                snapshot=a["snapshot"],
            )
        else:
            raise ValueError("Perintah tidak dikenal")
        return dict(state=p.state(), result=result)


if __name__ == "__main__":
    if "--sim" in sys.argv:
        simulator(Path(sys.argv[-1]))
    else:
        worker = Worker()
        try:
            for line in sys.stdin.buffer:
                try:
                    req = json.loads(line)
                    answer = dict(value=worker.call(req["op"], req["a"]))
                except Exception as e:
                    answer = dict(
                        error=str(e)
                        if isinstance(e, ValueError)
                        else "Periksa berkas, izin folder, kunci proyek dan ruang disk ("
                        + type(e).__name__
                        + ")"
                    )
                print(json.dumps(answer), flush=True)
        finally:
            worker.stop()
