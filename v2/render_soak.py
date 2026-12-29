"""Tes beban referensi sintetis, tanpa ekspor percetakan."""

import argparse
import json
import os
import tempfile
import time
from collections import Counter
from pathlib import Path

from studio import Project


def peak():
    if os.name != "nt":
        import resource

        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    import ctypes
    from ctypes import wintypes

    class Counts(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("faults", wintypes.DWORD),
            ("peak", ctypes.c_size_t),
            ("rest", ctypes.c_size_t * 7),
        ]

    c = Counts()
    if not ctypes.windll.psapi.GetProcessMemoryInfo(
        ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(c), ctypes.sizeof(c)
    ):
        raise ctypes.WinError()
    return c.peak


def run(n):
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        p = Project(tmp, "Render sintetis", True)
        try:
            p.inspect("sample/Merge-600.csv", "sample")
            p.process(n)
            counts = Counter()
            while result := p.tick():
                counts[result] += 1
                if sum(counts.values()) % 50 == 0:
                    print(counts, flush=True)
            report = {
                "jumlah": dict(counts),
                "detik": round(time.monotonic() - start, 2),
                "memori_puncak": peak(),
                "disk": sum(
                    f.stat().st_size for f in Path(tmp).rglob("*") if f.is_file()
                ),
            }
            print(json.dumps(report), flush=True)
            assert counts == {"Simulasi": n}
            assert all(
                p.intact(k, proof) for k, proof in p.q("select id,proof from job")
            )
        finally:
            p.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=600)
    run(parser.parse_args().count)
