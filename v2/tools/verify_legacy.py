"""Jalankan dengan PYTHONPATH=. sesudah legacy_fixture.py pada basis 2.4."""

import hashlib
import json
import shutil
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import corrections
import identity
from studio import Project, restore, validate

root = Path(sys.argv[1])
gold = json.loads((root / "manifest.json").read_text())
old = next(x for x in root.glob("TJ-*") if identity.version(x) == 2)
backup = next(
    x for x in root.glob("Cadangan-*") if not x.name.startswith("Cadangan-2.4")
)
with tempfile.TemporaryDirectory() as folder:
    base = Path(folder)
    src = base / "Lama"
    shutil.copytree(old, src)
    target = base / "Lama-v2.5"

    def blocked():
        try:
            identity.migrate(src)
        except (ValueError, sqlite3.Error, OSError):
            assert not target.exists()
        else:
            raise AssertionError("Migrasi seharusnya gagal")

    with closing(sqlite3.connect(src / "lock.sqlite")) as lock:
        lock.execute("begin exclusive")
        blocked()
    path = src / "foto" / gold["000000"][0]
    data = path.read_bytes()
    path.unlink()
    blocked()
    path.write_bytes(data)
    with patch("identity.shutil.copytree", side_effect=OSError("Disk penuh")):
        blocked()
    with patch("identity.os.rename", side_effect=OSError("Terputus")):
        blocked()
    with closing(sqlite3.connect(src / "studio.sqlite")) as db:
        db.execute("update project set name='WAL'")
        db.commit()
        assert (src / "studio.sqlite-wal").exists()
        assert identity.migrate(src) == target
    assert identity.version(src) == 2
    with closing(Project(target)) as p:
        assert p.name == "WAL"
    with closing(restore(backup, base)) as restored:
        alternate = restored.root
    for project in [target, alternate]:
        with closing(Project(project)) as p:
            ids = dict(p.q("select nik,n from employee"))
            assert len(set(ids.values())) == len(ids) == 12
            assert p.state()["present"] == 10
            for nik, hashes in gold.items():
                n = ids[nik]
                assert [
                    h
                    for (h,) in p.q(
                        "select h from revision where n=? order by rowid", (n,)
                    )
                ] == hashes
                for h in hashes:
                    assert hashlib.sha256(p.original(h)).hexdigest() == h
                assert bool(p.get(nik)[1]) == bool(hashes)
            before = list(p.q("select n,h,c from revision order by rowid"))
            edits = {
                ids[a]: [b, *p.get(a)[0][1:]]
                for a, b in [("000000", "000001"), ("000001", "000000")]
            }
            corrections.apply(p, corrections.plan(p, edits, validate), "Uji", validate)
            assert list(p.q("select n,h,c from revision order by rowid"))[-2:] == [
                before[1],
                before[2],
            ]
            for _ in range(10):
                state = p.tick()
                assert state == "Simulasi", state
            assert p.tick() is None
            assert p.q(
                "select count(*) from artifact join employee on active=id"
            ).fetchone() == (20,)
            saved = corrections.records(p)
            dest = base / p.backup(base)
        for app in [Project(project), restore(dest, base)]:
            with closing(app):
                assert corrections.records(app) == saved
                identity.check(app.q)
        print(
            "PASS 12 UID, 11 hash, 10 foto, 2 kosong, swap, 20 PDF simulasi, buka ulang dan restore",
            flush=True,
        )
