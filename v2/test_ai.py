"""Fixture NASA domain publik, tanpa data operator atau kamera fisik."""

import hashlib
import io
import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from openpyxl import load_workbook
from PIL import Image, ImageOps

import corrections
import framing
from studio import DEFAULT, Project, Worker, restore, validate

ON = {**framing.DEFAULTS, "enabled": True}
MANUAL = [[1.2, 0.7, 0.5, 0], [1.1, 0.2, 0.3, 0]]
D = ["000001", "Simulasi Satu", "Pramudi", "AMI", "Uji", ""]
FACE = [500, 260, 300, 400, 570, 400, 730, 404, 651, 450, 602, 530, 695, 531, 0.91]


def sample(count=1, exif=1, variant=0, rotate=0):
    with Image.open(framing.ASSETS / "astronaut.png") as src:
        im = Image.new("RGB", (1536 * max(1, count), 1536), (50, 60, 80))
        for i in range(count):
            im.paste(src.resize((1536, 1536)), (1536 * i, 0))
    im.putpixel((0, 0), (variant * 35, 10, 10))
    if rotate:
        im = im.rotate(rotate, expand=True)
    tags = Image.Exif()
    tags[274] = exif
    out = io.BytesIO()
    im.save(out, "JPEG", quality=92, exif=tags, comment=str(variant))
    return out.getvalue()


def ui_project(folder):
    with closing(Project(folder, "Latihan Auto Center", True)) as p:
        for i, (name, count) in enumerate(
            [("Satu", 1), ("Dua", 1), ("Tiga", 0), ("Empat", 2)]
        ):
            p.approve(
                [f"{i + 1:06}", "Simulasi " + name, *D[2:]],
                sample(count, variant=i),
                MANUAL,
            )
        return p.root


class Geometry(unittest.TestCase):
    def run_crop(self, faces, **opts):
        return framing.geometry(
            (1600, 1600), (100, 140), faces, {**ON, **opts}, MANUAL[0]
        )

    def test_zoom_position_and_legacy(self):
        z, x, y, _, _ = self.run_crop([FACE])
        self.assertAlmostEqual(z, 1.84)
        self.assertNotEqual(self.run_crop([FACE], horizontal=39)[1], x)
        self.assertNotEqual(self.run_crop([FACE], vertical=33)[2], y)
        self.assertNotEqual(self.run_crop([FACE], headroom=22)[2], y)
        self.assertEqual(self.run_crop([FACE], zoom=False)[0], 1.2)
        im = Image.linear_gradient("L")
        self.assertLess(
            framing.fit(im, (100, 100), [2, 0, 0, 0, 1], (0, 0)).getextrema()[1], 105
        )
        self.assertEqual(
            framing.fit(im, (100, 100), [2, 0, 0, 0], (0, 0)).tobytes(),
            ImageOps.fit(im, (100, 100), centering=(0, 0)).tobytes(),
        )

    def test_reject(self):
        for faces, error in [
            ([], "tidak ditemukan"),
            ([FACE, FACE], "Lebih"),
            ([FACE[:-1] + [0.7]], "rendah"),
            ([[*FACE[:1], 1, *FACE[2:]]], "Landmark|Ruang"),
            ([[*FACE[:4], 500, 400, 505, *FACE[7:]]], "Landmark"),
        ]:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                self.run_crop(faces)
        with self.assertRaisesRegex(ValueError, "300 ppi"):
            framing.geometry((1600, 1600), (300, 500), [FACE], ON, DEFAULT[0])
        for opts in (dict(), {**ON, "horizontal": -1}, {**ON, "enabled": "ya"}):
            with self.assertRaises(ValueError):
                framing.settings(opts)


class Inference(unittest.TestCase):
    def test_real(self):
        with patch.object(framing, "detect", wraps=framing.detect) as calls:
            for count, reason in [(0, "tidak ditemukan"), (1, ""), (2, "Lebih dari")]:
                after, msg = framing.safe_proposal(sample(count), MANUAL, ON, None)
                self.assertIn(reason, msg)
                if count == 1:
                    self.assertFalse(msg)
                    self.assertNotEqual(after[0], after[1])
                    self.assertTrue(all(len(x) == 5 for x in after))
                else:
                    self.assertEqual(after, MANUAL)
            a = framing.propose(sample(exif=6, rotate=90), DEFAULT, ON)
            b = framing.propose(sample(rotate=90), [[1, 0.5, 0.5, 90]] * 2, ON)
            self.assertEqual(a[0][:3], b[0][:3])
            self.assertEqual(calls.call_count, 5)

    def test_smoke(self):
        self.assertEqual(Worker().call("aiSmoke", {})["faces"], 1)

    def test_offline_fallback(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(framing, "MODEL", Path(temp) / "missing"),
        ):
            for err in ("tidak ditemukan", "Checksum"):
                crop, msg = framing.safe_proposal(sample(), MANUAL, ON, None)
                self.assertIn(err, msg)
                self.assertEqual(crop, MANUAL)
                framing.MODEL.write_bytes(b"not a model")


