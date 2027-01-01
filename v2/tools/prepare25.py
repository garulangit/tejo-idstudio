"""Lapisi checkout bersih tonggak 2.5 untuk membangun dua versi dari satu PR."""

import shutil
import subprocess
import sys
from pathlib import Path

BASE = "bcb4455730d2f09273f5a3ec380bf8efef30a399"
root = Path(__file__).resolve().parents[1]
checkout = Path(sys.argv[1]).resolve()
dest = checkout / "v2"
if (
    dest == root
    or subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=checkout, text=True
    ).strip()
    != BASE
):
    raise ValueError("Butuh checkout terpisah dari tonggak 2.5")
if subprocess.check_output(["git", "status", "--porcelain"], cwd=checkout):
    raise ValueError("Butuh checkout bersih")
patch = (root / "tools/ai25.patch").read_text(encoding="utf-8").encode()
subprocess.run(
    ["git", "apply", "--ignore-space-change", "--directory=v2", "-"],
    cwd=checkout,
    input=patch,
    check=True,
)
for rel in (
    "autocenter.py",
    "center.html",
    "center.ts",
    "framing.py",
    "crew.html",
    "review.html",
    "requirements.lock",
    "tools/ai_notices.py",
    "test_ai.py",
    "tools/ui/ai.cjs",
):
    shutil.copyfile(root / rel, dest / rel)
shutil.copytree(root / "ai", dest / "ai")
shutil.copytree(root / "docs/2.5", dest / "docs/2.5", dirs_exist_ok=True)
for doc in ("README.md", "QA.md"):
    with (dest / doc).open("a", encoding="utf-8") as f:
        f.write(
            "\n\n## Auto Center offline\n\nLihat docs/2.5/CATATAN-RILIS.md untuk penggunaan dan Lisensi-AI untuk atribusi. Verifikasi dengan python -m unittest test_ai dan node tools/ui/run.cjs --ai sesudah build.\n"
        )
