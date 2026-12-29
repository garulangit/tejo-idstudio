"""Penyimpanan satu kegiatan. Semua penulis melalui transaksi Studio."""

import hashlib
import json
import os
import re
import shutil
import sqlite3
import threading
import uuid
from contextlib import closing, contextmanager
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

from renderer import render as rr

BASE = Path(__file__).resolve().parents[1]
FOLDERS = [
    "DB",
    "Incoming",
    "Originals",
    "Selected",
    "Processed",
    "Quarantine",
    "Production",
    "Exports",
    "Backups",
    "Logs",
]


def uid():
    return uuid.uuid4().hex


def now():
    return datetime.now(UTC).isoformat()


def day():
    return datetime.now(timezone(timedelta(hours=7))).date().isoformat()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checksum(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False)


def require(condition, msg="Data berubah. Muat ulang dan periksa kembali."):
    if not condition:
        raise ValueError(msg)


def safe(name):
    require(
        isinstance(name, str)
        and re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9 _.-]{0,63}", name)
        and not name.endswith((" ", "."))
        and not re.fullmatch(
            r"CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9]", name.split(".")[0].rstrip(), re.IGNORECASE
        ),
        "Nama atau NIK tidak aman untuk Windows.",
    )
    return name


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix("." + uid() + ".part")
    with tmp.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    require(checksum(tmp) == digest(data), "Gagal memverifikasi salinan.")
    os.replace(tmp, path)


def local_root(path):
    candidate = Path(path).absolute()
    require(
        not candidate.is_symlink() and not candidate.is_junction(),
        "Folder tertaut tidak diizinkan.",
    )
    return candidate.resolve()


def probe(path):
    require(
        not path.is_symlink() and not path.is_junction(),
        "Gunakan folder lokal tanpa tautan.",
    )
    path.mkdir(parents=True, exist_ok=True)
    test = path / (uid() + ".tmp")
    atomic(test, b"TJ")
    test.unlink()
    return shutil.disk_usage(path).free


class Lock:
    def __init__(self, path):
        self.file = path.open("a+b")
        try:
            self.file.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self.file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.file.close()
            raise ValueError("Studio sudah dibuka. Kembali ke jendela aktif.") from None

    def close(self):
        self.file.close()


def check_db(db):
    require(
        db.execute("pragma integrity_check").fetchone()[0] == "ok"
        and not db.execute("pragma foreign_key_check").fetchone(),
        "Basis data rusak. Pulihkan cadangan.",
    )


def migrate(db, root):
    version = db.execute("pragma user_version").fetchone()[0]
    require(version <= 2, "Perbarui aplikasi sebelum membuka kegiatan.")
    if version == 0:
        if db.execute("select 1 from sqlite_master where type='table'").fetchone():
            with closing(sqlite3.connect(root / "Backups" / f"{uid()}.db")) as old:
                db.backup(old)
        db.executescript(
            (BASE / "tools/schema.sql").read_text(encoding="utf8")
            + """
  BEGIN IMMEDIATE;
  CREATE TABLE settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
  CREATE TABLE requests(id TEXT PRIMARY KEY,result TEXT);
  CREATE TABLE templates(id INTEGER PRIMARY KEY,data TEXT NOT NULL,created TEXT NOT NULL);
  CREATE TABLE imports(id TEXT PRIMARY KEY,content TEXT,created TEXT,applied TEXT);
  CREATE TABLE transfers(id TEXT PRIMARY KEY REFERENCES capture,filename TEXT,signature TEXT,attempts INTEGER DEFAULT 0);
  CREATE TABLE reviews(session_id TEXT PRIMARY KEY,capture_id TEXT,payload TEXT,token TEXT);
  CREATE TABLE tasks(id TEXT PRIMARY KEY,kind TEXT,state TEXT,payload TEXT,result TEXT,created TEXT);
  CREATE TABLE inventory(path TEXT PRIMARY KEY,sha256 TEXT);
  PRAGMA user_version=1;
  COMMIT;"""
        )

    if version == 1:
        from .backup import backup

        backup(root, root / "Backups", uid())
    if version < 2:
        db.executescript("""
        BEGIN IMMEDIATE;
        CREATE TABLE drafts(sid TEXT PRIMARY KEY REFERENCES session, capture_id TEXT REFERENCES capture, crops TEXT, pinned INTEGER, revision INTEGER);
        CREATE TABLE shipped(job_id TEXT REFERENCES job, task_id TEXT REFERENCES tasks, sha TEXT, PRIMARY KEY(job_id,task_id));
        CREATE UNIQUE INDEX one_open ON session((1)) WHERE closed_utc IS NULL;
        CREATE INDEX job_approval ON job(approval_id);
        INSERT OR IGNORE INTO shipped
        SELECT j.id,t.id,'' FROM tasks t JOIN json_each(t.payload,'$.rows') r
        JOIN job j ON j.approval_id=json_extract(r.value,'$.approval') AND j.input_hash=json_extract(r.value,'$.input')
        WHERE t.kind='export' AND t.state='ready';
        CREATE INDEX crew_days ON attendance(employee_id,day);
        PRAGMA user_version=2;
        COMMIT;""")


