"""Regresi operator 2.1 dengan proyek SQLite v2 sintetis."""

import tempfile
import unittest
from pathlib import Path

from studio import Project, Worker


class Review(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.worker = Worker()
        self.p = self.worker.p = Project(tmp.name, "Kru")
        self.addCleanup(self.p.close)
        self.p.inspect("sample/Merge-3.csv", "sample")
        self.p.process()

    def test_review_history_keeps_identity_and_attendance(self):
        p = self.p
        d, old = p.get("000001")
        p.approve(d, c=None)  # Reimport master yang sama
        p.approve(
            d,
            Path("sample/Photos/000001.jpg").read_bytes(),
            [[2, 0.4, 0.5, 0], [1, 0.5, 0.5, 0]],
            True,
        )
        pv = self.worker.call("select", dict(n=d[0], retake=True, review=True))[
            "result"
        ]
        self.assertEqual(pv["crop"][0][0], 2)
        self.assertEqual(len(pv["history"]), 2)
        self.assertTrue(pv["photo"] and pv["thumbs"][0])
        self.assertEqual(p.state()["present"], 0)
        with self.assertRaisesRegex(ValueError, "Revisi"):
            self.worker.call("revision", dict(id=p.get("000002")[1]))
        previous = self.worker.call("revision", dict(id=old))["result"]
        self.assertEqual(previous["crop"][0][0], 1)
        with self.assertRaises(ValueError):
            p.finish(pv["token"])
        p.finish(previous["token"])
        self.assertNotEqual(old, p.get(d[0])[1])
        self.assertEqual(p.state()["present"], 0)

    def test_cancel_preserves_unassigned_photo(self):
        p = self.p
        p.select("000001", True)
        p.candidate(Path("sample/Photos/000001.jpg").read_bytes() + b"new")
        p.finish()
        self.assertEqual(len(p.state()["inbox"]), 1)
        self.assertEqual(p.state()["present"], 1)

    def test_failed_open_keeps_current_project(self):
        with self.assertRaises(ValueError):
            self.worker.call("open", {"folder": str(self.p.root.parent)})
        self.assertEqual(self.worker.p.state()["name"], "Kru")
