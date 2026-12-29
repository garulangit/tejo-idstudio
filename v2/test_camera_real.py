"""Uji isolasi proyek produksi dan jalur perangkat, tanpa kamera fisik."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from camera import Camera
from studio import Project, Worker


class DirectCameraTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.worker = Worker()
        self.addCleanup(self.close)

    def close(self):
        self.worker.stop()
        if self.worker.p:
            self.worker.p.close()

    def test_move_roster_while_simulation_session_open(self):
        p = self.worker.p = Project(self.root, "Latihan", True)
        p.inspect("sample/Merge-3.csv", "sample")
        p.process()
        p.select("000001", True)
        path = p.root
        state = self.worker.call("production", dict(folder=self.root))["state"]
        self.assertFalse(state["sim"])
        self.assertEqual(state["present"], 0)
        self.assertEqual(
            [c[0][0] for c in state["crew"]], ["000001", "000002", "000003"]
        )
        self.assertFalse(any(c[2] for c in state["crew"]))
        self.assertFalse((self.worker.p.root / "foto").exists())
        for table in (
            "asset",
            "revision",
            "session",
            "capture",
            "inbox",
            "attendance",
            "job",
        ):
            self.assertEqual(
                self.worker.p.q("SELECT COUNT(*) FROM " + table).fetchone()[0], 0
            )
        original = Project(path)
        self.addCleanup(original.close)
        self.assertTrue(original.sim)
        self.assertEqual(original.state()["present"], 1)
        self.assertTrue(all(c[2] for c in original.state()["crew"]))
        with self.assertRaises(ValueError):
            self.worker.call("production", dict(folder=self.root))

    def test_real_project_never_launches_simulator(self):
        p = self.worker.p = Project(self.root, "Kamera", False)
        p.approve(["001", "Tes", "Kru", "AMI", "", ""])
        p.select("001")
        with patch("camera.subprocess.Popen") as process:
            with self.assertRaises(ValueError):
                self.worker.call("connect", {"backend": "sim"})
            process.assert_not_called()
        with patch("studio.Camera", side_effect=ValueError("NO_DEVICE")) as camera:
            with self.assertRaisesRegex(ValueError, "NO_DEVICE"):
                self.worker.call("connect", {})
            camera.assert_called_once_with(False, "usb", True)
            self.assertFalse(p.candidates)

    def test_diagnostic_does_not_mark_attendance(self):
        p = self.worker.p = Project(self.root, "Uji", True)
        with patch("studio.Camera") as camera:
            camera.return_value.latest.return_value = "frame"
            result = self.worker.call("checkCamera", dict(backend="edsdk"))
            camera.assert_called_once_with(False, "edsdk")
            camera.return_value.close.assert_called_once()
            self.assertEqual(result["frame"], "frame")
            self.assertFalse(p.state()["present"])

    def test_stale_frame(self):
        camera = Camera.__new__(Camera)
        camera.stream = "valid"
        camera.last_frame = 0
        with (
            patch("camera.time.monotonic", return_value=20),
            self.assertRaisesRegex(ValueError, "EVF_TIMEOUT"),
        ):
            camera.latest()
