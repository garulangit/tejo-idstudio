"""Journal Incoming. Jangan ambil identitas dari nama atau urutan JPEG."""

import base64
import json
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from tools.simulate import chart

from .core import atomic, checksum, day, digest, now, require, uid

LIMIT = 48_000_000
RESCAN = "Ditemukan saat pemindaian ulang"


def decode(data):
    require(len(data) <= LIMIT, "JPEG melebihi 48 MB.")
    with Image.open(BytesIO(data), formats=["JPEG"]) as im:
        require(im.width * im.height <= 48_000_000, "Resolusi terlalu besar.")
        im.load()
        stamp = im.getexif().get_ifd(34665).get(36867)
        return ImageOps.exif_transpose(im).convert("RGB"), stamp


def signature(p):
    s = p.lstat()
    return f"{s.st_ino}-{s.st_mtime_ns}-{s.st_size}"


class Camera:
    def init_camera(self, live):
        self.stop = threading.Event()
        self.inbox = self.root / "Incoming"
        self.quiet = time.monotonic()
        self.testing_since = None
        self.problem = ""
        self.live = live
        self.stable = {}
        self.observer = None
        with self.tx():
            self.db.execute("update capture set reason='Transfer terputus' where state='pending'")
            self.scan("Berkas lama")
        if live:

            class Handler(FileSystemEventHandler):
                def on_any_event(_, event):
                    if not event.is_directory and event.event_type in (
                        "created",
                        "modified",
                        "moved",
                    ):
                        try:
                            with self.tx():
                                self.observe(Path(event.dest_path or event.src_path), "")
                        except (ValueError, OSError, sqlite3.Error):
                            self.problem = "Event terputus. Periksa Incoming."

            self.observer = Observer()
            self.observer.schedule(Handler(), str(self.inbox))
            self.observer.start()
            self.monitor = threading.Thread(target=self.watch, daemon=True)
            self.monitor.start()

    def watch(self):
        while not self.stop.wait(0.25):
            try:
                with self.tx():
                    self.tick()
                    if self.problem:
                        self.problem = ""
                        self.log("camera", 0, "Pulih")
            except (ValueError, OSError, sqlite3.Error):
                if not self.problem:
                    self.problem = "Periksa izin atau ruang Incoming."
                    with self.tx():
                        self.log("camera", 0, "Terputus")

    def session(self):
        return self.one("""select s.*,a.day ticket_day,a.employee_id,a.queue_no,e.nik,e.name,e.position,e.operator,e.revision employee_revision
  from session s join attendance a on a.id=s.attendance_id join employee e on e.id=a.employee_id where closed_utc is null""")

    def transfer_test(self, start):
        require(not self.session(), "Akhiri sesi lebih dulu.")
        self.scan()
        require(not self.one("select id from capture where state='pending'"))
        self.testing_since = now() if start else None
        self.log("camera", 0, "Uji transfer" if start else "Uji berakhir")

    def conflict(self, sid):
        return self.one(
            "select id,original_rel is not null available from capture where observed_session=? and state='quarantine' and reason not like 'Ditinjau · %' limit 1",
            sid,
        )

    def acknowledge(self, sid, nik, id):
        s = self.session()
        require(s.get("id") == sid and s["nik"] == nik and self.conflict(sid).get("id") == id)
        self.db.execute("update capture set reason='Ditinjau · '||reason where id=?", (id,))
        self.log("capture", id, "Tetap di karantina", sid)

    def draft(self, sid, id, revision, version, crops, pinned):
        s = self.session()
        require(
            s.get("id") == sid and s["revision"] == revision and s["state"] in ("active", "review")
        )
        require(
            self.one(
                "select id from capture where id=? and state='candidate' and session_id=?", id, sid
            )
        )
        prev = self.one("select * from drafts where sid=?", sid)
        require(prev.get("revision", 0) == version, "Pilihan berubah, muat ulang.")
        value = json.dumps(crops, allow_nan=False)
        require(len(value) < 2048)
        self.db.execute(
            "insert or replace into drafts values(?,?,?,?,?)",
            (sid, id, value, int(pinned), version + 1),
        )
        self.db.execute("delete from reviews where session_id=?", (sid,))
        return version + 1

    def camera_state(self):
        s = self.session()
        return {
            "session": s,
            "draft": self.one("select * from drafts where sid=?", s.get("id")),
            "conflict": self.conflict(s.get("id")),
            "quarantine": self.one("select count(*) n from capture where state='quarantine'")["n"],
            "testing": self.testing_since,
            "tested": bool(
                self.testing_since
                and self.one(
                    "select id from capture where seen_utc>=? and reason='Uji transfer' and original_rel is not null",
                    self.testing_since,
                )
            ),
            "watch": self.problem
            or (
                "Folder terpantau"
                if self.observer and self.observer.is_alive()
                else "Pemantauan nonaktif"
            ),
            "pending": self.one("select count(*) n from capture where state='pending'")["n"],
            "last": self.one("select max(seen_utc) t from capture")["t"],
            "shots": self.rows(
                "select id,state,seen_utc from capture where session_id=? and state in ('candidate','confirmed') order by rowid",
                s.get("id"),
            ),
        }

    def gallery(self):
        return self.rows("""select c.id,c.state,c.seen_utc,c.reason,c.original_rel is not null available,c.session_id,
   e.nik,e.name,ap.approved_utc,ap.revoked_utc from capture c left join session s on s.id=c.session_id
   left join attendance a on a.id=s.attendance_id left join employee e on e.id=a.employee_id
   left join approval ap on ap.capture_id=c.id order by c.rowid desc""")

    def scan(self, reason=RESCAN):
        require(
            self.inbox.resolve() == self.inbox and self.inbox.is_dir(),
            "Periksa folder Incoming.",
        )
        for p in self.inbox.iterdir():
            self.observe(p, reason)

    def observe(self, p, reason):
        if p.parent != self.inbox or p.suffix.lower() not in (".jpg", ".jpeg"):
            return
        try:
            sig = signature(p)
        except FileNotFoundError:
            return
        key = digest((p.name + "|" + sig).encode())
        # Pemindai dapat memperoleh mutex sebelum callback OS. Hanya konfirmasi
        # event yang sama selama pending dan tanpa melintasi batas sesi.
        seen = self.one(
            "select id,reason,state,observed_session from capture where source_key=?", key
        )
        if seen:
            if not reason and seen["state"] == "pending" and seen["reason"] == RESCAN:
                current = self.session()
                if current.get("state") == "active" and current["id"] == seen["observed_session"]:
                    self.db.execute("update capture set reason='' where id=?", (seen["id"],))
            return
        previous = self.one(
            "select t.id from transfers t join capture c on c.id=t.id where filename=? and state='pending'",
            p.name,
        )
        if previous:
            if not reason:
                self.db.execute(
                    """update capture set reason='' where id=? and reason=?
                and observed_session in (select id from session where state='active')""",
                    (previous["id"], RESCAN),
                )
            self.db.execute(
                "update transfers set signature=?,attempts=0 where id=?",
                (sig, previous["id"]),
            )
            self.db.execute("update capture set source_key=? where id=?", (key, previous["id"]))
        else:
            s = self.session()
            if not s or s["state"] != "active":
                reason = "Uji transfer" if self.testing_since else reason or "Di luar sesi aktif"
            elif time.time() - datetime.fromisoformat(s["opened_utc"]).timestamp() < 1.5:
                reason = "Jeda pengaman sesi"
            elif p.lstat().st_mtime < datetime.fromisoformat(s["opened_utc"]).timestamp() - 1:
                reason = "Waktu berkas mendahului sesi"
            id = self.journal(key, s, reason)
            self.db.execute(
                "insert into transfers(id,filename,signature) values(?,?,?)",
                (id, p.name, sig),
            )
        self.quiet = time.monotonic()

    def journal(self, key, s, reason):
        id = uid()
        self.db.execute(
            "insert into capture(id,observed_session,seen_utc,source_key,state,reason) values(?,?,?,?,'pending',?)",
            (id, s.get("id"), now(), key, reason),
        )
        if s:
            self.db.execute(
                "update session set revision=revision+1,state=case when state='review' then 'active' else state end where id=?",
                (s["id"],),
            )
            self.db.execute("delete from reviews where session_id=?", (s["id"],))
        self.log("capture", id, "Terdeteksi")
        return id

    def tick(self):
        self.scan()
        for r in self.rows("select * from transfers join capture using(id) where state='pending'"):
            id = r["id"]
            p = self.inbox / r["filename"]
            try:
                require(
                    p.parent == self.inbox
                    and not p.is_symlink()
                    and p.is_file()
                    and p.stat().st_size <= LIMIT,
                    "Berkas tidak aman",
                )
                sig = signature(p)
                old, n = self.stable.get(id, ("", 0))
                n = n + 1 if sig == old else 1
                self.stable[id] = (sig, n)
                if n < 3 or sig != r["signature"]:
                    continue
                data = p.read_bytes()
                require(sig == signature(p) and digest(data) == checksum(p))
                self.ingest(id, data)
            except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
                if r["attempts"] < 16:
                    self.db.execute("update transfers set attempts=attempts+1 where id=?", (id,))
                    continue
                self.db.execute(
                    "update capture set state='quarantine',reason='JPEG rusak, hilang atau terkunci' where id=?",
                    (id,),
                )
                self.log("capture", id, "Karantina")
            self.stable.pop(id, None)
        s = self.session()
        if (
            s.get("state") == "draining"
            and time.monotonic() - self.quiet >= 1
            and not self.one("select id from capture where state='pending'")
        ):
            self.db.execute("update session set state='review' where id=?", (s["id"],))
            self.db.execute(
                "update attendance set state='review' where id=?", (s["attendance_id"],)
            )
            self.log("session", s["id"], "Tinjau")

    def ingest(self, id, data):
        _, stamp = decode(data)
        r = self.one("select * from capture where id=? and state='pending'", id)
        s = self.session()
        sha = digest(data)
        reason = r["reason"]
        if not s or r["observed_session"] != s["id"] or s["state"] not in ("active", "draining"):
            reason = reason or "Sesi berubah"
        elif stamp:
            try:
                t = datetime.strptime(stamp, "%Y:%m:%d %H:%M:%S").replace(
                    tzinfo=timezone(timedelta(hours=7))
                )
                if (
                    t.timestamp() < datetime.fromisoformat(s["opened_utc"]).timestamp() - 1
                    or t.timestamp() > time.time() + 5
                ):
                    reason = "Periksa jam kamera"
            except (ValueError, TypeError):
                reason = "EXIF meragukan"
        if self.one("select id from capture where sha256=?", sha):
            reason = "Uji transfer" if reason == "Uji transfer" else "Duplikat. Periksa sesi asal."
        rel = ("Quarantine/" if reason else "Originals/") + id + ".jpg"
        atomic(self.root / rel, data)
        self.db.execute(
            "update capture set sha256=?,original_rel=?,state=?,session_id=?,reason=? where id=?",
            (
                sha,
                rel,
                "quarantine" if reason else "candidate",
                None if reason else s["id"],
                reason,
                id,
            ),
        )
        self.log("capture", id, "Karantina" if reason else "Kandidat")
        return id

    def source(self, id):
        r = self.one("select * from capture where id=?", id)
        require(
            r and r["original_rel"] in ("Originals/" + id + ".jpg", "Quarantine/" + id + ".jpg"),
            "Foto tidak ditemukan.",
        )
        require(
            (self.root / r["original_rel"]).resolve() == self.root / r["original_rel"],
            "Tautan pada arsip ditolak.",
        )
        data = (self.root / r["original_rel"]).read_bytes()
        require(r["sha256"] == digest(data), "Hash foto berubah. Pulihkan cadangan.")
        return data

    def thumb(self, id):
        img, _ = decode(self.source(id))
        img.thumbnail((560, 680))
        b = BytesIO()
        img.save(b, "JPEG", quality=86)
        return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()

    def active(self, sid, state="active"):
        s = self.session()
        require(
            s.get("id") == sid and s.get("state") == state,
            "Status sesi berubah. Cocokkan kembali identitas.",
        )
        return s

    def manual(self, sid, file=None):
        s = self.active(sid)
        require(file or self.demo, "Simulasi hanya di ruang uji.")
        data = (
            base64.b64decode(file, validate=True)
            if file
            else chart(self.one("select count(*) n from capture")["n"] + 1)
        )
        return self.ingest(self.journal(uid(), s, ""), data)

    def link(self, id, sid, nik):
        s = self.active(sid)
        require(s["nik"] == nik, "NIK tidak cocok.")
        self.source(id)
        require(
            self.db.execute(
                "update capture set state='candidate',session_id=? where id=? and state='quarantine' and reason!='Uji transfer'",
                (sid, id),
            ).rowcount
        )
        self.db.execute("update session set revision=revision+1 where id=?", (sid,))
        self.log("capture", id, "Taut manual", sid)

    def start(self, id, revision):
        require(not self.testing_since, "Akhiri uji transfer dahulu.")
        self.scan()
        require(
            not self.session() and not self.one("select id from capture where state='pending'"),
            "Selesaikan sesi atau transfer sebelumnya.",
        )
        p = self.one(
            "select e.* from attendance a join employee e on e.id=a.employee_id where a.id=? and day=? and state='called' and active=1",
            id,
            day(),
        )
        require(p and p["revision"] == revision)
        require(
            not self.one(
                "select id from approval where revoked_utc is null and json_extract(identity_json,'$.id')=?",
                p["id"],
            )
            or self.setting("retake_" + str(id)),
            "Pilih foto ulang disertai alasan melalui galeri.",
        )
        sid = uid()
        self.db.execute(
            "insert into session(id,attendance_id,state,opened_utc) values(?,?,'active',?)",
            (sid, id, now()),
        )
        self.db.execute("update attendance set state='shooting' where id=?", (id,))
        self.log("session", sid, "Mulai")
        return sid

    def session_action(self, sid, action):
        s = self.session()
        require(s and s["id"] == sid)
        if action == "drain":
            self.active(sid)
            self.scan()
            self.quiet = time.monotonic()
            state = "draining"
        elif action == "recover":
            require(s["state"] == "interrupted")
            self.scan()
            state = "draining"
            self.quiet = time.monotonic()
        elif action == "resume":
            require(s["state"] in ("interrupted", "review", "draining"))
            self.scan()
            self.db.execute("update session set opened_utc=? where id=?", (now(), sid))
            state = "active"
        else:
            require(action == "cancel")
            state = "cancelled"
        self.db.execute(
            "update session set state=?,revision=revision+1,closed_utc=? where id=?",
            (state, now() if action == "cancel" else None, sid),
        )
        self.db.execute(
            "update attendance set state=? where id=?",
            ("skipped" if action == "cancel" else "shooting", s["attendance_id"]),
        )
        self.log("session", sid, action)

    def reuse(self, id, sid, nik):
        s = self.active(sid)
        require(s["nik"] == nik, "NIK tidak cocok.")
        old = self.one(
            """select c.* from capture c join session prev on c.session_id=prev.id
         join attendance a on a.id=prev.attendance_id
         where c.id=? and a.employee_id=? and prev.closed_utc is not null
         and c.state in ('confirmed','candidate')""",
            id,
            s["employee_id"],
        )
        require(old, "Pilih foto dari sesi lama karyawan yang sama.")
        data = self.source(id)
        new = self.journal(uid(), s, "")
        path = "Originals/" + new + ".jpg"
        atomic(self.root / path, data)
        self.db.execute(
            "update capture set sha256=?,original_rel=?,session_id=?,state='candidate',reason='Salinan untuk revisi' where id=?",
            (old["sha256"], path, sid, new),
        )
        self.log("capture", new, "Salinan manual", id)
        return new
