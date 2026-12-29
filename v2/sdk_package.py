"""Import lokal. Hanya dua DLL dari pasangan yang sudah diaudit."""

import hashlib
import json
import os
import shutil
import stat
import struct
import tempfile
import zipfile
from pathlib import Path

VERSION = "13.20.10"
PINS = json.loads(Path(__file__).with_name("canon-lock.json").read_text())
MAX_DLL = 16 << 20


def verify(data, name):
    if not 128 <= len(data) <= MAX_DLL or data[:2] != b"MZ":
        raise ValueError("Berkas runtime tidak valid [SDK_PE]")
    pe = struct.unpack_from("<I", data, 60)[0]
    if (
        pe + 26 > len(data)
        or data[pe : pe + 6] != b"PE\0\0\x64\x86"
        or data[pe + 24 : pe + 26] != b"\x0b\x02"
        or not struct.unpack_from("<H", data, pe + 22)[0] & 0x2000
    ):
        raise ValueError("Gunakan runtime Windows x64 [SDK_ARCH]")
    if hashlib.sha256(data).hexdigest() != PINS[name]:
        raise ValueError(f"{name} tidak sesuai paket Canon {VERSION} [SDK_HASH]")
    return data


def linked(path):
    return path.is_symlink() or path.is_junction()


def from_folder(folder):
    folder = Path(folder)
    if linked(folder):
        raise ValueError("Folder runtime berupa tautan [SDK_PATH]")
    result = {}
    for name in PINS:
        f = folder / name
        if linked(f) or not f.is_file() or f.stat().st_size > MAX_DLL:
            raise ValueError("Pasangan DLL Canon tidak lengkap [SDK_MISSING]")
        result[name] = verify(f.read_bytes(), name)
    return result


def runtime_status(folder):
    if not folder.exists():
        return ""
    try:
        from_folder(folder)
        return VERSION
    except (OSError, ValueError):
        return "invalid"


def read_package(path):
    # Tidak pernah extractall atau menggunakan nama dari ZIP sebagai jalur tulis.
    if Path(path).stat().st_size > 64 << 20:
        raise ValueError("ZIP lebih dari 64 MiB [SDK_LIMIT]")
    with zipfile.ZipFile(path) as z:
        if len(z.filelist) > 1024 or sum(i.file_size for i in z.filelist) > 128 << 20:
            raise ValueError("Paket terlalu besar [SDK_LIMIT]")
        seen, selected = set(), {}
        parents = set()
        for i in z.filelist:
            path = i.orig_filename.replace("\\", "/").removesuffix("/")
            parts = path.split("/")
            kind = stat.S_IFMT(i.external_attr >> 16)
            if (
                any(not p or p.endswith((" ", ".")) for p in parts)
                or ":" in path
                or "\0" in path
                or path.casefold() in seen
                or kind not in (0, stat.S_IFREG, stat.S_IFDIR)
                or i.flag_bits & 1
                or i.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
            ):
                raise ValueError("Struktur ZIP tidak aman atau ganda [SDK_PATH]")
            seen.add(path.casefold())
            for name in PINS:
                if parts[-3:] == ["EDSDK_64", "Dll", name]:
                    if name in selected or i.is_dir() or i.file_size > MAX_DLL:
                        raise ValueError("Runtime ganda atau terlalu besar [SDK_LIMIT]")
                    parents.add(tuple(parts[:-3]))
                    selected[name] = verify(z.read(i), name)
        if len(parents) != 1 or selected.keys() != PINS.keys():
            raise ValueError(
                "Pilih ZIP lengkap Canon dengan EDSDK_64/Dll [SDK_MISSING]"
            )
        return selected


def install(source, dest, *, folder=False):
    try:
        data = from_folder(source) if folder else read_package(source)
    except (zipfile.BadZipFile, EOFError, RuntimeError) as e:
        raise ValueError("ZIP SDK rusak atau terenkripsi [SDK_ZIP]") from e
    dest = Path(dest)
    if linked(dest.parent) or linked(dest):
        raise ValueError("Folder runtime tidak aman [SDK_PATH]")
    dest.parent.mkdir(exist_ok=True, parents=True)
    # Pertahankan folder lama, termasuk file pengguna, hingga pemasangan selesai.
    with tempfile.TemporaryDirectory(dir=dest.parent) as stage:
        ready = Path(stage) / "runtime"
        ready.mkdir()
        for name, b in data.items():
            with (ready / name).open("xb") as f:
                f.write(b)
                f.flush()
                os.fsync(f.fileno())
        from_folder(ready)
        backup = None
        if dest.exists():
            if not dest.is_dir():
                raise ValueError("Tujuan runtime tidak valid [SDK_PATH]")
            backup = (
                Path(tempfile.mkdtemp(prefix="sebelum-", dir=dest.parent)) / "runtime"
            )
            dest.rename(backup)
        try:
            ready.rename(dest)
        except OSError:
            if backup:
                backup.rename(dest)
            raise
        if backup and not any(backup.iterdir()):
            shutil.rmtree(backup.parent)
    return VERSION


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("target")
    parser.add_argument("--folder", action="store_true")
    args = parser.parse_args()
    print("Canon SDK", install(args.source, args.target, folder=args.folder))
