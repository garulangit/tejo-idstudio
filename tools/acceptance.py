"""Uji beban bisnis asli dengan JPEG penanda, tanpa data operator."""

import argparse
import base64
import json
import multiprocessing
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.backup import backup, inspect, restore
from app.core import checksum, digest, require, uid
from app.design import DEFAULT, IMPACT, KINDS
from app.export import BACK, MERGED, ROOTS, package, snapshot
from app.production import render_job
from app.service import Studio
from renderer import render as rr
from tools.simulate import chart


def camera(s, i, count, redo=False):
    with s.tx():
        ticket = s.one("select id from attendance where employee_id=? order by id desc limit 1", i)[
            "id"
        ]
        s.queue(ticket, "called")
        sid = s.start(ticket, 1)
        for n in range(3):
            marker = i + count * n + int(redo) * count * 3
            raw = chart(marker)
            id = s.manual(sid, base64.b64encode(raw))
            require(s.source(id) == raw)
        s.session_action(sid, "drain")
        s.quiet -= 2
        s.tick()
        p = s.preview(sid, id, dict.fromkeys(KINDS, DEFAULT))
        job = s.approve(sid, id, p["token"], f"{i:06d}", True)
        require(
            s.one("select sha256 from capture where id=?", id)["sha256"] == digest(chart(marker))
        )
        return job


def load_master(s):
    batch = s.call(
        "preview_import",
        {
            "file": base64.b64encode(
                (ROOT / "sample-data/Dummy_600_Karyawan.xlsx").read_bytes()
            ).decode()
        },
        uid(),
    )
    require(len(batch["rows"]) == 600)
    s.call("commit_import", {"id": batch["id"]}, uid())


def batch(s, n):
    load_master(s)
    s.call("checkin", {"ids": list(range(1, n + 1))}, uid())
    shoot(s, n, 1, n, True)
    check_totals(s, n, 1)


def check_totals(s, n, redo):
    people = s.roster()
    require(sum(bool(p["approval"]) for p in people) == n)
    require(sum(not p["approval"] for p in people) == 600 - n)
    require(s.one("select count(*) n from approval where revoked_utc is null")["n"] == n)
    require(s.one("select count(*) n from job where state='ready'")["n"] == n + redo)
    print(f"{n} unik, {600 - n} belum foto, {redo} ulang", flush=True)


def shoot(s, n, start, end, redo=False):
    tasks = {}

    def collect():
        for f in wait(tasks, return_when=FIRST_COMPLETED).done:
            s.finish(tasks.pop(f), f.result())

    with ProcessPoolExecutor(
        max_workers=3, mp_context=multiprocessing.get_context("spawn")
    ) as pool:
        for i in [*range(start, end + 1), *([n + 1] if redo else [])]:
            if i > n:
                require(s.one("select count(*) n from capture")["n"] == end * 3)
                with s.tx():
                    s.retake(1, "Uji ulang")
            job = camera(s, 1 if i > n else i, n, i > n)
            work = s.claim()
            require(work["id"] == job)
            tasks[pool.submit(render_job, work)] = job
            if len(tasks) >= 6:
                collect()
            if i % 25 == 0:
                print(i, flush=True)
        while tasks:
            collect()


def first_day(root):
    from unittest.mock import patch

    with (
        patch("app.core.day", return_value="2026-01-01"),
        patch("app.people.day", return_value="2026-01-01"),
        patch("app.capture.day", return_value="2026-01-01"),
    ):
        s = Studio(root, True)
        try:
            load_master(s)
            s.call("checkin", {"ids": list(range(1, 121))}, uid())
            shoot(s, 600, 1, 120)
            check_totals(s, 120, 0)
        finally:
            s.close()


def multiday(root, report, full):
    child = multiprocessing.get_context("spawn").Process(target=first_day, args=(root,))
    child.start()
    child.join()
    require(child.exitcode == 0)
    from unittest.mock import patch

    with (
        patch("app.core.day", return_value="2026-01-02"),
        patch("app.people.day", return_value="2026-01-02"),
        patch("app.capture.day", return_value="2026-01-02"),
    ):
        s = Studio(root, True)
        try:
            check_totals(s, 120, 0)
            require(not any(p["aid"] for p in s.roster()))
            originals = {r["id"]: r["sha256"] for r in s.rows("select id,sha256 from capture")}
            require(len(originals) == 360)
            s.call("checkin", {"ids": list(range(121, 256))}, uid())
            require(s.roster()[0]["queue_no"] == 1)
            shoot(s, 600, 121, 255, True)
            check_totals(s, 255, 1)
            require(all(digest(s.source(i)) == h for i, h in originals.items()))
            s.call("checkin", {"ids": list(range(256, 601))}, uid())
            shoot(s, 600, 256, 600)
            check_totals(s, 600, 1)
            report["unique"] = [120, 255, 600]
            verify_batch(s, 600, report, full)
        finally:
            s.close()


