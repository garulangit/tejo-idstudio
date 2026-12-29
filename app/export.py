"""Arsip vendor dari daftar eksplisit. Manifest internal berada di luar ZIP."""

import json
import os
import shutil
import zipfile
from pathlib import Path

from renderer import render as rr

from .core import atomic, canonical, checksum, digest, require, safe
from .design import ENGINE, fonts
from .production import EXT, KINDS, validate_page

ROOTS = {"front": "ID_CARD/DEPAN", "board": "ID_BOARD"}
BACK = "ID_CARD/BELAKANG/IDCard_Back.pdf"
MERGED = {
    "front": "PDF_GABUNGAN/IDCard_Depan.pdf",
    "board": "PDF_GABUNGAN/IDBoard.pdf",
    "duplex": "PDF_GABUNGAN/Duplex.pdf",
}


def eligible(p):
    return (
        p["active"]
        and p["output"] == "ready"
        and not p["stale"]
        and p["state"] not in ("shooting", "review", "retake")
        and p["operator"].strip().upper() == "AMI"
    )


def snapshot(s, ids, formats, duplex=False, partial=False, back_raster=False):
    require(
        ids and len(ids) == len(set(ids)) and formats and set(formats) <= set(EXT),
        "Pilih kru dan format.",
    )
    people = s.roster()
    require(partial or len(ids) == len(people), "Setujui jumlah ekspor parsial.")
    rows = []
    for p in people:
        if p["id"] not in ids:
            continue
        require(eligible(p), "Ada hasil yang perlu ditinjau ulang.")
        r = s.one(
            """select j.kind,j.path_rel,j.file_sha256,j.input_hash,a.*,c.sha256 from job j join approval a on j.approval_id=a.id join capture c on a.capture_id=c.id where j.id=? and a.revoked_utc is null""",
            p["job"],
        )
        person = json.loads(r["identity_json"])
        require(
            person["id"] == p["id"]
            and person["nik"] == safe(p["nik"])
            and person["sha"] == r["sha256"]
            and person["demo"] == s.demo
            and person["engine"] == ENGINE
        )
        if r["kind"].startswith("board:"):
            person["template"] = int(r["kind"].split(":")[1])
        payload = {
            "identity": person,
            "crops": json.loads(r["crops_json"]),
            "mapping": s.template(person["template"])["mapping"],
        }
        require(digest(canonical(payload).encode()) == r["input_hash"])
        rows.append(
            {
                "job": p["job"],
                "approval": r["id"],
                "person": person,
                "path": r["path_rel"],
                "hashes": json.loads(r["file_sha256"]),
                "input": r["input_hash"],
            }
        )
    require(len(rows) == len(ids))
    rows.sort(key=lambda r: r["person"]["nik"].casefold())
    return {
        "rows": rows,
        "formats": sorted(set(formats)),
        "duplex": duplex,
        "demo": s.demo,
        "back_raster": back_raster,
    }


def verify_qr():
    import cv2
    import numpy as np

    spec = rr.M["templates"]["back"]
    with rr.pdf.open(rr.source(spec)) as doc:
        for dpi in (150, 300):
            pix = doc[0].get_pixmap(dpi=dpi, colorspace=rr.pdf.csGRAY)
            a = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)
            value = cv2.QRCodeDetector().detectAndDecode(a)[0]
            if value != spec["qr"]["payload"]:
                x, y, w, h = (int(v * dpi / 72) for v in spec["qr"]["outline_centerline"])
                value = cv2.QRCodeDetector().detectAndDecode(
                    a[y - 14 : y + h + 14, x - 14 : x + w + 14]
                )[0]
            require(value == spec["qr"]["payload"], "QR tidak terbaca.")


def merge(paths, dest, rows, kind, check):
    # Deduplicate shared master streams in bounded groups before combining.
    with rr.pdf.open() as book:
        for first in range(0, len(paths), 20):
            check()
            with rr.pdf.open() as part:
                for path in paths[first : first + 20]:
                    with rr.pdf.open(path) as src:
                        require(len(src) == 1)
                        part.insert_pdf(src)
                with rr.pdf.open(
                    stream=part.tobytes(garbage=4, deflate=True), filetype="pdf"
                ) as chunk:
                    book.insert_pdf(chunk)
        book.save(dest, garbage=4, deflate=True)
    with rr.pdf.open(dest) as doc:
        require(len(doc) == len(paths))
        for i, r in enumerate(rows):
            validate_page(
                doc[i * 2 if kind == "duplex" else i],
                r["person"],
                "front" if kind == "duplex" else kind,
            )


