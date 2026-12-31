import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook

import corrections as c
from studio import Project, Worker, restore, validate


class Identity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.p = p = Project(self.root, "Koreksi", True)
        self.addCleanup(p.close)
        self.worker = Worker()
        self.worker.p = p
        for i in range(1, 5):
            p.approve(
                [f"00{i}", "Nama Sama", "Staf", "AMI", "", ""],
                Path(f"sample/Photos/00000{i}.jpg").read_bytes() if i < 4 else None,
            )
        self.file = self.root / "edit.xlsx"
        c.excel(p, self.file)
        self.book = load_workbook(self.file)
        self.ws = self.book.active
        self.original = c.records(p)

    def review(self):
        self.book.save(self.file)
        return self.worker.call("reviewChanges", dict(file=self.file))["result"][
            "token"
        ]

    def test_cycle(self):
        p = self.p
        self.ws.delete_rows(5)
        for i in range(3):
            self.ws.cell(i + 2, 6, f"00{(i + 1) % 3 + 1}")
        rows = list(self.ws.values)[1:]
        self.ws.delete_rows(2, 3)
        for row in reversed(rows):
            self.ws.append(row)
        token = self.review()
        result = self.worker.call("applyChanges", dict(token=token))["result"]
        self.assertEqual(result["count"], 3)
        for n, (d, k, _) in self.original.items():
            new, key, _ = c.records(p)[n]
            if k:
                self.assertEqual(new[0], f"00{int(d[0]) % 3 + 1}")
                self.assertNotEqual(key, k)
                self.assertEqual(p.out(key, "front").parent.name, key)
                self.assertEqual(
                    len(
                        list(
                            p.q(
                                "select distinct n,h,c from revision where id in (?,?)",
                                (key, k),
                            )
                        )
                    ),
                    1,
                )
            else:
                self.assertEqual(d, new)
        with self.assertRaises(ValueError):
            self.review()
        copy = restore(self.root / p.backup(self.root), self.root)
        try:
            self.assertEqual(copy.project_id, p.project_id)
            self.assertEqual(c.records(copy), c.records(p))
        finally:
            copy.close()
        c.undo(p, result["batch"], None, validate)
        self.assertEqual(len(c.history(p)), 6)
        for n, (d, _, _) in self.original.items():
            self.assertEqual(c.records(p)[n][0], d)

    def test_rollback(self):
        self.ws["F2"] = "002"
        self.ws["F3"] = "001"
        token = self.review()
        self.p.q(
            "create trigger fail before update on employee when new.nik='001' begin select raise(abort,'stop'); end"
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.worker.call("applyChanges", dict(token=token))
        self.assertEqual(c.records(self.p), self.original)
        self.assertFalse(c.history(self.p))

    def test_conflicts(self):
        for cell, value in [
            ("D2", "asing"),
            ("D2", self.ws["D3"].value),
            ("F2", 12),
            ("F2", "004"),
            ("E2", "abc"),
            ("A2", "asing"),
            ("G2", "=1+2"),
        ]:
            old = self.ws[cell].value
            self.ws[cell] = value
            with self.assertRaises(ValueError):
                self.review()
            self.ws[cell] = old
            self.assertEqual(c.records(self.p), self.original)

    def test_stale(self):
        self.ws["F2"] = "007"
        token = self.review()
        n = self.p.owner("001")
        d = json.loads(self.p.q("select d from employee where n=?", (n,)).fetchone()[0])
        c.apply(
            self.p, c.plan(self.p, {n: ["008", *d[1:]]}, validate), "Sunting", validate
        )
        with self.assertRaises(ValueError):
            self.worker.call("applyChanges", dict(token=token))
        self.assertEqual(self.p.owner("008"), n)
