"""Salin pemberitahuan distribusi dari wheel yang terpasang."""

import shutil
import sys
from importlib.metadata import distribution
from pathlib import Path

dest = Path(sys.argv[1]) / "Lisensi-AI"
dest.mkdir(exist_ok=True)
for source in ("SUMBER.md", "LICENSE-YuNet.txt"):
    shutil.copyfile(Path("ai") / source, dest / source)
for name in ("numpy", "opencv-python-headless"):
    dist = distribution(name)
    files = [
        p
        for p in dist.files or []
        if ".dist-info" in p.parts[0] and "license" in p.name.lower()
    ]
    if not files:
        raise ValueError("Lisensi tidak ditemukan untuk " + name)
    for file in files:
        target = dest / name / Path(*file.parts[1:])
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(dist.locate_file(file), target)
