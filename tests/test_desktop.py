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