def check_markers(directory, n):
    """Bandingkan piksel JPEG penanda yang diharapkan dengan foto di PDF gabungan."""
    from PIL import Image

    from app.design import crop_image

    for kind in KINDS:
        with rr.pdf.open(directory / (kind + ".pdf")) as doc:
            require(len(doc) == n)
            for i, page in enumerate(doc, 1):
                raw = chart(i + n * (5 if i == 1 else 2))
                image, _ppi = crop_image(raw, DEFAULT, rr.M["templates"][kind]["photo"])
                pix = rr.pdf.Pixmap(doc, page.get_images()[-1][0])
                with Image.open(image) as expected:
                    require(
                        expected.size == (pix.width, pix.height)
                        and expected.tobytes() == pix.samples,
                        "Penanda foto tidak cocok.",
                    )


def verify_batch(s, n, report, full_backup=False):
    require(s.demo)
    counts = inspect(s.db)
    require(
        counts
        == {
            "employee": 600,
            "attendance": n + int("unique" in report),
            "capture": n * 3 + 3,
            "approval": n + 1,
            "job": n + 1,
        }
    )
    for p in s.rows(
        """select a.identity_json,c.sha256,c.id from approval a join capture c on c.id=a.capture_id where revoked_utc is null"""
    ):
        person = json.loads(p["identity_json"])
        i = int(person["nik"])
        require(
            1 <= i <= n
            and person["nik"] == f"{i:06d}"
            and person["print_name"] == f"KRU UJI {i:03d}"
        )
        require(
            digest(chart(i + n * (5 if i == 1 else 2))) == p["sha256"] == digest(s.source(p["id"]))
        )
    spec = snapshot(s, list(range(1, n + 1)), ["pdf", "jpg", "png"], partial=n != 600)
    report["T06"] = {
        "status": "PASS",
        "initial_candidates": n * 3,
        "active_approvals": len(spec["rows"]),
        "retakes": 1,
    }
    print("Verifikasi penanda dan snapshot selesai. Menyusun ZIP.", flush=True)
    path = Path(package(s.root, uid(), spec))
    check_markers(path.parent, n)
    report["verified_photo_markers"] = 2 * n
    manifest = json.loads((path.parent / "manifest.json").read_text())
    require(manifest["snapshot"] == spec and manifest["pages"] == {"front": n, "board": n})
    expected = {BACK, MERGED["front"], MERGED["board"], "Petunjuk.txt"}
    for i, r in enumerate(spec["rows"], 1):
        require(r["person"]["nik"] == f"{i:06d}")
        for kind in KINDS:
            for ext in ("pdf", "jpg", "png"):
                name = f"{ROOTS[kind]}/{ext.upper()}/{i:06d}.{ext}"
                require(manifest["files"][name] == r["hashes"][kind + "." + ext])
                expected.add(name)
    with zipfile.ZipFile(path) as z:
        require(
            z.testzip() is None and set(z.namelist()) == expected and len(z.namelist()) == n * 6 + 4
        )
        require(z.read(BACK) == rr.source(rr.M["templates"]["back"]).read_bytes())
    report["T07_simulation"] = {
        "status": "PASS",
        "individual": n * 6,
        "pages": manifest["pages"],
        "entries": len(expected),
        "sha256": checksum(path),
    }
    print("ZIP dan PDF gabungan terverifikasi.", flush=True)
    if full_backup:
        archive = backup(s.root, s.destination, uid())
        copy = s.root.parent / ("Uji - " + uid())
        require(restore(archive, copy, True) == counts)
        other = Studio(copy, True)
        try:
            require(other.roster() == s.roster() and other.gallery() == s.gallery())
            require(
                snapshot(other, list(range(1, n + 1)), ["pdf", "jpg", "png"], partial=n != 600)
                == spec
            )
        finally:
            other.close()
        report["T08_snapshot"] = {"status": "PASS", **counts}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--synthetic", type=int, choices=range(1, 601), metavar="N", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--full-backup",
        action="store_true",
        help="Sertakan restore skala penuh, sediakan ruang kosong 22 GB",
    )
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    t = time.monotonic()
    report = {
        "scope": "Simulasi bertanda, tanpa perangkat fisik",
        "count": args.synthetic,
        "status": "FAIL",
        "impact": IMPACT.is_file(),
        "T07_vendor": "NOT_RUN — paket QA terisolasi",
        "T10-T12": "NOT_RUN — perlu Windows bersih, Canon dan cetak fisik",
        "open_issues": "Lihat QA_REPORT.md",
    }
    try:
        for label, cmd in [
            ("T01-T05_T08", [sys.executable, "-m", "pytest", "tests", "-q"]),
            ("T09", [shutil.which("npm") or "npm", "--prefix", "frontend", "run", "test:e2e"]),
        ]:
            subprocess.run(cmd, cwd=ROOT, check=True)
            report[label] = "PASS"
        with tempfile.TemporaryDirectory(prefix="tj-qa-") as temp:
            if args.synthetic == 600:
                multiday(Path(temp) / "Uji - Beban", report, args.full_backup)
            else:
                s = Studio(Path(temp) / "Uji - Beban", True)
                try:
                    batch(s, args.synthetic)
                    verify_batch(s, args.synthetic, report, args.full_backup)
                finally:
                    s.close()
        report["status"] = "PASS"
    finally:
        report["seconds"] = round(time.monotonic() - t, 2)
        (out / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf8")
        print(report, flush=True)


if __name__ == "__main__":
    main()
