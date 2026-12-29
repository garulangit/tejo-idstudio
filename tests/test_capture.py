import subprocess
import sys
import time

import pytest

from app.core import BASE, uid
from app.service import Studio
from tools.simulate import chart


def begin(s):
    with s.tx():
        i = s.save({"name": "A", "position": "KRU", "nik": "000023", "operator": "AMI"})
        s.checkin([i])
        s.queue(1, "called")
        return s.start(1, 1)


def wait_for(fn):
    for _ in range(100):
        if fn():
            return
        time.sleep(0.12)
    raise AssertionError("timeout")


def test_watch(tmp_path):
    s = Studio(tmp_path, True, True)
    try:
        sid = begin(s)
        with pytest.raises(ValueError):
            s.call("start", {"id": 1, "revision": 1}, uid())
        time.sleep(1.6)
        n = 1
        for mode in ["normal", "slow", "rename", "duplicate", "broken"]:
            subprocess.run(
                [
                    sys.executable,
                    str(BASE / "tools/simulate.py"),
                    "--out",
                    str(s.inbox),
                    "--mode",
                    mode,
                    "--start",
                    str(n),
                    "--count",
                    "2",
                ],
                check=True,
            )
            n += 2
        wait_for(
            lambda: (
                len(s.call("gallery", {}, uid())) == 10
                and not s.call("state", {}, uid())["pending"]
            )
        )
        shots = s.call("state", {}, uid())["shots"]
        assert len(shots) == 7
        assert s.source(shots[0]["id"]) == chart(1)
        (s.inbox / "TEST_000001.JPG").write_bytes(chart(33))
        wait_for(lambda: len(s.call("state", {}, uid())["shots"]) == 8)
        s.call("session_action", {"sid": sid, "action": "drain"}, uid())
        wait_for(lambda: s.call("state", {}, uid())["session"]["state"] == "review")
        (s.inbox / "late.JpG").write_bytes(chart(100))
        wait_for(lambda: s.call("gallery", {}, uid())[0]["state"] == "quarantine")
    finally:
        s.close()


def test_interrupt(tmp_path):
    s = Studio(tmp_path, True)
    sid = begin(s)
    p = s.inbox / "a.jpeg"
    p.write_bytes(chart(1)[:100])
    s.scan()
    s.session_action(sid, "cancel")
    with pytest.raises(ValueError):
        s.start(1, 1)
    s.close()
    p.write_bytes(chart(1))
    s = Studio(tmp_path, True)
    for _ in range(3):
        s.tick()
    assert s.gallery()[0]["state"] == "quarantine"
    s.queue(1, "called")
    sid = s.start(1, 1)
    s.link(s.gallery()[0]["id"], sid, "000023")
    s.manual(sid)
    s.close()
    s = Studio(tmp_path, True)
    assert s.session()["state"] == "interrupted"
    s.close()


def test_event_after_scan(tmp_path):
    s = Studio(tmp_path, True)
    sid = begin(s)
    s.db.execute("update session set opened_utc='2025-01-01T00:00:00+00:00'")
    a = s.inbox / "delayed.jpg"
    b = s.inbox / "lost.jpg"
    a.write_bytes(chart(21))
    b.write_bytes(chart(22))
    s.scan()
    s.observe(a, "")
    for _ in range(3):
        s.tick()
    shots = s.camera_state()["shots"]
    assert len(shots) == 1 and s.source(shots[0]["id"]) == chart(21)
    s.session_action(sid, "cancel")
    s.observe(b, "")
    assert len([r for r in s.gallery() if r["state"] == "quarantine"]) == 1
    s.close()
