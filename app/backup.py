"""Snapshot SQLite dan file immutable. Restore tidak pernah menimpa kegiatan."""

import json
import os
import re
import shutil
import sqlite3
import stat
import zipfile
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from .core import BASE, canonical, check_db, checksum, require, uid
from .production import EXT, KINDS

NEW = {"renderer/board-v11.json", "renderer/Templates/IDBoard-v11.pdf"}
ASSETS = ["renderer/mapping.json", "renderer/board-v11.json"] + [
    p.relative_to(BASE).as_posix()
    for p in (BASE / "renderer/Templates").rglob("*")
    if p.is_file() and p.suffix in (".pdf", ".ttf", ".txt")
]
DB = "DB/studio.db"


def references(db):
    for id, path, sha in db.execute(
        "select id,original_rel,sha256 from capture where original_rel is not null"
    ):
        require(
            re.fullmatch("[0-9a-f]{32}", id)
            and path in ("Originals/" + id + ".jpg", "Quarantine/" + id + ".jpg"),
            "Referensi JPEG rusak.",
        )
        yield path, sha
    for path, hashes in db.execute("select path_rel,file_sha256 from job where state='ready'"):
        require(re.fullmatch("Production/[a-f0-9]{32}", path))
        files = json.loads(hashes)
        for k in KINDS:
            for ext in EXT:
                name = k + "." + ext
                yield path + "/" + name, files[name]


def inspect(db):
    check_db(db)
    require(
        db.execute("pragma user_version").fetchone()[0] in (1, 2),
        "Versi skema tidak didukung.",
    )
    require(
        not db.execute("""select ap.id from approval ap join session s on s.id=ap.session_id join attendance a on a.id=s.attendance_id
 join capture c on c.id=ap.capture_id where s.state!='approved' or c.state!='confirmed' or c.session_id!=s.id
 or json_extract(ap.identity_json,'$.id') is not a.employee_id or json_extract(ap.identity_json,'$.sha') is not c.sha256""").fetchone(),
        "Persetujuan tidak konsisten.",
    )
    return {
        t: db.execute("select count(*) from " + t).fetchone()[0]
        for t in ("employee", "attendance", "capture", "approval", "job")
    }


def backup(root, destination, id):
    root = Path(root).resolve()
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    final = destination / (id + ".zip")
    require(not final.exists(), "Nama cadangan sudah digunakan.")
    with TemporaryDirectory(dir=destination) as tmp:
        tmp = Path(tmp)
        dbfile = tmp / "snapshot.db"
        with (
            closing(sqlite3.connect(root / DB)) as src,
            closing(sqlite3.connect(dbfile)) as db,
        ):
            src.backup(db)
            counts = inspect(db)
            expected = dict(references(db))
            db.execute("pragma journal_mode=delete")
        files = {
            DB: dbfile,
            **{p: BASE / p for p in ASSETS},
            **{p: root / p for p in expected},
        }
        sizes = {p: f.stat().st_size for p, f in files.items()}
        require(
            shutil.disk_usage(tmp).free > sum(sizes.values()) + 1_000_000,
            "Ruang cadangan tidak cukup.",
        )
        sha = {}
        with zipfile.ZipFile(tmp / "backup.zip", "w", allowZip64=True) as archive:
            for p, f in files.items():
                require(not f.is_symlink() and f.resolve() == f.absolute())
                sha[p] = checksum(f)
                require(
                    p not in expected or sha[p] == expected[p],
                    "Hash arsip sumber berubah.",
                )
                archive.write(f, p)
            archive.writestr(
                "manifest.json",
                canonical({"version": 1, "sha": sha, "sizes": sizes, "counts": counts}),
            )
        with zipfile.ZipFile(tmp / "backup.zip") as z:
            require(not z.testzip(), "CRC cadangan gagal.")
        os.replace(tmp / "backup.zip", final)
    return str(final)


