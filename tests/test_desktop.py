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
        "drop table drafts; drop table shipped; drop index one_open; drop index job_approval; pragma user_version=1;"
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
