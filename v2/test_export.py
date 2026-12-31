"""Bukti ekspor v2.2 dengan proyek dan foto sintetis di direktori sementara."""

import itertools
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import print_package as package
from studio import DEFAULT, Project, R, Worker, design, digest
from test_studio import D, P

ALL = [
    "idcard-pdf",
    "idcard-jpg",
    "idcard-png",
    "idboard-pdf",
    "idboard-jpg",
    "idboard-png",
    "belakang-pdf",
    "belakang-jpg",
    "belakang-png",
    "gabungan-idcard",
    "gabungan-idboard",
    "dupleks",
]


def seed(p, row=D, photo=P, render=False):
    # Isolasi pembentukan ZIP. Tanpa Impact, Board sintetis memuat penanda Oswald.
    p.approve(row, photo.read_bytes())
    key = p.get(row[0])[1]
    proof = []
    for j, t in enumerate(("front", "board")):
        if render:
            doc, _ = design(t, row, photo.read_bytes(), DEFAULT[j], True)
            with doc:
                data = doc.tobytes(deflate=True)
        else:
            data = R.source(R.M["templates"][t]).read_bytes()
        f = p.out(key, t)
        f.parent.mkdir(exist_ok=True, parents=True)
        f.write_bytes(data)
        proof.append(digest(data))
    with p.db:
        p.q(
            "update job set state='Siap cetak',proof=? where id=?",
            (json.dumps(proof), key),
        )
    return key


class ExportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.p = Project(self.root, "Uji ekspor")
        self.addCleanup(self.p.close)

    def check_zip(self, choices, expected, **options):
        if choices is not None:
            options["outputs"] = choices
        f = self.root / self.p.export(self.root, "all", [], False, **options)
        with zipfile.ZipFile(f) as z:
            self.assertIsNone(z.testzip())
            self.assertCountEqual(z.namelist(), [*expected, "Cetak.txt"])
            self.assertIn("100%", z.read("Cetak.txt").decode())
            print("Cetak", choices or "bawaan", f.stat().st_size, "byte", z.namelist())
        return f

    def test_default(self):
        k = seed(self.p, render=True)
        name = "idcard-Simulasi-000001-Pramudi.pdf"
        with patch.object(
            R.pdf.Page, "get_pixmap", side_effect=AssertionError("Raster tidak diminta")
        ):
            f = self.check_zip(None, [name])
        self.assertLess(f.stat().st_size, 2_000_000)
        with zipfile.ZipFile(f) as z:
            self.assertEqual(z.read(name), self.p.out(k, "front").read_bytes())
        self.assertEqual(json.loads(f.with_suffix(".json").read_text()), [[D[0], k]])

    def test_combinations(self):
        seed(self.p, render=True)
        name = "Simulasi-000001-Pramudi"
        files = [
            *(f"idcard-{name}.{fmt}" for fmt in ("pdf", "jpg", "png")),
            *(f"idboard-{name}.{fmt}" for fmt in ("pdf", "jpg", "png")),
            *("master-belakang." + fmt for fmt in ("pdf", "jpg", "png")),
            "gabungan-idcard.pdf",
            "gabungan-idboard.pdf",
            "dupleks.pdf",
        ]
        for key, filename in zip(ALL, files, strict=True):
            with self.subTest(output=key):
                self.check_zip([key], [filename])
        nested = [
            key + "/" + filename for key, filename in zip(ALL, files, strict=True)
        ]
        self.check_zip([ALL[0], ALL[4], ALL[6]], [nested[0], nested[4], nested[6]])
        self.check_zip(ALL, nested)

    def test_multiple_flat_and_unicode(self):
        row = ["000002", "Sári / W.", "Staf: IT", "AMI", "", "Alias"]
        seed(self.p, row, P.with_name("000002.jpg"))
        seed(self.p)
        f = self.check_zip(
            ["idboard-pdf"],
            [
                "idboard-Simulasi-000001-Pramudi.pdf",
                "idboard-Sári-W-000002-Staf-IT.pdf",
            ],
        )
        self.assertEqual(
            [n for n, _ in json.loads(f.with_suffix(".json").read_text())],
            ["000001", "000002"],
        )
        f = self.check_zip(["dupleks"], ["dupleks.pdf"])
        with (
            zipfile.ZipFile(f) as z,
            R.pdf.open(stream=z.read("dupleks.pdf"), filetype="pdf") as doc,
        ):
            self.assertEqual(len(doc), 4)

    def test_duplex_order_and_master_pixels(self):
        second = ["000002", "Kru Dua", "Kru", "AMI", "", ""]
        keys = [
            seed(self.p, render=True),
            seed(self.p, second, P.with_name("000002.jpg"), render=True),
        ]
        f = self.check_zip(["dupleks"], ["dupleks.pdf"])
        with (
            zipfile.ZipFile(f) as z,
            R.pdf.open(stream=z.read("dupleks.pdf"), filetype="pdf") as doc,
            R.pdf.open(R.source(R.M["templates"]["back"])) as back,
        ):
            self.assertEqual(len(doc), 4)
            fronts = []
            for i, key in enumerate(keys):
                with R.pdf.open(self.p.out(key, "front")) as front:
                    for j, reference in enumerate((front, back)):
                        page = doc[i * 2 + j]
                        self.assertEqual(page.rect, reference[0].rect)
                        expected = digest(reference[0].get_pixmap(dpi=300).samples)
                        self.assertEqual(
                            digest(page.get_pixmap(dpi=300).samples), expected
                        )
                        if j == 0:
                            fronts.append(expected)
            self.assertNotEqual(fronts[0], fronts[1])
        print(
            "::notice::PASS dupleks 4 halaman, 2 depan berbeda dan 2 belakang identik master pada 300 dpi"
        )

    def test_combined_preserves_card_and_board_pixels(self):
        key = seed(self.p, render=True)
        choices = ["gabungan-idcard", "gabungan-idboard"]
        names = [f"{k}/{k}.pdf" for k in choices]
        archive = self.check_zip(choices, names)
        with zipfile.ZipFile(archive) as z:
            for name, kind in zip(names, ("front", "board"), strict=True):
                with (
                    R.pdf.open(stream=z.read(name), filetype="pdf") as combined,
                    R.pdf.open(self.p.out(key, kind)) as source,
                ):
                    self.assertEqual(len(combined), 1)
                    self.assertEqual(combined[0].trimbox, source[0].trimbox)
                    self.assertEqual(
                        digest(combined[0].get_pixmap(dpi=300).samples),
                        digest(source[0].get_pixmap(dpi=300).samples),
                        kind,
                    )

    def test_collision(self):
        seed(self.p, ["000001", "A B", *D[2:]])
        seed(self.p, ["B-000001", "A", *D[2:]], P.with_name("000002.jpg"))
        with self.assertRaisesRegex(ValueError, "bertabrakan"):
            self.p.export(self.root, "all", [], False)
        self.assertFalse(list(self.root.glob("Cetak-*")))
        self.assertEqual(self.p.state()["exported"], [])

    def test_layout_matrix(self):
        seed(self.p)
        seed(self.p, ["000002", "Simulasi Dua", *D[2:]], P.with_name("000002.jpg"))
        _, rows, _ = self.p.package_plan("all", [])
        checked = 0
        for size in range(1, len(ALL) + 1):
            for choices in itertools.combinations(ALL, size):
                names = package.filenames(rows, package.checked(choices))
                self.assertEqual(
                    len(names), size + len(set(choices).intersection(ALL[:6]))
                )
                self.assertEqual({k for k, i in names}, set(choices))
                for (key, index), path in names.items():
                    self.assertEqual(path.count("/"), int(size > 1))
                    if size > 1:
                        self.assertEqual(path.split("/")[0], key)
                    if index is not None:
                        self.assertIn("-" + rows[index].nik + "-", path)
                checked += 1
        self.assertEqual(checked, 4095)

    def test_tamper_and_disk_space(self):
        key = seed(self.p)
        with patch("studio.shutil.disk_usage") as usage:
            usage.return_value.free = 512
            with self.assertRaisesRegex(ValueError, "Ruang disk"):
                self.p.export(self.root, "all", [], False)
        self.p.out(key, "front").write_bytes(b"rusak")
        with self.assertRaisesRegex(ValueError, "Tidak ada hasil"):
            self.p.export(self.root, "all", [], False)
        self.assertEqual(self.p.state()["exported"], [])
        self.assertFalse(list(self.root.glob("Cetak-*")))

    def test_same_count_different_identity(self):
        seed(self.p)
        seed(self.p, ["000002", "Simulasi Dua", *D[2:]], P.with_name("000002.jpg"))
        _, _, plan = self.p.package_plan("selected", ["000001"])
        with self.assertRaisesRegex(ValueError, "berubah"):
            self.p.export(
                self.root,
                "selected",
                ["000002"],
                True,
                expected=1,
                snapshot=plan["snapshot"],
            )
        self.assertFalse(list(self.root.glob("Cetak-*")))

    def test_invalid_and_master_only(self):
        seed(self.p)
        for bad in (
            [],
            ["../db"],
            ["idcard-pdf"] * 2,
            "idcard-pdf",
            ["unknown"],
            [{}],
            None,
        ):
            with self.subTest(outputs=bad), self.assertRaises(ValueError):
                self.p.export(self.root, "all", [], False, outputs=bad)
        self.assertFalse(list(self.root.glob("Cetak-*")))
        self.check_zip(["belakang-pdf"], ["master-belakang.pdf"])
        self.assertEqual(self.p.state()["exported"], [])

    def test_plan_and_stale(self):
        w = Worker()
        w.p = self.p
        seed(self.p)
        args = {"mode": "all", "selection": []}
        plan = w.call("plan", args)["result"]
        self.assertEqual(plan["count"], 1)
        self.assertEqual(set(plan["estimates"]), set(ALL))
        self.assertTrue(all(n > 0 for n in plan["estimates"].values()))
        with self.assertRaisesRegex(ValueError, "berubah"):
            w.call(
                "export",
                dict(
                    args,
                    control=self.root,
                    folder=self.root,
                    partial=False,
                    expected=1,
                    outputs=["idcard-pdf"],
                    snapshot="lama",
                ),
            )
        self.assertFalse(list(self.root.glob("Cetak-*")))
        res = w.call(
            "export",
            dict(
                args,
                control=self.root,
                folder=self.root,
                partial=False,
                expected=1,
                outputs=["idcard-pdf"],
                snapshot=plan["snapshot"],
            ),
        )
        self.assertTrue((self.root / res["result"]).is_file())


def ui_project(root):
    p = Project(root, "Koridor Malioboro")
    try:
        seed(p, render=True)
        seed(
            p,
            ["000002", "Simulasi Dua", *D[2:]],
            P.with_name("000002.jpg"),
            render=True,
        )
        return p.root
    finally:
        p.close()