def package(root, id, spec):
    root = Path(root).resolve()
    rows = spec["rows"]
    demo = spec["demo"]
    require(rows and all(r["person"]["demo"] == demo for r in rows))
    expected_fonts = fonts(demo)
    require(
        all(r["person"]["fonts"] == expected_fonts for r in rows),
        "Font berbeda dari versi disetujui.",
    )
    parent = root / ("QA" if demo else "Exports")
    parent.mkdir(exist_ok=True)
    target = parent / id
    work = parent / ("." + id)
    work.mkdir(exist_ok=True)
    label = "SIMULASI.zip" if demo else "Cetak.zip"
    if target.exists():
        require(checksum(target / label) == (target / "SHA256.txt").read_text())
        return str(target / label)
    require(
        shutil.disk_usage(parent).free > len(rows) * 15_000_000,
        "Ruang tidak cukup. Kosongkan disk lalu lanjutkan.",
    )

    def check():
        if (work / "pause").exists():
            raise InterruptedError()

    verify_qr()
    back = rr.source(rr.M["templates"]["back"])
    files = {BACK: back}
    expected = {BACK: rr.M["templates"]["back"]["sha256"]}
    paths = {k: [] for k in KINDS}
    for i, r in enumerate(rows):
        check()
        nik = safe(r["person"]["nik"])
        directory = (root / r["path"]).resolve()
        require(directory.parent == root / "Production")
        for k in KINDS:
            paths[k].append(directory / (k + ".pdf"))
            for ext in EXT:
                name = k + "." + ext
                path = directory / name
                require(
                    not path.is_symlink() and checksum(path) == r["hashes"][name],
                    "Hasil berubah. Render ulang.",
                )
                if ext in spec["formats"]:
                    member = f"{ROOTS[k]}/{ext.upper()}/{nik}.{ext}"
                    expected[member] = r["hashes"][name]
                    files[member] = path
        if i % 10 == 0:
            atomic(work / "progress", str(i).encode())
    require(len(files) == 1 + 2 * len(rows) * len(spec["formats"]))
    if spec["back_raster"]:
        with rr.pdf.open(back) as doc:
            pix = doc[0].get_pixmap(dpi=300)
            for ext in ("jpg", "png"):
                path = work / ("Back." + ext)
                atomic(path, pix.tobytes(ext, jpg_quality=97))
                files["ID_CARD/BELAKANG/IDCard_Back." + ext] = path
    if "pdf" in spec["formats"]:
        if spec["duplex"]:
            paths["duplex"] = [v for p in paths["front"] for v in (p, back)]
        for k, group in paths.items():
            dest = work / (k + ".pdf")
            merge(group, dest, rows, k, check)
            files[MERGED[k]] = dest
    notes = (
        ("SIMULASI • DILARANG CETAK\n" if demo else "")
        + f"{len(rows)} kru. Urutan NIK naik, sama di kedua desain. Cetak 100%, tanpa skala.\nKartu potret 84,355 × 129,872 mm. Belakang sama untuk semua. Board lanskap 190,906 × 129,881 mm.\nKonfirmasi orientasi balik, bleed, QR dan warna dengan proof fisik sebelum cetak massal."
    )
    atomic(work / "Petunjuk.txt", notes.encode())
    files["Petunjuk.txt"] = work / "Petunjuk.txt"
    require(len(files) == len({k.casefold() for k in files}))
    hashes = {}
    with zipfile.ZipFile(work / label, "w", allowZip64=True) as archive:
        for name, path in files.items():
            check()
            hashes[name] = expected.get(name) or checksum(path)
            archive.write(path, name)
    with zipfile.ZipFile(work / label) as archive:
        require(archive.namelist() == list(files))
        for name, h in hashes.items():
            check()
            with archive.open(name) as f:
                import hashlib

                require(
                    hashlib.file_digest(f, "sha256").hexdigest() == h,
                    "ZIP tidak valid.",
                )
    atomic(
        work / "manifest.json",
        canonical(
            {"snapshot": spec, "files": hashes, "pages": {k: len(g) for k, g in paths.items()}}
        ).encode(),
    )
    atomic(work / "SHA256.txt", checksum(work / label).encode())
    check()
    os.replace(work, target)
    return str(target / label)
