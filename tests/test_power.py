"""Matikan hanya proses anak sintetis pada batas commit/rename yang ditentukan."""

import multiprocessing
import time
from unittest.mock import patch

import pytest

from app.backup import backup, inspect
from app.core import uid
from app.export import package, snapshot
from app.production import render_job
from app.service import Studio
from tools.simulate import chart

from .test_design import review


def interrupt(root, point, pipe):
    s = Studio(root, True)

    def block(*args, **kwargs):
        pipe.send("staging")
        time.sleep(120)

    if point == "transfer":
        p = s.inbox / "test.jpg"
        p.write_bytes(chart(1))
        with s.tx():
            s.scan()
        with patch("app.capture.atomic", block):
            for _ in range(3):
                with s.tx():
                    s.tick()
    elif point == "backup":
        with patch("zipfile.ZipFile.write", block):
            backup(s.root, s.destination, uid())
    else:
        data = review(s)
        proof = s.preview(**data)
        with s.tx():
            s.approve(data["sid"], data["id"], proof["token"], "000023", True)
            if point == "approve":
                block()
        work = s.claim()
        s.finish(work["id"], render_job(work))
        with s.tx():
            id = s.schedule("export", {"ids": [1], "formats": ["pdf"]})
        with s.tx():
            s.db.execute("update tasks set state='working' where id=?", (id,))
        with patch("zipfile.ZipFile.write", block):
            package(root, id, snapshot(s, [1], ["pdf"]))


@pytest.mark.parametrize("point", ["transfer", "approve", "export", "backup"])
def test_power(point, tmp_path):
    s = Studio(tmp_path, True)
    old = backup(tmp_path, s.destination, uid())
    s.close()
    ctx = multiprocessing.get_context("spawn")
    reader, writer = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=interrupt, args=(tmp_path, point, writer))
    proc.start()
    try:
        assert reader.poll(100) and reader.recv() == "staging"
    finally:
        proc.kill()
        proc.join(10)
    assert proc.exitcode != 0
    s = Studio(tmp_path, True)
    try:
        assert s.archives() == [old.split("/")[-1].split("\\")[-1]]
        assert inspect(s.db)["approval"] == int(point == "export")
        if point == "approve":
            assert s.session()["state"] == "interrupted" and not s.rows("select * from job")
        if point == "transfer":
            for _ in range(3):
                s.tick()
            assert s.gallery()[0]["state"] == "quarantine" and s.source(
                s.gallery()[0]["id"]
            ) == chart(1)
        if point == "export":
            t = s.task_state()["tasks"][0]
            assert t["state"] == "paused"
            s.control(t["id"], "resume")
            assert s.one("select state from tasks")["state"] == "queued"
            assert package(tmp_path, t["id"], snapshot(s, [1], ["pdf"])).endswith("SIMULASI.zip")
    finally:
        s.close()
