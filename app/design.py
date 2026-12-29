"""Kalibrasi berversi dan masukan render immutable."""

import base64
import copy
import json
import math
import os
import time
from io import BytesIO
from pathlib import Path

from PIL import Image

from renderer import render as rr
from tools.simulate import chart

from .capture import decode
from .core import canonical, checksum, digest, now, require, uid

KINDS = ("front", "board")
DEFAULT = {"x": 0.5, "y": 0.5, "zoom": 1, "rotation": 0, "white": False}
IMPACT = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/impact.ttf"
ENGINE = "TJ1-" + rr.pdf.VersionBind + "-" + Image.__version__


def fonts(demo):
    files = [rr.ROOT / f["file"] for f in rr.M["fonts"].values() if f["file"]]
    if not demo:
        require(
            IMPACT.is_file() and rr.fontdata(str(IMPACT))[0]["name"].getDebugName(6) == "Impact",
            "Impact reguler wajib untuk produksi. Pasang font berlisensi lalu buka ulang.",
        )
    files.append(rr.ROOT / rr.M["fonts"]["impact"]["preview_alternative"] if demo else IMPACT)
    return [checksum(p) for p in files]


def suggest(data):
    import cv2
    import numpy as np

    img, _ = decode(data)
    low = img.width < 450 or img.height < 609
    img.thumbnail((680, 680))
    gray = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2GRAY)
    classifier = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    faces = classifier.detectMultiScale(gray, 1.1, 5, minSize=(42, 42))
    crop = DEFAULT.copy()
    warn = []
    if low:
        warn.append("Resolusi rendah")
    if cv2.Laplacian(gray, cv2.CV_64F).var() < 75:
        warn.append("Periksa ketajaman")
    if len(faces) != 1:
        warn.append("Tinjau manual · " + str(len(faces)) + " wajah terdeteksi")
    else:
        x, y, w, h = map(int, faces[0])
        height = min(img.height, img.width / 0.737)
        zoom = max(1, min(5, height / (h * 2.25)))
        gap = lambda val: float(max(0, min(1, val)))
        crop.update(
            zoom=zoom,
            x=gap(
                (x + w / 2 - height * 0.737 / zoom / 2) / max(1, img.width - height * 0.737 / zoom)
            ),
            y=gap((y - h * 0.46) / max(1, img.height - height / zoom)),
        )
    return {"crop": crop, "warn": warn}


def crop_image(data, opt, photo, screen=False):
    img, _ = decode(data)
    require(
        set(opt) == set(DEFAULT)
        and 0 <= opt["x"] <= 1
        and 0 <= opt["y"] <= 1
        and 1 <= opt["zoom"] <= 5
        and opt["rotation"] in (0, 90, 180, 270),
        "Crop tidak valid.",
    )
    img = img.rotate(-opt["rotation"], expand=True)
    w, h = photo["inner"][2:]
    ppi = min(img.width * 72 / w, img.height * 72 / h) / opt["zoom"]
    width, height = round(ppi * w / 72), round(ppi * h / 72)
    x = round((img.width - width) * opt["x"])
    y = round((img.height - height) * opt["y"])
    require(min(width, height) > 8, "Resolusi tidak cukup.")
    img = img.crop((x, y, x + width, y + height))
    if opt["white"]:
        import cv2
        import numpy as np

        small = img.copy()
        small.thumbnail((600, 600))
        a = np.asarray(small)
        mask = np.zeros(a.shape[:2], np.uint8)
        cv2.setNumThreads(1)
        cv2.setRNGSeed(7)
        cv2.grabCut(
            a,
            mask,
            (2, 2, small.width - 4, small.height - 4),
            None,
            None,
            4,
            cv2.GC_INIT_WITH_RECT,
        )
        img = Image.composite(
            img,
            Image.new("RGB", img.size, "white"),
            Image.fromarray((mask % 2) * 255).resize(img.size),
        )
    buf = BytesIO()
    # Preview uses the same crop and reports original PPI. Print pixels are unchanged.
    if screen:
        img.thumbnail((round(w * 240 / 72), round(h * 240 / 72)), Image.Resampling.LANCZOS)
    img.save(buf, "PNG", compress_level=1 if screen else 6)
    buf.seek(0)
    return buf, round(ppi, 1)


def render_one(payload, data, kind, screen=False):
    p = payload["identity"]
    require(
        digest(data) == p["sha"] and p["engine"] == ENGINE and fonts(p["demo"]) == p["fonts"],
        "Sumber atau versi renderer berubah.",
    )
    mapping = payload["mapping"]
    pic, ppi = crop_image(data, payload["crops"][kind], mapping["templates"][kind]["photo"], screen)
    values = dict(p, name=p["print_name"] or p["name"])
    doc = rr.render(
        kind,
        values,
        pic,
        preview=p["demo"],
        simulation=p["demo"],
        mapping=mapping,
        impact=IMPACT,
    )
    return doc, ppi


