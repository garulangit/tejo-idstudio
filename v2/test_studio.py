import sqlite3
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

from camera import Camera, uuid4
from print_package import OUTPUTS
from studio import IMPACT, Project, R, Worker, restore

P = Path("sample/Photos/000001.jpg")
D = ["000001", "Simulasi", "Pramudi", "AMI", "", ""]


class Cases(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.p = Project(self.root, "Uji")
        self.addCleanup(self.p.close)

    def test_master(self):
        for _ in range(2):
            rows = self.p.inspect("sample/Dummy_600_Karyawan.xlsx")
            self.assertEqual(len(rows), 600)
            self.p.process(600)
            self.assertEqual(len(self.p.state()["crew"]), 600)
            self.assertEqual(self.p.state()["crew"][0][0][0], "000001")

    def test_manual(self):
        p = self.p
        p.approve(D)
        p.select(D[0])
        p.finish()
        p.select(D[0])
        r = p.candidate(P.read_bytes())
        self.assertEqual(len(r["images"]), 2)
        new = p.preview(0, [[1, 0.5, 0.5, 90], [1, 0.5, 0.5, 0]])
        with self.assertRaises(ValueError):
            p.finish(r["token"])
        p.finish(new["token"])
        with self.assertRaises(ValueError):
            p.finish(new["token"])
        self.assertEqual(p.state()["present"], 1)
        self.assertEqual(
            p.tick(), "Siap cetak" if IMPACT.exists() else "Board tertahan • Impact"
        )
        k = p.get(D[0])[1]
        self.assertTrue(p.out(k, "front").exists())
        if IMPACT.exists():
            default = self.root / p.export(self.root, "all", [], False)
            with zipfile.ZipFile(default) as file:
                name = "idcard-Simulasi-000001-Pramudi.pdf"
                self.assertCountEqual(file.namelist(), [name, "Cetak.txt"])
                self.assertEqual(file.read(name), p.out(k, "front").read_bytes())
                self.assertLess(default.stat().st_size, 2_000_000)
                print(
                    f"::notice::PASS ZIP bawaan 1 NIK, PDF identik, {default.stat().st_size} byte"
                )
            z = p.export(self.root, "all", [], False, outputs=OUTPUTS)
            with zipfile.ZipFile(self.root / z) as file:
                self.assertEqual(len(file.namelist()), 13)
                with R.pdf.open(
                    stream=file.read("dupleks/dupleks.pdf"), filetype="pdf"
                ) as doc:
                    self.assertEqual(len(doc), 2)

    def test_merge(self):
        p = self.p
        for _ in range(2):
            r = p.inspect("sample/Merge-3.csv", "sample")
            self.assertEqual([i["error"] for i in r], [""] * 3)
            p.process()
        self.assertEqual(p.state()["present"], 0)
        self.assertEqual(p.q("select count(*) from revision").fetchone()[0], 3)
        with self.assertRaises(sqlite3.OperationalError):
            Project(p.root)
        other = restore(self.root / p.backup(self.root), self.root)
        self.addCleanup(other.close)
        self.assertEqual(other.state()["crew"], p.state()["crew"])

    def test_invalid(self):
        f = self.root / "test.csv"
        f.write_text(
            "NIK;Nama;Jabatan;Operator;PhotoPath\n1;A;A;A;Photos/000001.jpg\n2;B;B;B;Photos/000001.jpg\n3;C;C;C;../x.jpg\n4;=1;A;B;Photos/000002.jpg"
        )
        r = self.p.inspect(f, "sample")
        self.assertTrue(all(i["error"] for i in r))

    def test_watch(self):
        p = self.p
        f = self.root / "x.jpg"
        f.write_bytes(P.read_bytes())
        p.monitor(self.root)
        p.scan()
        self.assertFalse(p.state()["inbox"])
        (self.root / "next.jpg").write_bytes(P.read_bytes())
        p.scan()
        time.sleep(1.1)
        p.scan()
        self.assertEqual(len(p.state()["inbox"]), 1)
        self.assertFalse(p.state()["crew"])

    def test_camera(self):
        c = Camera(True)
        self.addCleanup(c.close)
        b = c.capture(uuid4())
        self.assertTrue(b.startswith(b"\xff\xd8"))
        c.proc.kill()
        c.proc.wait()
        with self.assertRaises((ValueError, OSError)):
            c.capture(uuid4())

    def test_simulation(self):
        w = Worker()
        w.p = Project(self.root, "Uji", True)
        self.addCleanup(w.p.close)
        with self.assertRaises(ValueError):
            w.p.export(self.root, "all", [], True)
