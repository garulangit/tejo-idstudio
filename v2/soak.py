import hashlib
import tempfile
import time
from pathlib import Path

from studio import Project

with tempfile.TemporaryDirectory() as tmp:
    start = time.monotonic()
    p = Project(tmp, "600", True)
    for end in (120, 255, 600, 600):
        p.inspect("sample/Merge-600.csv", "sample")
        p.process(end)
        root = p.root
        p.close()
        p = Project(root)
        # reimport processes existing rows first
        assert len(p.state()["crew"]) == end and not p.state()["present"]
        assert p.q("select count(*) from revision").fetchone()[0] == end
        for n, h in p.q("select nik,h from revision join employee using(n)"):
            assert hashlib.sha256(Path(f"sample/Batch/TEST_{n}.JPG").read_bytes()).hexdigest() == h
            p.original(h)
        print(end, "OK", time.monotonic() - start, flush=True)
    p.close()