class Workflow(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.worker = Worker()
        self.p = p = self.worker.p = Project(self.root, "Latihan", True)
        self.addCleanup(p.close)
        self.data = sample()
        p.approve(D, self.data, MANUAL)
        self.n = p.owner(D[0])
        self.key = p.get(D[0])[1]
        self.ref = dict(uid=self.n, id=self.key)
        self.assertFalse(p.state()["aiSettings"]["enabled"])
        self.call("aiSettings", values=ON)

    def call(self, op, **args):
        return self.worker.call(op, args)["result"]

    def analyze(self, ref):
        self.assertFalse(self.call("aiAnalyze", **ref)["reason"])
        return dict(**ref, token=self.p.state()["ai"][ref["uid"]]["token"])

    def crop(self):
        return json.loads(
            self.p.q(
                "select c from revision where id=(select active from employee where n=?)",
                (self.n,),
            ).fetchone()[0]
        )

    def test_proof_apply_restart_edit_undo(self):
        p = self.p
        self.assertIn("pairs", self.call("aiCompare", trial=ON, **self.ref))
        self.assertEqual(p.state()["ai"], {})
        item = self.analyze(self.ref)
        pairs = self.call("aiCompare", **item)["pairs"]
        self.assertTrue(
            all(
                a["jpg"] != b["jpg"] and b["ppi"] >= 300
                for a, b in zip(*pairs, strict=True)
            )
        )
        self.assertEqual(self.crop(), MANUAL)
        with self.assertRaises(ValueError):
            self.call("aiApply", items=[item])
        result = self.call("aiApply", items=[item], confirmed=True)
        self.assertNotEqual(self.crop(), MANUAL)
        with closing(restore(p.root / result["backup"], self.root)) as clone:
            self.assertEqual(clone.owner(D[0]), self.n)
            self.assertEqual(clone.get(D[0])[1], self.key)
        p.tick()
        self.assertEqual(p.q("select count(*) from artifact").fetchone()[0], 2)
        self.assertEqual(p.state()["present"], 0)
        with self.assertRaises(ValueError):
            self.call("aiUndo", items=[item], confirmed=True)
        p.close()
        self.p = p = self.worker.p = Project(p.root)
        self.addCleanup(p.close)
        self.assertEqual(p.state()["aiSettings"], ON)
        changes = corrections.plan(p, {self.n: ["000008", *D[1:]]}, validate)
        result = corrections.apply(p, changes, "Tes", validate)
        self.assertFalse(list(self.root.glob("Cadangan-*")))
        with closing(restore(p.root / result["backup"], self.root)) as prior:
            self.assertEqual(prior.owner(D[0]), self.n)
            self.assertTrue(prior.state()["ai"][self.n]["undo"])
        self.assertTrue(p.state()["ai"][self.n]["undo"])
        file = self.root / "rekap.xlsx"
        corrections.excel(p, file, True)
        with closing(load_workbook(file)) as wb:
            self.assertEqual(wb.active["J2"].value, "Diterapkan")
        key = p.get("000008")[1]
        self.call("aiUndo", items=[dict(uid=self.n, id=key)], confirmed=True)
        self.assertEqual(self.crop(), MANUAL)
        self.assertEqual(p.owner("000008"), self.n)
        self.assertEqual(p.original(hashlib.sha256(self.data).hexdigest()), self.data)
        self.assertEqual(p.q("select count(*) from asset").fetchone()[0], 1)

    def test_repeat_preserves_manual_undo(self):
        p = self.p
        self.call("aiApply", items=[self.analyze(self.ref)], confirmed=True)
        key = p.get(D[0])[1]
        ref = dict(uid=self.n, id=key)
        again = self.analyze(ref)
        before = set(p.root.iterdir())
        result = self.call("aiApply", items=[again], confirmed=True)
        self.assertEqual(p.get(D[0])[1], key)
        self.assertEqual((result["count"], result["skipped"]), (0, 1))
        self.assertEqual(set(p.root.iterdir()), before)
        self.assertEqual(p.q("select count(*) from job").fetchone()[0], 2)
        self.assertTrue(p.state()["ai"][self.n]["undo"])
        self.call("aiUndo", items=[ref], confirmed=True)
        self.assertEqual(self.crop(), MANUAL)

    def test_disabled_rejects_apply_but_allows_undo(self):
        item = self.analyze(self.ref)
        self.call("aiSettings", values=framing.DEFAULTS)
        with self.assertRaisesRegex(ValueError, "Aktifkan Auto Center"):
            self.call("aiApply", items=[item], confirmed=True)
        self.assertEqual(self.crop(), MANUAL)
        self.assertEqual(self.p.get(D[0])[1], self.key)
        self.call("aiSettings", values=ON)
        self.call("aiApply", items=[self.analyze(self.ref)], confirmed=True)
        self.call("aiSettings", values=framing.DEFAULTS)
        ref = dict(uid=self.n, id=self.p.get(D[0])[1])
        self.call("aiUndo", items=[ref], confirmed=True)
        self.assertEqual(self.crop(), MANUAL)

    def test_private_crop_recovery(self):
        p = self.p
        p.tick()
        outer = set(self.root.iterdir())
        first = self.call("aiApply", items=[self.analyze(self.ref)], confirmed=True)
        key = p.get(D[0])[1]
        second = self.call("aiUndo", items=[dict(uid=self.n, id=key)], confirmed=True)
        self.assertEqual(set(self.root.iterdir()), outer)
        for r, expected in [(first, self.key), (second, key)]:
            src = p.root / r["backup"]
            self.assertEqual(src.resolve().parent, p.root)
            if os.name == "posix":
                self.assertEqual(src.stat().st_mode & 0o077, 0)
            with self.assertRaisesRegex(ValueError, "Pulihkan cadangan"):
                Project(src)
            self.assertEqual(
                {x.name for x in src.iterdir()}, {"studio.sqlite", "manifest.json"}
            )
            with closing(restore(src, self.root)) as clone:
                self.assertEqual(clone.get(D[0])[1], expected)
                self.assertEqual(clone.owner(D[0]), self.n)
                self.assertEqual(
                    clone.original(hashlib.sha256(self.data).hexdigest()), self.data
                )
                if expected == self.key:
                    self.assertTrue(clone.out(expected, "front").is_file())
        self.assertEqual(self.crop(), MANUAL)
        outer = set(self.root.iterdir())
        p.asset(hashlib.sha256(self.data).hexdigest()).write_bytes(b"corrupt")
        with self.assertRaises(ValueError):
            restore(p.root / first["backup"], self.root)
        self.assertEqual(set(self.root.iterdir()), outer)

    def test_checkpoint_failure_does_not_publish(self):
        item = self.analyze(self.ref)
        before = set(self.p.root.iterdir())
        with (
            patch("studio.write", side_effect=OSError("Disk penuh")),
            self.assertRaises(OSError),
        ):
            self.call("aiApply", items=[item], confirmed=True)
        self.assertEqual(set(self.p.root.iterdir()), before)
        self.assertEqual(self.crop(), MANUAL)
        self.assertEqual(self.p.get(D[0])[1], self.key)
        result = self.call("aiApply", items=[item], confirmed=True)
        src = self.p.root / result["backup"]
        f = src / "manifest.json"
        manifest = json.loads(f.read_text())
        manifest["crop_v1"]["../studio.sqlite"] = "0" * 64
        f.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "Manifest"):
            restore(src, self.root)

    def test_repeat_in_mixed_batch(self):
        p = self.p
        p.approve(["000002", *D[1:]], sample(variant=1), MANUAL)
        self.call("aiApply", items=[self.analyze(self.ref)], confirmed=True)
        key = p.get(D[0])[1]
        one = self.analyze(dict(uid=self.n, id=key))
        two = self.analyze(dict(uid=p.owner("000002"), id=p.get("000002")[1]))
        result = self.call("aiApply", items=[one, two], confirmed=True)
        self.assertEqual(p.get(D[0])[1], key)
        self.assertNotEqual(p.get("000002")[1], two["id"])
        self.assertEqual((result["count"], result["skipped"]), (1, 1))
        self.assertEqual(p.q("select count(*) from job").fetchone()[0], 4)

    def test_atomic_and_stale(self):
        p = self.p
        d = ["000002", *D[1:]]
        p.approve(d, sample(variant=1))
        other = dict(uid=p.owner(d[0]), id=p.get(d[0])[1])
        stale = self.analyze(other)
        one, two = self.analyze(self.ref), self.analyze(other)
        for bad in [stale, {**two, "uid": one["uid"]}, {**two, "id": one["id"]}]:
            with self.assertRaises(ValueError):
                self.call("aiApply", items=[one, bad], confirmed=True)
        with p.db:
            p.q(f"""create trigger fail before update of active on employee when old.n='{other["uid"]}'
                begin select raise(abort,'fail'); end""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.call("aiApply", items=[one, two], confirmed=True)
        self.assertEqual(p.q("select count(*) from revision").fetchone()[0], 2)
        self.assertEqual(p.get(D[0])[1], self.key)
        with p.db:
            p.q("drop trigger fail")
        self.call("aiApply", items=[one, two], confirmed=True)
        self.assertEqual(p.q("select count(*) from revision").fetchone()[0], 4)
        self.assertEqual(p.q("select count(*) from asset").fetchone()[0], 2)

    def test_tamper_and_missing_model(self):
        p = self.p
        with patch.object(framing, "MODEL", self.root / "missing"):
            self.assertIn(
                "tidak ditemukan", self.call("aiAnalyze", **self.ref)["reason"]
            )
            view = p.select(D[0], True, True)
            failed = self.call("aiPreview", token=view["token"])
            self.assertEqual(failed["crop"], MANUAL)
            p.finish(failed["token"])
        item = self.analyze(self.ref)
        p.asset(hashlib.sha256(self.data).hexdigest()).write_bytes(b"broken")
        with self.assertRaises(ValueError):
            self.call("aiApply", items=[item], confirmed=True)
        self.assertIn("integritas", self.call("aiAnalyze", **self.ref)["reason"])
        self.assertEqual(p.get(D[0])[1], self.key)

    def test_camera_not_in_evf(self):
        p = self.p
        p.select(D[0], True)
        from unittest.mock import Mock

        self.worker.camera = Mock()
        self.worker.camera.capture.return_value = sample(variant=2)
        with patch.object(framing, "detect", wraps=framing.detect) as detect:
            for _ in range(60):
                self.worker.call("frame", {})
            detect.assert_not_called()
            view = self.call("capture")
            detect.assert_called_once()
        self.worker.camera.capture.assert_called_once_with(p.session)
        self.assertEqual(view["aiBefore"], DEFAULT)
        p.finish(view["token"])
        self.assertTrue(p.state()["ai"][self.n]["undo"])
        self.assertEqual(p.q("select count(*) from asset").fetchone()[0], 2)

    def test_after_import(self):
        p = self.p
        self.call("aiSettings", values={**ON, "afterImport": True})
        file = self.root / "test.jpg"
        file.write_bytes(sample(variant=1))
        csv = self.root / "merge.csv"
        csv.write_text(
            "NIK,Nama,Jabatan,Operator,Divisi,Nama Cetak,PhotoPath\n000002,UJI,KRU,AMI,UJI,,test.jpg\n"
        )
        p.inspect(csv, self.root)
        p.process()
        n = p.owner("000002")
        self.assertTrue(p.state()["ai"][n]["token"])
        p.select(D[0], True, True)
        view = self.call("manual", file=file)
        self.assertEqual(view["aiBefore"], DEFAULT)
        with self.assertRaisesRegex(ValueError, "NIK lain"):
            p.finish(view["token"])
        p.finish()
        self.assertEqual(p.get(D[0])[1], self.key)


class PhotoTime(unittest.TestCase):
    def test_validated_exif_only(self):
        with (
            tempfile.TemporaryDirectory() as root,
            closing(Project(root, "Latihan", True)) as p,
        ):
            for i, time in enumerate(("2024:02:29 13:27:00", "2023:02:29 13:27:00")):
                exif = Image.Exif()
                exif[34665] = {36867: time}
                out = io.BytesIO()
                Image.new("RGB", (200, 200)).save(out, "JPEG", exif=exif)
                nik = f"{i:06}"
                p.approve([nik, *D[1:]], out.getvalue())
                self.assertEqual(
                    corrections.captured_at(p, p.get(nik)[1]),
                    None if i else "2024-02-29 13:27:00",
                )