def previews(payload, data):
    result = {}
    for k in KINDS:
        doc, ppi = render_one(payload, data, k, screen=True)
        with doc:
            buf = doc[0].get_pixmap(dpi=125).tobytes("jpg", jpg_quality=94)
            result[k] = {
                "image": "data:image/jpeg;base64," + base64.b64encode(buf).decode(),
                "ppi": ppi,
            }
    return result


def calibrated(settings):
    m = copy.deepcopy(rr.M)
    if settings["templates"]["board"]["sha256"] == rr.LEGACY_BOARD["sha256"]:
        m["templates"]["board"] = copy.deepcopy(rr.LEGACY_BOARD)
    for kind in KINDS:
        t = m["templates"][kind]
        src = settings["templates"][kind]

        def numeric(d, k, lo, hi):
            x = d[k]
            require(
                isinstance(x, (float, int)) and math.isfinite(x) and lo <= x <= hi,
                "Kalibrasi di luar batas halaman.",
            )
            return x

        def box(values, t=t):
            w, h = t["size_pt"]
            require(
                len(values) == 4
                and all(isinstance(x, (int, float)) and math.isfinite(x) for x in values)
                and min(values) >= 0
                and min(values[2:]) > 3
                and values[0] + values[2] <= w
                and values[1] + values[3] <= h,
                "Bidang di luar halaman.",
            )
            return values

        photo = t["photo"]
        photo["inner"] = box(src["photo"]["inner"])
        if photo["draw_frame"]:
            stroke = photo["stroke_pt"] = numeric(src["photo"], "stroke_pt", 0.1, 12)
            x, y, w, h = photo["inner"]
            photo["frame_centerline"] = box(
                [x - stroke / 2, y - stroke / 2, w + stroke, h + stroke]
            )
        for field, edit in zip(t["fields"], src["fields"], strict=True):
            field["safe_box"] = box(edit["safe_box"])
            for k in ("size_pt", "center_x", "baseline_y"):
                field[k] = numeric(edit, k, 0.01, 550)
            require(
                edit["font_key"]
                in (["impact"] if kind == "board" else ["poppins_bold", "poppins_regular"])
            )
            field["font_key"] = edit["font_key"]
            require(len(edit["cmyk"]) == 4)
            field["cmyk"] = [numeric(edit["cmyk"], i, 0, 1) for i in range(4)]
    return m


