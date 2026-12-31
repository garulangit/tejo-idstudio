"""Beban transfer dan persetujuan. Render diuji terpisah."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from camera import Camera, uuid4
from studio import Project

with TemporaryDirectory() as tmp:
    p = Project(tmp, "Campuran", True)
    p.inspect("sample/Merge-600.csv", "sample")
    p.process(150)
    expected = {
        f"{i:06d}": sha256(
            Path(f"sample/Batch/TEST_{i:06d}.JPG").read_bytes()
        ).hexdigest()
        for i in range(1, 151)
    }
    c = Camera(True)
    try:
        for i in range(151, 601):
            n = f"{i:06d}"
            d = [n, "Simulasi", "Kru", "AMI", "", ""]
            p.approve(d)
            p.select(n)
            if i <= 550:
                b = c.capture(uuid4())
                while sha256(b).hexdigest() in expected.values():
                    b = c.capture(uuid4())
            else:
                b = Path(f"sample/Batch/TEST_{n}.JPG").read_bytes()
            expected[n] = sha256(b).hexdigest()
            p.approve(d, b)
            p.active = None
            if i % 50 == 0:
                print(i, flush=True)
    finally:
        c.close()
    assert p.state()["present"] == 450
    assert dict(p.q("select nik,h from revision join employee using(n)")) == expected
    assert len(expected) == 600 and len(set(expected.values())) == 600
    for h in expected.values():
        p.original(h)
    p.close()
    print("PASS 400 simulator + 150 merge + 50 manual")
