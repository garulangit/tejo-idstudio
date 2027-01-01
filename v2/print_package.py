"""Paket percetakan v2.2. Jalur ZIP selalu ditentukan oleh worker."""

import hashlib
import re
import unicodedata
import zipfile
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path

from renderer import render as R

DESIGNS = ("idcard", "idboard")
FORMATS = ("pdf", "jpg", "png")
COLLECTIONS = ("gabungan-idcard", "gabungan-idboard", "dupleks")
OUTPUTS = (
    *(f"{kind}-{fmt}" for kind in (*DESIGNS, "belakang") for fmt in FORMATS),
    *COLLECTIONS,
)
DEFAULT_OUTPUTS = ("idcard-pdf",)


@dataclass(frozen=True)
class Entry:
    nik: str
    name: str
    position: str
    paths: tuple[Path, Path]
    proof: tuple[str, str]


def checked(outputs):
    if (
        not isinstance(outputs, (list, tuple))
        or not outputs
        or len(outputs) > len(OUTPUTS)
        or not all(isinstance(k, str) and k in OUTPUTS for k in outputs)
        or len(set(outputs)) != len(outputs)
    ):
        raise ValueError("Pilih minimal satu jenis berkas yang valid, tanpa duplikat.")
    return frozenset(outputs)


def clean(text):
    # Hindari pemisah direktori, karakter kontrol, titik akhir dan jalur panjang.
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"[^\w-]+", "-", text)
    text = re.sub("-+", "-", text)[:44].encode("utf-8")[:80].decode("utf-8", "ignore")
    return text.strip("-_") or "tanpa-teks"


def filenames(rows, selected):
    names = {}
    seen = set()

    def add(key, index, filename):
        name = filename if len(selected) == 1 else f"{key}/{filename}"
        if name.casefold() in seen:
            raise ValueError(
                "Nama berkas bertabrakan setelah dibersihkan. "
                f"Periksa data kru sebelum mengekspor ulang ({name})."
            )
        seen.add(name.casefold())
        names[key, index] = name

    for key in OUTPUTS:
        if key not in selected:
            continue
        if key in COLLECTIONS:
            add(key, None, key + ".pdf")
            continue
        kind, fmt = key.split("-")
        if kind == "belakang":
            add(key, None, "master-belakang." + fmt)
            continue
        for i, row in enumerate(rows):
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", row.nik):
                raise ValueError("NIK tidak aman")
            add(
                key,
                i,
                f"{kind}-{clean(row.name)}-{row.nik}-{clean(row.position)}.{fmt}",
            )
    return names


def estimates(rows):
    # PDF dihitung dari berkas aktif. Raster memakai sampel cetak 300 dpi per
    # desain ditambah selisih ukuran foto terhadap template, tanpa meraster.
    sizes = {}
    for i, (kind, template, jpg, png) in enumerate(
        (
            ("idcard", "front", 310_000, 500_000),
            ("idboard", "board", 960_000, 1_660_000),
            ("belakang", "back", 410_000, 610_000),
        )
    ):
        base = R.source(R.M["templates"][template]).stat().st_size
        count = 1 if kind == "belakang" else len(rows)
        size = (
            base
            if kind == "belakang"
            else sum(row.paths[i].stat().st_size for row in rows)
        )
        excess = max(0, size - (base + 160_000) * count)
        sizes[kind + "-pdf"] = size
        sizes[kind + "-jpg"] = jpg * count + excess // 3
        sizes[kind + "-png"] = png * count + excess
    sizes["gabungan-idcard"] = sizes["idcard-pdf"]
    sizes["gabungan-idboard"] = sizes["idboard-pdf"]
    sizes["dupleks"] = sizes["idcard-pdf"] + sizes["belakang-pdf"] * len(rows)
    return sizes


