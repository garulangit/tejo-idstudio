"""Run with PYTHONPATH pointing at an isolated 2.4 checkout."""

import hashlib
import io
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from studio import Project

root = Path(sys.argv[1])
root.mkdir()
p = Project(root, "Acuan", True)
expected = {}
for i in range(12):
    n = f"{i:06}"
    d = [n, "Rini" if i < 2 else f"Kru Yogyakarta {i}", "Pramudi", "AMI", "Depo", ""]
    p.approve(d)
    expected[n] = []
    if i >= 10:
        continue
    for j in range(1 + int(i == 0)):
        img = Image.new("RGB", (1600, 2200), (20 * i, 80 + 100 * j, 160))
        ImageDraw.Draw(img).text((600, 800), f"{n} / {j}", font_size=80)
        buf = io.BytesIO()
        img.save(
            buf,
            "JPEG",
            exif=Image.Exif()
            if i
            else b"Exif\x00\x00MM\x00*\x00\x00\x00\x08\x00\x01\x01\x12\x00\x03\x00\x00\x00\x01\x00\x06\x00\x00\x00\x00\x00\x00",
        )
        b = buf.getvalue()
        expected[n].append(hashlib.sha256(b).hexdigest())
        p.select(n, bool(j))
        p.finish(p.candidate(b, [[1.1, 0.45, 0.55, 0], [1.2, 0.52, 0.46, 0]])["token"])
(root / "manifest.json").write_text(json.dumps(expected))
print(p.root, p.backup(root))
p.close()
