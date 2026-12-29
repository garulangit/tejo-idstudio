import pytest
from fastapi.testclient import TestClient

from app.core import BASE, Store
from app.main import Hub, api


def test_api(tmp_path):
    hub = Hub(tmp_path)
    try:
        with pytest.raises(ValueError):
            Hub(tmp_path)
        with TestClient(api(hub, 6001, "test"), base_url="http://127.0.0.1:6001") as c:
            assert c.get("/api/events").status_code == 403
            c.headers.update({"x-studio": "test"})
            for h in [{"host": "evil"}, {"origin": "https://evil"}]:
                assert c.post("/api/health", json={}, headers=h).status_code == 403
            assert c.post("/api/open", json={"data": {"name": "Uji", "demo": True}}).json()["demo"]
            assert c.post("/api/preflight", json={}).json()["templates"] == 3
            assert c.post("/api/sample", json={}).json().startswith("iVBOR")
    finally:
        hub.close()
    with pytest.raises(ValueError):
        Store(tmp_path / "Uji - Uji", False)
    store = Store(tmp_path / "Uji - Uji", True)
    assert store.db.execute("pragma foreign_keys").fetchone()[0] == 1
    store.close()


def test_root(tmp_path):
    for root in [BASE, BASE.anchor]:
        with pytest.raises(ValueError):
            Store(root, True)
    f = tmp_path / "file"
    f.touch()
    with pytest.raises(OSError):
        Store(f, True)


def test_picker(tmp_path):
    paths = iter([tmp_path / "data", tmp_path / "data" / "Incoming", tmp_path / "other"])
    h = Hub(tmp_path / "initial", picker=lambda: next(paths))
    try:
        assert h.dispatch("pick", {"data": {"folder": "/"}})["base"] == str(tmp_path / "data")
        with pytest.raises(ValueError):
            h.dispatch("pick", {"data": {"backup": True}})
        assert h.dispatch("pick", {"data": {"backup": True}})["backup"] == str(tmp_path / "other")
    finally:
        h.close()


def test_normalized_root(tmp_path):
    (tmp_path / "alias").mkdir()
    h = Hub(tmp_path / "alias" / ".." / "data")
    try:
        assert h.dispatch("open", {"data": {"name": "Uji", "demo": True}})["demo"]
        assert h.studio.inbox == h.studio.inbox.resolve()
    finally:
        h.close()