def instructions(count, selected, pages=None):
    def size(k, default):
        if not pages:
            return default
        return " × ".join(
            f"{pages[k][field]:.3f}".replace(".", ",") for field in ("w", "h")
        )

    lines = [
        f"Cakupan proyek: {count} kru.",
        "Isi: " + ", ".join(k for k in OUTPUTS if k in selected) + ".",
        "Cetak pada skala 100%, tanpa penyesuaian halaman.",
    ]
    if any(
        "idcard" in k or k.startswith("belakang-") or k == "dupleks" for k in selected
    ):
        lines.append("ID Card: " + size("front", "84,355 × 129,872") + " mm.")
    if any("idboard" in k for k in selected):
        lines.append("ID Board: " + size("board", "190,906 × 129,881") + " mm.")
    if any(k.startswith("belakang-") for k in selected):
        lines.append("Master belakang sama untuk seluruh ID Card.")
    if "dupleks" in selected:
        lines.append("Dupleks: depan lalu belakang untuk setiap kru.")
    lines.append("Uji satu lembar dan periksa arah serta QR bila mencetak belakang.")
    return "\r\n".join(lines) + "\r\n"


def _append_page(target, source):
    """Salin satu desain, termasuk grup transparansi CMYK templat bawaan."""
    target.insert_pdf(source)
    original, copied = source[0].xref, target[-1].xref
    # insert_pdf menyalin Resources tetapi melewatkan Group pada halaman.
    # Xref profil ICC harus merujuk ke salinan dalam dokumen tujuan.
    if source.xref_get_key(original, "Group/S") != ("name", "/Transparency"):
        return
    profile = "Resources/ColorSpace/DefaultCMYK"
    kind, ref = target.xref_get_key(copied, profile)
    if kind != "xref" or source.xref_get_key(
        original, "Group/CS"
    ) != source.xref_get_key(original, profile):
        raise ValueError("Profil warna templat PDF tidak sesuai.")
    target.xref_set_key(copied, "Group", f"<</S/Transparency/CS {ref}>>")


def build_archive(tmp, rows, selected, progress, custom_back=None, pages=None):
    names = filenames(rows, selected)
    with (
        ExitStack() as stack,
        zipfile.ZipFile(tmp, "x", zipfile.ZIP_DEFLATED, allowZip64=True) as z,
    ):
        combined = {
            key: stack.enter_context(R.pdf.open())
            for key in COLLECTIONS
            if key in selected
        }

        def add(kind, index, data, pages, scope):
            pdf_key = kind + "-pdf"
            if pdf_key in selected:
                z.writestr(names[pdf_key, index], data)
            jpg, png = kind + "-jpg", kind + "-png"
            raster = jpg in selected or png in selected
            if not pages and not raster:
                return None
            doc = scope.enter_context(R.pdf.open(stream=data, filetype="pdf"))
            if raster:
                pix = doc[0].get_pixmap(dpi=300)
                if jpg in selected:
                    z.writestr(names[jpg, index], pix.tobytes("jpg", jpg_quality=97))
                if png in selected:
                    z.writestr(names[png, index], pix.tobytes("png"))
            return doc

        duplex = combined.get("dupleks")
        if duplex is not None or any(k.startswith("belakang-") for k in selected):
            back = custom_back or R.source(R.M["templates"]["back"]).read_bytes()
            master = add("belakang", None, back, duplex is not None, stack)

        for i, row in enumerate(rows):
            progress(i)
            for j, kind in enumerate(DESIGNS):
                group = combined.get("gabungan-" + kind)
                both = kind == "idcard" and duplex is not None
                if (
                    group is None
                    and not both
                    and not any(k.startswith(kind + "-") for k in selected)
                ):
                    continue
                data = row.paths[j].read_bytes()
                if hashlib.sha256(data).hexdigest() != row.proof[j]:
                    raise ValueError("Hasil cetak berubah. Periksa dan render ulang.")
                with ExitStack() as scope:
                    doc = add(kind, i, data, group is not None or both, scope)
                    if group is not None:
                        _append_page(group, doc)
                    if both:
                        _append_page(duplex, doc)
                        _append_page(duplex, master)

        for key, doc in combined.items():
            if len(doc) != len(rows) * (2 if key == "dupleks" else 1):
                raise ValueError("Jumlah halaman salah")
            path = tmp.parent / (key + ".pdf")
            doc.save(path, garbage=3, deflate=True)
            z.write(path, names[key, None])
        z.writestr("Cetak.txt", instructions(len(rows), selected, pages))

    with zipfile.ZipFile(tmp) as z:
        if (
            sorted(z.namelist()) != sorted([*names.values(), "Cetak.txt"])
            or z.testzip() is not None
        ):
            raise ValueError("Isi atau integritas ZIP tidak sesuai")
    progress(len(rows))
