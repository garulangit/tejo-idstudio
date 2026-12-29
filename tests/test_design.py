import pytest, base64
from io import BytesIO
from PIL import Image
from app.design import DEFAULT, KINDS, fonts, calibrated, rr, suggest
from app.capture import decode
from app.service import Studio
from .test_capture import begin
from tools.simulate import chart


def review(s):
    sid = begin(s)
    with s.tx():
        id = s.manual(sid)
        s.session_action(sid, "drain")
        s.quiet -= 2
        s.tick()
        return dict(id=id, sid=sid, crops=dict.fromkeys(KINDS, DEFAULT))


def test_design(tmp_path, monkeypatch):
    s = Studio(tmp_path, True)
    r = review(s)
    assert s.suggest(r["id"])["warn"]
    p = s.preview(**r)
    assert p["front"]["ppi"] > 300 and p["board"]["image"].startswith("data:")
    with pytest.raises(ValueError):
        s.approve(r["sid"], r["id"], p["token"], "23", True)
    with s.tx():
        job = s.approve(r["sid"], r["id"], p["token"], "000023", True)
    assert s.one("select state from job where id=?", job)["state"] == "queued"
    assert s.source(r["id"]) == chart(1)
    m = s.template()["mapping"]
    with pytest.raises(ValueError):
        s.calibrate(m, 1, "W" * 120)
    s.calibrate(m, 1, "ÉKA", True)
    assert s.roster()[0]["stale"]
    m["templates"]["front"]["photo"]["inner"][0] = -1
    with pytest.raises(ValueError):
        calibrated(m)
    monkeypatch.setattr("app.design.IMPACT", tmp_path / "absent")
    with pytest.raises(ValueError):
        fonts(False)
    s.close()


def test_exif(tmp_path):
    img = Image.new("RGB", (120, 80))
    b = BytesIO()
    e = Image.Exif()
    e[274] = 6
    img.save(b, "JPEG", exif=e)
    assert decode(b.getvalue())[0].size == (80, 120)
    assert suggest(b.getvalue())["warn"]
    s = Studio(tmp_path, True)
    r = review(s)
    p = s.preview(**r)
    (s.inbox / "late.jpg").write_bytes(chart(4))
    with pytest.raises(ValueError):
        s.approve(r["sid"], r["id"], p["token"], "000023", True)
    assert not s.rows("select * from approval")
    s.close()
