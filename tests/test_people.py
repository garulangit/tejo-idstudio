import base64, pytest
from concurrent.futures import ThreadPoolExecutor
from openpyxl import Workbook
from io import BytesIO
from app.service import Studio
from app.core import BASE, uid
from app.people import HEADERS


def excel(rows):
    b = Workbook()
    s = b.active
    s.title = "Karyawan"
    s.append(HEADERS)
    for row in rows:
        s.append(row)
    f = BytesIO()
    b.save(f)
    return base64.b64encode(f.getvalue()).decode()


def test_import(tmp_path):
    s = Studio(tmp_path, True)
    data = base64.b64encode(
        (BASE / "sample-data/Dummy_600_Karyawan.xlsx").read_bytes()
    ).decode()
    assert not s.preview_import(excel([]))["rows"]
    for _ in range(2):
        r = s.call("preview_import", dict(file=data), uid())
        assert s.call("commit_import", dict(id=r["id"]), uid()) == 600
    assert len(s.roster()) == 600 and s.roster()[22]["nik"] == "000023"
    entries = [
        [k, "A", "B", "AMI"]
        for k in ["23", 23, "ab", "AB", "nul", "../x", "=1", "000023"]
    ]
    r = s.preview_import(excel(entries))
    assert [x["line"] for x in r["rows"] if "error" in x] == [3, 4, 5, 6, 7, 8]
    p = s.roster()[22]
    s.checkin([p["id"]])
    s.save(dict(p, name="D'Arcy"))
    with pytest.raises(ValueError):
        s.call("commit_import", dict(id=r["id"]), uid())
    assert len(s.roster()) == 600 and s.roster()[0]["queue_no"] == 1
    s.close()


def test_queue(tmp_path, monkeypatch):
    s = Studio(tmp_path, False)
    for i in range(2):
        s.save(dict(nik=str(i), name="A", operator="AMI", position="B"))
    with ThreadPoolExecutor(2) as pool:
        list(
            pool.map(lambda _: s.call("checkin", dict(ids=[2, 1, 2]), uid()), range(4))
        )
    assert [p["queue_no"] for p in s.roster()] == [1, 2]
    s.queue(1, "skipped")
    s.queue(2, "called")
    with pytest.raises(ValueError):
        s.queue(1, "called")
    monkeypatch.setattr("app.people.day", lambda: "2029-12-12")
    s.checkin([1])
    assert s.roster()[0]["queue_no"] == 1
    s.close()
