import json

import pytest

from app.core import canonical, uid
from app.export import snapshot
from app.production import render_job
from app.service import Studio
from renderer import render as rr

from .test_design import review


def test_upgrade(tmp_path):
    s = Studio(tmp_path, True)
    m = s.template()["mapping"]
    m["templates"]["board"] = rr.LEGACY_BOARD
    s.db.execute("update templates set data=?", (canonical(m),))
    r = review(s)
    proof = s.preview(**r)
    j = s.approve(r["sid"], r["id"], proof["token"], "000023", True)
    s.finish(j, render_job(s.claim()))
    before = snapshot(s, [1], ["pdf"])["rows"][0]
    s.close()
    import sqlite3

    db = sqlite3.connect(tmp_path / "DB/studio.db")
    db.executescript(
        "drop table drafts; drop table shipped; drop index one_open; drop index job_approval; drop index crew_days; pragma user_version=1;"
    )
    db.close()
    s = Studio(tmp_path, True)
    assert len(s.archives()) == 1
    s.call("upgrade_board", {"version": 1}, uid())
    assert snapshot(s, [1], ["pdf"])["rows"][0] == before
    proof = s.board_revision(j)
    with pytest.raises(ValueError):
        s.board_revision(j, "wrong")
    new = s.board_revision(j, proof["token"])
    s.finish(new, render_job(s.claim()))
    after = snapshot(s, [1], ["pdf"])["rows"][0]
    assert (
        before["path"] != after["path"]
        and before["hashes"]["board.pdf"] != after["hashes"]["board.pdf"]
    )
    for ext in ("pdf", "jpg", "png"):
        assert before["hashes"]["front." + ext] == after["hashes"]["front." + ext]
    assert (
        len(s.gallery()) == 1
        and json.loads(s.one("select identity_json from approval")["identity_json"])["template"]
        == 1
    )
    s.close()


def test_resume_and_stale(tmp_path, monkeypatch):
    from app.core import day
    from app.design import DEFAULT, KINDS
    from app.main import Hub

    pointer = tmp_path / "last"
    h = Hub(tmp_path / "base")
    h.remember(pointer)
    h.dispatch("open", {"data": {"demo": True, "name": "Kru"}})
    s = h.studio
    for nik in ("001", "002"):
        s.save({"nik": nik, "name": "Nama", "position": "Kru", "operator": "AMI"})
    action = {"id": 1, "revision": 1, "date": day(), "begin": True}
    assert s.call("arrive", action, "once") == s.call("arrive", action, "once") == 1
    sid = s.session()["id"]
    id = s.call("manual", {"sid": sid}, uid())
    rev = s.session()["revision"]
    crops = {key: dict(DEFAULT, zoom=1.2) for key in KINDS}
    assert (
        s.call(
            "draft",
            {"id": id, "sid": sid, "version": 0, "revision": rev, "crops": crops, "pinned": True},
            uid(),
        )
        == 1
    )
    s.call("arrive", dict(action, id=2, begin=False), uid())
    assert s.session()["id"] == sid
    h.close()
    h = Hub(tmp_path / "base")
    h.remember(pointer)
    s = h.studio
    assert (
        s.session()["state"] == "interrupted"
        and json.loads(s.camera_state()["draft"]["crops"]) == crops
    )
    s.call("session_action", {"sid": sid, "action": "resume"}, uid())
    rev = s.session()["revision"]
    proof = s.call(
        "preview", {"id": id, "sid": sid, "crops": crops, "revision": rev, "version": 1}, uid()
    )
    approve = {
        "id": id,
        "sid": sid,
        "token": proof["token"],
        "nik": "001",
        "confirmed": True,
        "revision": rev,
    }
    s.call("manual", {"sid": sid}, uid())
    with pytest.raises(ValueError):
        s.call("approve", approve, uid())
    monkeypatch.setattr("app.people.day", lambda: "2099-12-02")
    monkeypatch.setattr("app.core.day", lambda: "2099-12-02")
    assert s.state()["previous"][0]["nik"] == "002" and s.session()["id"] == sid
    assert s.call("arrive", dict(action, id=2, begin=False, date="2099-12-02"), uid()) == 1
    h.close()
    (tmp_path / "base").rename(tmp_path / "moved")
    h = Hub(tmp_path / "base")
    h.remember(pointer)
    assert h.problem and not h.studio and not (h.base / "Uji - Kru").exists()
    h.close()


def test_transfer_without_identity(tmp_path):
    from tools.simulate import chart

    from .test_capture import begin

    s = Studio(tmp_path, True)
    s.transfer_test(True)
    f = s.inbox / "TEST.JPG"
    f.write_bytes(chart(99))
    s.observe(f, "")
    for _ in range(3):
        s.tick()
    assert s.camera_state()["tested"]
    s.transfer_test(False)
    sid = begin(s)
    with pytest.raises(ValueError):
        s.call("link", {"sid": sid, "id": s.gallery()[0]["id"], "nik": "000023"}, uid())
    assert not s.camera_state()["shots"]
    s.inbox.rename(tmp_path / "unplugged")
    with pytest.raises(ValueError):
        s.scan()
    s.close()


def test_shipped(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from pathlib import Path

    from app.core import checksum
    from tools.acceptance import batch

    s = Studio(tmp_path, True)
    batch(s, 2)
    jobs = [p["job"] for p in s.roster()]

    def request(i):
        return s.call(
            "schedule",
            {
                "kind": "export",
                "options": {
                    "ids": [i],
                    "partial": True,
                    "formats": ["jpg"],
                    "expected": [jobs[i - 1]],
                    "fresh": True,
                },
            },
            uid(),
        )

    with ThreadPoolExecutor(1) as pool:
        for i in (1, 2):
            id = request(i)
            with pytest.raises(ValueError):
                request(i)
            assert s.run_task(pool)
            record = s.one("select * from tasks where id=?", id)
            assert record["state"] == "ready"
            assert s.one("select sha from shipped where task_id=?", id)["sha"] == checksum(
                Path(record["result"])
            )
            with pytest.raises(ValueError):
                request(i)
            assert sum(r["shipped"] for r in s.roster()) == i
    s.close()
