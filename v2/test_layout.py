"""Paket dan renderer template tanpa lisensi Impact atau foto privat."""

import tempfile
import unittest
import zipfile
from contextlib import closing
from pathlib import Path

from PIL import Image, ImageChops

import corrections
import layout
from studio import Project, R, design, restore, validate


class LayoutTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.p = p = Project(self.root, "Uji", True)
        self.addCleanup(p.close)
        self.data = ["000001", "Putri", "Staf", "AMI", "", ""]
        self.raw = Path("sample/Photos/000001.jpg").read_bytes()
        p.approve(self.data, self.raw)
        self.owner = p.owner("000001")
        self.spec = layout.initial()

    def test_uuid_corner_without_background(self):
        # Bandingkan bidang PDF sebenarnya dengan desain tanpa lapisan UUID.
        self.assertEqual(self.spec["pages"]["back"]["layers"], [])
        for side in ("front", "board"):
            with self.subTest(side=side):
                doc, _ = layout.render(
                    self.p,
                    self.spec,
                    side,
                    self.owner,
                    self.data,
                    self.raw,
                    [1, 0.5, 0.5, 0],
                    True,
                    design,
                )
                base, _ = design(side, self.data, self.raw, [1, 0.5, 0.5, 0], True)
                with doc, base:
                    page = doc[0]
                    clip = R.pdf.Rect(
                        page.rect.width - 50 * layout.PT,
                        page.rect.height - 10 * layout.PT,
                        page.rect.width,
                        page.rect.height,
                    )

                    def corner(pdf, clip=clip):
                        pix = pdf[0].get_pixmap(dpi=300, clip=clip)
                        return Image.frombytes(
                            "RGB", (pix.width, pix.height), pix.samples
                        )

                    with R.pdf.open(
                        stream=doc.tobytes(deflate=True), filetype="pdf"
                    ) as saved:
                        diff = ImageChops.difference(corner(saved), corner(base))
                        left, top, right, bottom = diff.getbbox()
                        self.assertGreater(left, 0)
                        self.assertGreater(top, 0)
                        for px in (diff.width - right, diff.height - bottom):
                            self.assertTrue(5 <= px <= 11)
                    self.assertEqual(page.get_text().count(self.owner), 1)
                    (box,) = page.search_for(self.owner)
                    self.assertAlmostEqual(
                        (page.rect.x1 - box.x1) / layout.PT, 0.6, delta=0.08
                    )
                    self.assertLess((page.rect.y1 - box.y1) / layout.PT, 0.2)
                    self.assertGreaterEqual(box.y1 - box.y0, 4.8)
                    if side == "front":
                        self.assertGreater(box.x0 / layout.PT, 53)
                    self.assertEqual(
                        len(page.get_drawings()), len(base[0].get_drawings())
                    )
                    ink = page.get_texttrace()[-1]
                    self.assertAlmostEqual(ink["opacity"], 0.4, places=2)
                    if side == "front":
                        self.assertTrue(3.5 <= ink["size"] <= 4.201)
                    else:
                        self.assertAlmostEqual(ink["size"], 5, places=2)
                    self.assertEqual(len(ink["chars"]), 36)
                    self.assertTrue(
                        all(glyph[3][2] > glyph[3][0] for glyph in ink["chars"])
                    )

    def test_package_and_rotation(self):
        file = self.root / "contoh.pdf"
        with R.pdf.open() as doc:
            doc.new_page()
            page = doc.new_page(width=300, height=400)
            page.insert_text((80, 90), "Vektor")
            page.set_rotation(90)
            doc.save(file)
        result = layout.command(self.p, "importArt", dict(file=file), design)
        self.assertEqual(len(result["pages"]), 2)
        page = self.spec["pages"]["front"]
        page.update(asset=result["asset"], page=1, w=400 / layout.PT, h=300 / layout.PT)
        page["layers"][0]["y"] = 90
        page["layers"].append(dict(type="photo", x=8, y=8, w=20, h=26, radius=2))
        file.unlink()
        archive = self.root / "desain.zip"
        layout.exchange(self.p, archive, self.spec)
        with closing(Project(self.root, "Lain")) as p:
            spec = layout.exchange(p, archive)
            doc, _ = layout.render(
                p,
                spec,
                "front",
                self.owner,
                self.data,
                self.raw,
                [1, 0.5, 0.5, 0],
                True,
                design,
            )
            with doc:
                self.assertIn("Vektor", doc[0].get_text())
                self.assertIn(self.owner, doc[0].get_text())
                self.assertAlmostEqual(doc[0].rect.width, 400, places=3)
                image = doc[0].get_image_info()[0]
                self.assertLessEqual(
                    abs(round(image["bbox"][0] * 300 / 72) - round(8 * 300 / 25.4)), 1
                )
        with zipfile.ZipFile(archive, "a") as z:
            z.writestr("../keluar", b"x")
        with self.assertRaises(ValueError):
            layout.exchange(self.p, archive)

    def test_bad_field_and_glyph(self):
        item = self.spec["pages"]["front"]["layers"][0]
        for text in ["{unknown}", "{nik}", "{uuid}{uuid}"]:
            item["value"] = text
            with self.assertRaises(ValueError):
                layout.validate(self.spec)
        item["value"] = "{uuid}漢"
        with self.assertRaisesRegex(ValueError, "Glyph"):
            layout.preview_page(self.p, self.spec, self.owner, "front", design)
        item["font"] = "Tidak ada"
        with self.assertRaisesRegex(ValueError, "Font"):
            layout.validate(self.spec)

    def test_png_and_jpeg(self):
        for mode, ext in [("RGBA", "png"), ("RGB", "jpg")]:
            file = self.root / ("media." + ext)
            Image.new(mode, (850, 1200)).save(file)
            info = layout.command(self.p, "importArt", dict(file=file), design)
            self.assertEqual(info["pages"][0]["px"], 850)
            page = dict(asset=info["asset"], w=85, h=120, page=0)
            doc, ppi = layout.base_document(self.p, "front", page)
            with doc:
                self.assertAlmostEqual(ppi, 254)
                self.assertTrue(doc[0].get_images())

    def test_apply_edit_restore(self):
        p = self.p
        n = self.owner
        a = dict(spec=self.spec, owners=[n])
        result = layout.apply(p, a, design)
        self.assertEqual(result["issues"], [])
        a["token"] = result["token"]
        applied = layout.apply(p, a, design)
        self.assertFalse(list(self.root.glob("Cadangan-*")))
        with closing(restore(p.root / applied["backup"], self.root)) as prior:
            self.assertIsNone(layout.assigned(prior, n))
            self.assertEqual(prior.owner("000001"), n)
        version = layout.assigned(p, n)
        self.assertTrue(version)
        with self.assertRaises(ValueError):
            layout.apply(p, a, design)
        changes = corrections.plan(p, {n: ["007", *self.data[1:]]}, validate)
        corrections.apply(p, changes, "Uji", validate)
        k = p.get("007")[1]
        self.assertEqual(layout.revision(p, k), version)
        self.assertEqual(p.tick(), "Simulasi")
        self.assertIsNone(p.tick())
        with closing(restore(self.root / p.backup(self.root), self.root)) as copy:
            self.assertEqual(layout.load(copy, version), self.spec)
            for side in ("front", "board"):
                with R.pdf.open(copy.out(k, side)) as doc:
                    self.assertEqual(doc[0].get_text().count(n), 1)
            old = dict(spec=None, owners=[n])
            old["token"] = layout.apply(copy, old, design)["token"]
            layout.apply(copy, old, design)
            self.assertIsNone(layout.assigned(copy, n))
            self.assertEqual(layout.revision(copy, k), version)
