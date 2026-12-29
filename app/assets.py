"""Jejak master kit. Kalibrasi operator hanya disimpan di basis data."""

from renderer import render as rr

from .core import checksum, require

HASHES = {
    "board-v11.json": "53bd7de632eb230351df7e9565f54cf768662ddbb9947fc8b5ef518e0c5fe3fb",
    "mapping.json": "29b41f8e6dc89ffeefec7391e881a646bdb14edd7743de441f076a8451082419",
    "Templates/Fonts/Oswald/Oswald_700Bold.ttf": "21843a0ccca2e97030da1330961646510ed6e9b8bb39620974c1195b9803034a",
    "Templates/Fonts/Poppins/Poppins_400Regular.ttf": "707fdc5c8bab57a90061c6a8ed7b70d5ffb82fc810e994e79f90bace890c255a",
    "Templates/Fonts/Poppins/Poppins_700Bold.ttf": "7219547ee25334cbac0fe4b3acf0bf631e48ebb622c71af038edaaa652c60875",
}


def verify_assets():
    for path, sha in HASHES.items():
        require(
            checksum(rr.ROOT / path) == sha,
            "Master font atau mapping berubah. Pulihkan paket asli.",
        )
    rr.source(rr.LEGACY_BOARD)
    for spec in rr.M["templates"].values():
        rr.source(spec)
