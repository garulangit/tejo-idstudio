import json
import stat
import zipfile
from pathlib import Path

import pytest

from app.backup import backup, restore
from app.core import uid
from app.service import Studio


@pytest.mark.parametrize(
    "fault", ["duplicate", "symlink", "version", "missing", "checksum", "absolute"]
)
def test_reject(tmp_path, fault):
    s = Studio(tmp_path / "old", True)
    src = Path(backup(s.root, s.destination, uid()))
    s.close()
    bad = tmp_path / "invalid.zip"
    with zipfile.ZipFile(src) as z, zipfile.ZipFile(bad, "w") as out:
        meta = json.loads(z.read("manifest.json"))
        for n in meta["sha"]:
            if n == "DB/studio.db":
                if fault == "missing":
                    continue
                if fault == "duplicate":
                    out.writestr(n.upper(), z.read(n))
                if fault == "checksum":
                    meta["sha"][n] = "0" * 64
                if fault == "symlink":
                    i = zipfile.ZipInfo(n)
                    i.external_attr = (stat.S_IFLNK | 0o777) << 16
                    out.writestr(i, z.read(n))
                    continue
            out.writestr(n, z.read(n))
        if fault == "absolute":
            out.writestr("D:/file", "x")
            meta["sha"]["D:/file"] = "x"
        if fault == "version":
            meta["version"] = 2
        out.writestr("manifest.json", json.dumps(meta))
    with pytest.raises(ValueError):
        restore(bad, tmp_path / "new", True)
    assert not (tmp_path / "new").exists()
    assert src.exists()
