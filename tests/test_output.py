import shutil
import zipfile
from pathlib import Path

import pytest
from openpyxl import load_workbook

from app.backup import backup, restore
from app.core import uid
from app.export import BACK, package, snapshot
from app.production import render_job, rr
from app.service import Studio
from tools.acceptance import batch


def test_export(tmp_path, monkeypatch):
    s = Studio(tmp_path / "studio", True)
    batch(s, 2)
    spec = snapshot(s, [1, 2], ["jpg", "png", "pdf"], True, True)
    id = uid()
    with monkeypatch.context() as m:
        m.setattr(shutil, "disk_usage", lambda p: type("Disk", (), {"free": 0}))
        with pytest.raises(ValueError):
            package(s.root, id, spec)
    path = Path(package(s.root, id, spec))
    assert path.parent.parent.name == "QA"
    with zipfile.ZipFile(path) as z:
        assert len(z.namelist()) == 17 and z.testzip() is None
        assert z.read(BACK) == rr.source(rr.M["templates"]["back"]).read_bytes()
        with rr.pdf.open(stream=z.read("PDF_GABUNGAN/Duplex.pdf"), filetype="pdf") as doc:
            assert len(doc) == 4
    assert package(s.root, id, spec) == str(path)
    with pytest.raises(ValueError):
        snapshot(s, [1], ["jpg"])
    subset = snapshot(s, [1], ["jpg"], partial=True)
    with zipfile.ZipFile(package(s.root, uid(), subset)) as z:
        assert len(z.namelist()) == 4
    old = s.roster()[0]
    s.retry(old["job"])
    work = s.claim()
    s.finish(old["job"], render_job(work))
    r = snapshot(s, [1], ["jpg"], partial=True)["rows"][0]
    assert r["hashes"]["front.png"] == subset["rows"][0]["hashes"]["front.png"]
    (s.root / r["path"] / "front.jpg").write_bytes(b"x")
    with pytest.raises(ValueError):
        package(s.root, uid(), snapshot(s, [1], ["jpg"], partial=True))
    s.close()


def test_backup(tmp_path):
    s = Studio(tmp_path / "studio", True)
    batch(s, 1)
    s.save({"nik": "N", "operator": "AMI", "name": "=1", "position": "A"})
    wb = load_workbook(s.recap())
    assert all(c.data_type != "f" for row in wb.active for c in row)
    wb.close()
    p = backup(s.root, s.destination, uid())
    counts = restore(p, tmp_path / "copy", True)
    assert counts["approval"] == 2
    c = Studio(tmp_path / "copy", True)
    assert s.roster() == c.roster()
    for f in s.gallery():
        assert s.source(f["id"]) == c.source(f["id"])
    c.close()
    with pytest.raises(ValueError):
        restore(p, tmp_path / "copy", True)
    with zipfile.ZipFile(p, "a") as z:
        z.writestr("../unsafe", "bad")
    with pytest.raises(ValueError):
        restore(p, tmp_path / "bad", True)
    assert not (tmp_path / "bad").exists()
    s.close()
