"""Buat ikon dan PDF operator dari sumber lokal saat build."""

from pathlib import Path

import pymupdf as pdf
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parents[1]
fonts = BASE / "renderer/Templates/Fonts/Poppins"
out = BASE / "build/guides"
out.mkdir(exist_ok=True, parents=True)
icon = Image.new("RGBA", (256, 256))
draw = ImageDraw.Draw(icon)
draw.rounded_rectangle((5, 5, 251, 251), 54, fill="#074B3B")
draw.text(
    (128, 130),
    "TJ",
    anchor="mm",
    font=ImageFont.truetype(str(fonts / "Poppins_700Bold.ttf"), 155),
    fill="#FAD249",
)
icon.save(out.parent / "studio.ico", sizes=[(x, x) for x in (16, 24, 32, 48, 64, 128, 256)])
for src in (BASE / "docs").glob("Panduan-*.md"):
    with pdf.open() as d:
        writer = pdf.Story(
            html="<p><b>TJ ID STUDIO  /  TRANS JOGJA</b></p>"
            + "".join(
                f"<{tag}>{line.lstrip('# ')}</{tag}>"
                for line in src.read_text(encoding="utf8").splitlines()
                for tag in [
                    "h1" if line.startswith("# ") else "h2" if line.startswith("## ") else "p"
                ]
            ),
            user_css="body{font-family:sans-serif;font-size:11pt;line-height:1.45;color:#183a32} h1,h2,b{color:#074b3b} h2{font-size:15pt}",
        )
        path = out / (src.stem + ".pdf")
        with pdf.DocumentWriter(str(path)) as dest:
            more = True
            while more:
                device = dest.begin_page(pdf.paper_rect("a4"))
                more, _ = writer.place(pdf.Rect(48, 48, 548, 788))
                writer.draw(device)
                dest.end_page()
        with pdf.open(path) as check:
            if not len(check) or "TJ ID STUDIO" not in check[0].get_text():
                raise RuntimeError(src.stem)
