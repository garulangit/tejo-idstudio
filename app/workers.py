import json
import multiprocessing
import os
import re
import sqlite3
import threading
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO

from openpyxl import Workbook

from .backup import backup, restore
from .core import atomic, canonical, now, require, safe, uid
from .export import package, snapshot
from .production import render_job


class Tasks:
    def schedule(self, kind, options=None):
        require(kind in ("backup", "export", "restore"))
        payload = options or {}
        if kind == "export":
            args = dict(payload)
            expected = args.pop("expected", None)
            fresh = args.pop("fresh", False)
            payload = snapshot(self, **args)
            jobs = {r["job"] for r in payload["rows"]}
            if expected is not None:
                require(set(expected) == jobs, "Versi hasil berubah. Periksa ulang pilihan.")
            if fresh:
                require(
                    not any(self.one("select 1 from shipped where job_id=?", job) for job in jobs),
                    "Versi ini sudah diekspor.",
                )
                for pending in self.rows(
                    "select payload from tasks where kind='export' and state in ('queued','working','paused')"
                ):
                    require(
                        not jobs.intersection(
                            row.get("job") for row in json.loads(pending["payload"])["rows"]
                        ),
                        "Sebagian hasil masih dalam antrean ekspor.",
                    )
        if kind == "restore":
            require(
                re.fullmatch("[a-f0-9]{32}.zip", payload["file"])
                and payload["file"] in self.archives()
            )
            safe(payload["name"])
        id = uid()
        self.db.execute(
            "insert into tasks values(?,?,'queued',?,null,?)",
            (id, kind, canonical(payload), now()),
        )
        self.log("task", id, "Dijadwalkan")
        return id

    def archives(self):
        return sorted(
            [
                p.name
                for p in self.destination.glob("*.zip")
                if not p.is_symlink() and re.fullmatch(r"[a-f0-9]{32}\.zip", p.name)
            ],
            key=lambda n: (self.destination / n).stat().st_mtime,
            reverse=True,
        )

    def task_state(self):
        tasks = self.rows(
            "select id,kind,state,result,created from tasks order by rowid desc limit 20"
        )
        for task in tasks:
            if task["state"] == "working" and task["kind"] == "export":
                p = self.workdir(task["id"]) / "progress"
                if p.is_file():
                    task["progress"] = p.read_text()
        return {
            "tasks": tasks,
            "archives": self.archives(),
            "lastBackup": self.one(
                "select created from tasks where kind='backup' and state='ready' order by rowid desc limit 1"
            ).get("created"),
            "interval": int(self.setting("interval", 0)),
            "destination": str(self.destination),
            "inventory": self.one("select count(*) n from inventory")["n"],
        }

    def workdir(self, id):
        return self.root / ("QA" if self.demo else "Exports") / ("." + id)

    def control(self, id, action):
        task = self.one("select * from tasks where id=?", id)
        require(task and re.fullmatch("[a-f0-9]{32}", id))
        pause = self.workdir(id) / "pause"
        if action == "pause":
            require(task["kind"] == "export" and task["state"] in ("working", "queued"))
            if task["state"] == "working":
                atomic(pause, b"1")
            else:
                self.db.execute("update tasks set state='paused' where id=?", (id,))
        else:
            require(action == "resume" and task["state"] in ("paused", "failed"))
            pause.unlink(missing_ok=True)
            self.db.execute("update tasks set state='queued',result=null where id=?", (id,))
        self.log("task", id, action)

    def interval(self, minutes):
        require(minutes in (0, 15, 30, 60, 120))
        self.db.execute("insert or replace into settings values('interval',?)", (str(minutes),))
        self.next_backup = time.monotonic() + minutes * 60
        self.log("settings", 0, "Interval")

    def recap(self):
        book = Workbook()
        sheet = book.active
        sheet.title = "Internal"
        sheet.append(
            [
                "NIK",
                "Nama",
                "Jabatan",
                "Operator",
                "Tanggal WIB",
                "Antrean",
                "Hadir UTC",
                "Status",
            ]
        )
        for row in self.db.execute(
            "select nik,name,position,operator,day,queue_no,arrived_utc,state from employee e left join attendance a on e.id=a.employee_id order by day,queue_no"
        ):
            sheet.append(list(row))
            for cell in sheet[sheet.max_row]:
                if isinstance(cell.value, str):
                    cell.data_type = "s"
        f = BytesIO()
        book.save(f)
        path = self.root / "Processed" / ("Rekap-" + uid() + ".xlsx")
        atomic(path, f.getvalue())
        return str(path)

    def folder(self, incoming=False):
        require(os.name == "nt", "Gunakan pengelola berkas lokal.")
        os.startfile(str(self.inbox if incoming else self.root))

    def run_task(self, pool):
        with self.tx():
            if self.setting("interval", "0") != "0" and time.monotonic() >= self.next_backup:
                self.schedule("backup")
                self.next_backup = time.monotonic() + 60 * int(self.setting("interval"))
            t = self.one("select * from tasks where state='queued' order by rowid limit 1")
            if not t:
                return False
            id = t["id"]
            self.db.execute("update tasks set state='working' where id=?", (id,))
            self.log("task", id, "Mulai")
        data = json.loads(t["payload"])
        try:
            if t["kind"] == "backup":
                result = backup(self.root, self.destination, id)
            elif t["kind"] == "restore":
                require(data["file"] in self.archives())
                dest = self.root.parent / (
                    ("Uji - " if self.demo else "Kru - ") + safe(data["name"])
                )
                counts = restore(self.destination / data["file"], dest, self.demo)
                result = f"{dest.name} · {counts['employee']} kru, {counts['attendance']} hadir, {counts['capture']} foto, {counts['approval']} versi. Buka ulang aplikasi."
            else:
                require(data["demo"] == self.demo)
                result = pool.submit(package, self.root, id, data).result()
                sha = (self.workdir(id).with_name(id) / "SHA256.txt").read_text()
            state = "ready"
        except InterruptedError:
            state, result = "paused", "Ditunda. Hasil sebelumnya aman."
        except (
            OSError,
            ValueError,
            TypeError,
            KeyError,
            RuntimeError,
            sqlite3.Error,
            zipfile.BadZipFile,
        ) as e:
            state, result = (
                "failed",
                str(e)
                if isinstance(e, ValueError)
                else "Periksa izin, ruang dan integritas berkas.",
            )
        with self.tx():
            self.db.execute("update tasks set state=?,result=? where id=?", (state, result, id))
            if state == "ready" and t["kind"] == "export":
                self.db.executemany(
                    "insert or ignore into shipped values(?,?,?)",
                    [(r["job"], id, sha) for r in data["rows"] if "job" in r],
                )
            self.log("task", id, state)
        return True

    def start_worker(self):
        self.next_backup = time.monotonic() + 60 * int(self.setting("interval", 0))
        self.worker = threading.Thread(target=self.run_worker, daemon=True)
        self.worker.start()

    def run_worker(self):
        with ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn")) as pool:
            while not self.stop.is_set():
                if self.run_task(pool):
                    continue
                work = self.claim()
                if not work:
                    self.stop.wait(0.4)
                    continue
                try:
                    result = pool.submit(render_job, work).result()
                except (OSError, ValueError, TypeError, KeyError, RuntimeError) as error:
                    self.finish(work["id"], error=error)
                else:
                    self.finish(work["id"], result)
