"""Identitas skema 3. Kolom relasi n menyimpan UUID, nik hanya label."""

import hashlib
import json
import os
import re
import shutil
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from uuid import uuid4


def require(ok, message):
    if not ok:
        raise ValueError(message)


def private_dir(path):
    # Python Windows membuat DACL terlindung untuk 0700. Tolak penyimpanan
    # yang tidak mendukung ACL, sebelum menulis data ke folder baru.
    if os.name == "nt":
        import ctypes
        import sys

        require(sys.version_info >= (3, 12, 4), "Gunakan runtime Windows terbaru")
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        volume = ctypes.create_unicode_buffer(32768)
        flags = ctypes.c_ulong()
        require(
            kernel.GetVolumePathNameW(str(path.parent), volume, len(volume))
            and kernel.GetVolumeInformationW(
                volume, None, 0, None, None, ctypes.byref(flags), None, 0
            )
            and flags.value & 8,  # FILE_PERSISTENT_ACLS
            "Gunakan drive dengan izin privat (NTFS)",
        )
    path.mkdir(mode=0o700)


def uuid():
    return str(uuid4())


def check(q):
    require(
        q("pragma integrity_check").fetchall() == [("ok",)]
        and not q("pragma foreign_key_check").fetchall(),
        "Integritas proyek gagal",
    )
    for n, d, active, owner, snapshot in q(
        "select e.n,e.d,e.active,r.n,r.d from employee e left join revision r on e.active=r.id"
    ):
        require(
            not active or (n == owner and json.loads(d) == json.loads(snapshot)),
            "Pemilik revisi tidak cocok",
        )


def upgrade(db):
    q = db.execute
    with db:
        q("begin immediate")
        q("pragma defer_foreign_keys=on")
        check(q)
        q("alter table employee add column nik text collate nocase")
        q("create unique index by_nik on employee(nik)")
        q("create table identity(project text primary key)")
        q("insert into identity values(?)", (uuid(),))
        q("create table snapshots(id text primary key, data text)")
        q(
            "create table changes(batch text,n text references employee,source text,before text,after text,at text default current_timestamp,primary key(batch,n))"
        )
        q(
            "create temp table mapping(old text primary key collate nocase,new text unique)"
        )
        for n, d in q("select n,d from employee").fetchall():
            require(json.loads(d)[0] == n, "NIK lama tidak konsisten")
            q("insert into mapping values(?,?)", (n, uuid()))
        for table in (
            "asset",
            "attendance",
            "session",
            "revision",
            "audit",
            "import_row",
        ):
            q(
                f"update {table} set n=(select new from mapping where old={table}.n) where n in (select old from mapping)"
            )
        q("update employee set nik=n,n=(select new from mapping where old=employee.n)")
        q("drop table mapping")
        q("create index revision_owner on revision(n)")
        q("pragma user_version=3")
        check(q)


def version(root):
    root = Path(root).resolve()
    require(
        not re.fullmatch("Titik-Crop-[a-f0-9]{32}", root.name),
        "Gunakan Pulihkan cadangan untuk titik crop",
    )
    file = root / "studio.sqlite"
    require(file.is_file() and not file.is_symlink(), "Pilih proyek TJ")
    with closing(sqlite3.connect(file.as_uri() + "?mode=ro", uri=True)) as db:
        return db.execute("pragma user_version").fetchone()[0]


def migrate(root, preview=False):
    root = Path(root).resolve()
    import layout

    old = version(root)
    require(old in (2, 3), "Skema bukan versi 2.4 atau 2.5")
    with (
        closing(sqlite3.connect(root / "lock.sqlite", timeout=0)) as lock,
        closing(sqlite3.connect(root / "studio.sqlite", timeout=0)) as db,
    ):
        lock.execute("begin exclusive")
        db.execute("pragma trusted_schema=off")
        db.execute("pragma foreign_keys=on")
        db.execute("begin")
        check(db.execute)
        hashes = {
            h
            for (h,) in db.execute(
                "select h from asset union select h from inbox union select h from capture union select h from transfer"
            )
        }
        size = 0
        for path in root.rglob("*"):
            require(
                not path.is_symlink() and not path.is_junction(),
                "Tautan folder tidak didukung",
            )
            size += path.stat().st_size
        required = size * 2 + 16777216
        dest = root.with_name(root.name + "-v2.6")
        require(not dest.exists(), "Salinan sudah ada. Buka folder " + str(dest))
        if preview:
            return dict(
                count=db.execute("select count(*) from employee").fetchone()[0],
                photos=len(hashes),
                dest=str(dest),
                mb=required // 1048576 + 1,
            )
        require(shutil.disk_usage(root.parent).free >= required, "Ruang tidak cukup")
        with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
            backup = Path(tmp) / "Cadangan"
            stage = Path(tmp) / "Kerja"
            private_dir(backup)
            for f in root.iterdir():
                if (
                    f.name.startswith(("studio.sqlite", "lock.sqlite"))
                    or f.name == "manifest.json"
                ):
                    continue
                if f.is_dir():
                    shutil.copytree(f, backup / f.name)
                else:
                    shutil.copy2(f, backup / f.name)
            with closing(sqlite3.connect(backup / "studio.sqlite")) as target:
                db.backup(target)
            files = {
                "studio.sqlite": hashlib.sha256(
                    (backup / "studio.sqlite").read_bytes()
                ).hexdigest()
            }
            for h in hashes:
                require(re.fullmatch("[a-f0-9]{64}", h), "Hash salah")
                rel = "foto/" + h
                require(
                    hashlib.sha256((backup / rel).read_bytes()).hexdigest() == h,
                    "Foto berubah",
                )
                files[rel] = h
            (backup / "manifest.json").write_text(json.dumps(files))
            private_dir(stage)
            shutil.copytree(
                backup,
                stage,
                ignore=lambda folder, names: (
                    ["manifest.json"] if Path(folder) == backup else []
                ),
                dirs_exist_ok=True,
            )
            with closing(sqlite3.connect(stage / "studio.sqlite")) as target:
                target.execute("pragma trusted_schema=off")
                target.execute("pragma foreign_keys=on")
                if old == 2:
                    upgrade(target)
                layout.schema(target)
            for h in hashes:
                require(
                    hashlib.sha256((stage / "foto" / h).read_bytes()).hexdigest() == h,
                    "Salinan rusak",
                )
            os.rename(backup, root.parent / (f"Cadangan-2.{old + 2}-" + uuid()))
            os.rename(stage, dest)
            return dest
