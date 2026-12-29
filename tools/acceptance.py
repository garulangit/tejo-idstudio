"""Uji beban bisnis asli dengan JPEG penanda, tanpa data operator."""

import argparse
import base64
import json
import multiprocessing
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.core import digest, require, uid
from app.design import DEFAULT, IMPACT, KINDS
from app.production import render_job
from app.service import Studio
from tools.simulate import chart


def camera(s, i, count, redo=False):
    with s.tx():
        s.queue(i, "called")
        sid = s.start(i, 1)
        for n in range(3):
            marker = i + count * n + int(redo) * count * 3
            raw = chart(marker)
            id = s.manual(sid, base64.b64encode(raw))
            require(s.source(id) == raw)
        s.session_action(sid, "drain")
        s.quiet -= 2
        s.tick()
        p = s.preview(sid, id, dict.fromkeys(KINDS, DEFAULT))
        job = s.approve(sid, id, p["token"], f"{i:06d}", True)
        require(
            s.one("select sha256 from capture where id=?", id)["sha256"] == digest(chart(marker))
        )
        return job


def batch(s, n):
    batch = s.call(
        "preview_import",
        {
            "file": base64.b64encode(
                (ROOT / "sample-data/Dummy_600_Karyawan.xlsx").read_bytes()
            ).decode()
        },
        uid(),
    )
    require(len(batch["rows"]) == 600)
    s.call("commit_import", {"id": batch["id"]}, uid())
    s.call("checkin", {"ids": list(range(1, n + 1))}, uid())
    tasks = {}

    def collect():
        for f in wait(tasks, return_when=FIRST_COMPLETED).done:
            s.finish(tasks.pop(f), f.result())

    with ProcessPoolExecutor(
        max_workers=3, mp_context=multiprocessing.get_context("spawn")
    ) as pool:
        for i in range(1, n + 2):
            if i > n:
                require(s.one("select count(*) n from capture")["n"] == n * 3)
                with s.tx():
                    s.retake(1, "Uji ulang")
            job = camera(s, 1 if i > n else i, n, i > n)
            work = s.claim()
            require(work["id"] == job)
            tasks[pool.submit(render_job, work)] = job
            if len(tasks) >= 6:
                collect()
            if i % 25 == 0:
                print(i, flush=True)
        while tasks:
            collect()
    require(s.one("select count(*) n from approval where revoked_utc is null")["n"] == n)
    require(s.one("select count(*) n from job where state='ready'")["n"] == n + 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--synthetic", type=int, choices=range(1, 601), metavar="N", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    t = time.monotonic()
    report = {
        "scope": "Simulasi bertanda, bukan vendor",
        "count": args.synthetic,
        "status": "FAIL",
        "impact": IMPACT.is_file(),
        "T10-T12": "NOT_RUN — perlu Windows, Canon dan cetak fisik",
    }
    try:
        s = Studio(out / "Uji - Beban", True)
        try:
            batch(s, args.synthetic)
        finally:
            s.close()
        report["status"] = "PASS"
    finally:
        report["seconds"] = round(time.monotonic() - t, 2)
        (out / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf8")
        print(report)


if __name__ == "__main__":
    main()
