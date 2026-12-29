"""Pekerja PDF terisolasi dan validasi hasil."""

import json
import os
from io import BytesIO
from pathlib import Path

from PIL import Image

from renderer import render as rr

from .core import atomic, canonical, digest, require, uid
from .design import KINDS, render_one

EXT = ("pdf", "jpg", "png")


def validate_page(page, p, kind):
    import unicodedata

    text = page.get_text()
    normalize = lambda x: unicodedata.normalize("NFC", x.strip()).upper()
    require(
        all(normalize(v) in text for v in [p["print_name"] or p["name"], p["position"]]),
        "Teks cetak tidak sesuai.",
    )
    if kind == "front":
        require("ID " + p["nik"] in text, "NIK berbeda.")
    require(("SIMULASI - BUKAN UNTUK CETAK" in text) == p["demo"], "Mode cetak salah.")
    dynamic = [f for f in page.get_fonts() if f[4].startswith("TJ")]
    require(
        dynamic and all(page.parent.extract_font(f[0])[3] for f in dynamic),
        "Font tidak tertanam.",
    )
    require(
        max(
            abs(a - b)
            for a, b in zip(page.rect[2:], rr.M["templates"][kind]["size_pt"], strict=True)
        )
        < 0.002,
        "Ukuran berubah.",
    )


def render_job(work):
    root = Path(work["root"])
    payload = work["payload"]
    p = payload["identity"]
    data = (root / work["source"]).read_bytes()
    stage = root / "Production" / ("." + uid() + ".part")
    stage.mkdir()
    hashes = {}
    if "front" in work:
        prior = work["front"]
        folder = (root / prior["path_rel"]).resolve()
        require(folder.parent == root / "Production")
        for ext in EXT:
            name = "front." + ext
            raw = (folder / name).read_bytes()
            hashes[name] = digest(raw)
            require(hashes[name] == json.loads(prior["file_sha256"])[name])
            atomic(stage / name, raw)
    for kind in ("board",) if "front" in work else KINDS:
        doc, _ppi = render_one(payload, data, kind)
        with doc:
            pdf = doc.tobytes(garbage=3, deflate=True)
        with rr.pdf.open(stream=pdf, filetype="pdf") as reopened:
            page = reopened[0]
            validate_page(page, p, kind)
            pix = page.get_pixmap(dpi=300)
            dims = rr.M["templates"][kind]["pymupdf_300dpi_px"]
            require([pix.width, pix.height] == dims, "Dimensi salah.")
            for ext in EXT:
                buf = pdf if ext == "pdf" else pix.tobytes(ext, jpg_quality=97)
                if ext != "pdf":
                    with Image.open(BytesIO(buf)) as image:
                        image.load()
                        require(
                            list(image.size) == dims and not image.getexif(),
                            "Metadata foto tidak bersih.",
                        )
                name = kind + "." + ext
                atomic(stage / name, buf)
                hashes[name] = digest(buf)
    final = stage.with_name(uid())
    os.replace(stage, final)
    return {"path_rel": final.relative_to(root).as_posix(), "file_sha256": canonical(hashes)}


class Production:
    def claim(self):
        with self.tx():
            j = self.one("""select j.id,j.input_hash,j.kind,j.approval_id,a.*,c.original_rel from job j join approval a on a.id=j.approval_id
   join capture c on c.id=a.capture_id where j.state='queued' order by j.rowid limit 1""")
            if not j:
                return
            id = j["id"]
            p = json.loads(j["identity_json"])
            extra = {}
            if j["kind"].startswith("board:"):
                p["template"] = int(j["kind"].split(":")[1])
                extra["front"] = self.one(
                    "select path_rel,file_sha256 from job where approval_id=? and kind='pair' and state='ready'",
                    j["approval_id"],
                )
            t = self.template(p["template"])
            payload = {"identity": p, "crops": json.loads(j["crops_json"]), "mapping": t["mapping"]}
            if (
                p["demo"] != self.demo
                or digest(canonical(payload).encode()) != j["input_hash"]
                or j["original_rel"]
                not in (
                    "Originals/" + j["capture_id"] + ".jpg",
                    "Quarantine/" + j["capture_id"] + ".jpg",
                )
            ):
                self.db.execute(
                    "update job set state='failed',error_code='Periksa integritas' where id=?",
                    (id,),
                )
                self.log("job", id, "Ditahan")
                return
            self.db.execute("update job set state='working' where id=?", (id,))
            return {
                **extra,
                "root": str(self.root),
                "id": id,
                "payload": payload,
                "source": j["original_rel"],
            }

    def finish(self, id, result=None, error=None):
        with self.tx():
            if error:
                self.db.execute(
                    "update job set state='failed',error_code=? where id=?",
                    (
                        str(error)
                        if isinstance(error, ValueError)
                        else "Periksa ruang dan izin penyimpanan.",
                        id,
                    ),
                )
            else:
                self.db.execute(
                    "update job set state='ready',path_rel=?,file_sha256=?,error_code=null where id=?",
                    (result["path_rel"], result["file_sha256"], id),
                )
            self.log("job", id, "Gagal" if error else "Siap")

    def retry(self, id):
        require(
            self.db.execute(
                "update job set state='queued' where id=? and state in ('failed','ready')",
                (id,),
            ).rowcount
        )
        self.log("job", id, "Cetak ulang")
