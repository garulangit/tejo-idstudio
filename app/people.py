import base64
import json
import zipfile
from collections import Counter
from io import BytesIO

from openpyxl import load_workbook

from .core import canonical, day, now, require, safe, uid

FIELDS = ["nik", "name", "position", "operator", "division", "print_name"]
HEADERS = ["NIK", "Nama", "Jabatan", "Operator", "Divisi", "Nama Cetak"]


def validate(person):
    p = {k: person.get(k) or "" for k in FIELDS}
    require(
        all(
            isinstance(v, str) and len(v) <= 160 and all(ord(c) >= 32 for c in v)
            for v in p.values()
        ),
        "Isi sebagai teks biasa (maks. 160 karakter).",
    )
    require(
        all(p[k].strip() for k in FIELDS[:4]),
        "Lengkapi NIK, nama, jabatan dan operator.",
    )
    p["nik"] = safe(p["nik"].strip())
    require(not p["nik"].upper().startswith("ID "), "Masukkan NIK tanpa awalan ID.")
    return p


class People:
    def roster(self):
        return self.rows(
            """select e.*,a.id aid,a.queue_no,a.arrived_utc,a.state,ap.approved_utc,
   (select day from session ss join attendance aa on aa.id=ss.attendance_id where ss.id=ap.session_id) photo_day,
   exists(select 1 from shipped where job_id=j.id) shipped,
   case when j.kind like 'board:%' then cast(substr(j.kind,7) as integer) else json_extract(ap.identity_json,'$.template') end board_version,
   j.state output,j.id job,j.error_code,ap.id approval,
   case when ap.id is not null and (json_extract(ap.identity_json,'$.revision')!=e.revision
    or exists(select 1 from attendance r join settings st on st.key='retake_'||r.id where r.employee_id=e.id)
    or (case when j.kind like 'board:%' then cast(substr(j.kind,7) as integer) else json_extract(ap.identity_json,'$.template') end not in
   ((select max(id) from templates),coalesce((select cast(value as integer) from settings where key='previous_board'),-1)))) then 1 else 0 end stale
   from employee e left join attendance a on e.id=a.employee_id and day=?
   left join approval ap on json_extract(ap.identity_json,'$.id')=e.id and ap.revoked_utc is null
   left join job j on j.rowid=(select max(rowid) from job where approval_id=ap.id)
   order by a.queue_no is null,a.queue_no,e.nik""",
            day(),
        )

    def history(self, id):
        return self.rows(
            "select * from event_log where entity='employee' and entity_id=? order by seq desc",
            str(id),
        )

    def save(self, person):
        p = validate(person)
        old = self.one("select * from employee where nik=?", p["nik"])
        active = int(bool(person.get("active", True)))
        if old:
            require(
                old["id"] == person.get("id")
                and old["revision"] == person.get("revision")
                and old["nik"] == p["nik"],
                "NIK bentrok atau revisi berubah. Tinjau ulang.",
            )
            if all((old[k] or "") == p[k] for k in FIELDS) and old["active"] == active:
                return old["id"]
            require(
                not self.one(
                    "select s.id from session s join attendance a on s.attendance_id=a.id where employee_id=? and s.closed_utc is null",
                    old["id"],
                ),
                "Akhiri sesi sebelum koreksi.",
            )
            self.db.execute(
                "update employee set name=?,position=?,operator=?,division=?,print_name=?,active=?,revision=revision+1 where id=?",
                (*list(p.values())[1:], active, old["id"]),
            )
            id = old["id"]
            if not active:
                self.db.execute(
                    "update attendance set state='skipped' where employee_id=? and state in ('called','waiting','retake') and day=?",
                    (id, day()),
                )
        else:
            require(not person.get("id"), "NIK tidak dapat diganti.")
            id = self.db.execute(
                "insert into employee(nik,name,position,operator,division,print_name,active) values(?,?,?,?,?,?,?)",
                (*p.values(), active),
            ).lastrowid
        self.log(
            "employee",
            id,
            "Koreksi" if old else "Terdaftar",
            canonical(dict(p, active=active)),
        )
        return id

    def preview_import(self, file):
        try:
            data = BytesIO(base64.b64decode(file, validate=True))
            with zipfile.ZipFile(data) as z:
                require(sum(i.file_size for i in z.infolist()) < 32_000_000)
            book = load_workbook(data, read_only=True, keep_links=False)
            try:
                sheet = book["Karyawan"]
                require((sheet.max_row or 0) <= 10001 and (sheet.max_column or 0) <= 32)
                rows = sheet.iter_rows(max_col=6, max_row=sheet.max_row or 10001)
                head = [c.value for c in next(rows)]
                require(
                    head[:4] == HEADERS[:4]
                    and all(not h or h == HEADERS[i] for i, h in enumerate(head))
                )
                report = []
                for n, row in enumerate(rows, 2):
                    if all(c.value in ("", None) for c in row):
                        continue
                    item = {"line": n}
                    try:
                        require(
                            all(c.data_type not in ("f", "e") for c in row),
                            "Rumus atau galat Excel.",
                        )
                        p = validate(
                            {k: c.value for k, c, h in zip(FIELDS, row, head, strict=True) if h}
                        )
                        old = self.one("select * from employee where nik=?", p["nik"])
                        require(
                            not old or old["nik"] == p["nik"],
                            "Kapitalisasi NIK bentrok.",
                        )
                        item.update(
                            person={**old, **p},
                            changes={k: old[k] for k in FIELDS if old and (old[k] or "") != p[k]},
                            existing=bool(old),
                        )
                    except ValueError as e:
                        item["error"] = str(e)
                    report.append(item)
            finally:
                book.close()
        except Exception as e:
            raise ValueError("Periksa tab Karyawan, ukuran dan header template Excel.") from e
        counts = Counter(r["person"]["nik"].lower() for r in report if "person" in r)
        for r in report:
            if "person" in r and counts[r["person"]["nik"].lower()] > 1:
                r["error"] = "NIK ganda"
        id = uid()
        self.db.execute("insert into imports values(?,?,?,null)", (id, canonical(report), now()))
        return {"id": id, "rows": report}

    def commit_import(self, id):
        batch = self.one("select * from imports where id=?", id)
        require(batch)
        rows = [r for r in json.loads(batch["content"]) if "error" not in r]
        require(rows, "Tidak ada data valid.")
        if not batch["applied"]:
            for row in rows:
                self.save(row["person"])
            self.db.execute("update imports set applied=? where id=?", (now(), id))
            self.log("import", id, "Impor", str(len(rows)))
        return len(rows)

    def arrive(self, id, revision, date, begin=False):
        require(
            day() == date
            and self.one(
                "select id from employee where id=? and revision=? and active=1", id, revision
            ),
            "Hari atau identitas berubah.",
        )
        self.checkin([id])
        ticket = self.one("select * from attendance where employee_id=? and day=?", id, date)
        if begin:
            require(not self.session(), "Selesaikan kru aktif dahulu.")
            self.queue(ticket["id"], "called")
            self.start(ticket["id"], revision)
        return ticket["queue_no"]

    def checkin(self, ids):
        today = day()
        n = self.one("select coalesce(max(queue_no),0) n from attendance where day=?", today)["n"]
        for id in ids:
            require(
                self.one("select id from employee where id=? and active=1", id),
                "Karyawan tidak aktif.",
            )
            if self.one("select id from attendance where employee_id=? and day=?", id, today):
                continue
            n += 1
            self.db.execute(
                "insert into attendance(employee_id,day,queue_no,arrived_utc) values(?,?,?,?)",
                (id, today, n, now()),
            )
            self.log("employee", id, "Hadir", str(n))

    def queue(self, id, state):
        require(state in ("called", "skipped"))
        if state == "called":
            require(
                not self.one(
                    "select id from attendance where day=? and state='called' and id!=?",
                    day(),
                    id,
                ),
                "Selesaikan panggilan sebelumnya.",
            )
        require(
            self.db.execute(
                "update attendance set state=? where id=? and day=? and state in ('waiting','called','skipped','retake') and employee_id in (select id from employee where active=1)",
                (state, id, day()),
            ).rowcount
        )
        self.log("attendance", id, state)