class Design:
    def template(self, version=None):
        t = self.one(
            "select * from templates where id=coalesce(?,(select max(id) from templates))",
            version,
        )
        require(t)
        return {"version": t["id"], "mapping": json.loads(t["data"])}

    def calibrate(self, mapping, version, name, save=False):
        require(self.template()["version"] == version)
        data = chart(1)
        m = calibrated(mapping)
        p = {
            "name": name,
            "print_name": "",
            "nik": "000001",
            "position": "PRAMUDI",
            "demo": True,
            "engine": ENGINE,
            "sha": digest(data),
            "fonts": fonts(True),
        }
        result = previews(
            {"identity": p, "crops": dict.fromkeys(KINDS, DEFAULT), "mapping": m}, data
        )
        if save:
            require(not self.session(), "Selesaikan sesi dahulu.")
            self.db.execute(
                "insert into templates(data,created) values(?,?)", (canonical(m), now())
            )
            self.db.execute("delete from settings where key='previous_board'")
            self.log("template", version + 1, "Kalibrasi")
        return result

    def upgrade_board(self, version):
        t = self.template()
        require(not self.session() and version == t["version"])
        m = t["mapping"]
        require(m["templates"]["board"]["sha256"] == rr.LEGACY_BOARD["sha256"])
        m["templates"]["board"] = rr.M["templates"]["board"]
        self.db.execute("insert into templates(data,created) values(?,?)", (canonical(m), now()))
        self.db.execute(
            "insert or replace into settings values('previous_board',?)", (str(version),)
        )
        self.log("template", version + 1, "Board 1.1 untuk pekerjaan baru")

    def board_revision(self, job, token=None):
        r = self.one(
            """select a.*,j.id jid from approval a join job j on a.id=j.approval_id
         where j.id=? and j.state='ready' and a.revoked_utc is null and
         j.rowid=(select max(rowid) from job where approval_id=a.id)""",
            job,
        )
        require(r and not self.session(), "Selesaikan sesi dan periksa hasil terbaru.")
        p = json.loads(r["identity_json"])
        t = self.template()
        require(
            self.one(
                "select id from employee where id=? and revision=? and active=1",
                p["id"],
                p["revision"],
            )
        )
        require(
            self.template(p["template"])["mapping"]["templates"]["front"]
            == t["mapping"]["templates"]["front"],
            "Kalibrasi kartu berubah. Tinjau kedua desain.",
        )
        p["template"] = t["version"]
        payload = {"identity": p, "crops": json.loads(r["crops_json"]), "mapping": t["mapping"]}
        fingerprint = digest(canonical(payload).encode())
        key = "proof_" + job
        if not token:
            doc, _ = render_one(payload, self.source(r["capture_id"]), "board")
            with doc:
                image = base64.b64encode(doc[0].get_pixmap(dpi=125).tobytes("png")).decode()
            nonce = uid()
            self.db.execute(
                "insert or replace into settings values(?,?)", (key, nonce + fingerprint)
            )
            return {
                "image": "data:image/png;base64," + image,
                "token": nonce,
                "version": t["version"],
            }
        require(self.setting(key) == token + fingerprint)
        self.source(r["capture_id"])
        self.db.execute("delete from settings where key=?", (key,))
        new = uid()
        self.db.execute(
            "insert into job(id,approval_id,input_hash,kind,state) values(?,?,?,?,'queued')",
            (new, r["id"], fingerprint, "board:" + str(t["version"]) + ":" + new),
        )
        self.log("employee", p["id"], "Revisi Board v" + str(t["version"]), new)
        return new

    def suggest(self, id):
        return suggest(self.source(id))

    def payload(self, sid, id, crops):
        s = self.session()
        require(s.get("id") == sid and s["state"] in ("active", "review"))
        require(not self.conflict(sid), "Periksa karantina sesi ini dahulu.")
        require(
            self.one(
                "select id from capture where id=? and session_id=? and state='candidate'",
                id,
                sid,
            ),
            "Foto tidak cocok dengan sesi.",
        )
        require(
            not self.one("select id from capture where state='pending'"),
            "Tunggu transfer selesai.",
        )
        p = self.one("select * from employee where id=? and active=1", s["employee_id"])
        require(
            p and p["operator"].strip().upper() == "AMI",
            "Template penerbit hanya untuk AMI.",
        )
        t = self.template()
        data = self.source(id)
        p.update(
            template=t["version"],
            demo=self.demo,
            engine=ENGINE,
            sha=digest(data),
            fonts=fonts(self.demo),
            session_revision=s["revision"],
        )
        require(set(crops) == set(KINDS))
        return {"identity": p, "crops": crops, "mapping": t["mapping"]}, data

    def preview(self, sid, id, crops, revision=None, version=None):
        if revision is not None:
            self.scan()
            d = self.one("select * from drafts where sid=?", sid)
            require(
                self.session().get("revision") == revision
                and d.get("revision") == version
                and d["capture_id"] == id
                and json.loads(d["crops"]) == crops
            )
        payload, data = self.payload(sid, id, crops)
        result = previews(payload, data)
        token = uid()
        self.db.execute(
            "insert or replace into reviews values(?,?,?,?)",
            (sid, id, canonical(payload), token),
        )
        return dict(result, token=token)

    def approve(self, sid, id, token, nik, confirmed, revision=None):
        self.scan()
        r = self.one(
            "select * from reviews where session_id=? and capture_id=? and token=?",
            sid,
            id,
            token,
        )
        require(r and confirmed is True, "Tinjau ulang foto dan kedua desain.")
        payload, _data = self.payload(sid, id, json.loads(r["payload"])["crops"])
        p = payload["identity"]
        require(
            p["nik"] == nik and canonical(payload) == r["payload"],
            "Identitas atau desain berubah.",
        )
        s = self.session()
        if s["state"] == "active":
            require(
                revision == s["revision"]
                and not self.problem
                and time.monotonic() - self.quiet >= 1,
                "Tunggu transfer selesai, lalu periksa foto kembali.",
            )
            self.db.execute("update session set state='review' where id=?", (sid,))
            self.db.execute(
                "update attendance set state='review' where id=?", (s["attendance_id"],)
            )
        self.scan()
        require(not self.one("select id from capture where state='pending'"))
        require(
            self.one(
                "select id from attendance where id=? and state='review'",
                s["attendance_id"],
            )
        )
        aid = uid()
        job = uid()
        self.db.execute("update capture set state='confirmed' where id=?", (id,))
        self.db.execute(
            "update approval set revoked_utc=? where revoked_utc is null and json_extract(identity_json,'$.id')=?",
            (now(), p["id"]),
        )
        self.db.execute(
            "insert into approval values(?,?,?,?,?,?,?,null)",
            (
                aid,
                sid,
                id,
                canonical(p),
                canonical(payload["crops"]),
                digest(canonical(payload["mapping"]).encode()),
                now(),
            ),
        )
        self.db.execute(
            "insert into job(id,approval_id,input_hash,kind,state) values(?,?,?,'pair','queued')",
            (job, aid, digest(r["payload"].encode())),
        )
        self.db.execute("update attendance set state='done' where id=?", (s["attendance_id"],))
        self.db.execute("update session set state='approved',closed_utc=? where id=?", (now(), sid))
        self.db.execute(
            "delete from settings where key in (select 'retake_'||id from attendance where employee_id=?)",
            (p["id"],),
        )
        self.log("approval", aid, "Disetujui", job)
        return job

    def retake(self, id, reason):
        require(
            reason.strip() and not self.session(),
            "Berikan alasan dan selesaikan sesi sebelumnya.",
        )
        self.checkin([id])
        from .core import day

        a = self.one("select id from attendance where employee_id=? and day=?", id, day())
        self.db.execute("update attendance set state='retake' where id=?", (a["id"],))
        self.db.execute(
            "insert or replace into settings values(?,?)",
            ("retake_" + str(a["id"]), reason),
        )
        self.log("employee", id, "Foto ulang", reason)
