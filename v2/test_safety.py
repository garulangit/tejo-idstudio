"""Regresi sumber rusak, pesan kamera dan pemulihan proses."""

import io
import json
import queue
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from openpyxl import Workbook

from camera import Camera
from print_package import OUTPUTS
from studio import FORMATS, HERE, Project, Worker, restore
from test_studio import D, P


class Safety(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def project(self):
        p = Project(self.root, "Tes")
        self.addCleanup(p.close)
        return p

    def test_formats(self):
        for name in FORMATS:
            f = self.root / name
            Worker().call("format", dict(format=name, file=str(f)))
            self.assertEqual(f.read_bytes(), (HERE / "formats" / name).read_bytes())

    def test_numeric_formula(self):
        x = Workbook()
        x.active.title = "Karyawan"
        x.active.append(["NIK", "Nama", "Jabatan", "Operator"])
        x.active.append([1, "Test", "A", "B"])
        x.active.append(["002", "=1+1", "A", "B"])
        f = self.root / "bad.xlsx"
        x.save(f)
        x.close()
        self.assertTrue(all(i["error"] for i in self.project().inspect(f)))

    def test_recovery(self):
        p = self.project()
        root = p.root
        p.approve(D)
        p.close()
        code = """import sys,os
from studio import Project
from pathlib import Path
p=Project(sys.argv[1]);p.select('000001')
r=p.candidate(Path('sample/Photos/000001.jpg').read_bytes())
if sys.argv[2]=='after':
 p.finish(r['token'])
 with p.db:p.q("update job set state='Merender'")
os._exit(17)"""
        for mode in ["before", "after"]:
            result = subprocess.run(
                [sys.executable, "-c", code, str(root), mode], timeout=60
            )
            self.assertEqual(result.returncode, 17)
            p = Project(root)
            try:
                self.assertEqual(p.state()["present"], 1)
                self.assertEqual(
                    p.state()["crew"][0][1],
                    "Antre" if mode == "after" else "Belum foto",
                )
                self.assertEqual(len(p.state()["inbox"]), int(mode == "before"))
            finally:
                p.close()

    def test_corrupt_backup(self):
        p = self.project()
        p.approve(D, P.read_bytes())
        src = self.root / p.backup(self.root)
        next((src / "foto").iterdir()).write_bytes(b"bad")
        with self.assertRaises(ValueError):
            restore(src, self.root)

    def test_no_cross_owner(self):
        p = self.project()
        p.approve(D, P.read_bytes())
        with self.assertRaises(ValueError):
            p.approve(["000002", *D[1:]], P.read_bytes())
        self.assertEqual(len(p.state()["crew"]), 1)

    def test_lost_capture(self):
        c = Camera.__new__(Camera)
        c.request = lambda *args, **kw: None
        c.next = lambda: dict(
            type="downloaded", captureId="old", sessionId="old", fileToken="../img.jpg"
        )
        with self.assertRaises(ValueError):
            c.capture("new")

    def test_bad_messages(self):
        for data in [
            b"not JSON\n",
            b"{}\n",
            b"x" * 4000001,
            json.dumps(dict(v=1, type="state", state="disconnected")).encode(),
        ]:
            c = Camera.__new__(Camera)
            c.events = queue.Queue(2)
            c.stream = "active"
            c.proc = SimpleNamespace(stdout=io.BytesIO(data))
            c.reader()
            self.assertIsNone(c.stream)
            with self.assertRaises(ValueError):
                c.next()
            with patch.object(c.events, "get", side_effect=queue.Empty):
                with self.assertRaisesRegex(ValueError, "TIMEOUT"):
                    c.next()

    def test_full(self):
        p = self.project()
        with patch("studio.write", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                p.approve(D, P.read_bytes())
        self.assertFalse(p.state()["crew"])

    def test_archive_structure_and_cancel(self):
        # Isolate ZIP assembly using blank PDFs. No Impact or print-readiness claim.
        import json
        import zipfile

        from studio import R, digest

        p = self.project()
        p.approve(D, P.read_bytes())
        k = p.get(D[0])[1]
        checks = []
        for t in ("front", "board"):
            f = p.out(k, t)
            f.parent.mkdir(exist_ok=True, parents=True)
            f.write_bytes(R.source(R.M["templates"][t]).read_bytes())
            checks.append(digest(f.read_bytes()))
        with p.db:
            p.q(
                "update job set state='Siap cetak',proof=? where id=?",
                (json.dumps(checks), k),
            )
        signal = self.root / "cancel"
        signal.touch()
        with self.assertRaisesRegex(ValueError, "dibatalkan"):
            p.export(self.root, "selected", [D[0]], False, self.root, 1)
        self.assertFalse(list(self.root.glob("*.zip")))
        self.assertEqual(p.state()["exported"], [])
        signal.unlink()
        name = p.export(self.root, "changed", [], False, self.root, 1, outputs=OUTPUTS)
        self.assertEqual(p.export_plan("changed", []), ([], 1))
        with zipfile.ZipFile(self.root / name) as z:
            self.assertEqual(len(z.namelist()), 13)
            self.assertEqual(
                z.read("belakang-pdf/master-belakang.pdf"),
                R.source(R.M["templates"]["back"]).read_bytes(),
            )
            with R.pdf.open(
                stream=z.read("dupleks/dupleks.pdf"), filetype="pdf"
            ) as doc:
                self.assertEqual(len(doc), 2)

        self.assertEqual(p.state()["exported"], [D[0]])
        # Satu kru belum punya foto. Konfirmasi eksplisit tetap wajib.
        p.approve(["000002", *D[1:]])
        self.assertEqual(p.export_plan("selected", ["000002"]), ([], 2))
        with self.assertRaisesRegex(ValueError, "parsial"):
            p.export(self.root, "selected", [D[0]], False, expected=1)
        with self.assertRaisesRegex(ValueError, "berubah"):
            p.export(self.root, "selected", [D[0]], True, expected=2)
        part = p.export(
            self.root, "selected", [D[0]], True, expected=1, outputs=OUTPUTS
        )
        with zipfile.ZipFile(self.root / part) as z:
            self.assertIsNone(z.testzip())
            self.assertIn("idcard-pdf/idcard-Simulasi-000001-Pramudi.pdf", z.namelist())
            self.assertIn(
                "idboard-pdf/idboard-Simulasi-000001-Pramudi.pdf", z.namelist()
            )
            self.assertFalse(any("000002" in f for f in z.namelist()))
        p.approve([D[0], "Nama baru", *D[2:]], replace=True)
        self.assertEqual(p.state()["exported"], [])
        self.assertEqual(p.export_plan("all", []), ([], 2))

    def test_edit_identity(self):
        p = self.project()
        w = Worker()
        w.p = p
        w.call("edit", {"d": D})
        other = ["000002", *D[1:]]
        w.call("edit", {"d": other})
        with self.assertRaises(ValueError):
            w.call("edit", {"d": other, "original": D[0]})
        with self.assertRaises(ValueError):
            w.call("edit", {"d": D})
        changed = [*D]
        changed[1] = "Sunting"
        w.call(
            "edit", {"d": changed, "original": D[0], "uid": p.owner(D[0]), "before": D}
        )
        self.assertEqual(p.get(D[0])[0], changed)

    def test_late_eos(self):
        p = self.project()
        p.approve(D)
        p.approve(["000002", *D[1:]])
        p.select(D[0])
        first = p.session
        p.monitor(self.root)
        file = self.root / "delayed.jpg"
        file.write_bytes(b"partial")
        p.scan()
        p.finish()
        p.select("000002")
        file.write_bytes(P.read_bytes())
        p.scan()
        self.assertIn(file.resolve(), p.pending)
        p.pending[file.resolve()] -= 2
        p.scan()
        self.assertEqual(p.q("select session from transfer").fetchone(), (first,))
        self.assertFalse(p.candidates)
        self.assertIsNone(p.get("000002")[1])
