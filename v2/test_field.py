"""Bukti sintetis 2.4. Berkas dan sesi terisolasi dari proyek operator."""

import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, patch

from camera import problem
from studio import DEFAULT, Project, R, Worker, design, digest


class FieldTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.worker = Worker()
        self.p = self.worker.p = Project(Path(tmp.name), "Uji lapangan", True)
        self.addCleanup(self.p.close)
        self.addCleanup(self.worker.stop)

    def select(self, index):
        row = [f"{index:06d}", f"Pola {index}", "Kru", "AMI", "", ""]
        self.worker.call("edit", {"d": row})
        self.worker.call("select", {"n": row[0], "retake": False})
        return row

    def test_transfer_failure_never_approves_or_retries(self):
        for index, code in enumerate(("DISCONNECTED", "TIMEOUT", "CARD"), 1):
            with self.subTest(code=code):
                row = self.select(index)
                device = self.worker.camera = Mock()
                device.capture.side_effect = problem(code)
                with self.assertRaisesRegex(ValueError, rf"\[{code}\]"):
                    self.worker.call("capture", {})
                device.capture.assert_called_once_with(self.p.session)
                device.close.assert_called_once_with()
                self.assertIsNone(self.worker.camera)
                self.assertEqual(self.p.active, row)
                self.assertFalse(self.p.candidates)
                self.worker.call("finish", {})
        for table in ("capture", "asset", "revision", "job", "inbox"):
            self.assertEqual(self.p.q(f"select count(*) from {table}").fetchone()[0], 0)

    def test_ten_simulator_sessions_queue_and_identity(self):
        # Catat JPEG persis saat keluar dari simulator, sebelum pencatatan oleh worker.
        expected = {}
        for index in range(1, 11):
            row = self.select(index)
            self.worker.call("connect", {})
            camera = self.worker.camera
            self.assertEqual(camera.model, "SIMULATOR")
            capture = camera.capture

            def observe(session, capture=capture, row=row):
                self.assertEqual(session, self.p.session)
                data = capture(session)
                expected[row[0]] = (row, data)
                return data

            with patch.object(camera, "capture", side_effect=observe) as shutter:
                preview = self.worker.call("capture", {})["result"]
                shutter.assert_called_once_with(self.p.session)
            self.assertEqual((preview["count"], len(preview["images"])), (1, 2))
            self.worker.call("finish", {"token": preview["token"]})
            self.assertIsNone(self.worker.camera)

        hashes = {n: digest(data) for n, (_, data) in expected.items()}
        self.assertEqual(len(set(hashes.values())), 10)
        self.assertEqual(
            [status for _, status, _ in self.p.state()["crew"]], ["Antre"] * 10
        )
        for _ in range(10):
            self.assertEqual(self.p.tick(), "Simulasi")
        self.assertIsNone(self.p.tick())
        self.p.close()
        with closing(Project(self.p.root)) as reopened:
            state = reopened.state()
            self.assertEqual(state["present"], 10)
            self.assertEqual(state["inbox"], [])
            self.assertEqual(len(state["crew"]), 10)
            self.assertCountEqual(
                reopened.q(
                    "select nik,h from session s join employee using(n) join capture c on s.id=c.session where s.state='simpan'"
                ),
                hashes.items(),
            )
            self.assertCountEqual(
                reopened.q("select nik,h from revision join employee using(n)"), hashes.items()
            )
            self.assertEqual(
                reopened.q("select count(*) from artifact").fetchone()[0], 20
            )
            for actual, status, key in state["crew"]:
                row, raw = expected[actual[0]]
                self.assertEqual((actual, status), (row, "Simulasi"))
                self.assertEqual(reopened.original(hashes[row[0]]), raw)
                (proof,) = reopened.q(
                    "select proof from job where id=?", (key,)
                ).fetchone()
                self.assertTrue(reopened.intact(key, proof))
                # Bandingkan kedua desain dengan render ulang dari pasangan NIK/JPEG
                # yang direkam sebelumnya, terlepas dari urutan dan isi antrean.
                for side, kind in enumerate(("front", "board")):
                    reference, _ = design(kind, row, raw, DEFAULT[side], True)
                    with reference, R.pdf.open(reopened.out(key, kind)) as saved:
                        reference[0].insert_text((10, 20), "SIMULASI", color=(1, 0, 0))
                        self.assertEqual(len(saved), 1)
                        self.assertEqual(
                            digest(saved[0].get_pixmap(dpi=90).samples),
                            digest(reference[0].get_pixmap(dpi=90).samples),
                            (row[0], kind),
                        )
        print(
            "::notice::PASS 10 sesi simulator, 10 NIK, 10 JPEG unik, 10 render tuntas, 20 PDF cocok setelah buka ulang"
        )