def restore(archive, dest, demo):
    dest = Path(dest)
    require(not dest.exists(), "Pilih nama kegiatan baru.")
    stage = dest.parent / (".restore-" + uid())
    stage.mkdir()
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        require(
            len(names) == len({n.casefold() for n in names}) and "manifest.json" in names,
            "Daftar isi tidak sah.",
        )
        require(z.getinfo("manifest.json").file_size < 15_000_000)
        m = json.loads(z.read("manifest.json"))
        require(m["version"] == 1 and set(names) == set(m["sha"]) | {"manifest.json"})
        require(
            sum(i.file_size for i in z.infolist()) < shutil.disk_usage(stage).free,
            "Ruang pemulihan tidak cukup.",
        )
        for i in z.infolist():
            n = i.filename
            require(
                not stat.S_ISLNK(i.external_attr >> 16) and not i.is_dir(),
                "Tautan ditolak.",
            )
            if n == "manifest.json":
                continue
            require(
                n == DB
                or n in ASSETS
                or re.fullmatch(
                    r"(?:Originals|Quarantine)/[0-9a-f]{32}\.jpg|Production/[0-9a-f]{32}/(?:front|board)\.(?:jpg|png|pdf)",
                    n,
                ),
                "Jalur cadangan tidak sah.",
            )
            require(i.file_size == m["sizes"][n])
            path = stage / n
            path.parent.mkdir(exist_ok=True, parents=True)
            with z.open(i) as src, path.open("xb") as out:
                shutil.copyfileobj(src, out)
            require(checksum(path) == m["sha"][n], "Hash cadangan tidak cocok.")
            if n in ASSETS:
                require(checksum(BASE / n) == m["sha"][n], "Versi master berbeda.")
    require((stage / DB).exists())
    with closing(sqlite3.connect(stage / DB)) as db:
        db.execute("pragma trusted_schema=off")
        counts = inspect(db)
        require(counts == m["counts"])
        require(
            db.execute("select value from settings where key='demo'").fetchone() == (str(demo),),
            "Mode kegiatan berbeda.",
        )
        refs = dict(references(db))
        require(
            set(m["sha"])
            == set(refs)
            | (
                set(ASSETS)
                - (
                    NEW
                    if db.execute("pragma user_version").fetchone()[0] == 1
                    and not NEW.intersection(names)
                    else set()
                )
            )
            | {DB}
            and all(m["sha"][p] == v for p, v in refs.items()),
            "Arsip tidak lengkap.",
        )
        db.execute("update tasks set state='paused' where state in ('queued','working')")
        db.execute("delete from settings where key='interval'")
        db.commit()
    require(not dest.exists())
    stage.rename(dest)
    return counts


def reconcile(s):
    # Inventory uncommitted writes; never adopt an unbound file as a new candidate.
    refs = dict(references(s.db))
    for folder in ("Originals", "Quarantine", "Production", "Exports", "QA"):
        for f in (s.root / folder).rglob("*"):
            if not f.is_file() or f.is_symlink():
                continue
            path = f.relative_to(s.root).as_posix()
            if path not in refs and not s.one("select path from inventory where path=?", path):
                s.db.execute("insert into inventory values(?,?)", (path, checksum(f)))
    for path, h in refs.items():
        f = s.root / path
        if not f.is_file() or f.is_symlink() or checksum(f) != h:
            if path.startswith("Production/"):
                s.db.execute(
                    "update job set state='failed',error_code='Hasil berubah. Render ulang.' where path_rel=?",
                    (path.rsplit("/", 1)[0],),
                )
            else:
                s.db.execute(
                    "update job set state='failed',error_code='Foto rusak. Pulihkan cadangan.' where approval_id in (select a.id from approval a join capture c on c.id=a.capture_id where c.original_rel=?)",
                    (path,),
                )
            s.log("inventory", 0, "Berkas hilang atau rusak")
