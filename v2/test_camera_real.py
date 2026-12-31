"""Uji isolasi proyek produksi dan jalur perangkat, tanpa kamera fisik."""

import base64
import io
import json
import queue
import tempfile
import threading
import unittest
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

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


class LiveViewTests(unittest.TestCase):
    def read_frames(self, frames):
        camera = Camera.__new__(Camera)
        camera.events = queue.Queue(2)
        camera.seq = camera.received = 0
        camera.fault = None
        camera.ready = threading.Event()
        camera.stream = "live"
        payload = b"".join(
            json.dumps(
                dict(v=1, type="frame", streamId=stream, seq=seq, jpegBase64=encoded)
            ).encode()
            + b"\n"
            for stream, seq, encoded in frames
        )
        camera.proc = SimpleNamespace(stdout=io.BytesIO(payload))
        camera.reader()
        return camera

    def test_sample_only_accepted_frames(self):
        jpeg = base64.b64encode(Path("sample/Photos/000001.jpg").read_bytes()).decode()
        frames = [
            ("other", 1, "?"),
            ("live", 4, jpeg),
            ("live", 4, "?"),
            ("live", 2, "?"),
        ]
        frames.extend(("live", i * 3, jpeg) for i in range(2, 62))
        with patch("camera.Image.open", wraps=Image.open) as opened:
            cam = self.read_frames(frames)
        self.assertEqual((cam.received, cam.seq, cam.fault), (61, 183, None))
        self.assertEqual(opened.call_count, 3)
        self.assertEqual(cam.frame, jpeg)
        self.assertIsNone(cam.events.get_nowait())  # EOF, tanpa event unduhan

    def test_reject_invalid_first_and_periodic_sample(self):
        jpeg = base64.b64encode(Path("sample/Photos/000001.jpg").read_bytes()).decode()
        corrupt = base64.b64encode(b"\xff\xd8\xffbad-header").decode()
        for count, data in [(0, corrupt), (30, corrupt), (1, "%%%%"), (1, "YWJjZGVm")]:
            with self.subTest(count=count, data=data):
                frames = [("live", i + 1, jpeg) for i in range(count)]
                cam = self.read_frames(frames + [("live", count + 1, data)])
                self.assertEqual((cam.received, cam.fault), (count, "INVALID_JPEG"))

    def test_stalled_or_lost_stream_has_no_result(self):
        cam = Camera.__new__(Camera)
        cam.received, cam.stream, cam.fault = 1, "live", None
        with patch("camera.time.sleep"):
            with self.assertRaisesRegex(ValueError, "EVF_TIMEOUT"):
                cam.measure_fps()
            cam.stream = None
            with self.assertRaisesRegex(ValueError, "DISCONNECTED"):
                cam.measure_fps()

    def test_simulator_diagnostic_isolated_and_measured(self):
        worker = Worker()
        with self.assertRaisesRegex(ValueError, "latihan"):
            worker.call("checkCamera", dict(simulator=True))
        with tempfile.TemporaryDirectory() as directory:
            with closing(Project(Path(directory), "Kamera", False)) as worker.p:
                with self.assertRaisesRegex(ValueError, "latihan"):
                    worker.call("checkCamera", dict(simulator=True))
            with closing(Project(Path(directory), "Latihan", True)) as worker.p:
                result = worker.call("checkCamera", dict(simulator=True))
                self.assertEqual(result["model"], "SIMULATOR")
                self.assertGreaterEqual(result["fps"], 20)
                data = base64.b64decode(result["frame"], validate=True)
                self.assertEqual(len(data), result["frameBytes"])
                with Image.open(io.BytesIO(data)) as im:
                    im.load()
                    self.assertEqual(im.size, (480, 640))
                self.assertEqual(worker.p.state()["present"], 0)
                self.assertIsNone(worker.camera)
                self.assertFalse(worker.p.active)
                self.assertFalse((worker.p.root / "foto").exists())
