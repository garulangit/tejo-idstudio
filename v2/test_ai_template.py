"""Integrasi template 2.6 dan hasil YuNet."""

import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import framing
import layout
from studio import Project, Worker, design, restore
from test_ai import ON, D, sample


class TemplateAI(unittest.TestCase):
    def test_two_ratios_and_version(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            closing(Project(folder, "Uji", True)) as p,
        ):
            w = Worker()
            w.p = p
            photo = sample()
            p.approve(D, photo)
            n = p.owner(D[0])
            spec = layout.initial()
            w.call("aiSettings", dict(values=ON))
            old = dict(id=p.get(D[0])[1], uid=n)
            w.call("aiAnalyze", old)
            old["token"] = p.state()["ai"][n]["token"]
            for kind, width, height in (("front", 31, 40), ("board", 33, 34)):
                page = spec["pages"][kind]
                page["asset"] = "blank"
                page["layers"].insert(
                    0,
                    dict(
                        type="photo",
                        x=4,
                        y=6,
                        w=width,
                        h=height,
                        fitX=0,
                        fitY=1,
                        radius=1,
                    ),
                )
            args = dict(owners=[n], spec=spec)
            args["token"] = layout.apply(p, args, design)["token"]
            layout.apply(p, args, design)
            with self.assertRaises(ValueError):
                w.call("aiApply", dict(items=[old], confirmed=True))
            item = dict(uid=n, id=p.get(D[0])[1])
            self.assertFalse(w.call("aiAnalyze", item)["result"]["reason"])
            item["token"] = p.state()["ai"][n]["token"]
            before, after = w.call("aiCompare", item)["result"]["pairs"]
            self.assertNotEqual(after[0]["ppi"], after[1]["ppi"])
            for a, b in zip(before, after, strict=True):
                self.assertNotEqual(a["jpg"], b["jpg"])
            w.call("aiApply", dict(items=[item], confirmed=True))
            k = p.get(D[0])[1]
            p.tick()
            with closing(restore(Path(folder) / p.backup(folder), folder)) as clone:
                self.assertEqual(layout.load(clone, layout.revision(clone, k)), spec)
                self.assertTrue(clone.state()["ai"][n]["undo"])
                for kind in ("front", "board"):
                    with layout.R.pdf.open(clone.out(k, kind)) as doc:
                        self.assertIn(n, doc[0].get_text())
                        self.assertTrue(doc[0].get_images())
            spec["pages"]["board"]["layers"][0]["rotation"] = 90
            self.assertEqual(framing.field_for(spec, "board")[2], 90)
            spec["pages"]["board"]["layers"].append(dict(type="photo", w=10, h=20))
            with self.assertRaisesRegex(ValueError, "rotasi"):
                framing.field_for(spec, "board")
