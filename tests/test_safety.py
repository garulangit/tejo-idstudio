import pytest

from app.core import uid
from app.service import Studio
from tools.simulate import chart

from .test_capture import begin
from .test_design import review


def test_repeat_and_relink(tmp_path):
    s = Studio(tmp_path, True)
    r = review(s)
    p = s.preview(**r)
    s.approve(r["sid"], r["id"], p["token"], "000023", True)
    s.retake(1, "Uji salah pilih")
    s.queue(1, "called")
    assert s.roster()[0]["stale"]
    sid = s.start(1, 1)
    import base64

    id = s.call("manual", {"sid": sid, "file": base64.b64encode(chart(1)).decode()}, uid())
    assert s.gallery()[0]["state"] == "quarantine" and not s.camera_state()["shots"]
    with pytest.raises(ValueError):
        s.link(id, sid, "23")
    s.link(id, sid, "000023")
    assert s.camera_state()["shots"][0]["id"] == id
    s.close()


def test_idempotency(tmp_path):
    s = Studio(tmp_path, True)
    sid = begin(s)
    key = uid()
    first = s.call("manual", {"sid": sid}, key)
    assert first == s.call("manual", {"sid": sid}, key)
    with pytest.raises(ValueError):
        s.call("session_action", {"sid": sid, "action": "cancel"}, key)
    assert len(s.gallery()) == 1
    s.close()


def test_disabled_called(tmp_path):
    s = Studio(tmp_path, True)
    for i in range(2):
        s.save({"nik": str(i), "name": "A", "position": "A", "operator": "AMI"})
    s.checkin([1, 2])
    s.queue(1, "called")
    s.save(dict(s.roster()[0], active=False))
    s.queue(2, "called")
    assert s.roster()[0]["state"] == "skipped"
    s.close()


def test_lost_pending(tmp_path):
    s = Studio(tmp_path, True)
    begin(s)
    p = s.inbox / "A.JPG"
    p.write_bytes(chart(8))
    with s.tx():
        s.scan()
    with pytest.raises(ValueError):
        s.call("session_action", {"sid": s.session()["id"], "action": "resume"}, uid())
    for _ in range(3):
        s.tick()
    assert not s.camera_state()["shots"] and s.gallery()[0]["state"] == "quarantine"
    s.close()


def test_reuse(tmp_path):
    s = Studio(tmp_path, True)
    r = review(s)
    s.session_action(r["sid"], "cancel")
    s.save({"nik": "23", "name": "B", "position": "A", "operator": "AMI"})
    s.checkin([2])
    s.queue(2, "called")
    second = s.start(2, 1)
    with pytest.raises(ValueError):
        s.reuse(r["id"], second, "23")
    s.session_action(second, "cancel")
    s.queue(1, "called")
    sid = s.start(1, 1)
    other = s.reuse(r["id"], sid, "000023")
    assert other != r["id"] and s.source(other) == s.source(r["id"])
    s.close()