class Store:
    def __init__(self, root, demo):
        self.root = local_root(root)
        require(
            not self.root.resolve().is_relative_to(BASE)
            and self.root.parent != self.root
            and not str(self.root).startswith(("//", "\\\\")),
            "Pilih lokasi lokal di luar aplikasi.",
        )
        probe(self.root)
        self.guard = Lock(self.root / ".studio.lock")
        self.mutex = threading.RLock()
        self.demo = demo
        try:
            for f in FOLDERS:
                probe(self.root / f)
            self.db = sqlite3.connect(
                self.root / "DB/studio.db",
                check_same_thread=False,
                isolation_level=None,
            )
            self.db.row_factory = sqlite3.Row
            self.db.executescript(
                "pragma foreign_keys=on;pragma journal_mode=WAL;pragma synchronous=FULL;"
            )
            check_db(self.db)
            migrate(self.db, self.root)
            self.db.execute(
                "create unique index if not exists effective on approval(json_extract(identity_json,'$.id')) where revoked_utc is null"
            )
            with self.tx():
                self.db.execute("insert or ignore into settings values('demo',?)", (str(demo),))
                require(
                    self.setting("demo") == str(demo),
                    "Simulasi dan produksi wajib terpisah.",
                )
                if not self.one("select id from templates"):
                    self.db.execute("insert into templates values(1,?,?)", (canonical(rr.M), now()))
                self.db.execute(
                    "update session set state='interrupted',revision=revision+1 where state in ('active','draining','review')"
                )
                self.db.execute("update job set state='queued' where state='working'")
                self.db.execute("update tasks set state='paused' where state='working'")
        except BaseException:
            self.close()
            raise

    def close(self):
        if hasattr(self, "db"):
            self.db.close()
        self.guard.close()

    @contextmanager
    def tx(self):
        with self.mutex:
            self.db.execute("begin immediate")
            try:
                yield
                self.db.commit()
            except BaseException:
                self.db.rollback()
                raise

    def rows(self, sql, *args):
        return [dict(r) for r in self.db.execute(sql, args)]

    def one(self, sql, *args):
        row = self.db.execute(sql, args).fetchone()
        return dict(row) if row else {}

    def setting(self, key, default=""):
        return self.one("select value from settings where key=?", key).get("value", default)

    def log(self, kind, id, event, detail=""):
        self.db.execute(
            "insert into event_log(at_utc,entity,entity_id,event,detail) values(?,?,?,?,?)",
            (now(), kind, id, event, detail),
        )

    def preflight(self):
        for spec in rr.M["templates"].values():
            rr.source(spec)
        for f in rr.M["fonts"].values():
            rr.fontdata(str(rr.ROOT / (f["file"] or f["preview_alternative"])))
        return {
            "free": min(probe(self.root / f) for f in FOLDERS),
            "templates": 3,
            "board": rr.M["templates"]["board"]["sha256"],
            "incoming": str(self.root / "Incoming"),
            "backup": str(self.root / "Backups"),
        }

    def sequence(self):
        with self.mutex:
            return self.one("select coalesce(max(seq),0) n from event_log")["n"]

    def state(self):
        return {
            "project": self.root.name,
            "demo": self.demo,
            "day": day(),
            "seq": self.one("select coalesce(max(seq),0) n from event_log")["n"],
        }
